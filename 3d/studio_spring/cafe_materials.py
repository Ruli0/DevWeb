"""Matériaux it.5 : remplace les textures Spring interdites (fabrics/*, grunge/*) par du CC0 Poly Haven
(wool_boucle pour les tissus, brown_leather pour les bottes) en gardant la teinte d'origine ; matériaux du décor.

Principe : chaque Image Texture au chemin interdit reçoit une image générée (sans fichier) =
structure (luminance normalisée) de la texture Poly Haven x couleur moyenne de l'image d'origine.
Les liens de nœuds sont inchangés ; les cartes de normales deviennent des normales plates.
"""
import os
import numpy as np
import bpy

PH = "/home/user/DevWeb/3d/assets/polyhaven/textures"
WOOL = PH + "/wool_boucle/textures/wool_boucle_diff_1k.jpg"
LEATHER = PH + "/brown_leather/textures/brown_leather_albedo_1k.jpg"
FORBIDDEN = ("fabrics", "grunge", "rocky_ridge", "hdri")
DESAT = 0.15          # désaturation légère de la teinte d'origine
MIN_ROUGH_WOOL = 0.7
_cache = {}


def _is_forbidden(img):
    p = (img.filepath or "").replace("\\", "/").lower() if img else ""
    return any(k in p for k in FORBIDDEN)


def _load_src(path):
    if path in _cache:
        return _cache[path]
    img = bpy.data.images.load(path, check_existing=True)
    n = img.size[0] * img.size[1] * img.channels
    a = np.empty(n, dtype=np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(img.size[1], img.size[0], img.channels)[..., :3]
    lum = a @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    lum = lum / max(float(lum.mean()), 1e-4)       # moyenne 1 : la teinte d'origine est conservée
    _cache[path] = (lum, img.size[0], img.size[1])
    return _cache[path]


def _stats(img):
    """(moyenne, écart-type) par canal (RGB, tampon d'affichage) d'une image d'origine, via une copie 128x128."""
    c = img.copy()
    try:
        c.scale(128, 128)
        a = np.empty(128 * 128 * c.channels, dtype=np.float32)
        c.pixels.foreach_get(a)
        a = a.reshape(-1, c.channels)
        if c.channels < 3:
            a = np.repeat(a[:, :1], 3, axis=1)
        a = a[:, :3]
        return a.mean(axis=0), a.std(axis=0)
    finally:
        bpy.data.images.remove(c)


def _mean_color(img):
    return _stats(img)[0]


def _make(name, w, h, rgb, noncolor=False):
    im = bpy.data.images.get(name)
    if im is None:
        im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=False)
    if tuple(im.size) != (w, h):
        im.scale(w, h)
    im.pixels.foreach_set(np.dstack([rgb, np.ones(rgb.shape[:2], np.float32)]).ravel())
    im.colorspace_settings.name = "Non-Color" if noncolor else "sRGB"
    im.pack()
    return im


def _replacement(img, kind):
    """kind : 'wool' | 'leather'. Retourne une image générée sans chemin interdit."""
    base = os.path.basename(img.filepath).lower()
    name = "ph_" + kind + "_" + os.path.splitext(base)[0]
    if bpy.data.images.get(name) is not None and bpy.data.images[name].filepath == "":
        return bpy.data.images[name]
    lum, w, h = _load_src(LEATHER if kind == "leather" else WOOL)
    if "normal" in base:
        rgb = np.empty((h, w, 3), np.float32)
        rgb[...] = (0.5, 0.5, 1.0)
        return _make(name, w, h, rgb, noncolor=True)
    if base.startswith("grunge") or "bump" in base or "disp" in base:
        g = np.clip(lum * 0.5, 0, 1)                   # masque neutre gris moyen
        return _make(name, w, h, np.repeat(g[..., None], 3, axis=2), noncolor=False)
    mc, sd = _stats(img)
    gray = float(mc @ np.array([0.2126, 0.7152, 0.0722]))
    mc = mc * (1 - DESAT) + gray * DESAT
    # même moyenne ET même contraste que l'original (les rampes du shader sont réglées dessus),
    # structure = laine/cuir PH standardisée
    z = (lum - 1.0) / max(float(lum.std()), 1e-4)
    rgb = np.clip(mc[None, None, :] + z[..., None] * sd[None, None, :], 0, 1)
    return _make(name, w, h, rgb.astype(np.float32))


