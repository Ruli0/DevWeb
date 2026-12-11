"""Assemblage it.5 : Mila (Spring) dans le café, 3 plans (wide, face, cup).

Usage : flock /tmp/render.lock .venv/bin/python studio_spring/build_cafe.py --out out/spring/iter_5 [--spp 16] [--res 1280x720] [--views wide,face,cup]
"""
import argparse, os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector
from studio_spring import import_spring, pose, face_speak, cafe_assets, cafe_materials, cafe_layout, cafe_lighting, import_phil, phil_outfit, phil_pose
from studio_spring.build_spring import world_bounds, CREDIT


def vmhwm_gb():
    for l in open("/proc/self/status"):
        if l.startswith("VmHWM"):
            return round(int(l.split()[1]) / 1048576, 2)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out/spring/iter_5")
    ap.add_argument("--spp", type=int, default=16)
    ap.add_argument("--res", default="1280x720")
    ap.add_argument("--views", default="wide,face,cup")
    ap.add_argument("--no-phil", action="store_true")
    ap.add_argument("--phil-pose", default="barista_idle")
    ap.add_argument("--face-pose", default=None)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    os.makedirs(a.out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    t0 = time.time()
    ns = import_spring.append_spring(sc)
    cafe_materials.replace_spring_fabrics(ns)
    forb = import_spring._forbidden_assets(ns.geo_objs)
    pose.apply(ns.rig, "idle_stand")
    if a.face_pose:
        face_speak.apply_pose(ns.rig, a.face_pose)
    else:
        face_speak.rest(ns.rig)
    phil = import_phil.append_phil(sc)
    phil_outfit.dress(phil)
    cafe = cafe_layout.build_cafe(sc, cafe_assets)
    ps = cafe.anchors["phil_spot"]
    import_phil.place(phil, (ps.x, ps.y, 0.0), -90)
    import_phil.set_visible(phil, not a.no_phil)
    cafe_materials.apply_cafe_materials(cafe)
    bpy.context.view_layer.update()
    bounds = world_bounds(ns)
    cams = cafe_lighting.setup(sc, cafe, bounds)
    w, h = (int(v) for v in a.res.split("x"))
    cafe_lighting.configure_cycles(sc, spp=a.spp, res=(w, h))
    times, ram = {}, {}
    for name in a.views.split(","):
        cam = cams[name]
        sc.camera = cam
        import_spring.set_particle_lod(ns, cafe_lighting.set_hair_lod_for(name))
        import_phil.set_hair_lod(phil, "full" if name == "cup" else "half")
        if not a.no_phil:
            kw = dict(counter_top=cafe_layout.COUNTER_TOP)
            if name == "cup":
                kw["cup"] = cafe.anchors["table_cup"]
            phil_pose.apply(phil, a.phil_pose if name != "cup" else "serve_cup", **kw)
        pose.look_at(ns.rig, Vector(cam["look_target"]))
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.abspath(os.path.join(a.out, name + ".png"))
        t = time.time()
        bpy.ops.render.render(write_still=True)
        times[name] = round(time.time() - t, 1)
        ram[name] = vmhwm_gb()
        print("[CAFE] rendu", name, times[name], "s  VmHWM", ram[name], "Go", flush=True)
    open(os.path.join(a.out, "credits.txt"), "w").write(
        CREDIT + "\n" + import_phil.credit_line() + "\nDécor : Poly Haven (CC0). Personnage modifié ; animation originale.\n")
    rep = {"forbidden_assets": len(forb), "polys_cafe": cafe_layout.poly_count(cafe),
           "times_s": times, "vmhwm_gb": ram, "spp": a.spp, "res": a.res, "total_s": round(time.time() - t0, 1)}
    json.dump(rep, open(os.path.join(a.out, "report.json"), "w"), indent=1)
    print("[CAFE] OK", json.dumps(rep), flush=True)


main()
