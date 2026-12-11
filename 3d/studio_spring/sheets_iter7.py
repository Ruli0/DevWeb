"""Planches it.7 : speak_sheet.png (plan visage, 4 vignettes) et cup_sheet.png (plan tasse, 4 frames).
Usage : flock /tmp/render.lock .venv/bin/python studio_spring/sheets_iter7.py --out out/spring/iter_7 [--which speak,cup]
640x360, 6 spp (4 rendus par planche, un seul Blender a la fois, sous verrou)."""
import argparse, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector
from PIL import Image
from studio_spring import check_anim, anim_speak, anim_cup, import_spring, import_phil, cafe_lighting, pose
from studio_spring.build_spring import world_bounds


def _render(sc, cam, path):
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def _sheet(paths, out):
    ims = [Image.open(p) for p in paths]
    w, h = ims[0].size
    sh = Image.new("RGB", (w * 2, h * 2))
    for i, im in enumerate(ims):
        sh.paste(im.convert("RGB"), ((i % 2) * w, (i // 2) * h))
    sh.save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out/spring/iter_7")
    ap.add_argument("--which", default="speak,cup")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    os.makedirs(a.out, exist_ok=True)
    ns, phil, cafe = check_anim.build_scene()
    sc = bpy.context.scene
    bounds = world_bounds(ns)
    cams = cafe_lighting.setup(sc, cafe, bounds)
    cafe_lighting.configure_cycles(sc, spp=8, res=(640, 360))
    sc.cycles.samples = 6
    sc.cycles.adaptive_min_samples = 4
    tmp = []
    if "speak" in a.which:
        import_phil.set_visible(phil, False)
        pose.look_at(ns.rig, Vector(cams['face']['look_target']))
        info = anim_speak.build_speech(ns, 2)
        tl = info["timeline"]
        def fr_of(ph_idx):       # frame (pair) au centre du phoneme
            _, _, t0, t1 = tl[ph_idx]
            return info["f0"] + int(round(0.5 * (t0 + t1) * 24 / 2)) * 2
        # fermee (p de « plait »), ouverte (a de « ca »), arrondie (ou de « vous »), etiree (i de « s'il »)
        idx = {"m": next(i for i, x in enumerate(tl) if x[0] == "p"), "a": next(i for i, x in enumerate(tl) if x[0] == "a"),
               "ou": next(i for i, x in enumerate(tl) if x[0] == "ou"), "i": next(i for i, x in enumerate(tl) if x[0] == "i")}
        import_spring.set_particle_lod(ns, "half")
        pose_ok = []
        for k in ("m", "a", "ou", "i"):
            f = fr_of(idx[k])
            sc.frame_set(f)
            sc.render.use_stamp = False
            p = os.path.join(a.out, "_sp_%s.png" % k)
            _render(sc, cams["face"], p)
            tmp.append(p)
            pose_ok.append((k, f))
        print("[SHEET] speak frames", pose_ok, flush=True)
        _sheet(tmp, os.path.join(a.out, "speak_sheet.png"))
        for p in tmp:
            os.remove(p)
        tmp = []
        # defait l'animation de la bouche pour le plan suivant (action propre a la phrase)
        ns.rig.animation_data.action = None
        import_phil.set_visible(phil, True)
    if "cup" in a.which:
        cup = bpy.data.objects["tea_set_01_cup_small_01"]
        info = anim_cup.build_cup_grasp(ns, phil, cup, 100)
        T = info["timeline"]
        # camera de profil : voit Mila (yaw +90 -> regarde +X), la tasse et Phil
        cd = bpy.data.cameras.new("Cam_cup7")
        cd.lens, cd.sensor_width = 50, 36
        cam = bpy.data.objects.new("Cam_cup7", cd)
        sc.collection.objects.link(cam)
        tgt = Vector((1.58, 0.36, 1.02))
        cam.location = tgt + Vector((0.15, -1.55, 0.18))
        cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cd.dof.use_dof = False
        key = bpy.data.lights.new("KeyCup7", "AREA")
        key.energy, key.size = 120, 1.2
        ko = bpy.data.objects.new("KeyCup7", key)
        sc.collection.objects.link(ko)
        ko.location = tgt + Vector((0.4, -1.4, 1.1))
        ko.rotation_euler = (tgt - ko.location).to_track_quat('-Z', 'Y').to_euler()
        import_spring.set_particle_lod(ns, "half")
        import_phil.set_hair_lod(phil, "half")
        frames = [T["push0"] + 14, T["m_pre"] + 2, T["m_closed"] + 2, T["lift1"]]
        for i, f in enumerate(frames):
            sc.frame_set(f)
            p = os.path.join(a.out, "_cp_%d.png" % i)
            _render(sc, cam, p)
            tmp.append(p)
        print("[SHEET] cup frames", frames, flush=True)
        _sheet(tmp, os.path.join(a.out, "cup_sheet.png"))
        for p in tmp:
            os.remove(p)


main()
