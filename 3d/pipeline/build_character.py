#!/usr/bin/env python3
"""Assemble le personnage à partir des modules de studio/ puis rend les images de revue.

  python pipeline/build_character.py --iter 1 --check     # construit seulement, vérifie, ~5 s
  python pipeline/build_character.py --iter 1             # + 3 plans fixes + clips corps/visage
Sorties : out/studio/iter_N/{full,three_quarter,face}.png, clip_full.mp4, clip_face.mp4, sheet.png, report.json
"""
import argparse, importlib, json, subprocess, sys, time, traceback
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))
import bpy  # noqa: E402
import render as R  # noqa: E402

# (module, fonction) – l'ordre est le contrat
PIPELINE = [("skeleton", "build"), ("shapes_body", "build"), ("shapes_head", "build"),
            ("face_expressions", "apply"), ("face_eyes", "apply"),      # visage AVANT matériaux : tout objet créé est habillé
            ("materials_skin", "apply"), ("materials_outfit", "apply"),
            ("anim_locomotion", "animate"), ("anim_secondary", "animate")]


def run_module(ctx, mod, fn, report):
    t = time.time()
    try:
        getattr(importlib.import_module(f"studio.{mod}"), fn)(ctx)
        report["modules"][mod] = {"ok": True, "s": round(time.time() - t, 2)}
    except Exception:
        report["modules"][mod] = {"ok": False, "error": traceback.format_exc(limit=4)}
        print(f"[FAIL] {mod}\n{report['modules'][mod]['error']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iter", type=int, required=True)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--res", default="640x360")
    ap.add_argument("--step", type=int, default=4, help="1 image de clip toutes les N frames")
    ap.add_argument("--stills", action="store_true", help="rendu rapide : 3 images fixes seulement (~30 s), pas de clips")
    ap.add_argument("--frame", type=int, default=12, help="frame des images fixes")
    ap.add_argument("--save-blend", action="store_true")
    a = ap.parse_args()

    out = ROOT / "out" / "studio" / f"iter_{a.iter}"
    out.mkdir(parents=True, exist_ok=True)
    sc = R.reset_scene()
    sc.frame_start, sc.frame_end = 1, 47
    ctx = SimpleNamespace(scene=sc, frames=(1, 47), fps=24, meshes=[], rig=None, cameras={}, bounds=None)
    report = {"iter": a.iter, "modules": {}}

    for mod, fn in PIPELINE:
        run_module(ctx, mod, fn, report)
    if ctx.rig is None:
        sys.exit("skeleton a échoué : abandon")

    meshes = [o for o in ctx.meshes if o.type == "MESH"]
    sc.frame_start, sc.frame_end = ctx.frames
    ctx.bounds = R.scene_bounds(sc, meshes) if meshes else None
    if ctx.bounds is None:
        sys.exit("aucun mesh : abandon")
    run_module(ctx, "stage", "setup", report)

    head = bpy.data.objects.get("Head")
    sk = head.data.shape_keys if head and head.data else None
    act = ctx.rig.animation_data.action if ctx.rig.animation_data else None
    report["stats"] = dict(
        meshes=len(meshes), tris=sum(len(o.data.polygons) for o in meshes),
        shape_keys=[k.name for k in sk.key_blocks] if sk else [],
        face_animated=bool(sk and sk.animation_data and sk.animation_data.action),
        body_fcurves=len(R.fcurves_of(act)) if act else 0,
        bones_animated=sorted({fc.data_path.split('"')[1] for fc in R.fcurves_of(act)}) if act else [],
        materials_missing=[o.name for o in meshes if not o.data.materials],
        cameras=list(ctx.cameras), bounds=[list(map(lambda v: round(v, 2), b)) for b in ctx.bounds])
    fb = bpy.data.materials.new("FALLBACK_MAGENTA"); fb.use_nodes = True
    fb.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 0, 1, 1)
    for o in meshes:                       # magenta = matériau oublié, visible immédiatement à l'image
        if not o.data.materials:
            o.data.materials.append(fb)
    report["ok"] = (all(m["ok"] for m in report["modules"].values()) and len(ctx.cameras) == 3
                    and not report["stats"]["materials_missing"])
    print(json.dumps(report["stats"], indent=1))

    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "character.blend"))
    if not a.check and report["ok"]:
        render_all(ctx, a, out, report)
    (out / "report.json").write_text(json.dumps(report, indent=1))
    print("[BUILD]", "OK" if report["ok"] else "ÉCHEC (voir report.json)")
    sys.exit(0 if report["ok"] else 1)


