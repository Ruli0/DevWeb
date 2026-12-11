"""Apercu it.7 : rend les frames paires d'un plan (walk|speak|cup) en basse resolution.
Usage : flock /tmp/render.lock .venv/bin/python studio_spring/preview_it7.py --shot walk --out out/spring/iter_7/prev [--res 640x360 --spp 5]"""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector
from studio_spring import check_anim, anim_speak, anim_cup, anim_walk, import_spring, import_phil, cafe_lighting, pose, phil_pose, cafe_layout
from studio_spring.build_spring import world_bounds

ap = argparse.ArgumentParser()
ap.add_argument("--shot", required=True)
ap.add_argument("--out", default="out/spring/iter_7/prev")
ap.add_argument("--res", default="640x360")
ap.add_argument("--spp", type=int, default=5)
ap.add_argument("--limit", type=int, default=0)
a = ap.parse_args(sys.argv[1:])
out = os.path.join(a.out, a.shot)
os.makedirs(out, exist_ok=True)
ns, phil, cafe = check_anim.build_scene()
sc = bpy.context.scene
cams = cafe_lighting.setup(sc, cafe, world_bounds(ns))
w, h = (int(v) for v in a.res.split("x"))
cafe_lighting.configure_cycles(sc, spp=a.spp, res=(w, h))
sc.cycles.samples = a.spp
sc.cycles.adaptive_min_samples = 4
import_spring.set_particle_lod(ns, "half")
import_phil.set_hair_lod(phil, "half")
kw = dict(counter_top=cafe_layout.COUNTER_TOP)
if a.shot == "walk":
    phil_pose.apply(phil, "barista_idle", **kw)
    anim_walk.build_walk(ns, (-1.85, 2.6), (0.0, 0.0), 2, 120, face_yaw_deg=35.0)
    cam, frames = cams["wide"], list(range(2, 122, 2))
elif a.shot == "speak":
    import_phil.set_visible(phil, False)
    pose.look_at(ns.rig, Vector(cams["face"]["look_target"]))
    anim_speak.build_speech(ns, 2)
    cam, frames = cams["face"], list(range(2, 62, 2))
else:
    cup = bpy.data.objects["tea_set_01_cup_small_01"]
    anim_cup.build_cup_grasp(ns, phil, cup, 2)
    cd = bpy.data.cameras.new("Cam_cup7"); cd.lens, cd.sensor_width = 50, 36
    cam = bpy.data.objects.new("Cam_cup7", cd); sc.collection.objects.link(cam)
    tgt = Vector((1.58, 0.36, 1.02))
    cam.location = tgt + Vector((0.15, -1.55, 0.18))
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    key = bpy.data.lights.new("KeyCup7", "AREA"); key.energy, key.size = 120, 1.2
    ko = bpy.data.objects.new("KeyCup7", key); sc.collection.objects.link(ko)
    ko.location = tgt + Vector((0.4, -1.4, 1.1))
    ko.rotation_euler = (tgt - ko.location).to_track_quat('-Z', 'Y').to_euler()
    frames = list(range(2, 98, 2))
if a.limit:
    frames = frames[:a.limit]
sc.camera = cam
t0 = time.time()
for i, f in enumerate(frames):
    sc.frame_set(f)
    sc.render.filepath = os.path.abspath(os.path.join(out, "%04d.png" % f))
    bpy.ops.render.render(write_still=True)
    print("[PREV]", a.shot, f, round(time.time() - t0), "s", flush=True)
print("[PREV] OK", a.shot, len(frames), flush=True)
