"""decor_check (it.9, 1C) : construit un .blend de verification du decor (Mila + Phil + cafe + rue) pour cam_bar_wide / cam_door_in.
Usage : .venv/bin/python studio_spring/decor_check.py --view bar_wide|door   -> out/spring/iter_9/shots/decor_<view>_draft.blend
Puis rendre avec render_queue.py --camera cam_bar_wide|cam_door_in. Ne remplace pas build_night (qui reste le builder des plans)."""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def build(view):
    import bpy
    from studio_spring import build_night as BN, import_spring, import_phil, phil_pose, cafe_layout, cafe_lighting
    P = dict(cam="cam_bar", light="S0" if view == "bar_wide" else "S2", res=(720, 1280), spp=8, phil=True)
    notes = []
    B = BN._base_scene(P, notes)
    sc, ns = B["sc"], B["ns"]
    phil_pose.apply(B["phil"], "barista_idle", counter_top=cafe_layout.COUNTER_TOP)
    cam = bpy.data.objects["cam_bar_wide" if view == "bar_wide" else "cam_door_in"]
    sc.camera = cam
    if view == "bar_wide":        # Mila hors champ (S0 : le plan montre le bar et Phil)
        for o in bpy.data.collections["CH-spring"].all_objects:
            o.hide_render = True
    sc.frame_start = sc.frame_end = 0
    cafe_lighting.set_shot_lighting(P["light"])
    import_spring.set_particle_lod(ns, "off")
    import_phil.set_hair_lod(B["phil"], "off")
    path = os.path.abspath("out/spring/iter_9/shots/decor_%s_draft.blend" % view)
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True, compress=False)
    info = dict(view=view, blend=path, decor=B["decor"].metrics, camera=cam.name)
    print("[DECOR_CHECK]", json.dumps(info, default=str))
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", default="bar_wide")
    a = ap.parse_args()
    build(a.view)
