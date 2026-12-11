"""anim_hands : poses de doigts + placement de paume + controle de contact (it.8, B3).

Fermeture des doigts = ECHELLE Y de `hand_close_<side>` (mesure it.8, pointes en mm depuis le poignet, ind/mid/ring/lit/pouce) :
  1.2 -> 159/165/156/143/116   1.0 -> 155/160/152/139/114   0.8 -> 98/102/101/96/104   0.6 -> 63/50/54/65/82   0.5 -> 75/62/63/72/61
(sous ~0.5 les doigts se recroisent : ne jamais descendre sous 0.5). Les 5 doigts (ind, mid, ring, lit, pouce=fing_thumb_3) sont comptes
par `finger_report`.
Retournement de `hand_def_*` : mesure it.8 (main ouverte, poignet fixe, inclinaison 0-180 deg, roulis 0-315 deg) : longueur poignet->bout du
majeur 162 +- 1 mm partout, aucun retournement de ce type. CAUSE REELLE du « poing parasite » vu en it.7 : `anim_cup.rot_of/place_hand` donnent une
rotation IMPROPRE (det -1) quand la calibration a retourne t (cas de la main R) -> `hand_ik_ctrl_R` passe a echelle -1 ; ici `rot_of` signe t
pour que det(B)=det(C) (rotation propre, echelle +1 verifiee). Anatomie verifiee a l'image (paume vers le plan, pouce cote corps).

API
  grip_pose(ns, side, kind, amount=1.0, key_frame=None) -> dict      kind in {'push_flat','cup_full','cloth','open'}
  finger_report(ns, side) -> dict(n_fingers, tip_mm[5], mid_len_mm, tilt_deg, flipped)
  place_palm(ns, side, point_world, normal_world, f0, f1, finger_dir=None, gap_mm=3.0, kind='push_flat') -> dict
      amene la paume (peau de la paume) a `point_world` ; normal_world = normale du plan, orientee VERS Mila ; la paume regarde -normal.
  contact_check(ns, obj_or_plane, side) -> dict(distance_mm, penetration_mm_est, method)
      obj : objet maillage STATIQUE (BVH monde) ; ou (point, normal) pour un plan (mesure analytique).
"""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from studio_spring import anim_cup
from studio_spring import anim_speak as _S
from studio_spring import pose

# kind -> echelle Y de hand_close a amount = 1.0 (amount 0 = main relachee 1.0)
KINDS = {"open": 1.2, "push_flat": 1.0, "cloth": 0.7, "cup_full": 0.6}
TIPS = ("fing_ind_4_", "fing_mid_4_", "fing_ring_4_", "fing_lit_4_", "fing_thumb_3_")
ARM_MESH = "GEO_spring_arms"
_CAL = {}          # (rig.name, side) -> (C, o)


def _rig(ns):
    return getattr(ns, "rig", ns)


def _upd():
    bpy.context.view_layer.update()


def _w(rig, name, which="head"):
    return rig.matrix_world @ getattr(rig.pose.bones[name], which)


def grip_pose(ns, side, kind, amount=1.0, key_frame=None):
    """Pose les doigts de la main `side` ('L'/'R'). `key_frame` : si donne, insere la cle (hand_close scale)."""
    rig = _rig(ns)
    if kind not in KINDS:
        raise ValueError("kind %r inconnu ; %s" % (kind, sorted(KINDS)))
    amount = max(0.0, min(1.0, amount))
    s = 1.0 + (KINDS[kind] - 1.0) * amount
    rig.pose.bones["hand_close_" + side].scale[1] = s
    _upd()
    if key_frame is not None:
        _S.key(rig, "hand_close_" + side, "scale", int(key_frame), 1)
    rep = finger_report(ns, side)
    rep.update(kind=kind, amount=amount, scale_y=round(s, 3))
    return rep


def finger_report(ns, side):
    rig = _rig(ns)
    wr = _w(rig, "hand_def_" + side)
    tips = [(_w(rig, t + side, "tail") - wr) for t in TIPS]
    tip_mm = [round(t.length * 1000) for t in tips]
    # 5 doigts distincts : bouts a > 8 mm les uns des autres
    pts = [wr + t for t in tips]
    distinct = sum(all((p - q).length > 0.008 for q in pts[:i]) for i, p in enumerate(pts))
    f = tips[1].normalized()
    tilt = math.degrees(f.angle(Vector((0, 0, -1))))
    sc = rig.pose.bones["hand_close_" + side].scale[1]
    flipped = bool(sc >= 0.95 and tip_mm[1] < 120)      # main ouverte dont le majeur est replie = poing parasite
    return dict(n_fingers=distinct, tip_mm=tip_mm, mid_len_mm=tip_mm[1], tilt_deg=round(tilt, 1), flipped=flipped)


