"""anim_scene : choregraphie de Mila (it.8, agent C1) - porte poussee, approche du portemanteau, apres-portemanteau, tasse pleine main.

API (positions MONDE ; Mila regarde -Y a lacet 0, `master` lacet +90 = regarde +X ; cles sur frames PAIRES, interpolation CONSTANTE)
  build_push_door(ns, door_ns, f0, f1, ...)   S2 : marche vers la porte, paume `push_flat` au battant (distance 0-8 mm), la porte s'ouvre
                                              AVEC la poussee (le battant est cle ICI), la main lache, Mila passe (marge a mesurer) et s'arrete
  build_rack_approach(ns, rack_ns, f0, f1)    S3a : marche vers le mur, dos 3/4, les DEUX mains montent vers col/epaules (>= 5 cm du corps), geste ouvert
  build_after_rack(ns, rack_ns, prop, f0, f1) S3b : pull rouge (veste-prop pendue), main droite pres du col de la prop (>= 3 cm, sans contact),
                                              puis elle s'ecarte, Mila se tourne et part vers le bar
  hold_cup(ns, cup, f0, f1)                   S5 : un seul essai de `anim_cup.build_cup_full(hold=(0.40,-0.04,1.0))` ; `ok` False => S5 supprime
Chaque fonction renvoie un dict de mesures (distances, cles de contact, retournement de main, marges). Elles construisent AUSSI la marche
(`anim_walk.build_walk(..., key_look=False)`) : C2 n'appelle PAS build_walk pour ces plans (param `walk=False` pour reutiliser des cles existantes).
`look` n'est jamais ecrit ici (propriete de anim_gaze).
"""
from __future__ import annotations

import math
from contextlib import contextmanager

import bpy
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

from studio_spring import anim_cup
from studio_spring import anim_hands as H
from studio_spring import anim_speak as _S
from studio_spring import anim_walk, pose

ESSENTIAL = ("GEO_spring_arms", "GEO-spring_jacket", "GEO-spring_pullover", "GEO_spring_scarf")
CTRL = {"L": "hand_ik_ctrl_L", "R": "hand_ik_ctrl_R"}
Y_UP = Vector((0.0, 0.0, 1.0))


# ------------------------------------------------------------------ outils
def _rig(ns):
    return getattr(ns, "rig", ns)


def _upd():
    bpy.context.view_layer.update()


def _ev(f):
    f = int(round(f))
    return f + (f & 1)


def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def _M(rig, name):
    return rig.matrix_world @ rig.pose.bones[name].matrix


def _blend(Ma, Mb, w):
    """Interpolation de deux matrices monde (translation lerp, rotation slerp)."""
    qa, qb = Ma.to_3x3().to_quaternion(), Mb.to_3x3().to_quaternion()
    M = qa.slerp(qb, w).to_matrix().to_4x4()
    M.translation = Ma.translation.lerp(Mb.translation, w)
    return M


@contextmanager
def _authoring(ns):
    """Pendant l'ecriture des cles : masque (viewport) la geo non essentielle et les particules -> frame_set rapide. Restaure ensuite."""
    saved = []
    for o in ns.geo_objs:
        saved.append((o, o.hide_viewport, [(m, m.show_viewport) for m in o.modifiers if m.type == 'PARTICLE_SYSTEM']))
        if o.name not in ESSENTIAL:
            o.hide_viewport = True
        for m in o.modifiers:
            if m.type == 'PARTICLE_SYSTEM':
                m.show_viewport = False
    for o in getattr(ns, "hair_objs", []):
        saved.append((o, o.hide_viewport, [(m, m.show_viewport) for m in o.modifiers if m.type == 'PARTICLE_SYSTEM']))
        o.hide_viewport = True
    prefs = bpy.context.preferences.edit
    old = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = 'CONSTANT'
    try:
        yield
    finally:
        prefs.keyframe_new_interpolation_type = old
        for o, hv, mods in saved:
            o.hide_viewport = hv
            for m, sv in mods:
                m.show_viewport = sv


def _fcurves(act):
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                yield from cb.fcurves


def _constant(rig, bones=None):
    ad = rig.animation_data
    if not ad or not ad.action:
        return
    for fc in _fcurves(ad.action):
        if bones is None or any('["%s"]' % b in fc.data_path for b in bones):
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'
            fc.update()


def _key_ctrl(rig, bone, fr):
    anim_cup._key_xform(rig, bone, fr)


_REST = {}


def _set_rest(ns):
    """Matrice de repos de `master` (idle a l'origine) : le repere du corps = master @ rest^-1 (x = gauche de Mila, -y = devant, z = haut)."""
    rig = _rig(ns)
    _REST[rig.name] = Matrix(_M(rig, 'master'))


def _body(rig):
    return _M(rig, 'master') @ _REST[rig.name].inverted()


def _sample(ns, frames, bones):
    """{frame: {bone: Matrix monde}} lu sur les cles existantes (frame_set)."""
    sc = bpy.context.scene
    rig = _rig(ns)
    out = {}
    for fr in frames:
        sc.frame_set(fr)
        out[fr] = {b: Matrix(_M(rig, b)) for b in bones}
        out[fr]["body"] = Matrix(_body(rig))
    return out


def _hold_start(ns, f_from, f_to):
    """Cles de maintien : pose evaluee a `f_to` copiee sur f_from..f_to-2 (corps immobile avant le depart de la marche)."""
    rig = _rig(ns)
    sc = bpy.context.scene
    sc.frame_set(f_to)
    for b in anim_walk.KEYED:
        if b == 'look':
            continue
        for fr in range(f_from, f_to, 2):
            anim_cup._key_xform(rig, b, fr)
    _constant(rig, [b for b in anim_walk.KEYED if b != 'look'])


@contextmanager
def _yaw_override(yaw_start_deg, f0, turn_frames):
    """Fait demarrer la marche avec un lacet initial different (rotation douce vers le cap sur `turn_frames`) : enveloppe de plan_walk."""
    orig = anim_walk.plan_walk
    ys = math.radians(yaw_start_deg)

    def wrapped(*a, **k):
        P = orig(*a, **k)
        yfn = P['yaw']
        P['yaw'] = lambda tt: anim_walk._lerp_angle(ys, yfn(tt), _smooth((tt - f0) / float(turn_frames)))
        return P
    anim_walk.plan_walk = wrapped
    try:
        yield
    finally:
        anim_walk.plan_walk = orig


