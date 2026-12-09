"""Assemblage it.4 : Spring (CC-BY) posée, éclairée soirée, 3 vues rendues.

Usage : flock /tmp/render.lock .venv/bin/python studio_spring/build_spring.py --out out/spring/iter_4 [--spp 32] [--res 1280x720] [--lod full|half|off] [--views full,face]
"""
import argparse, os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector
from studio_spring import import_spring, pose, face_speak, lighting

CREDIT = "Spring Rig (CC-BY) Blender Foundation | studio.blender.org"


def world_bounds(ns):
    dg = bpy.context.evaluated_depsgraph_get()
    mn, mx = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in ns.geo_objs:
        if o.type != "MESH" or "cornea" in o.name.lower():
            continue
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return mn, mx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out/spring/iter_4")
    ap.add_argument("--spp", type=int, default=32)
    ap.add_argument("--res", default="1280x720")
    ap.add_argument("--lod", default="full")
    ap.add_argument("--views", default="full,three_quarter,face")
    ap.add_argument("--face-pose", default=None)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    os.makedirs(a.out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    t0 = time.time()
    ns = import_spring.append_spring(sc)
    import_spring.set_particle_lod(ns, a.lod)
    pose.apply(ns.rig, "idle_stand")
    if a.face_pose:
        face_speak.apply_pose(ns.rig, a.face_pose)
    else:
        face_speak.rest(ns.rig)
    bpy.context.view_layer.update()
    bounds = world_bounds(ns)
    cams = lighting.setup(sc, bounds)
    w, h = (int(v) for v in a.res.split("x"))
    lighting.configure_cycles(sc, spp=a.spp, res=(w, h))
    times = {}
    for name in a.views.split(","):
        cam = cams[name]
        sc.camera = cam
        pose.look_at(ns.rig, Vector(cam["look_target"]))
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.abspath(os.path.join(a.out, name + ".png"))
        t = time.time()
        bpy.ops.render.render(write_still=True)
        times[name] = round(time.time() - t, 1)
        print("[SPRING] rendu", name, times[name], "s", flush=True)
    open(os.path.join(a.out, "credits.txt"), "w").write(CREDIT + "\nPersonnage modifié (pose, éclairage, matériaux) ; animation originale.\n")
    rep = {"height": ns.height, "bounds": [list(bounds[0]), list(bounds[1])], "times_s": times,
           "unresolved_drivers": len(ns.unresolved_drivers), "forbidden_assets": len(ns.forbidden_assets),
           "spp": a.spp, "res": a.res, "lod": a.lod, "total_s": round(time.time() - t0, 1)}
    json.dump(rep, open(os.path.join(a.out, "report.json"), "w"), indent=1)
    print("[SPRING] OK", json.dumps(rep), flush=True)


if __name__ == "__main__":
    main()