def _kind_for(mat_name, img_path):
    p = img_path.lower()
    if "leather" in p or "boots" in mat_name:
        return "leather"
    return "wool"


def _walk_trees(mat):
    stack, seen = [mat.node_tree], set()
    while stack:
        nt = stack.pop()
        if nt is None or nt.name in seen:
            continue
        seen.add(nt.name)
        yield nt
        for n in nt.nodes:
            if n.type == 'GROUP' and n.node_tree:
                stack.append(n.node_tree)


# couleurs d'albédo cibles (sRGB hex) : (cible, part de la cible mélangée au résultat texturé)
TINTS = {
    "MAT_spring.scarf": ("#6B4A33", 0.85), "MAT_spring.scarf_ends": ("#6B4A33", 0.85),
    # NB : GEO-spring_jacket = le corps rouge du pull ; GEO-spring_pullover = les poignets crème
    "MAT_spring.jacket": ("#D4503C", 0.45), "MAT_spring.jacket_hair_ends": ("#D4503C", 0.45),
    "MAT_spring.jacket_hair_fluff": ("#D4503C", 0.45),
    "MAT_spring.pants": ("#5A4A3C", 0.92), "MAT_spring.boots_hair": ("#3A2A20", 0.95),
    "MAT_spring.pullover": ("#E8D8B8", 0.85), "MAT_spring.pullover_hair": ("#E8D8B8", 0.85),
}


def _srgb_to_lin(h):
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out) + (1.0,)


def _tint_material(m, hexcol, fac):
    """Mélange la couleur d'albédo finale (avant BSDF) avec la cible : garde le relief/structure, fixe la teinte."""
    nt, col = m.node_tree, _srgb_to_lin(hexcol)
    for n in list(nt.nodes):
        if n.type == 'BSDF_PRINCIPLED':
            sock = n.inputs["Base Color"]
        elif n.type in ('BSDF_DIFFUSE', 'BSDF_GLOSSY', 'BSDF_TRANSLUCENT'):
            sock = n.inputs["Color"]
        else:
            continue
        if sock.is_linked and sock.links[0].from_node.name.startswith("_tint"):
            continue
        mx = nt.nodes.new("ShaderNodeMix")
        mx.name = "_tint_" + n.name
        mx.data_type = 'RGBA'
        mx.blend_type = 'MIX'
        mx.inputs[0].default_value = fac
        mx.inputs[7].default_value = col
        if sock.is_linked:
            nt.links.new(sock.links[0].from_socket, mx.inputs[6])
        else:
            mx.inputs[6].default_value = sock.default_value
        nt.links.new(mx.outputs[2], sock)


def replace_spring_fabrics(ns):
    """Remplace toutes les images fabrics/grunge des matériaux des objets de ns.geo_objs.
    -> {'replaced': int, 'remaining_forbidden': list[str]}"""
    replaced = 0
    mats = {}
    for o in ns.geo_objs:
        for s in o.material_slots:
            if s.material and s.material.node_tree:
                mats[s.material.name] = s.material
    cache = {}
    for m in mats.values():
        wool_mat = False
        for nt in _walk_trees(m):
            for n in nt.nodes:
                img = getattr(n, "image", None)
                if img is None or not _is_forbidden(img):
                    continue
                kind = _kind_for(m.name, img.filepath)
                key = (img.name, kind)
                if key not in cache:
                    cache[key] = _replacement(img, kind)
                n.image = cache[key]
                replaced += 1
                wool_mat = wool_mat or kind == "wool"
        if m.name in TINTS:
            _tint_material(m, *TINTS[m.name])
        if wool_mat:
            for nt in [m.node_tree]:
                for n in nt.nodes:
                    if n.type == 'BSDF_PRINCIPLED':
                        r = n.inputs["Roughness"]
                        if not r.is_linked and r.default_value < MIN_ROUGH_WOOL:
                            r.default_value = MIN_ROUGH_WOOL
    try:
        tune_pull_skin()
    except Exception:                                  # ne jamais casser le build pour un reglage materiau
        pass
    remaining = []
    for m in mats.values():
        for nt in _walk_trees(m):
            for n in nt.nodes:
                img = getattr(n, "image", None)
                if img is not None and _is_forbidden(img):
                    remaining.append("%s | %s" % (m.name, img.filepath))
    return {"replaced": replaced, "remaining_forbidden": sorted(set(remaining))}