def _walk_budget(n_frames, settle, already):
    """Distance max (m) d'une marche de n_frames images (pas <= 0,30, v <= 0,65 m/s, cadence 100-140 pas/min) ; 0 si N >= 3 pas ne tient pas."""
    best = 0.0
    for N in range(3, 40):
        T = (n_frames - settle) / float(N)
        if not (1440.0 / 140 <= T <= 1440.0 / 100):
            continue
        S = sum(anim_walk._increments(N, already)) + (0.5 if already else 0.0)
        best = max(best, min(0.30, 0.65 * T / 24.0) * S)
    return best


def _stand(ns, xy, yaw_deg, f0, f1):
    """Mila immobile a `xy` (lacet `yaw_deg`) sur f0..f1 : cles de maintien (repli quand la duree ne permet pas 3 pas)."""
    rig = _rig(ns)
    sc = bpy.context.scene
    pose.apply(rig, 'idle_stand')
    rest = Matrix(_M(rig, 'master'))
    B = Matrix.Translation((xy[0], xy[1], 0.0)) @ Matrix.Rotation(math.radians(yaw_deg), 4, 'Z')
    pose.set_bone_world(rig, 'master', B @ rest)
    _upd()
    for fr in range(f0, f1 + 1, 2):
        for b in anim_walk.KEYED:
            if b != 'look':
                anim_cup._key_xform(rig, b, fr)
    sc.frame_start, sc.frame_end = f0, f1
    _constant(rig, [b for b in anim_walk.KEYED if b != 'look'])
    sc.frame_set(f0)


def _torso_bvh(ns, lat=0.10, zr=(0.55, 1.30)):
    """BVH de la bande centrale du torse (|lateral| < lat dans le repere de master, jacket/pull/echarpe visibles) : le corps sans les bras."""
    rig = _rig(ns)
    Mi = _body(rig).inverted()
    dg = bpy.context.evaluated_depsgraph_get()
    verts, polys = [], []
    for o in ns.geo_objs:
        if o.name not in ("GEO-spring_jacket", "GEO-spring_pullover", "GEO_spring_scarf") or o.hide_viewport or o.hide_render:
            continue
        eo = o.evaluated_get(dg)
        me = eo.to_mesh()
        mw = eo.matrix_world
        W = [mw @ v.co for v in me.vertices]
        keep = []
        for w in W:
            l = Mi @ w
            keep.append(abs(l.x) < lat and zr[0] < w.z < zr[1])
        off = len(verts)
        verts += W
        for p in me.polygons:
            if all(keep[i] for i in p.vertices):
                polys.append(tuple(i + off for i in p.vertices))
        eo.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if polys else None


def _tip_depth_mm(ns, side, names=("GEO-spring_pullover", "GEO_spring_pants", "GEO-spring_jacket")):
    """Profondeur max (mm, >= 0) des bouts de doigts `side` DANS le corps visible (distance signee a la normale de la face la plus proche)."""
    rig = _rig(ns)
    dg = bpy.context.evaluated_depsgraph_get()
    dep = 0.0
    for o in ns.geo_objs:
        if o.name not in names or o.hide_viewport or o.hide_render:
            continue
        b = _obj_bvh(o)
        for t in H.TIPS:
            pw = rig.matrix_world @ rig.pose.bones[t + side].tail
            loc, nrm, idx, dist = b.find_nearest(pw, 0.3)
            if loc is None:
                continue
            sd = (pw - loc).dot(nrm)
            if sd < 0:
                dep = max(dep, -sd * 1000.0)
    return dep


def _tip_pen(ns, side, names=("GEO-spring_pullover", "GEO_spring_pants", "GEO-spring_jacket")):
    """(profondeur max mm, vecteur de sortie monde) du pire bout de doigt dans le corps visible."""
    rig = _rig(ns)
    best, vec = 0.0, Vector((0, 0, 0))
    for o in ns.geo_objs:
        if o.name not in names or o.hide_viewport or o.hide_render:
            continue
        b = _obj_bvh(o)
        for t in H.TIPS:
            pw = rig.matrix_world @ rig.pose.bones[t + side].tail
            loc, nrm, idx, dist = b.find_nearest(pw, 0.3)
            if loc is None:
                continue
            sd = (pw - loc).dot(nrm)
            if sd < 0 and -sd * 1000 > best:
                best, vec = -sd * 1000.0, Vector(nrm)
    return best, vec


def _min_dist(bvh, pts, cap=0.6):
    d = 1e9
    for p in pts:
        loc, nrm, idx, dist = bvh.find_nearest(p, cap)
        if loc is not None and dist < d:
            d = dist
    return d


