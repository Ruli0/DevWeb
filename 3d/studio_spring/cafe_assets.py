"""cafe_assets : telechargement, cache, verification et import des assets Poly Haven (CC0).

Reseau : uniquement api.polyhaven.com et dl.polyhaven.org (User-Agent 'asset-fetch').
Import : append de `objects` + `materials` seulement (jamais worlds/scenes/objets de demo).
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
CACHE = ROOT / "assets" / "polyhaven"
MANIFEST = ROOT / "agents" / "iter_5" / "polyhaven_manifest.json"
UA = "asset-fetch"
RES = "1k"
MAX_BYTES = 150 * 1024 * 1024
ALLOWED_HOSTS = {"api.polyhaven.com", "dl.polyhaven.org"}
_KIND_BY_TYPE = {0: "hdris", 1: "textures", 2: "models"}
_DEMO_PREFIXES = ("Sphere", "Plane", "Rim", "Kick", "Key", "Fill", "Camera")


# ---------------------------------------------------------------- reseau
def _get(url: str, retries: int = 3) -> bytes:
    host = urllib.parse.urlparse(url).hostname
    if host not in ALLOWED_HOSTS:
        raise ValueError(f"hote non autorise: {host}")
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:  # reprise simple
            last = e
            time.sleep(1 + i)
    raise RuntimeError(f"echec {url}: {last}")


def _api(path: str):
    return json.loads(_get("https://api.polyhaven.com/" + path))


def _md5(p: pathlib.Path) -> str:
    h = hashlib.md5()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


# ---------------------------------------------------------------- manifest
def _load_manifest() -> dict:
    return json.loads(MANIFEST.read_text())


def _save_manifest(m: dict) -> None:
    MANIFEST.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n")


def _entry(m: dict, aid: str):
    for a in m["assets"]:
        if a["id"] == aid:
            return a
    return None


def manifest_urls() -> list[str]:
    """URL de page/API des assets du manifest (test des hotes contactes)."""
    return [a["page"] for a in _load_manifest()["assets"]]


def _dir(kind: str, aid: str) -> pathlib.Path:
    return CACHE / kind / aid


def _main_file(kind: str, aid: str) -> pathlib.Path:
    d = _dir(kind, aid)
    return d / (f"{aid}_{RES}.hdr" if kind == "hdris" else f"{aid}_{RES}.blend")


def _entry_ok(e: dict) -> bool:
    d = _dir(e["kind"], e["id"])
    for rel, md5 in e["files"].items():
        p = d / rel
        if not p.is_file() or _md5(p) != md5:
            return False
    return True


# ---------------------------------------------------------------- telechargement
def _plan(aid: str):
    """Retourne (kind, info, [(rel, url, md5)])."""
    info = _api(f"info/{aid}")
    kind = _KIND_BY_TYPE[info["type"]]
    files = _api(f"files/{aid}")
    out = []
    if kind == "hdris":
        f = files["hdri"][RES]["hdr"]
        out.append((f"{aid}_{RES}.hdr", f["url"], f["md5"]))
    else:
        b = files["blend"][RES]["blend"]
        out.append((f"{aid}_{RES}.blend", b["url"], b["md5"]))
        for rel, f in b.get("include", {}).items():
            out.append((rel, f["url"], f["md5"]))
    return kind, info, out


def _download(aid: str, m: dict) -> None:
    kind, info, plan = _plan(aid)
    d = _dir(kind, aid)
    sizes = {}
    for rel, url, md5 in plan:
        p = d / rel
        if p.is_file() and _md5(p) == md5:
            sizes[rel] = p.stat().st_size
            continue
        data = _get(url)
        if hashlib.md5(data).hexdigest() != md5:
            raise RuntimeError(f"md5 invalide pour {aid}/{rel}")
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(p.suffix + ".part")
        tmp.write_bytes(data)
        tmp.replace(p)
        sizes[rel] = len(data)
    total = sum(sizes.values())
    if _cache_bytes() > MAX_BYTES:
        raise RuntimeError("cache assets/polyhaven > 150 Mo")
    e = {
        "id": aid, "kind": kind, "name": info.get("name", aid), "license": "CC0",
        "polycount": None, "authors": info.get("authors", {}), "res": RES,
        "bytes": total, "page": f"https://polyhaven.com/a/{aid}",
        "files": {rel: md5 for rel, _u, md5 in plan},
    }
    old = _entry(m, aid)
    if old:
        old.update(e)
    else:
        m["assets"].append(e)


def _cache_bytes() -> int:
    return sum(p.stat().st_size for p in CACHE.rglob("*") if p.is_file())


def ensure_assets(ids: list[str]) -> dict[str, pathlib.Path]:
    """Garantit la presence (md5 verifie) des assets ; retourne {id: fichier principal}."""
    m = _load_manifest()
    changed = False
    res = {}
    for aid in ids:
        e = _entry(m, aid)
        if e is None or not _entry_ok(e) or not _main_file(e["kind"], aid).is_file():
            _download(aid, m)
            changed = True
            e = _entry(m, aid)
        res[aid] = _main_file(e["kind"], aid)
    if changed:
        m["fetched"] = time.strftime("%Y-%m-%d")
        _save_manifest(m)
    return res


def total_cache_bytes() -> int:
    return _cache_bytes()


def hdri_path(asset_id: str) -> str:
    return str(ensure_assets([asset_id])[asset_id])


# ---------------------------------------------------------------- import bpy
def purge_orphans() -> int:
    """Supprime images sans fichier (size==(0,0)) non utilisees puis orphelins. Retourne le nb supprime."""
    import bpy
    n = 0
    for im in list(bpy.data.images):
        if im.users == 0 or (tuple(im.size) == (0, 0) and im.users <= 1):
            if im.name in ("Render Result", "Viewer Node"):
                continue
            bpy.data.images.remove(im)
            n += 1
    before = _count_ids()
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    return n + max(0, before - _count_ids())


def _count_ids() -> int:
    import bpy
    return sum(len(c) for c in (bpy.data.objects, bpy.data.meshes, bpy.data.materials,
                                bpy.data.images, bpy.data.node_groups, bpy.data.textures))


def _missing_images_in(mats) -> list:
    import bpy, os
    bad = []
    for mt in mats:
        if not mt or not mt.node_tree:
            continue
        for n in mt.node_tree.nodes:
            im = getattr(n, "image", None)
            if im and im.source == "FILE" and not os.path.exists(bpy.path.abspath(im.filepath)):
                bad.append(im.name)
    return bad


def _is_demo(name: str) -> bool:
    return name.startswith(_DEMO_PREFIXES)


def load_model(asset_id: str, collection=None) -> list:
    """Append des objets (et materiaux) d'un modele PH ; les lie a `collection` (ou a la scene)."""
    import bpy
    path = ensure_assets([asset_id])[asset_id]
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = list(src.objects)
        dst.materials = [x for x in src.materials if x != "Dots Stroke"]
    objs = [o for o in dst.objects if o is not None and o.type in {"MESH", "EMPTY", "CURVE"}]
    for o in dst.objects:  # grease pencil / divers : retires
        if o is not None and o not in objs:
            bpy.data.objects.remove(o)
    tgt = collection or bpy.context.scene.collection
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        tgt.objects.link(o)
    # images referencees par les matos mais absentes (scene d'apercu) : retirees
    for im in list(bpy.data.images):
        if im.source == "FILE" and im.users == 0:
            bpy.data.images.remove(im)
    return objs


def load_material(asset_id: str):
    """Append du seul materiau d'une texture PH (jamais objets de demo, lumieres, camera)."""
    import bpy
    path = ensure_assets([asset_id])[asset_id]
    if asset_id in bpy.data.materials:
        return bpy.data.materials[asset_id]
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        names = [n for n in src.materials if n == asset_id] or \
                [n for n in src.materials if n != "Dots Stroke"][:1]
        dst.materials = names
    mat = dst.materials[0]
    mat.use_fake_user = True  # survit a purge_orphans() tant qu'aucun objet ne l'utilise
    for im in list(bpy.data.images):
        if im.source == "FILE" and im.users == 0:
            bpy.data.images.remove(im)
    return mat
