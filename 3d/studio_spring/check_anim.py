"""check_anim : metriques SANS rendu pour anim_speak / anim_cup (secondes, pas de Cycles).

Usage : .venv/bin/python studio_spring/check_anim.py [--speak] [--cup] [--wav chemin.wav] [--json out.json]
Fonctions : speak_metrics(ns, info), cup_metrics(ns_mila, ns_phil, cup, info), parity_report(objs), build_scene()
"""
import argparse, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def _fcurves(act):
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                yield from cb.fcurves


def parity_report(ids):
    """Toutes les keyframes des actions des objets `ids` sont-elles sur des frames paires ?"""
    n, odd = 0, []
    for o in ids:
        ad = getattr(o, "animation_data", None)
        if not ad or not ad.action:
            continue
        for fc in _fcurves(ad.action):
            for kp in fc.keyframe_points:
                n += 1
                if abs(kp.co.x - round(kp.co.x)) > 1e-6 or int(round(kp.co.x)) % 2:
                    odd.append((o.name, fc.data_path, kp.co.x))
    return dict(keys=n, odd=len(odd), odd_samples=odd[:5])


def speak_metrics(ns, info):
    rig = getattr(ns, "rig", ns)
    sc = bpy.context.scene
    P = rig.pose.bones
    sc.frame_set(info["f0"] - 2 if info["f0"] > 2 else 0)
    base = (rig.matrix_world @ P["lip_low_ctrl"].matrix).translation.copy()
    base_c = (rig.matrix_world @ P["mouth_corner_L"].matrix).translation.copy()
    jaw_mm, jaw_ctrl, width_mm = [], [], []
    for f in info["frames"]:
        sc.frame_set(f)
        jaw_ctrl.append(round(-P["mouth_ctrl"].location.z * 1000, 2))
        d = base.z - (rig.matrix_world @ P["lip_low_ctrl"].matrix).translation.z
        jaw_mm.append(round(d * 1000, 1))
        width_mm.append(round(((rig.matrix_world @ P["mouth_corner_L"].matrix).translation - base_c).length * 1000, 1))
    lid = [f for f in info["blinks"]]
    return dict(frames=info["frames"], jaw_ctrl_mm=jaw_ctrl, lower_lip_drop_mm=jaw_mm, corner_move_mm=width_mm,
                jaw_max_mm=max(jaw_mm), jaw_min_mm=min(jaw_mm), n_keyframes_f0_f1=len(info["frames"]), blinks=lid,
                blink_period_s=(round((lid[1] - lid[0]) / 24.0, 2) if len(lid) > 1 else None),
                parity=parity_report([rig]))


def _hand_verts(ns, wrist, rad=0.16):
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in ns.geo_objs:
        if o.name not in ("GEO_spring_arms", "GEO-spring_jacket", "GEO-spring_pullover"):
            continue
        eo = o.evaluated_get(dg)
        me = eo.to_mesh()
        mw = eo.matrix_world
        for v in me.vertices:
            w = mw @ v.co
            if (w - wrist).length < rad:
                out.append(w)
        eo.to_mesh_clear()
    return out