# ------------------------------------------------------------------ geometrie
def _hand_verts(ns, side, rad=0.14):
    rig = _rig(ns)
    wr = _w(rig, "hand_def_" + side)
    f = (_w(rig, "fing_mid_4_" + side, "tail") - wr).normalized()
    dg = bpy.context.evaluated_depsgraph_get()
    obj = bpy.data.objects.get(ARM_MESH)
    if obj is None:
        return [], wr, f
    eo = obj.evaluated_get(dg)
    me = eo.to_mesh()
    mw = eo.matrix_world
    out = [mw @ v.co for v in me.vertices if (mw @ v.co - wr).length < rad and (mw @ v.co - wr).dot(f) > -0.01]
    eo.to_mesh_clear()
    return out, wr, f


def _overlap_faces(ns, side, obj_bvh, rad=0.14):
    rig = _rig(ns)
    wr = _w(rig, "hand_def_" + side)
    obj = bpy.data.objects.get(ARM_MESH)
    if obj is None:
        return 0
    dg = bpy.context.evaluated_depsgraph_get()
    eo = obj.evaluated_get(dg)
    me = eo.to_mesh()
    mw = eo.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons if all((vs[i] - wr).length < rad for i in p.vertices)]
    eo.to_mesh_clear()
    if not polys:
        return 0
    hb = BVHTree.FromPolygons(vs, polys)
    return len(obj_bvh.overlap(hb))


