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
GRASP = dict(d=0.056, s=0.000, h=0.000, close=0.70, open_=1.12, handle_deg=100.0)   # affine par le script de recherche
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


def calibrate_hand(rig, side="R", ctrl_name=None):
    """Mesure le repere de main : retourne (C, o) tels que, pour un controle de rotation R et de position p,
    f/t/n monde = R @ C[:, i] et poignet = p + R @ o. n = direction de fermeture des doigts (paume)."""
    P = rig.pose.bones
    hc, ctrl = P["hand_close_" + side], P[ctrl_name or "hand_fk_" + side]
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


def _aim_bone(rig, name, head, target):
    """Oriente l'os `name` (axe Y vers son tail) de `head` vers `target`, rotation minimale depuis sa pose courante (monde)."""
    m = rig.matrix_world @ rig.pose.bones[name].matrix
    cur = m.to_3x3() @ Vector((0, 1, 0))
    q = cur.normalized().rotation_difference((Vector(target) - Vector(head)).normalized())
    r = q.to_matrix() @ m.to_3x3()
    M = r.to_4x4()
    M.translation = Vector(head)
    pose.set_bone_world(rig, name, M)


def place_hand(rig, side, wrist, f_d, n_d, C, o, pole=None, lens=None):
    """Bras en FK (ik_arm = 1.0) : les doigts BlenRig sont parentes a `hand_fk_<side>`, qui ne suit PAS le controle IK (mesure :
    doigts replies a l'envers des que la main quitte la pose de repos). On resout donc a la main un 2-os (epaule/coude/poignet) en
    monde, puis on pose `hand_fk` (poignet en `wrist`, doigts vers f_d, paume vers n_d)."""
    f = Vector(f_d).normalized()
    n = (Vector(n_d) - Vector(n_d).dot(f) * f).normalized()
    t = f.cross(n).normalized()
    R = Matrix((f, t, n)).transposed() @ C.inverted()
    M = R.to_4x4()
    M.translation = Vector(wrist) - R @ o
    pa = rig.pose.bones["properties_arm_" + side]
    pa["ik_arm_" + side] = 1.0
    S = _w(rig, "arm_fk_" + side)
    L1, L2 = lens
    W = Vector(wrist)
    d = (W - S).length
    dd = min(d, (L1 + L2) * 0.999)
    u = (W - S).normalized()
    a = (L1 * L1 - L2 * L2 + dd * dd) / (2 * dd)
    h = math.sqrt(max(L1 * L1 - a * a, 0.0))
    pv = Vector(pole) - Vector(pole).dot(u) * u
    E = S + u * a + pv.normalized() * h
    _aim_bone(rig, "arm_fk_" + side, S, E)
    _aim_bone(rig, "forearm_fk_" + side, E, S + u * dd)
    pose.set_bone_world(rig, "hand_fk_" + side, M)
    # le poignet reel peut differer si la cible depasse la portee : on laisse la chaine FK ecrire sa position (mesure dans check_anim)


# ---------------------------------------------------------------- construction
def _hand_targets(cg, g, fd, nd):
    """Poignet au contact : axe de la tasse A ; poignet = A + z_mid - n*d - f*s + t*h."""
    td = fd.cross(nd)
    A = Vector((cg["x"], cg["y"], cg["z0"] + cg["h"] * 0.5))
    return A - nd * g["d"] - fd * g["s"] + td * g["h"], td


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
    rig.pose.bones["properties_arm_R"]["ik_arm_R"] = 1.0
    _upd()
    C, o = calibrate_hand(rig, "R")
    S0 = _w(rig, "arm_fk_R")
    lens = ((_w(rig, "forearm_fk_R") - S0).length, (_w(rig, "hand_fk_R") - _w(rig, "forearm_fk_R")).length)
    # direction de face de Mila (monde) et sa gauche : -Y tourne de yaw
    fwd_m = Vector((math.cos(math.radians(yaw_deg) - math.pi / 2), math.sin(math.radians(yaw_deg) - math.pi / 2), 0))   # -Y tourne de yaw
    left_m = Vector((-fwd_m.y, fwd_m.x, 0))
    pole = Vector((0, 0, -1.0)) - left_m * 0.6          # coude vers le bas et vers l'exterieur (droite)
    fd = Vector((1.0, 0.0, 0.0))
    nd = Vector((0.0, 1.0, 0.0))                               # paume vers +Y : la tasse est a la gauche de Mila
    W_grasp, td = _hand_targets(dict(cg, x=cup_dest.x, y=cup_dest.y), g, fd, nd)
    W_pre = W_grasp - nd * 0.09 - fd * 0.06 + Vector((0, 0, 0.07))
    # depart : poignet au repos (apres deplacement du master) ; doigts vers le bas, paume vers le corps
    W_start = _w(rig, "hand_def_R")
    f_start, n_start = Vector((0, 0, -1)), left_m
    f_pre, n_pre = (fd + Vector((0, 0, -0.35))).normalized(), nd
    def bez(p0, p1, p2, u):
        return p0 * (1 - u) ** 2 + p1 * 2 * u * (1 - u) + p2 * u * u
    cp = (W_start + W_pre) * 0.5 + Vector((0.0, 0.0, 0.10))        # point de controle : arc releve
    close_series = {}
    for r in frames:
        if r <= T["m_move0"]:
            W, f, n, c = W_start, f_start, n_start, 1.0
        elif r <= T["m_pre"]:
            u = _smooth((r - T["m_move0"]) / float(T["m_pre"] - T["m_move0"]))
            W = bez(W_start, cp, W_pre, u)
            f = f_start.lerp(f_pre, u).normalized()
            n = n_start.lerp(n_pre, u).normalized()
            c = 1.0 + (g["open_"] - 1.0) * u
        elif r <= T["m_touch"]:
            u = _smooth((r - T["m_pre"]) / float(T["m_touch"] - T["m_pre"]))
            W = W_pre.lerp(W_grasp, u)
            f = f_pre.lerp(fd, u).normalized()
            n, c = nd, g["open_"]
        else:
            lz = lift_z(r)
            W = W_grasp + Vector((0, 0, lz))
            f, n = fd, nd
            c = g["open_"] + (g["close"] - g["open_"]) * _smooth((r - T["m_touch"]) / float(T["m_closed"] - T["m_touch"]))
        place_hand(rig, "R", W, f, n, C, o, pole=pole, lens=lens)
        rig.pose.bones["hand_close_R"].scale[1] = c
        _upd()
        close_series[r] = c
        for b in ("arm_fk_R", "forearm_fk_R", "hand_fk_R"):
            _key_xform(rig, b, f0 + r)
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
