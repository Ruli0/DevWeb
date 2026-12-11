"""decor_check (it.9, 1C) : construit un .blend de verification du decor (Mila + Phil + cafe + rue) pour cam_bar_wide / cam_door_in.
Usage : .venv/bin/python studio_spring/decor_check.py --view bar_wide|door   -> out/spring/iter_9/shots/decor_<view>_draft.blend
Puis rendre avec render_queue.py --camera cam_bar_wide|cam_door_in. Ne remplace pas build_night (qui reste le builder des plans)."""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def build(view):
    import bpy
    from studio_spring import build_night as BN, import_spring, import_phil, phil_pose, cafe_layout, cafe_lighting
    P = dict(cam="cam_bar", light={"bar_wide": "S0", "hero": "S4"}.get(view, "S2"), res=(720, 1280), spp=8, phil=True)
    notes = []
    B = BN._base_scene(P, notes)
    sc, ns = B["sc"], B["ns"]
    phil_pose.apply(B["phil"], "barista_idle", counter_top=cafe_layout.COUNTER_TOP)
    if view == "hero":
        for o in B["phil"].geo_objs:
            o.hide_render = True
    from studio_spring import cafe_lighting as CL
    CL.make_camera(sc, "cam_s2_prev", (-0.95, 0.95, 1.32), (-1.45, 3.1, 1.12), 30, (720, 1280))   # cadrage S2 it.8 (apercu)
    cam = bpy.data.objects[{"bar_wide": "cam_bar_wide", "hero": "cam_hero"}.get(view, "cam_door_in")]
    sc.camera = cam
    if view != "hero":            # Mila hors champ (S0 : le plan montre le bar et Phil)
        for o in bpy.data.objects:
            if "spring" in o.name.lower() or o.name.startswith(("GEO", "MAT")) and "phil" not in o.name.lower():
                o.hide_render = True
        for c in bpy.data.collections:
            if c.name.startswith(("spring", "CH-spring")):
                c.hide_render = True
    sc.frame_start = sc.frame_end = 0
    cafe_lighting.set_shot_lighting(P["light"])
    import_spring.set_particle_lod(ns, "off" if view != "hero" else "half")
    import_phil.set_hair_lod(B["phil"], "off")
    path = os.path.abspath("out/spring/iter_9/shots/decor_%s_draft.blend" % view)
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True, compress=False)
    info = dict(view=view, blend=path, decor=B["decor"].metrics, camera=cam.name)
    print("[DECOR_CHECK]", json.dumps(info, default=str))
    return path


def count_visible(blend, camname, frame=0):
    """Objets distincts (nom sans suffixe .001/_N) dont un point de la bbox est dans le cadre ET non masque (rayon). -> dict"""
    import bpy, re
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    cam = bpy.data.objects[camname]
    sc.camera = cam
    sc.frame_set(frame)
    for o in bpy.data.objects:
        if "haze" in o.name:
            o.hide_viewport = True
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    cpos = cam.matrix_world.translation
    seen = {}
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render or o.name.startswith(("Wall", "Floor", "Ceiling", "Beam", "EXT_", "Wainscot", "Window")):
            continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        pts.append(sum(pts, Vector()) / 8)
        for p in pts:
            v = world_to_camera_view(sc, cam, p)
            if not (0.0 <= v.x <= 1.0 and 0.0 <= v.y <= 1.0 and v.z > 0):
                continue
            d = (p - cpos)
            L = d.length
            ok, loc, n, i, hit, m = sc.ray_cast(dg, cpos, d.normalized(), distance=L + 0.02)
            if ok and (hit == o or (L - (loc - cpos).length) < 0.03):
                base = re.sub(r"(\.\d+|_\d+)+$", "", o.name)
                base = re.sub(r"_(L|R|[a-z]+\d*)$", "", base) if o.name.startswith(("garland", "Edison")) else base
                seen.setdefault(base, 0)
                seen[base] += 1
                break
    return seen


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", default="bar_wide")
    ap.add_argument("--count", default="")
    a = ap.parse_args()
    if a.count:
        r = count_visible(os.path.abspath("out/spring/iter_9/shots/decor_%s_draft.blend" % a.view), a.count)
        print("[VISIBLE]", len(r), json.dumps(sorted(r)))
    else:
        build(a.view)