def _bvh(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = obj.evaluated_get(dg)
    me = eo.to_mesh()
    mw = eo.matrix_world
    bvh = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    eo.to_mesh_clear()
    return bvh


def contact_check(ns, target, side):
    """Distance / penetration estimee (mm) entre le maillage de la main et `target`.
    target : objet maillage statique (BVH) ou (point_monde, normale_monde) pour un plan. distance_mm = plus petit ecart signe (>0 = jeu),
    penetration_mm_est = plus grand enfoncement (0 si aucun)."""
    verts, _, _ = _hand_verts(ns, side)
    if not verts:
        return dict(distance_mm=None, penetration_mm_est=None, method="no_hand_mesh")
    if isinstance(target, (tuple, list)):
        p0, nrm = Vector(target[0]), Vector(target[1]).normalized()
        ds = [(v - p0).dot(nrm) for v in verts]
        method = "plane"
    else:
        bvh = _bvh(target)
        # croisement de surface (coque mince : le signe de la normale ne suffit pas) : faces de la main qui coupent celles de l'objet
        overlap = _overlap_faces(ns, side, bvh)
        ds = []
        for v in verts:
            loc, nrm, idx, dist = bvh.find_nearest(v, 0.5)
            if loc is None:
                continue
            ds.append((v - loc).dot(nrm))
        method = "bvh"
    if not ds:
        return dict(distance_mm=None, penetration_mm_est=0.0, method=method)
    out = dict(distance_mm=round(min(ds) * 1000, 2), penetration_mm_est=round(max(0.0, -min(ds)) * 1000, 2), method=method)
    if method == "bvh":
        out["overlap_faces"] = overlap
        if overlap:
            out["penetration_mm_est"] = max(out["penetration_mm_est"], 3.5)     # une surface traversee compte comme > 3 mm
    return out


# ------------------------------------------------------------------ placement de paume
def rot_of(f_d, n_d, C):
    """Rotation PROPRE (det +1) du controle pour que les doigts aillent vers f_d et la paume vers n_d.
    MESURE it.8 : `anim_cup.rot_of` construit t = f x n sans tenir compte de la chiralite de C (la calibration retourne t si le pouce est
    de l'autre cote) -> controle a echelle -1 (reflexion). Ici t est signe pour que det(B) = det(C)."""
    f = Vector(f_d).normalized()
    n = (Vector(n_d) - Vector(n_d).dot(f) * f).normalized()
    t = f.cross(n).normalized()
    if Matrix((f, t, n)).determinant() * C.determinant() < 0:
        t = -t
    return Matrix((f, t, n)).transposed() @ C.inverted()


def place_rot(rig, side, wrist, R, o):
    M = R.to_4x4()
    M.translation = Vector(wrist) - R @ o
    pose.set_bone_world(rig, "hand_ik_ctrl_" + side, M)


def _calibrate(rig, side, passes=1):
    ctrl = "hand_ik_ctrl_" + side
    C, o = anim_cup.calibrate_hand(rig, side, ctrl)
    for _ in range(passes - 1):
        _CAL[(rig.name, side)] = (C, o)
    _CAL[(rig.name, side)] = (C, o)
    return C, o


def place_palm(ns, side, point_world, normal_world, f0, f1, finger_dir=None, gap_mm=3.0, kind="push_flat", amount=1.0,
               start_amount=0.0):
    """Anime la main `side` de sa pose courante (a f0) jusqu'a la paume posee a `point_world` (a f1), cles sur frames PAIRES.
    La paume regarde -normal_world ; `finger_dir` (monde) = direction des doigts (defaut : vers le haut projete dans le plan).
    Boucle de correction : apres pose, distance mesuree du maillage de la main au plan -> decalage le long de la normale (2 passes)."""
    rig = _rig(ns)
    f0, f1 = int(f0) + (int(f0) & 1), int(f1) + (int(f1) & 1)
    nrm = Vector(normal_world).normalized()
    pt = Vector(point_world)
    fd = Vector(finger_dir) if finger_dir is not None else Vector((0, 0, 1))
    fd = (fd - fd.dot(nrm) * nrm)
    if fd.length < 1e-4:
        fd = Vector((0, 0, 1)) - Vector((0, 0, 1)).dot(nrm) * nrm
    fd.normalize()
    nd = -nrm
    side_ctrl = "hand_ik_ctrl_" + side
    close_start = rig.pose.bones["hand_close_" + side].scale[1]
    # etat de depart (pose courante)
    M0 = (rig.matrix_world @ rig.pose.bones[side_ctrl].matrix)
    R_start, p_start = M0.to_3x3().copy(), M0.translation.copy()
    wr_start = _w(rig, "hand_def_" + side)
    # --- main a l'arrivee : calibration a la pose finale (repere de main remesure, comme anim_cup) puis boucle de correction
    grip_pose(ns, side, kind, amount)
    C, o = _calibrate(rig, side)
    wrist = pt - nrm * 0.0 + nd * 0.0 + fd * (-0.05)         # premier jet : poignet 5 cm sous le point, paume (surface) ~ au plan
    wrist = pt - fd * 0.06 + nrm * 0.02
    for _ in range(2):
        place_rot(rig, side, wrist, rot_of(fd, nd, C), o)
        C, o = _calibrate(rig, side)
    R_end = rot_of(fd, nd, C)
    err = []
    for it in range(4):
        place_rot(rig, side, wrist, R_end, o)
        _upd()
        cc = contact_check(ns, (pt, nrm), side)
        d = cc["distance_mm"]
        err.append(d)
        if d is None or abs(d - gap_mm) < 0.6:
            break
        wrist = wrist - nrm * ((d - gap_mm) / 1000.0)
    place_rot(rig, side, wrist, R_end, o)
    _upd()
    end_ctrl = Matrix(rig.matrix_world @ rig.pose.bones[side_ctrl].matrix)
    # --- animation : lerp position, slerp rotation ; doigts de close_start -> close_end
    close_end = rig.pose.bones["hand_close_" + side].scale[1]
    q0, q1 = R_start.to_quaternion(), end_ctrl.to_3x3().to_quaternion()
    p_end = end_ctrl.translation.copy()
    _S._action(rig)
    frames = list(range(f0, f1 + 1, 2))
    for fr in frames:
        u = _S._smooth((fr - f0) / float(max(f1 - f0, 2)))
        M = q0.slerp(q1, u).to_matrix().to_4x4()
        M.translation = p_start.lerp(p_end, u)
        pose.set_bone_world(rig, side_ctrl, M)
        rig.pose.bones["hand_close_" + side].scale[1] = close_start + (close_end - close_start) * u
        _upd()
        anim_cup._key_xform(rig, side_ctrl, fr)
        _S.key(rig, "hand_close_" + side, "scale", fr, 1)
    # etat final garanti
    pose.set_bone_world(rig, side_ctrl, end_ctrl)
    rig.pose.bones["hand_close_" + side].scale[1] = close_end
    _upd()
    bpy.context.scene.frame_end = max(bpy.context.scene.frame_end, f1)
    cc = contact_check(ns, (pt, nrm), side)
    return dict(side=side, f0=f0, f1=f1, frames=frames, distance_mm=cc["distance_mm"], penetration_mm_est=cc["penetration_mm_est"],
                correction_trace_mm=err, wrist_end=tuple(wrist), finger_dir=tuple(fd), report=finger_report(ns, side))
