"""anim_cup : Phil sert la tasse, la main DROITE de Mila la saisit et la soulève (~4 s = 96 frames, keyframes sur frames PAIRES, 24 fps).

API : build_cup_grasp(ns_mila, ns_phil, cup_obj, f0, saucer_obj=None, **kw) -> dict (metadonnees, voir `info` en fin de fonction)

Choix (tous MESURES, voir rapport iter_7/speak_cup) :
 * Mila ne peut pas atteindre la tasse (1,65 m) depuis l'origine, et le comptoir est a SA GAUCHE (+X) alors que le plan l'oblige a
   saisir de la main DROITE. L'os `master` (jamais l'objet rig) est donc deplace a MASTER_XY et tourne de MASTER_YAW_DEG autour de Z
   (elle regarde le comptoir, +X) : cle UNIQUE a f0 (constante). Le rig reste pose en MONDE (pb.matrix), rotation_mode jamais ecrit.
 * Phil : `phil_pose.serve_cup(cup=...)` (non modifie) rappele a chaque cle avec la position courante de la tasse ; on cle les os de
   controle (IK-MSTR-Wrist.L/R, IK-POLE-Arm.L/R, MSTR-Spine_Chest, FK-Head, MSTR-TGT-Eyes) ; retour a `barista_idle` apres la poussee.
 * Tasse : objet parent d'un empty anime `Cup_Empty` (pas de physique) ; soucoupe animee directement ; la tasse quitte la soucoupe au
   soulevement (+LIFT m).
 * Main de Mila : repere de main (f = doigts, t = pouce, n = paume) CALIBRE par les os (courbure de `hand_close_R`), puis le controle
   `hand_ik_ctrl_R` est pose en monde ; fermeture des 5 doigts = ECHELLE Y de l'os `hand_close_R` (1.0 = relache, 0.1 min, mesure :
   0.5 -> pointes a 66 mm du poignet au lieu de 136).
"""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from studio_spring import anim_speak as _S
from studio_spring import phil_pose, pose

MASTER_XY = (1.22, 0.42)       # position monde de l'os master de Mila pour ce plan (documente dans le rapport)
MASTER_YAW_DEG = 90.0          # +90 : Mila regarde +X (le comptoir) au lieu de -Y
LIFT = 0.045
CUP_START_DX = 0.24            # la tasse part a +0,24 m (cote Phil) de l'ancre `table_cup`, y arrive
GRASP = dict(d=0.055, s=-0.02, h=0.10, close=0.50, open_=1.2, handle_deg=100.0, tilt=12.0)   # recherche en grille : pen <= 2,5 mm (tasse+soucoupe+comptoir), 4 bouts de doigts a < 6 mm de la tasse
PHIL_KEY_BONES = ("IK-MSTR-Wrist.L", "IK-MSTR-Wrist.R", "IK-POLE-Arm.L", "IK-POLE-Arm.R", "MSTR-Spine_Chest", "FK-Head", "MSTR-TGT-Eyes")


def _smooth(a):
    a = max(0.0, min(1.0, a))
    return a * a * (3 - 2 * a)


def _upd():
    bpy.context.view_layer.update()


def _act(rig, name):
    ad = rig.animation_data or rig.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.get(name) or bpy.data.actions.new(name)
    return ad.action


def _key_xform(rig, bone, frame):
    pb = rig.pose.bones[bone]
    _S.key(rig, bone, "location", frame)
    if pb.rotation_mode == 'QUATERNION':
        _S.key(rig, bone, "rotation_quaternion", frame)
    elif pb.rotation_mode != 'AXIS_ANGLE':
        _S.key(rig, bone, "rotation_euler", frame)