def tune_mouth_inside(tint=(0.07, 0.018, 0.02, 1.0)):
    """it.11 (4A) : interieur de bouche + langue (meme materiau) = rouge tres sombre (teinte levre interieure) : langue invisible, bouche = cavite."""
    m = bpy.data.materials.get("MAT_spring.head.mouth_inside")
    if not (m and m.node_tree) or m.node_tree.nodes.get("_mouth_dark"):
        return {}
    nt = m.node_tree
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            inp = n.inputs["Base Color"]
            mx = nt.nodes.new("ShaderNodeMix")
            mx.name = "_mouth_dark"
            mx.data_type = 'RGBA'
            mx.blend_type = 'MULTIPLY'
            mx.inputs[0].default_value = 1.0
            mx.inputs[7].default_value = tint
            if inp.is_linked:
                nt.links.new(inp.links[0].from_socket, mx.inputs[6])
            else:
                mx.inputs[6].default_value = inp.default_value
            nt.links.new(mx.outputs[2], inp)
            n.inputs["Roughness"].default_value = 0.8
            if "Specular IOR Level" in n.inputs:
                n.inputs["Specular IOR Level"].default_value = 0.1
            if "Subsurface Weight" in n.inputs:
                n.inputs["Subsurface Weight"].default_value = 0.0
    return {"mouth_inside": True}


def tune_pull_skin():
    """it.11 (2e passe, defauts 24/23/N13) : pull = laine mate (roughness >= 0,55, bump laine 0,6, sheen) ; peau = SSS (rayon 1/0,35/0,2 x 0,02 m)."""
    out = {}
    m = bpy.data.materials.get("MAT_spring.pullover")
    if m and m.node_tree:
        nt = m.node_tree
        for n in nt.nodes:
            if n.type == 'BUMP' and n.name == 'Bump':
                n.inputs["Strength"].default_value = 0.6
            if n.type == 'BSDF_PRINCIPLED':
                r = n.inputs["Roughness"]
                if r.is_linked and not nt.nodes.get("_wool_rough"):
                    mx = nt.nodes.new("ShaderNodeMath")
                    mx.name = "_wool_rough"
                    mx.operation = 'MAXIMUM'
                    mx.inputs[1].default_value = 0.7
                    src = r.links[0].from_socket
                    nt.links.new(src, mx.inputs[0])
                    nt.links.new(mx.outputs[0], r)
                elif not r.is_linked:
                    r.default_value = max(r.default_value, 0.7)
                n.inputs["Specular IOR Level"].default_value = 0.25
                n.inputs["Sheen Weight"].default_value = 0.35
                n.inputs["Sheen Roughness"].default_value = 0.5
        out["pull"] = True
    out.update(tune_mouth_inside())
    h = bpy.data.materials.get("MAT_spring.head")
    if h and h.node_tree:
        for n in h.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                n.inputs["Subsurface Weight"].default_value = 0.6
                n.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
                n.inputs["Subsurface Scale"].default_value = 0.02
        out["skin_sss"] = True
    return out


def apply_cafe_materials(cafe):
    """Décor : roughness >= 0,6 (>= 0,45 pour métaux/ampoules), albédo légèrement désaturé."""
    seen, min_r = set(), 1.0
    for o in cafe.objs:
        for s in getattr(o, "material_slots", []):
            m = s.material
            if not m or m.name in seen or not m.node_tree:
                continue
            seen.add(m.name)
            for n in m.node_tree.nodes:
                if n.type != 'BSDF_PRINCIPLED':
                    continue
                metal = n.inputs["Metallic"].default_value > 0.5
                floor = 0.45 if metal else 0.6
                r = n.inputs["Roughness"]
                if not r.is_linked:
                    r.default_value = max(r.default_value, floor)
                    min_r = min(min_r, r.default_value)
                c = n.inputs["Base Color"]
                if not c.is_linked:
                    v = list(c.default_value)
                    g = 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
                    c.default_value = tuple(x * 0.7 + g * 0.3 for x in v[:3]) + (v[3],)
    return {"materials": len(seen), "min_roughness": min_r if seen else 1.0}