def _obj_bvh(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = obj.evaluated_get(dg)
    me = eo.to_mesh()
    mw = eo.matrix_world
    b = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    eo.to_mesh_clear()
    return b


def _body_points(ns, with_arms=True):
    """Sommets monde du corps visible (jacket|pull, echarpe, bras) : echantillon pour marges de passage."""
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    names = ("GEO-spring_jacket", "GEO-spring_pullover", "GEO_spring_scarf") + (("GEO_spring_arms",) if with_arms else ())
    for o in ns.geo_objs:
        if o.name in names and not o.hide_viewport and not o.hide_render:
            eo = o.evaluated_get(dg)
            me = eo.to_mesh()
            mw = eo.matrix_world
            pts += [mw @ v.co for v in me.vertices]
            eo.to_mesh_clear()
    return pts


def _hand_pts(ns, side):
    verts, _, _ = H._hand_verts(ns, side)
    return verts


def _palm_solve(ns, side, pt, nrm_to_mila, fd, gap_mm=3.0):
    """Resout la pose de poignet pour que la paume soit a `gap_mm` du plan (pt, nrm) (comme anim_hands.place_palm, sans cles).
    Retourne dict(C, o, off=(a,b,c) poignet-pt dans la base (fd, nrm, t), R, wrist, M(ctrl monde), distance_mm)."""
    rig = _rig(ns)
    nrm = Vector(nrm_to_mila).normalized()
    fd = (Vector(fd) - Vector(fd).dot(nrm) * nrm).normalized()
    nd = -nrm
    H.grip_pose(ns, side, "push_flat", 1.0)
    C, o = H._calibrate(rig, side)
    wrist = pt - fd * 0.06 + nrm * 0.02
    for _ in range(2):
        H.place_rot(rig, side, wrist, H.rot_of(fd, nd, C), o)
        C, o = H._calibrate(rig, side)
    R = H.rot_of(fd, nd, C)
    d = None
    for _ in range(5):
        H.place_rot(rig, side, wrist, R, o)
        _upd()
        cc = H.contact_check(ns, (pt, nrm), side)
        d = cc["distance_mm"]
        if d is None or abs(d - gap_mm) < 0.5:
            break
        wrist = wrist - nrm * ((d - gap_mm) / 1000.0)
    H.place_rot(rig, side, wrist, R, o)
    _upd()
    t = fd.cross(nrm).normalized()
    rel = wrist - pt
    off = (rel.dot(fd), rel.dot(nrm), rel.dot(t))
    M = Matrix(_M(rig, CTRL[side]))
    return dict(C=C, o=o, off=off, R=R, wrist=wrist, M=M, distance_mm=d, fd=fd)


def _ctrl_from(sol, side, pt, nrm_to_mila):
    """Matrice monde du controle pour un plan (pt, nrm) en suivant l'offset poignet/plan mesure."""
    nrm = Vector(nrm_to_mila).normalized()
    fd = sol["fd"]
    t = fd.cross(nrm).normalized()
    a, b, c = sol["off"]
    wrist = pt + fd * a + nrm * b + t * c
    R = H.rot_of(fd, -nrm, sol["C"])
    M = R.to_4x4()
    M.translation = wrist - R @ sol["o"]
    return M


def _door_angle_for_y(push_fn, y_target, hi):
    """Angle (deg) du battant tel que le point de poussee soit a y = y_target (y decroit quand le battant s'ouvre)."""
    lo = 0.0
    if push_fn(0.0)[0].y <= y_target:
        return 0.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if push_fn(mid)[0].y > y_target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _key_door(door_ns, angles):
    """angles : {frame_pair: deg}. Cles CONSTANTES, rotation z du battant."""
    ob = door_ns.leaf
    ob.animation_data_clear()
    for fr in sorted(angles):
        ob.rotation_euler = (0.0, 0.0, -math.radians(angles[fr]))
        ob.keyframe_insert("rotation_euler", index=2, frame=fr)
    ad = ob.animation_data
    for fc in _fcurves(ad.action):
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
        fc.update()


def _hermite(a, va, b, vb, n, u):
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    return h00 * a + h10 * n * va + h01 * b + h11 * n * vb


# ================================================================== S2 : porte
def build_push_door(ns, door_ns, f0, f1, start=None, end=None, side="R", open_deg=105.0, release_deg=24.0, reach=0.46,
                    walk=True, settle=6, measure=True, gap_mm=3.0, palm_dz=0.20, d_con_range=(0.40, 0.50), palm_du=-0.26):
    """Mila (repos a `start`, devant la porte) avance, pose la paume `side` (defaut main gauche) a plat sur le battant ferme a la hauteur de
    `push_world`, POUSSE (le battant est anime ici : son angle est calcule pour que le point de poussee reste a `reach` m devant l'epaule),
    lache a `release_deg`, le battant finit de s'ouvrir (Hermite, vitesse finale nulle) pendant que Mila entre ; arret d'entree.
    start/end : positions monde (x, y) de master. Retour : dict de mesures."""
    from studio_spring import door_street as DS
    rig = _rig(ns)
    sc = bpy.context.scene
    f0, f1 = _ev(f0), _ev(f1)
    frames = list(range(f0, f1 + 1, 2))
    door_ns.open_deg = float(open_deg)
    tg = DS.door_targets(door_ns)
    # it.9 : la paume pousse la VITRE (z = PUSH_Z + palm_dz, au-dessus du panneau plein) : la main reste visible a travers le verre depuis cam_door_in
    n_push = Vector(tg["push_normal"])
    off_v = lambda n: Vector((0, 0, palm_dz)) + n * 0.0165 + Vector((-n.y, n.x, 0.0)) * palm_du          # + 16,5 mm : la vitre est en retrait du plan des montants (T/2 - 6 mm)
    pt0 = Vector(tg["push_world"]) + off_v(n_push)
    nrm_m = -n_push                                         # normale du plan orientee VERS Mila (rue, +Y)
    _pf = tg["push_fn"]
    push_fn = lambda d: (_pf(d)[0] + off_v(_pf(d)[1]), _pf(d)[1])
    y_face = pt0.y
    dmax = anim_walk.max_distance(f0, f1, settle, False)      # distance faisable (v <= 0,65 m/s, depart a l'arret)
    if start is None:
        cx = 0.5 * (tg["clear_corridor"][0] + tg["clear_corridor"][1])      # axe du couloir libre (battant ouvert a open_deg)
        start = (cx, y_face + (0.52 if dmax >= 0.12 else 0.46))                      # epaule a ~0,40 m du battant : la main peut se poser des le debut
    if end is None:
        end = (start[0], start[1] - 0.92 * dmax)           # arret d'entree : dans l'epaisseur du mur / encadrement si la duree le permet
    info = dict(f0=f0, f1=f1, side=side, open_deg=open_deg, start=tuple(start), end=tuple(end))
    with _authoring(ns):
        sc.frame_set(f0)
        pose.apply(rig, 'idle_stand')
        _set_rest(ns)
        if walk and dmax >= 0.12:
            P = anim_walk.build_walk(ns, start, end, f0, f1, face_yaw_deg=0.0, settle=settle, key_look=False)
            info["walk"] = {k: P[k] for k in ("N", "h", "cadence_spm", "speed_mps", "ok", "L")}
        else:             # duree trop courte pour marcher (< 3 pas) : Mila arrive a ~0,46 m du battant et pousse a l'arret
            _stand(ns, start, 0.0, f0, f1)
            info["walk"] = "static (budget %.2f m)" % dmax
        sh_name = "arm_ik_" + side
        S = _sample(ns, frames, ["master", CTRL[side], sh_name])
        ysh = {fr: S[fr][sh_name].translation.y for fr in frames}
        # --- trame de contact : 1re frame ou l'epaule est a <= reach + 0.04 de la face du battant
        fc = next((fr for fr in frames if ysh[fr] - y_face <= reach + 0.04), frames[len(frames) // 3])
        fc = max(fc, f0 + 8)
        d_con = max(d_con_range[0], min(d_con_range[1], ysh[fc] - y_face))
        theta = {}
        for fr in frames:
            theta[fr] = 0.0 if fr <= fc else _door_angle_for_y(push_fn, ysh[fr] - d_con, open_deg)
        # fr_rel : 1re frame ou le battant atteint release_deg
        fr_rel = next((fr for fr in frames if theta[fr] >= release_deg), None)
        if fr_rel is None:
            fr_rel = frames[-1]
        # fin d'ouverture : Hermite de theta(fr_rel) a open_deg (vitesse finale nulle)
        f_open = min(f1, fr_rel + 16)
        va = (theta[fr_rel] - theta[max(fr_rel - 2, f0)]) / 2.0 if fr_rel > f0 else 0.0
        for fr in frames:
            if fr > fr_rel:
                u = min(1.0, (fr - fr_rel) / float(max(f_open - fr_rel, 2)))
                th = _hermite(theta[fr_rel], va, open_deg, 0.0, f_open - fr_rel, u)
                theta[fr] = max(theta[fr - 2], min(open_deg, th))
        _key_door(door_ns, theta)
        # --- solution de paume au contact (corps a la pose de fc, porte fermee)
        sc.frame_set(fc)
        sol = _palm_solve(ns, side, pt0, nrm_m, Y_UP, gap_mm)
        info["solve"] = dict(distance_mm=sol["distance_mm"], off=tuple(round(x, 4) for x in sol["off"]), fc=fc, fr_rel=fr_rel, f_open=f_open,
                             d_con=round(d_con, 3))
        f_a = max(f0, fc - 14)
        keys = {}
        Mhold = None
        for fr in frames:
            if fr < f_a:
                continue
            Mw = S[fr][CTRL[side]]
            if fr <= fr_rel:
                p, n = push_fn(theta[fr])
                Mc = _ctrl_from(sol, side, p, -n)
                w = _smooth((fr - f_a) / float(max(fc - f_a, 2))) if fr < fc else 1.0
                M = _blend(Mw, Mc, w)
                if fr == fr_rel:
                    Mhold = S[fr]["master"].inverted() @ Mc
            else:
                kk = (fr - fr_rel) / 10.0
                if kk > 1.0:
                    break
                Mc = S[fr]["master"] @ Mhold
                M = _blend(Mc, Mw, _smooth(kk))
            keys[fr] = M
        for fr, M in keys.items():
            sc.frame_set(fr)      # parents evalues a la frame de la cle (pose.set_bone_world est relatif au parent courant)
            pose.set_bone_world(rig, CTRL[side], M)
            _key_ctrl(rig, CTRL[side], fr)
        _constant(rig, [CTRL[side]])
        info["key_frames"] = sorted(keys)
        if measure:
            info.update(_measure_push(ns, door_ns, side, sol, push_fn, theta, fc, fr_rel, frames, tg))
        sc.frame_set(f0)
    return info


def _measure_push(ns, door_ns, side, sol, push_fn, theta, fc, fr_rel, frames, tg):
    sc = bpy.context.scene
    rig = _rig(ns)
    res = dict(contact=[], flips=0, tilt_max=0.0, margin_mm=None)
    leaf_deg = {}
    margin = 1e9
    frames_r = [objn for objn in ("Door_frame_L", "Door_frame_R") if bpy.data.objects.get(objn)]
    for fr in frames:
        sc.frame_set(fr)
        rep = H.finger_report(ns, side)
        if rep["flipped"]:
            res["flips"] += 1
        res["tilt_max"] = max(res["tilt_max"], rep["tilt_deg"])
        if fc <= fr <= fr_rel:
            p, n = push_fn(theta[fr])
            cc = H.contact_check(ns, (p, -n), side)
            res["contact"].append((fr, cc["distance_mm"], cc["penetration_mm_est"], rep["n_fingers"]))
        if fr >= fr_rel:
            lb = _obj_bvh(door_ns.leaf)
            fb = [_obj_bvh(bpy.data.objects[nm]) for nm in frames_r]
            for tag, with_arms in (("torso", False), ("arms", fr > fr_rel + 10)):
                if tag == "arms" and not with_arms:
                    continue
                pts = _body_points(ns, with_arms=with_arms)
                md = min([_min_dist(lb, pts, 0.8)] + [_min_dist(b, pts, 0.8) for b in fb])
                res.setdefault("margin_" + tag, []).append((fr, round(md * 1000)))
                margin = min(margin, md) if tag == "arms" else margin
    res["margin_mm"] = round(margin * 1000, 1)       # marge mini corps+bras / (battant, montants)
    res["margin_torso_mm"] = min([m for _, m in res.get("margin_torso", [(0, None)]) if m is not None] or [None])
    res["corridor_m"] = tg["clear_corridor"]
    return res


# ================================================================== S3a : portemanteau
def _stand_point(rack_ns, dist):
    n = Vector(rack_ns.normal)
    return Vector((rack_ns.hook_world.x, rack_ns.hook_world.y, 0.0)) + n * dist


def _solve_hand_local(ns, side, Mm, local_wrist, fd_local, nd_local, kind="open", amount=0.8):
    """Controle de main place dans le repere de master Mm : retourne (L = Mm^-1 @ Mctrl, C, o, rapport doigts)."""
    rig = _rig(ns)
    H.grip_pose(ns, side, kind, amount)
    C, o = H._calibrate(rig, side)
    fd = Mm.to_3x3() @ Vector(fd_local)
    nd = Mm.to_3x3() @ Vector(nd_local)
    W = Mm @ Vector(local_wrist)
    for _ in range(2):
        H.place_rot(rig, side, W, H.rot_of(fd, nd, C), o)
        C, o = H._calibrate(rig, side)
    R = H.rot_of(fd, nd, C)
    H.place_rot(rig, side, W, R, o)
    _upd()
    M = Matrix(_M(rig, CTRL[side]))
    return Mm.inverted() @ M, H.finger_report(ns, side)


POLE = {"L": "elbow_pole_L", "R": "elbow_pole_R"}


def _hands_to_local(ns, f0, fg0, f1, targets, S, kinds, kind="open", amount=0.8, poles=None):
    """Cle les mains `targets` = {side: L (matrice locale a master)} sur fg0..f1 : blend de la marche vers L ; doigts de 1.0 vers l'echelle `kind`."""
    sc = bpy.context.scene
    rig = _rig(ns)
    frames = list(range(fg0, f1 + 1, 2))
    for fr in frames:
        w = _smooth((fr - fg0) / float(max(f1 - fg0, 2)))
        sc.frame_set(fr)
        for side, L in targets.items():
            M = _blend(S[fr][CTRL[side]], S[fr]["body"] @ L, w)
            pose.set_bone_world(rig, CTRL[side], M)
            for _k in range(4):      # it.11 : en transit, la main ne traverse pas le corps (bouts de doigts <= 2 mm dans pull/pantalon/veste)
                _upd()
                dep, out = _tip_pen(ns, side)
                if dep <= 2.0:
                    break
                M = M.copy()
                M.translation = M.translation + out * ((dep + 4.0) / 1000.0)
                pose.set_bone_world(rig, CTRL[side], M)
            _key_ctrl(rig, CTRL[side], fr)
            if poles and side in poles:
                Mp = _blend(S[fr][POLE[side]], S[fr]["body"] @ poles[side], w)
                pose.set_bone_world(rig, POLE[side], Mp)
                _key_ctrl(rig, POLE[side], fr)
            s0 = 1.0
            s1 = 1.0 + (H.KINDS[kind] - 1.0) * amount
            rig.pose.bones["hand_close_" + side].scale[1] = s0 + (s1 - s0) * w
            _S.key(rig, "hand_close_" + side, "scale", fr, 1)
    _constant(rig, [CTRL[s] for s in targets] + [POLE[s] for s in targets] + ["hand_close_" + s for s in targets])
    return frames


def build_rack_approach(ns, rack_ns, f0, f1, stand=None, start=None, wall_dist=0.32, win=14, reach_fwd=0.36, walk=True, measure=True, pole_x=0.30, pole_z=0.95,
                        collar_gap_mm=15.0, face_yaw_deg=-8.0):
    """S3a : Mila marche (deja en marche) vers le mur du portemanteau, arrive dos 3/4 a la camera, face au mur (lacet -90 si mur -X), et
    les deux mains montent vers le col/les epaules (dans le repere du corps, 5-8 cm du torse), doigts ouverts. Fin du plan = geste ouvert.
    stand : (x, y) de master a l'arrivee (defaut : mur + wall_dist le long de la normale, y du crochet)."""
    rig = _rig(ns)
    sc = bpy.context.scene
    from studio_spring import jacket_prop as _JP
    _JP.pullover_full(ns)
    f0, f1 = _ev(f0), _ev(f1)
    frames = list(range(f0, f1 + 1, 2))
    n = Vector(rack_ns.normal)
    st = Vector(stand) if stand is not None else _stand_point(rack_ns, wall_dist)
    st = Vector((st.x, st.y, 0.0))
    dmax = _walk_budget(f1 - f0, 4, True)
    do_walk = walk and dmax > 0.12
    if start is None:
        L = min(0.9 * dmax, 0.70)
        start = (st.x, st.y + L)                     # arrive du cote +Y (porte) en longeant le mur
    face_yaw = math.degrees(math.atan2(-(-n.x), (-n.y)))     # lacet pour regarder -normale (vers le mur) : yaw = atan2(d.x, -d.y), d = -n
    face_yaw = math.degrees(math.atan2(-n.x, n.y))
    if face_yaw_deg is not None:      # it.11 : 3/4 face camera (camera cote +X/-Y) au lieu de dos au mur ; la tete regarde le portemanteau (anim_gaze)
        face_yaw = float(face_yaw_deg)
    info = dict(f0=f0, f1=f1, stand=tuple(st), start=tuple(start), face_yaw_deg=round(face_yaw, 1))
    with _authoring(ns):
        sc.frame_set(f0)
        pose.apply(rig, 'idle_stand')
        _set_rest(ns)
        if do_walk:
            P = anim_walk.build_walk(ns, start, (st.x, st.y), f0, f1, face_yaw_deg=face_yaw, settle=4, already_walking=True, key_look=False)
            info["walk"] = {k: P[k] for k in ("N", "h", "cadence_spm", "speed_mps", "ok", "L")}
        elif walk:
            _stand(ns, (st.x, st.y), face_yaw, f0, f1)
            info["walk"] = "static (duree trop courte pour 3 pas : %d frames, budget %.2f m)" % (f1 - f0, dmax)
        S = _sample(ns, frames, ["master"] + list(CTRL.values()) + list(POLE.values()))
        fg0 = max(f0, f1 - win)
        # --- geste final (it.9) : mains AU COL (paume vers le col, doigts en haut), a `collar_gap_mm` du pull/echarpe (jamais dedans)
        sc.frame_set(f1)
        Mm = S[f1]["body"]
        tgt = {}
        reps = {}
        cb = _torso_bvh(ns, lat=0.11, zr=(0.80, 1.30))
        info["collar_gap_mm"] = {}
        for side in "LR":
            sgn = 1.0 if side == "L" else -1.0           # L = +X local
            # it.11 (4A, 3e passe) : plus de mains montees vers le visage (geste « chut ») : pose neutre, bras le long du corps, mains pres des hanches
            lw = Vector((sgn * 0.22, -0.04, 0.80))
            fdl = Vector((0.0, -0.10, -1.0))
            ndl = Vector((-sgn * 1.0, 0.1, 0.0))
            for it in range(6):
                L_, rep = _solve_hand_local(ns, side, Mm, lw, fdl, ndl, "open", 0.3)
                hp = _hand_pts(ns, side)
                d = _min_dist(cb, hp, 0.4) if (cb and hp) else None
                if d is None or abs(d - collar_gap_mm / 1000.0) < 0.003:
                    break
                lw = lw + Vector(ndl).normalized() * (d - collar_gap_mm / 1000.0)    # vers le corps si trop loin, en retrait si trop pres
            # it.11 : bouts de doigts jamais DANS le corps (check_it8 hand_body : pull/pantalon/veste, profondeur <= 2 mm) ; on recule la main (-ndl)
            for it in range(8):
                dep = _tip_depth_mm(ns, side)
                if dep <= 2.0:
                    break
                lw = lw - Vector(ndl).normalized() * (dep + 4.0) / 1000.0
                L_, rep = _solve_hand_local(ns, side, Mm, lw, fdl, ndl, "open", 0.3)
            info.setdefault("tip_depth_mm", {})[side] = round(_tip_depth_mm(ns, side), 1)
            tgt[side], reps[side] = L_, rep
            info["collar_gap_mm"][side] = None if d is None else round(d * 1000, 1)
        poles = {}
        for side in "LR":
            sg = 1.0 if side == "L" else -1.0
            poles[side] = Mm.inverted() @ (Matrix.Translation(Mm @ Vector((sg * pole_x, 0.02, pole_z))) @ S[f1][POLE[side]].to_3x3().to_4x4())
        _hands_to_local(ns, f0, fg0, f1, tgt, S, None, "open", 0.3, poles=poles)
        info["gesture_frames"] = (fg0, f1)
        info["finger_reports"] = reps
        if measure:
            info.update(_measure_rack(ns, frames, fg0))
            sc.frame_set(f1)
            pts = _body_points(ns, with_arms=False)
            hk = rack_ns.hooks[len(rack_ns.hooks) // 2]
            tip = Vector(hk) + n * 0.14
            info["body_front_to_hook_tip_horiz_mm"] = round(min(((Vector((p.x, p.y, 0)) - Vector((tip.x, tip.y, 0))).length for p in pts)) * 1000)
            info["body_to_hook_tip_3d_mm"] = round(min(((p - tip).length for p in pts)) * 1000)
        sc.frame_set(f0)
    return info


def _measure_rack(ns, frames, fg0):
    sc = bpy.context.scene
    rig = _rig(ns)
    out = dict(body_clear_mm=[], flips=0, tilt_max=0.0, elbow_cross=0)
    for fr in frames:
        if fr < fg0:
            continue
        sc.frame_set(fr)
        bvh = _torso_bvh(ns)
        Mi = _body(rig).inverted()
        for side in "LR":
            rep = H.finger_report(ns, side)
            out["flips"] += int(rep["flipped"])
            out["tilt_max"] = max(out["tilt_max"], rep["tilt_deg"])
            hp = _hand_pts(ns, side)
            if bvh and hp:
                out["body_clear_mm"].append((fr, side, round(_min_dist(bvh, hp) * 1000, 1)))
            # coude / avant-bras : ne traverse pas la ligne mediane
            el = Mi @ _M(rig, "forearm_ik_" + side).translation
            sgn = 1.0 if side == "L" else -1.0
            if el.x * sgn < 0.02:
                out["elbow_cross"] += 1
    return out


# ================================================================== S3b : apres le portemanteau
def _prop_bvh(prop, zmin=0.9, xmax=None):
    """BVH (monde) de la partie utile de la veste-prop (z > zmin) : evite de construire 240 k faces."""
    dg = bpy.context.evaluated_depsgraph_get()
    eo = prop.evaluated_get(dg)
    me = eo.to_mesh()
    mw = eo.matrix_world
    W = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons if all(W[i].z > zmin for i in p.vertices)]
    eo.to_mesh_clear()
    return BVHTree.FromPolygons(W, polys), W


def build_after_rack(ns, rack_ns, prop, f0, f1, yaw_start_deg=-60.0, hold=8, wrist_z=1.22, gap_m=0.085, pole_x=0.40, pole_z=0.90,
                     walk=True, measure=True, hand_to_prop=False, turn_deg=40.0):
    """(it.9) hand_to_prop=False (defaut, repli nominal) : AUCUNE main vers la prop ni au front : les mains restent celles de la marche / du repos
    (le long du corps). Cause du geste « main au front » it.8 : la main etait tenue a wrist_z=1,22 m (hauteur du nez) pour la phase `hold`.
    S3b : veste ENLEVEE (prop pendue ; set_jacket_state(..., 'off') est appele ici). Mila est a ~30 cm du mur, lacet `yaw_start_deg`, la main
    DROITE (cote mur) tient, paume vers la prop, a `gap_m` du maillage de la prop (>= 3 cm, aucun contact) pendant `hold` frames ; puis la main
    s'ecarte vers le balancement de marche et Mila part vers le bar (cap +X/-Y, lacet vers le cap). Marche reelle si f1-f0 >= ~44 frames,
    sinon Mila reste immobile (seule la main s'ecarte). Retour : dict de mesures."""
    from studio_spring import jacket_prop as JP
    rig = _rig(ns)
    sc = bpy.context.scene
    f0, f1 = _ev(f0), _ev(f1)
    frames = list(range(f0, f1 + 1, 2))
    side = "R"
    JP.set_jacket_state(ns, prop, "off")
    _upd()
    pbvh, W = _prop_bvh(prop)
    zs = [w.z for w in W if w.z > 0.9]
    n = Vector(rack_ns.normal)
    ztop = max(zs)
    front = max(w.dot(n) for w in W if 1.10 < w.z < 1.35 and abs(w.y - rack_ns.hook_world.y) < 0.15)
    Wt = Vector((0.0, 0.0, wrist_z))
    along = Vector((-n.y, n.x, 0.0))
    base_xy = Vector((rack_ns.hook_world.x, rack_ns.hook_world.y, 0.0))
    Wt = base_xy + n * 0.0 + Vector((0.0, 0.0, wrist_z))
    Wt.x = front + gap_m                                       # premier jet (mur -X : n=+X), affine plus bas par mesure
    # --- position du corps : l'epaule droite a ~0,29 m du poignet vise
    psi = math.radians(yaw_start_deg)
    best = None
    sh_loc = Vector((-0.094, 0.015, 0.99))
    for dx in [i * 0.01 for i in range(5, 70)]:
        for dy in [i * 0.01 for i in range(-30, 31, 2)]:
            xs, ys = Wt.x + dx, Wt.y + dy
            sh = Vector((xs, ys, 0)) + Matrix.Rotation(psi, 3, 'Z') @ sh_loc
            d = (sh - Wt).length
            clr = xs - 0.20 - front                           # corps (rayon ~0,2) a >= 0 de la face de la prop
            if clr < 0.07:
                continue
            loc = (Matrix.Translation((xs, ys, 0)) @ Matrix.Rotation(psi, 4, 'Z')).inverted() @ Wt      # le poignet doit rester a droite/devant, pas contre le sternum
            sc_ = abs(d - 0.30) + 2.0 * (abs(loc.x + 0.18) + abs(loc.y + 0.16))
            if best is None or sc_ < best[0]:
                best = (sc_, xs, ys, d)
    _, xs, ys, dsh = best
    stand = (xs, ys)
    info = dict(f0=f0, f1=f1, stand=(round(xs, 3), round(ys, 3)), yaw_start_deg=yaw_start_deg, prop_front_x=round(front, 3),
                shoulder_to_target=round(dsh, 3))
    with _authoring(ns):
        sc.frame_set(f0)
        pose.apply(rig, 'idle_stand')
        _set_rest(ns)
        f_w0 = f0 + 2 * ((hold + 4) // 2)           # le corps ne tourne qu'apres le debut du recul de la main
        wbud = _walk_budget(f1 - f_w0, 0, False)
        do_walk = walk and wbud > 0.15
        if do_walk:
            L = min(0.9 * wbud, 0.55)
            d = Vector((0.6, -0.8, 0.0))
            end = (xs + d.x * L, ys + d.y * L)
            with _yaw_override(yaw_start_deg, f_w0, 14):
                P = anim_walk.build_walk(ns, stand, end, f_w0, f1, face_yaw_deg=math.degrees(math.atan2(d.x, -d.y)), settle=2, key_look=False)
            info["walk"] = {k: P[k] for k in ("N", "h", "cadence_spm", "speed_mps", "ok", "L")}
            _hold_start(ns, f0, f_w0)
            sc.frame_start, sc.frame_end = f0, f1
        else:
            _stand(ns, stand, yaw_start_deg, f0, f1)
            info["walk"] = "static (budget %.2f m)" % wbud
            if turn_deg:      # petit tour de buste vers la salle (master seul, 2 cm de glissement max) pour ne pas figer le plan
                # it.11 (2e passe, N12 bras tendu a l'envers) : les controles de main/coude sont en MONDE ; sans re-cle ils restaient figes pendant
                # le tour de buste (bras tendu derriere). On les re-cle dans le repere du corps (pose de repos relative a f0).
                sc.frame_set(f0)
                _b0i = Matrix(_body(rig)).inverted()
                _loc0 = {b_: _b0i @ Matrix(_M(rig, b_)) for b_ in ("hand_ik_ctrl_L", "hand_ik_ctrl_R", "elbow_pole_L", "elbow_pole_R")}
                _follow = []
                for fr in frames:
                    u = _smooth((fr - f0 - 2) / float(max(f1 - f0 - 4, 2)))
                    # it.11 : pose vivante = transfert de poids (balancement lateral 2 cm, affaissement 6 mm, lacet +-2 deg) sur le tour de buste
                    ph = 2.0 * math.pi * (fr - f0) / float(max(f1 - f0, 2))
                    yaw_i = yaw_start_deg + turn_deg * u + 2.0 * math.sin(ph)
                    side_v = Vector((math.cos(math.radians(yaw_i)), math.sin(math.radians(yaw_i)), 0.0))
                    sw = 0.02 * math.sin(ph)
                    Mw = (Matrix.Translation((xs + side_v.x * sw, ys + side_v.y * sw, -0.006 * abs(math.sin(ph))))
                          @ Matrix.Rotation(math.radians(yaw_i), 4, 'Z') @ _REST[rig.name])
                    sc.frame_set(fr)
                    pose.set_bone_world(rig, "master", Mw)
                    _key_ctrl(rig, "master", fr)
                    _upd()
                    _bd = Matrix(_body(rig))
                    for b_, L_ in _loc0.items():
                        pose.set_bone_world(rig, b_, _bd @ L_)
                        _key_ctrl(rig, b_, fr)
                _constant(rig, ["master"] + list(_loc0))
                info["turn_deg"] = turn_deg
        S = _sample(ns, frames, ["master", CTRL[side], POLE[side]])
        if not hand_to_prop:
            _constant(rig, None)
            if measure:
                sc.frame_set(f0)
                info["body_prop_mm"] = [(fr, round(_min_dist(pbvh, _body_points(ns, with_arms=True), 0.6) * 1000, 1)) for fr in frames[::4]]
                zmax = max((_M(rig, CTRL[s_]).translation.z for fr in frames for s_ in "LR" if sc.frame_set(fr) is None), default=0.0)
                info["hand_z_max_m"] = round(zmax, 3)
            sc.frame_set(f0)
            return info
        # --- main droite vers la prop, solution a f0 (corps immobile)
        sc.frame_set(f0)
        Bf = S[f0]["body"]
        fd_w = Vector((-n.x * 0.35, -n.y * 0.35, 1.0))                  # doigts en haut, penches vers la prop
        nd_w = -n                                                       # paume vers la prop
        H.grip_pose(ns, side, "open", 0.5)
        C, o = H._calibrate(rig, side)
        wrist = Wt.copy()
        for _ in range(2):
            H.place_rot(rig, side, wrist, H.rot_of(fd_w, nd_w, C), o)
            C, o = H._calibrate(rig, side)
        R = H.rot_of(fd_w, nd_w, C)
        trace = []
        for _ in range(6):
            H.place_rot(rig, side, wrist, R, o)
            _upd()
            hp = _hand_pts(ns, side)
            dd = _min_dist(pbvh, hp, 0.5) if hp else None
            trace.append(None if dd is None else round(dd * 1000, 1))
            if dd is None or abs(dd - gap_m) < 0.004:
                break
            wrist = wrist + n * (gap_m - dd)
        H.place_rot(rig, side, wrist, R, o)
        _upd()
        Mhold_w = Matrix(_M(rig, CTRL[side]))
        L_hold = Bf.inverted() @ Mhold_w
        pole_l = Bf.inverted() @ (Matrix.Translation(Bf @ Vector((-pole_x, 0.02, pole_z))) @ S[f0][POLE[side]].to_3x3().to_4x4())
        info["solve_trace_mm"] = trace
        info["wrist"] = tuple(round(x, 3) for x in wrist)
        f_h = f0 + hold
        f_m = min(f1, f_h + 8)                         # fin de l'etape 1 : main devant la taille, loin de la prop
        f_r = min(f1, f_h + 22)                        # fin de l'etape 2 : main = balancement de marche
        Bm = S[f_m]["body"]
        R1 = (Bm.inverted() @ S[f_m][CTRL[side]]).to_3x3().to_4x4()
        L1 = Matrix.Translation(Vector((-0.30, -0.12, 0.98))) @ L_hold.to_3x3().to_4x4()      # etape 1 : la main descend sans tourner (doigts en haut)
        rep_hold = H.finger_report(ns, side)
        for fr in frames:
            sc.frame_set(fr)
            Bf_ = S[fr]["body"]
            Mw = S[fr][CTRL[side]]
            if fr <= f_h:
                M, w = Bf_ @ L_hold, 1.0
            elif fr <= f_m:
                u = _smooth((fr - f_h) / float(max(f_m - f_h, 2)))
                M = _blend(Bf_ @ L_hold, Bf_ @ L1, u)
                w = 1.0
            elif fr < f_r:
                u = _smooth((fr - f_m) / float(max(f_r - f_m, 2)))
                M = _blend(Bf_ @ L1, Mw, u)
                w = 1.0 - u
            else:
                break
            pose.set_bone_world(rig, CTRL[side], M)
            _key_ctrl(rig, CTRL[side], fr)
            Mp = _blend(S[fr][POLE[side]], Bf_ @ pole_l, w)
            pose.set_bone_world(rig, POLE[side], Mp)
            _key_ctrl(rig, POLE[side], fr)
            rig.pose.bones["hand_close_" + side].scale[1] = 1.0 + (H.KINDS["open"] - 1.0) * 0.5 * w
            _S.key(rig, "hand_close_" + side, "scale", fr, 1)
        _constant(rig, [CTRL[side], POLE[side], "hand_close_" + side])
        info["finger_report_hold"] = rep_hold
        if measure:
            out = dict(hand_prop_mm=[], body_prop_mm=[], flips=0, body_clear_mm=[])
            for fr in frames:
                if fr > f_r:
                    break
                sc.frame_set(fr)
                rep = H.finger_report(ns, side)
                out["flips"] += int(rep["flipped"])
                out.setdefault("wrist_local", []).append((fr, tuple(round(x, 2) for x in (_body(rig).inverted() @ _M(rig, "hand_def_R").translation))))
                hp = _hand_pts(ns, side)
                out["hand_prop_mm"].append((fr, round(_min_dist(pbvh, hp, 0.6) * 1000, 1)))
                bvh = _torso_bvh(ns)
                if bvh:
                    out["body_clear_mm"].append((fr, round(_min_dist(bvh, hp) * 1000, 1)))
                out["body_prop_mm"].append((fr, round(_min_dist(pbvh, _body_points(ns, with_arms=False), 0.6) * 1000, 1)))
            info.update(out)
        sc.frame_set(f0)
    return info


# ================================================================== S5 : tasse pleine main
def hold_cup(ns, cup, f0, f1, hold=(0.40, -0.04, 1.0), side="R", max_pen_mm=3.0):
    """Un SEUL essai de `anim_cup.build_cup_full` (prise pleine main, tasse deja en main a f0). `ok` False si la penetration > max_pen_mm :
    dans ce cas les cles de main/tasse sont ANNULEES (hand_ik_ctrl + hand_close + Cup_Empty) et S5 doit etre supprime (repli tasse hors champ)."""
    rig = _rig(ns)
    with _authoring(ns):
        res = anim_cup.build_cup_full(ns, cup, f0, f1, side=side, hold=hold)
    pen = res.get("penetration_mm_est")
    ok = (pen is not None and pen <= max_pen_mm and res["finger_report"]["n_fingers"] == 5 and not res["finger_report"]["flipped"]
          and res.get("tips_near_cup", 0) >= 3)         # doigts reellement enroules (>= 3 bouts a < 12 mm de la tasse)
    res["ok"] = bool(ok)
    if not ok:
        ad = rig.animation_data
        if ad and ad.action:
            for layer in ad.action.layers:
                for strip in layer.strips:
                    for cb in strip.channelbags:
                        for fc in list(cb.fcurves):
                            if any(k in fc.data_path for k in ('"hand_ik_ctrl_%s"' % side, '"hand_close_%s"' % side)):
                                cb.fcurves.remove(fc)
        emp = bpy.data.objects.get("Cup_Empty")
        if emp is not None:
            emp.animation_data_clear()
        res["verdict"] = "echec : penetration %s mm, bouts pres de la tasse %s/5 -> S5 supprime (repli tasse hors champ)" % (pen, res.get("tips_near_cup"))
    else:
        res["verdict"] = "ok"
    return res