# ---------------------------------------------------------------- geometrie de la tasse
def cup_geometry(cup):
    """Axe vertical (x, y), z du pied, hauteur, rayon du corps, direction de l'anse (angle monde, rad) ; mesures sur les sommets monde."""
    mw = cup.matrix_world
    vs = [mw @ v.co for v in cup.data.vertices]
    z0 = min(v.z for v in vs)
    foot = [v for v in vs if v.z < z0 + 0.012]
    cx = sum(v.x for v in foot) / len(foot)
    cy = sum(v.y for v in foot) / len(foot)
    h = max(v.z for v in vs) - z0
    mid = [v for v in vs if abs(v.z - (z0 + h * 0.55)) < 0.004]
    rs = sorted(math.hypot(v.x - cx, v.y - cy) for v in mid)
    body_r = rs[len(rs) // 4] if rs else 0.043
    handle = [v for v in vs if math.hypot(v.x - cx, v.y - cy) > body_r * 1.25]
    ang = math.atan2(sum(v.y - cy for v in handle), sum(v.x - cx for v in handle)) if handle else 0.0
    return dict(x=cx, y=cy, z0=z0, h=h, r=body_r, handle_ang=ang, origin=Vector(mw.translation))


def cup_bvh(cup, depsgraph=None):
    dg = depsgraph or bpy.context.evaluated_depsgraph_get()
    mesh = cup.evaluated_get(dg).to_mesh()
    mw = cup.matrix_world
    verts = [mw @ v.co for v in mesh.vertices]
    polys = [tuple(p.vertices) for p in mesh.polygons]
    bvh = BVHTree.FromPolygons(verts, polys)
    cup.evaluated_get(dg).to_mesh_clear()
    return bvh


# ---------------------------------------------------------------- repere de main (calibration)
def _w(rig, name, which="head"):
    return rig.matrix_world @ getattr(rig.pose.bones[name], which)


def calibrate_hand(rig, side="R", ctrl_name="hand_ik_ctrl_R"):
    """Mesure le repere de main : retourne (C, o) tels que, pour un controle de rotation R et de position p,
    f/t/n monde = R @ C[:, i] et poignet = p + R @ o. n = direction de fermeture des doigts (paume)."""
    P = rig.pose.bones
    hc, ctrl = P["hand_close_" + side], P[ctrl_name]
    _upd()
    wr = _w(rig, "hand_def_" + side)
    tip0 = _w(rig, "fing_mid_4_" + side, "tail")
    f = (tip0 - wr).normalized()
    sy = hc.scale[1]
    hc.scale[1] = 0.55
    _upd()
    tip1 = _w(rig, "fing_mid_4_" + side, "tail")
    hc.scale[1] = sy
    _upd()
    d = tip1 - tip0
    n = (d - d.dot(f) * f).normalized()
    t = f.cross(n).normalized()
    # signe : pour une main droite, t doit pointer vers la racine du pouce
    tr = _w(rig, "fing_thumb_1_" + side) - wr
    if tr.dot(t) < 0:
        t = -t
        n = f.cross(t).normalized() * -1 if False else n
    B = Matrix((f, t, n)).transposed()                 # colonnes f, t, n
    M = rig.matrix_world @ ctrl.matrix
    R0, p0 = M.to_3x3(), M.translation
    C = R0.inverted() @ B
    o = R0.inverted() @ (wr - p0)
    return C, o


def place_hand(rig, side, wrist, f_d, n_d, C, o, **_):
    """Pose `hand_ik_ctrl_<side>` en monde : poignet en `wrist`, doigts vers f_d, paume vers n_d.
    MESURE : au-dela d'une inclinaison des doigts ~45 deg par rapport a la verticale, `hand_def_R` (Damped Track vers l'avant-bras)
    se retourne et les doigts se replient en poing ; la prise reste donc doigts vers le bas (inclinaison <= GRASP['tilt'])."""
    f = Vector(f_d).normalized()
    n = (Vector(n_d) - Vector(n_d).dot(f) * f).normalized()
    t = f.cross(n).normalized()
    R = Matrix((f, t, n)).transposed() @ C.inverted()
    M = R.to_4x4()
    M.translation = Vector(wrist) - R @ o
    pose.set_bone_world(rig, "hand_ik_ctrl_" + side, M)


def rot_of(f_d, n_d, C):
    f = Vector(f_d).normalized()
    n = (Vector(n_d) - Vector(n_d).dot(f) * f).normalized()
    t = f.cross(n).normalized()
    return Matrix((f, t, n)).transposed() @ C.inverted()


def place_rot(rig, side, wrist, R, o):
    M = R.to_4x4()
    M.translation = Vector(wrist) - R @ o
    pose.set_bone_world(rig, "hand_ik_ctrl_" + side, M)


# ---------------------------------------------------------------- construction
def _hand_targets(cg, g, fd, nd):
    """Poignet au contact : axe de la tasse A ; poignet = A + z_mid - n*d - f*s + t*h."""
    td = fd.cross(nd)
    A = Vector((cg["x"], cg["y"], cg["z0"] + cg["h"] * 0.5))
    return A - nd * g["d"] - fd * g["s"] + Vector((0, 0, g["h"])), td


def build_cup_grasp(ns_mila, ns_phil, cup_obj, f0, saucer_obj=None, master_xy=MASTER_XY, yaw_deg=MASTER_YAW_DEG, grasp=None,
                    lift=LIFT, anchor=None, total=96, counter_top=0.92):
    g = dict(GRASP)
    g.update(grasp or {})
    rig = getattr(ns_mila, "rig", ns_mila)
    prig = getattr(ns_phil, "rig", ns_phil)
    sc = bpy.context.scene
    f0 = int(f0) + (int(f0) & 1)
    sc.render.fps = 24
    if saucer_obj is None:
        saucer_obj = bpy.data.objects.get("tea_set_01_saucer_circular_04")
    for r, nm in ((rig, "Mila_anim"), (prig, "Phil_anim")):
        if r.animation_data and r.animation_data.action:
            r.animation_data.action = None
        _act(r, nm)

    # --- 1. Mila : master vers le comptoir (cle unique), idle, autres bras inchanges
    old = rig.matrix_world @ rig.pose.bones["master"].matrix
    R_old = old.to_3x3().to_4x4()
    M = Matrix.Translation((master_xy[0], master_xy[1], 0.0)) @ Matrix.Rotation(math.radians(yaw_deg), 4, 'Z') @ R_old
    pose.set_bone_world(rig, "master", M)
    _S.key(rig, "master", "location", f0)
    _S.key(rig, "master", "rotation_euler", f0)
    _upd()

    # --- 2. tasse : empty anime, soucoupe
    cg = cup_geometry(cup_obj)
    anchor = Vector(anchor) if anchor is not None else Vector((cg["x"], cg["y"], cg["z0"]))
    cup_dest = Vector((anchor.x, anchor.y, cg["z0"]))
    cup_start = cup_dest + Vector((CUP_START_DX, 0.0, 0.0))
    # anse : orientation voulue (angle monde) -> rotation de l'empty autour de l'axe de la tasse
    yaw_cup = math.radians(g["handle_deg"]) - cg["handle_ang"]
    emp = bpy.data.objects.new("Cup_Empty", None)
    emp.empty_display_type = 'PLAIN_AXES'
    emp.empty_display_size = 0.02
    sc.collection.objects.link(emp)
    emp.location = (cg["x"], cg["y"], cg["z0"])
    emp.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    cup_obj.parent = emp
    cup_obj.matrix_parent_inverse = emp.matrix_world.inverted()
    emp.animation_data_create()
    emp.animation_data.action = bpy.data.actions.new("Cup_Empty_anim")
    sau_off = (saucer_obj.location - Vector((cg["x"], cg["y"], saucer_obj.location.z))) if saucer_obj else Vector()
    if saucer_obj:
        saucer_obj.animation_data_create()
        saucer_obj.animation_data.action = bpy.data.actions.new("Saucer_anim")

    # --- 3. calendrier (frames relatives, pairs)
    T = dict(phil_serve=8, push0=8, push1=36, hold1=46, retreat1=58, m_move0=26, m_pre=44, m_touch=56, m_closed=68, lift0=74, lift1=94)
    def cup_xy(r):
        a = _smooth((r - T["push0"]) / float(T["push1"] - T["push0"]))
        return cup_start + (cup_dest - cup_start) * a
    def lift_z(r):
        return lift * _smooth((r - T["lift0"]) / float(T["lift1"] - T["lift0"]))
    frames = list(range(0, total + 1, 2))

    # --- 4. Phil : serve_cup rappele a chaque cle
    for r in frames:
        pos = cup_xy(r)
        if r < T["phil_serve"]:
            phil_pose.barista_idle(ns_phil)
        elif r < T["hold1"] + 2:
            phil_pose.serve_cup(ns_phil, cup=(pos.x, pos.y, counter_top))
        else:
            a = _smooth((r - T["hold1"]) / float(T["retreat1"] - T["hold1"]))
            if a < 0.5:
                phil_pose.serve_cup(ns_phil, cup=(cup_dest.x, cup_dest.y, counter_top))
            else:
                phil_pose.barista_idle(ns_phil)
        for b in PHIL_KEY_BONES:
            _key_xform(prig, b, f0 + r)

    # --- 5. objets (cle a chaque frame paire)
    for r in frames:
        p = cup_xy(r)
        emp.location = (p.x, p.y, p.z + lift_z(r))
        emp.rotation_euler = (0, 0, yaw_cup)
        emp.keyframe_insert("location", frame=f0 + r)
        emp.keyframe_insert("rotation_euler", frame=f0 + r)
        if saucer_obj:
            q = cup_xy(r)
            saucer_obj.location = Vector((q.x, q.y, 0.0)) + Vector((sau_off.x, sau_off.y, saucer_obj.location.z))
            saucer_obj.keyframe_insert("location", frame=f0 + r)

    # --- 6. Mila : calibration, trajectoire de la main droite
    pose.look_at(rig, (cup_dest.x, cup_dest.y, cup_dest.z + 0.05))
    C, o = calibrate_hand(rig, "R", "hand_ik_ctrl_R")          # repere au repos (main le long du corps)
    # direction de face de Mila (monde) et sa gauche : -Y tourne de yaw
    fwd_m = Vector((math.cos(math.radians(yaw_deg) - math.pi / 2), math.sin(math.radians(yaw_deg) - math.pi / 2), 0))   # -Y tourne de yaw
    left_m = Vector((-fwd_m.y, fwd_m.x, 0))
    th = math.radians(g["tilt"])
    fd = Vector((math.sin(th), 0.0, -math.cos(th)))       # doigts vers le bas, legerement vers l'avant
    nd = Vector((0.0, 1.0, 0.0))                               # paume vers +Y : la tasse est a la gauche de Mila
    W_grasp, td = _hand_targets(dict(cg, x=cup_dest.x, y=cup_dest.y), g, fd, nd)
    W_pre = W_grasp - nd * 0.10 + Vector((-0.03, 0, 0.07))
    # depart : poignet au repos (apres deplacement du master) ; doigts vers le bas, paume vers le corps
    W_start = _w(rig, "hand_def_R")
    f_start, n_start = Vector((0, 0, -1)), left_m
    f_pre, n_pre = fd, nd
    def bez(p0, p1, p2, u):
        return p0 * (1 - u) ** 2 + p1 * 2 * u * (1 - u) + p2 * u * u
    cp = (W_start + W_pre) * 0.5 + Vector((0.0, 0.0, 0.10))        # point de controle : arc releve
    # le repere de main (BlenRig : hand_def se retourne selon l'orientation) est REMESURE a la pose de saisie (2 passes), puis
    # les rotations sont interpolees (slerp) entre repos et saisie
    R_s = rot_of(f_start, n_start, C)
    Cg, og = C, o
    for _ in range(2):
        place_hand(rig, "R", W_grasp, fd, nd, Cg, og)
        Cg, og = calibrate_hand(rig, "R", "hand_ik_ctrl_R")
    R_g = rot_of(fd, nd, Cg)
    q_s, q_g = R_s.to_quaternion(), R_g.to_quaternion()
    place_rot(rig, "R", W_start, R_s, o)
    close_series = {}
    for r in frames:
        if r <= T["m_move0"]:
            W, R, oo, c = W_start, R_s.copy(), o, 1.0
        elif r <= T["m_pre"]:
            u = _smooth((r - T["m_move0"]) / float(T["m_pre"] - T["m_move0"]))
            W = bez(W_start, cp, W_pre, u)
            R, oo = q_s.slerp(q_g, u).to_matrix(), o.lerp(og, u)
            c = 1.0 + (g["open_"] - 1.0) * u
        elif r <= T["m_touch"]:
            u = _smooth((r - T["m_pre"]) / float(T["m_touch"] - T["m_pre"]))
            W = W_pre.lerp(W_grasp, u)
            R, oo, c = R_g, og, g["open_"]
        else:
            lz = lift_z(r)
            W = W_grasp + Vector((0, 0, lz))
            R, oo = R_g, og
            c = g["open_"] + (g["close"] - g["open_"]) * _smooth((r - T["m_touch"]) / float(T["m_closed"] - T["m_touch"]))
        place_rot(rig, "R", W, R, oo)
        rig.pose.bones["hand_close_R"].scale[1] = c
        _upd()
        close_series[r] = c
        _key_xform(rig, "hand_ik_ctrl_R", f0 + r)
        _S.key(rig, "hand_close_R", "scale", f0 + r, 1)
        # regard : suit la tasse
        cpos = cup_xy(r) + Vector((0, 0, lift_z(r) + 0.05))
        pose.look_at(rig, cpos)
        _S.key(rig, "look", "location", f0 + r)
    sc.frame_end = max(sc.frame_end, f0 + total)
    info = dict(f0=f0, f1=f0 + total, frames=[f0 + r for r in frames], timeline={k: f0 + v for k, v in T.items()},
                cup_dest=tuple(cup_dest), cup_start=tuple(cup_start), cup_geom=cg, grasp=g, master_xy=master_xy, master_yaw_deg=yaw_deg,
                lift=lift, close_series=close_series, W_grasp=tuple(W_grasp), cup_empty=emp.name, handle_yaw=yaw_cup)
    return info


# =====================================================================  it.8 (B3) : prise pleine main (S5), tasse DEJA en main a f0
def _forward_right(rig):
    """(fwd, right) horizontaux de Mila, mesures sur les epaules (arm_def_R - arm_def_L) : suit le yaw de `master` (yaw +90 -> fwd +X)."""
    r = (rig.matrix_world @ rig.pose.bones["arm_def_R"].head) - (rig.matrix_world @ rig.pose.bones["arm_def_L"].head)
    right = Vector((r.x, r.y, 0.0)).normalized()
    fwd = Vector((0, 0, 1)).cross(right)
    return fwd, right


def build_cup_full(ns_mila, cup_obj, f0, f1, side="R", hold=None, grasp_grid=None, lift=0.015, verbose=False):
    """Mila tient la tasse a pleine main (cote `side`), tasse deja en main a f0 ; legere montee `lift` m sur f0..f1 ; cles PAIRES.
    La paume est sur le flanc du corps de la tasse, doigts enroules autour (`anim_hands` kind 'cup_full'), anse tournee vers l'autre
    cote (jamais saisie). Position de la tasse : `hold` = (avant, lateral vers le cote de la main, z_centre) en metres dans le repere de Mila (defaut 0.30, -0.04, 1.00 : devant le sternum).
    Retour : dict (reglage retenu, pénétration/distance mesurees sur le maillage tasse via BVH, frames)."""
    from studio_spring import anim_hands as H
    rig = getattr(ns_mila, "rig", ns_mila)
    sc = bpy.context.scene
    f0, f1 = int(f0) + (int(f0) & 1), int(f1) + (int(f1) & 1)
    fwd, right = _forward_right(rig)
    sgn = 1.0 if side == "R" else -1.0          # cote de la main par rapport a Mila (R = right)
    master_p = (rig.matrix_world @ rig.pose.bones["master"].matrix).translation
    hf, hl, hz = hold or (0.30, -0.04, 1.00)
    # --- tasse : empty anime, geometrie mesuree dans la pose actuelle
    cg = cup_geometry(cup_obj)
    axis = Vector((master_p.x, master_p.y, 0)) + fwd * hf + right * (sgn * hl)
    base = Vector((axis.x, axis.y, hz - 0.5 * cg["h"]))
    side_dir = right * sgn                        # direction (monde) du cote de la main
    handle_world = math.atan2(-side_dir.y, -side_dir.x)   # anse du cote OPPOSE a la paume
    yaw_cup = handle_world - cg["handle_ang"]
    emp = bpy.data.objects.get("Cup_Empty") or bpy.data.objects.new("Cup_Empty", None)
    if emp.name not in sc.collection.objects:
        sc.collection.objects.link(emp)
    if cup_obj.parent is not None:
        cup_obj.parent = None
    emp.location = (cg["x"], cg["y"], cg["z0"])
    emp.rotation_euler = (0, 0, 0)
    emp.animation_data_clear()
    bpy.context.view_layer.update()
    cup_obj.parent = emp
    cup_obj.matrix_parent_inverse = emp.matrix_world.inverted()
    emp.location = base
    emp.rotation_euler = (0, 0, yaw_cup)
    bpy.context.view_layer.update()
    cg2 = cup_geometry(cup_obj)
    bvh = cup_bvh(cup_obj)
    A = Vector((cg2["x"], cg2["y"], cg2["z0"] + 0.5 * cg2["h"]))
    # --- recherche de prise (grille) : doigts horizontaux vers l'avant (f), paume vers l'axe (n = -side_dir), pouce en haut
    nd = -side_dir
    best = None
    grid = grasp_grid or dict(d=(0.050, 0.058, 0.066, 0.074, 0.084), s=(0.0, 0.03, 0.06), h=(-0.02, 0.01), c=(0.80, 0.90, 1.00), pitch=(0.0,))
    H.grip_pose(ns_mila, side, "open", 0.0)
    C, o = H._calibrate(rig, side)
    trace = []
    for pitch in grid["pitch"]:
        pr = math.radians(pitch)
        fd = (fwd * math.cos(pr) + Vector((0, 0, 1)) * math.sin(pr)).normalized()
        R = H.rot_of(fd, nd, C)
        for s_ in grid["s"]:
            for h in grid["h"]:
                for c in grid["c"]:
                    for d in grid["d"]:               # d croissant : la 1re prise sans croisement de surface est la plus serree
                        W = A - nd * d - fd * s_ + Vector((0, 0, h))
                        H.place_rot(rig, side, W, R, o)
                        rig.pose.bones["hand_close_" + side].scale[1] = c
                        bpy.context.view_layer.update()
                        wr = H._w(rig, "hand_def_" + side)
                        reach = (wr - W).length
                        cc = H.contact_check(ns_mila, cup_obj, side)
                        if cc["distance_mm"] is None:
                            continue
                        near = sum(1 for t in H.TIPS if bvh.find_nearest(H._w(rig, t + side, "tail"), 0.012)[0] is not None)
                        pen, dist = cc["penetration_mm_est"], cc["distance_mm"]
                        ok = pen <= 2.5 and not cc.get("overlap_faces")
                        score = (0 if ok else 1000 + pen) + (abs(dist) * 2 if ok else 0) + 40 * (5 - near) + reach * 1000 * 2
                        trace.append((round(score, 1), pitch, d, s_, h, c, pen, dist, near, round(reach * 1000, 1)))
                        if best is None or score < best[0]:
                            best = (score, dict(pitch=pitch, d=d, s=s_, h=h, c=c), W.copy(), fd.copy(), R.copy(), pen, dist, near, reach)
                        if ok:
                            break
    score, g, W_best, fd, R_best, pen, dist, near, reach = best
    if verbose:
        for t in sorted(trace)[:6]:
            print("  grid", t)
    # --- animation : tasse + main montent ensemble de `lift`
    from studio_spring import anim_speak as _S
    _S._action(rig)
    emp.animation_data_create()
    emp.animation_data.action = bpy.data.actions.new("Cup_Empty_hold")
    frames = list(range(f0, f1 + 1, 2))
    close = g["c"]
    for fr in frames:
        u = _smooth((fr - f0) / float(max(f1 - f0, 2)))
        dz = lift * u
        H.place_rot(rig, side, W_best + Vector((0, 0, dz)), R_best, o)
        rig.pose.bones["hand_close_" + side].scale[1] = close
        _upd()
        _key_xform(rig, "hand_ik_ctrl_" + side, fr)
        _S.key(rig, "hand_close_" + side, "scale", fr, 1)
        emp.location = (base.x, base.y, base.z + dz)
        emp.rotation_euler = (0, 0, yaw_cup)
        emp.keyframe_insert("location", frame=fr)
        emp.keyframe_insert("rotation_euler", frame=fr)
    sc.frame_end = max(sc.frame_end, f1)
    sc.frame_set(f0)
    cc = H.contact_check(ns_mila, cup_obj, side)
    return dict(f0=f0, f1=f1, frames=frames, grasp=g, penetration_mm_est=cc["penetration_mm_est"], distance_mm=cc["distance_mm"],
                tips_near_cup=near, reach_err_mm=round(reach * 1000, 2), cup_empty=emp.name, cup_axis=tuple(A), handle_yaw=yaw_cup,
                finger_report=H.finger_report(ns_mila, side), n_candidates=len(trace))
