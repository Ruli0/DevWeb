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


def _sample(ns, frames, bones):
    """{frame: {bone: Matrix monde}} lu sur les cles existantes (frame_set)."""
    sc = bpy.context.scene
    rig = _rig(ns)
    out = {}
    for fr in frames:
        sc.frame_set(fr)
        out[fr] = {b: Matrix(_M(rig, b)) for b in bones}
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
    Mi = _M(rig, 'master').inverted()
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
def build_push_door(ns, door_ns, f0, f1, start=None, end=None, side="L", open_deg=105.0, release_deg=24.0, reach=0.36,
                    walk=True, settle=6, measure=True, gap_mm=3.0):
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
    pt0, n_push = Vector(tg["push_world"]), Vector(tg["push_normal"])
    nrm_m = -n_push                                         # normale du plan orientee VERS Mila (rue, +Y)
    push_fn = tg["push_fn"]
    y_face = pt0.y
    dmax = anim_walk.max_distance(f0, f1, settle, False)      # distance faisable (v <= 0,65 m/s, depart a l'arret)
    if start is None:
        cx = 0.5 * (tg["clear_corridor"][0] + tg["clear_corridor"][1])      # axe du couloir libre (battant ouvert a open_deg)
        start = (cx, y_face + 0.40)                      # epaule a ~0,40 m du battant : la main peut se poser des le debut
    if end is None:
        end = (start[0], start[1] - 0.92 * dmax)           # arret d'entree : dans l'epaisseur du mur / encadrement si la duree le permet
    info = dict(f0=f0, f1=f1, side=side, open_deg=open_deg, start=tuple(start), end=tuple(end))
    with _authoring(ns):
        sc.frame_set(f0)
        pose.apply(rig, 'idle_stand')
        if walk:
            P = anim_walk.build_walk(ns, start, end, f0, f1, face_yaw_deg=0.0, settle=settle, key_look=False)
            info["walk"] = {k: P[k] for k in ("N", "h", "cadence_spm", "speed_mps", "ok", "L")}
        sh_name = "arm_ik_" + side
        S = _sample(ns, frames, ["master", CTRL[side], sh_name])
        ysh = {fr: S[fr][sh_name].translation.y for fr in frames}
        # --- trame de contact : 1re frame ou l'epaule est a <= reach + 0.04 de la face du battant
        fc = next((fr for fr in frames if ysh[fr] - y_face <= reach + 0.04), frames[len(frames) // 3])
        fc = max(fc, f0 + 8)
        d_con = max(0.30, min(0.42, ysh[fc] - y_face))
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


def _hands_to_local(ns, f0, fg0, f1, targets, S, kinds, kind="open", amount=0.8):
    """Cle les mains `targets` = {side: L (matrice locale a master)} sur fg0..f1 : blend de la marche vers L ; doigts de 1.0 vers l'echelle `kind`."""
    sc = bpy.context.scene
    rig = _rig(ns)
    frames = list(range(fg0, f1 + 1, 2))
    for fr in frames:
        w = _smooth((fr - fg0) / float(max(f1 - fg0, 2)))
        sc.frame_set(fr)
        for side, L in targets.items():
            M = _blend(S[fr][CTRL[side]], S[fr]["master"] @ L, w)
            pose.set_bone_world(rig, CTRL[side], M)
            _key_ctrl(rig, CTRL[side], fr)
            s0 = 1.0
            s1 = 1.0 + (H.KINDS[kind] - 1.0) * amount
            rig.pose.bones["hand_close_" + side].scale[1] = s0 + (s1 - s0) * w
            _S.key(rig, "hand_close_" + side, "scale", fr, 1)
    _constant(rig, [CTRL[s] for s in targets] + ["hand_close_" + s for s in targets])
    return frames


def build_rack_approach(ns, rack_ns, f0, f1, stand=None, start=None, wall_dist=0.62, win=14, reach_fwd=0.20, walk=True, measure=True):
    """S3a : Mila marche (deja en marche) vers le mur du portemanteau, arrive dos 3/4 a la camera, face au mur (lacet -90 si mur -X), et
    les deux mains montent vers le col/les epaules (dans le repere du corps, 5-8 cm du torse), doigts ouverts. Fin du plan = geste ouvert.
    stand : (x, y) de master a l'arrivee (defaut : mur + wall_dist le long de la normale, y du crochet)."""
    rig = _rig(ns)
    sc = bpy.context.scene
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
    info = dict(f0=f0, f1=f1, stand=tuple(st), start=tuple(start), face_yaw_deg=round(face_yaw, 1))
    with _authoring(ns):
        sc.frame_set(f0)
        pose.apply(rig, 'idle_stand')
        if do_walk:
            P = anim_walk.build_walk(ns, start, (st.x, st.y), f0, f1, face_yaw_deg=face_yaw, settle=4, already_walking=True, key_look=False)
            info["walk"] = {k: P[k] for k in ("N", "h", "cadence_spm", "speed_mps", "ok", "L")}
        elif walk:
            _stand(ns, (st.x, st.y), face_yaw, f0, f1)
            info["walk"] = "static (duree trop courte pour 3 pas : %d frames, budget %.2f m)" % (f1 - f0, dmax)
        S = _sample(ns, frames, ["master"] + list(CTRL.values()))
        fg0 = max(f0, f1 - win)
        # --- geste final : mains devant le col/les epaules, paumes vers le corps, doigts en haut/vers l'interieur
        sc.frame_set(f1)
        Mm = S[f1]["master"]
        tgt = {}
        reps = {}
        for side in "LR":
            sgn = 1.0 if side == "L" else -1.0           # L = +X local
            lw = Vector((sgn * 0.17, -reach_fwd, 1.02))
            fdl = Vector((-sgn * 0.30, -0.10, 1.0))
            ndl = Vector((-sgn * 0.45, 1.0, 0.0))
            L_, rep = _solve_hand_local(ns, side, Mm, lw, fdl, ndl, "open", 0.8)
            tgt[side], reps[side] = L_, rep
        _hands_to_local(ns, f0, fg0, f1, tgt, S, None, "open", 0.8)
        info["gesture_frames"] = (fg0, f1)
        info["finger_reports"] = reps
        if measure:
            info.update(_measure_rack(ns, frames, fg0))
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
        Mi = _M(rig, 'master').inverted()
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