def _bvh_world(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = obj.evaluated_get(dg)
    me = eo.to_mesh()
    mw = eo.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    eo.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def penetration(ns_mila, cup, wrist_bone="hand_def_R", others=(), floor_z=None):
    """(penetration max m, distance min hand->tasse m, n sommets < 5 mm). Sommets de la main evalues vs surface de la tasse (BVH monde).
    `others` : objets supplementaires (soucoupe) comptes dans la penetration ; `floor_z` : plan du comptoir (sommets en dessous = penetration)."""
    rig = ns_mila.rig
    wr = rig.matrix_world @ rig.pose.bones[wrist_bone].head
    bvh = _bvh_world(cup)
    extra = [_bvh_world(o) for o in others]
    vs = _hand_verts(ns_mila, wr, 0.14)
    pen, dmin, touch = 0.0, 9.9, 0
    for v in vs:
        loc, nrm, idx, dist = bvh.find_nearest(v)
        if loc is not None:
            if (v - loc).dot(nrm) < 0:
                pen = max(pen, dist)
            dmin = min(dmin, dist)
            if dist < 0.005:
                touch += 1
        for eb in extra:
            l2, n2, _, d2 = eb.find_nearest(v)
            if l2 is not None and (v - l2).dot(n2) < 0:
                pen = max(pen, d2)
        if floor_z is not None and v.z < floor_z:
            pen = max(pen, floor_z - v.z)
    return pen, dmin, touch


def cup_metrics(ns_mila, ns_phil, cup, info, sample=None):
    rig, prig = ns_mila.rig, ns_phil.rig
    sc = bpy.context.scene
    f = info["frames"]
    sample = sample or sorted(set([f[0], info["timeline"]["push1"], info["timeline"]["hold1"], info["timeline"]["m_pre"],
                                   info["timeline"]["m_touch"], info["timeline"]["m_closed"], info["timeline"]["lift1"], f[-1]]))
    emp = bpy.data.objects[info["cup_empty"]]
    rows = []
    for fr in sample:
        sc.frame_set(fr)
        bpy.context.view_layer.update()
        cg_c = Vector((emp.matrix_world.translation.x, emp.matrix_world.translation.y, emp.matrix_world.translation.z))
        wR = rig.matrix_world @ rig.pose.bones["hand_def_R"].head
        palm = wR + 0.5 * ((rig.matrix_world @ rig.pose.bones["fing_mid_1_R"].head) - wR)
        axis = Vector((cg_c.x, cg_c.y, palm.z))
        pw = prig.matrix_world @ prig.pose.bones["IK-Wrist.R"].head
        near = (palm - axis).length < 0.2      # saucer/comptoir comptes seulement quand la main est pres de la tasse
        pen, dmin, touch = penetration(ns_mila, cup, others=[bpy.data.objects["tea_set_01_saucer_circular_04"]] if near and (fr - info["f0"]) < info["timeline"]["lift0"] - info["f0"] + 2 else [],
                                       floor_z=0.92 if near else None)
        tips = [rig.matrix_world @ rig.pose.bones["fing_%s_4_R" % k].tail for k in ("ind", "mid", "ring", "lit")]
        rows.append(dict(frame=fr, rel=fr - info["f0"], palm_to_cup_axis_mm=round((palm - axis).length * 1000, 1),
                         hand_to_cup_min_mm=round(dmin * 1000, 1), penetration_mm=round(pen * 1000, 2), verts_touch_5mm=touch,
                         cup_z_mm=round(cg_c.z * 1000, 1), cup_xy=(round(cg_c.x, 3), round(cg_c.y, 3)),
                         phil_wrist_to_cup_mm=round((Vector((pw.x, pw.y, cg_c.z)) - cg_c).length * 1000, 1),
                         hand_close=round(rig.pose.bones["hand_close_R"].scale[1], 3),
                         tip_to_axis_mm=[round(math.hypot(t.x - cg_c.x, t.y - cg_c.y) * 1000) for t in tips]))
    sc.frame_set(info["timeline"]["m_touch"])
    lift = rows[-1]["cup_z_mm"] - rows[0]["cup_z_mm"]
    return dict(rows=rows, lift_mm=round(lift, 1), pen_max_mm=max(r["penetration_mm"] for r in rows),
                parity=parity_report([rig, prig, emp, bpy.data.objects.get("tea_set_01_saucer_circular_04")]))


def build_scene(with_cafe=True):
    from studio_spring import import_spring, pose, face_speak, import_phil, phil_outfit, cafe_assets, cafe_layout, cafe_materials
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    ns = import_spring.append_spring(sc)
    cafe_materials.replace_spring_fabrics(ns)
    pose.apply(ns.rig, "idle_stand")
    face_speak.rest(ns.rig)
    phil = import_phil.append_phil(sc)
    phil_outfit.dress(phil)
    cafe = cafe_layout.build_cafe(sc, cafe_assets)
    ps = cafe.anchors["phil_spot"]
    import_phil.place(phil, (ps.x, ps.y, 0.0), -90)
    cafe_materials.apply_cafe_materials(cafe)
    bpy.context.view_layer.update()
    return ns, phil, cafe


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--speak", action="store_true")
    ap.add_argument("--cup", action="store_true")
    ap.add_argument("--wav", default=None)
    ap.add_argument("--json", default=None)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    from studio_spring import anim_speak, anim_cup
    ns, phil, cafe = build_scene()
    res = {}
    if a.speak or not a.cup:
        env = anim_speak.envelope_from_wav(a.wav) if a.wav else None
        info = anim_speak.build_speech(ns, 10, envelope=env)
        res["speak"] = speak_metrics(ns, info)
    if a.cup or not a.speak:
        cup = bpy.data.objects["tea_set_01_cup_small_01"]
        info = anim_cup.build_cup_grasp(ns, phil, cup, 100)
        res["cup"] = cup_metrics(ns, phil, cup, info)
    txt = json.dumps(res, indent=1, default=str)
    print("[CHECK_ANIM]", txt)
    if a.json:
        open(a.json, "w").write(txt)


if __name__ == "__main__":
    main()