def acquire_render_slot(max_slots=2):
    """File d'attente de rendu : au plus `max_slots` rendus Cycles simultanés (le CPU n'a que 4 cœurs).
    Verrou fichier (flock) : libéré automatiquement à la fin du processus."""
    import fcntl
    paths = [Path(f"/tmp/mila_render_slot_{i}.lock") for i in range(max_slots)]
    t0 = time.time()
    while True:
        for p in paths:
            fh = open(p, "w")
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                if time.time() - t0 > 1:
                    print(f"[QUEUE] attendu {time.time() - t0:.0f} s pour un créneau de rendu")
                return fh                     # garder la référence : le verrou tient tant que fh vit
            except OSError:
                fh.close()
        time.sleep(3)


def render_all(ctx, a, out, report):
    _slot = acquire_render_slot()
    sc = ctx.scene
    w, h = (int(x) for x in a.res.split("x"))
    R.configure_render(sc, dict(R.PRESETS["draft"], samples=a.samples), (w, h), ctx.fps)
    sc.cycles.use_adaptive_sampling = False
    t0 = time.time()
    mid = a.frame
    for name, cam in ctx.cameras.items():
        sc.camera = cam
        sc.frame_set(mid)
        sc.render.resolution_x, sc.render.resolution_y = (h, h) if name == "face" else (w, h)
        sc.render.filepath = str(out / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    for name in (() if a.stills else ("full", "face")):
        d = out / f"clip_{name}"
        d.mkdir(exist_ok=True)
        sc.camera = ctx.cameras[name]
        sc.render.resolution_x, sc.render.resolution_y = (h, h) if name == "face" else (w, h)
        for i, f in enumerate(range(ctx.frames[0], ctx.frames[1] + 1, a.step)):
            sc.frame_set(f)
            sc.render.filepath = str(d / f"f_{i:03d}.png")
            bpy.ops.render.render(write_still=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "8", "-i", str(d / "f_%03d.png"),
                        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(out / f"clip_{name}.mp4")], check=True)
    if not a.stills:
        make_sheet(out)
    report["render_seconds"] = round(time.time() - t0)


def make_sheet(out):
    from PIL import Image
    imgs = [Image.open(out / f"{n}.png").convert("RGB") for n in ("full", "three_quarter", "face")]
    faces = sorted((out / "clip_face").glob("f_*.png"))[::2][:6]
    bodies = sorted((out / "clip_full").glob("f_*.png"))[::2][:6]
    th = 220
    def row(paths):
        ims = [Image.open(p).convert("RGB") for p in paths]
        ims = [i.resize((int(i.width * th / i.height), th)) for i in ims]
        r = Image.new("RGB", (sum(i.width for i in ims), th)); x = 0
        for i in ims: r.paste(i, (x, 0)); x += i.width
        return r
    rows = [row([out / "full.png", out / "three_quarter.png", out / "face.png"]), row(bodies), row(faces)]
    W = max(r.width for r in rows)
    sheet = Image.new("RGB", (W, th * len(rows)), (20, 20, 24))
    for k, r in enumerate(rows): sheet.paste(r, (0, k * th))
    sheet.save(out / "sheet.png")


if __name__ == "__main__":
    main()
