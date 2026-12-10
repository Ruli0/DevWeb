"""Animation idle de Phil (it.11, agent 3C) : respiration, tete, bras qui essuie le comptoir, clignement.

build_idle(ns, f0, f1, period=24, head_scale=0.72, ...) pose Phil (phil_pose.barista_idle) a chaque cle puis
keyframe les controles. Aucune rotation_mode ecrite ; positions MONDE via phil_pose. Phil seul (Mila masquee en S0).
Cycle de `period` frames (24 = 1 s) bouclable : cle d'arrivee == cle de depart.
"""
from __future__ import annotations

import math

from mathutils import Vector

from studio_spring import phil_pose as PP

CTRL = ('MSTR-Spine_Chest', 'MSTR-Spine_Hips', 'FK-Spine', 'FK-Head', 'FK-Shoulder.L', 'FK-Shoulder.R', 'MSTR-TGT-Eyes',
        'IK-MSTR-Wrist.L', 'IK-MSTR-Wrist.R', 'IK-POLE-Arm.L', 'IK-POLE-Arm.R',
        'ACT-Eyelid_Upper.L', 'ACT-Eyelid_Upper.R', 'ACT-Eyelid_Lower.L', 'ACT-Eyelid_Lower.R', 'Jaw')
BLINK_UP_DZ = -0.012          # decalage local Z des paupieres sup. (fermeture), calibre par essai


def _key(rig, name, frame):
    pb = rig.pose.bones[name]
    pb.keyframe_insert('location', frame=frame, group=name)
    if pb.rotation_mode == 'QUATERNION':
        pb.keyframe_insert('rotation_quaternion', frame=frame, group=name)
    elif pb.rotation_mode != 'AXIS_ANGLE':
        pb.keyframe_insert('rotation_euler', frame=frame, group=name)
    pb.keyframe_insert('scale', frame=frame, group=name)


def _shift_world(rig, name, delta):
    m = PP._wmat(rig, name)
    m.translation = m.translation + Vector(delta)
    PP._set_world(rig, name, m)


def set_proportions(rig, head_scale=0.72, shoulder_lift=0.025, chest_w=1.06):
    """Tete plus petite (echelle pose de FK-Head autour du cou), epaules relevees, torse un peu plus large."""
    pb = rig.pose.bones
    pb['FK-Head'].scale = (head_scale,) * 3
    for s in 'LR':
        sh = pb['FK-Shoulder.' + s]
        sh.location = (0.0, 0.0, 0.0)
    PP._upd()


def pose_at(ns, t, period=24, wipe_amp=0.13, breath=0.012, head_scale=0.72, blink_frames=(), shoulder_lift=0.02):
    """Pose Phil a l'instant t (frames, phase = t/period) sans keyframer."""
    rig = PP._rig(ns)
    ph = 2 * math.pi * t / period
    breath_v = math.sin(ph)                           # 1 cycle de respiration par periode
    look = (0.0, 0.0 + 0.55 * math.sin(ph + 0.8), 1.15 + 0.12 * math.sin(ph + 2.0))
    PP.barista_idle(rig, lean_deg=10.0 + 2.5 * breath_v, look=look)
    fwd, left = PP._frame(rig)
    # chest monte/descend (respiration) + epaules relevees
    _shift_world(rig, 'MSTR-Spine_Chest', (0, 0, breath * breath_v + shoulder_lift))
    # bras droit (cote Mila-exterieur) : essuie le comptoir, va-et-vient sur Y et leger X ; bras gauche : micro-mouvement
    wy = wipe_amp * math.sin(ph)
    wx = 0.025 * math.sin(2 * ph)
    for s, k, a, p0 in (('R', 1.0, 1.0, 0.0), ('L', 1.0, 0.55, 1.9)):
        wyk, wxk = wipe_amp * a * math.sin(ph + p0), 0.025 * a * math.sin(2 * ph + p0)
        d = (wxk, wyk, 0.0)
        _shift_world(rig, 'IK-MSTR-Wrist.' + s, d)
        _shift_world(rig, 'IK-POLE-Arm.' + s, (d[0] * 0.5, d[1] * 0.5, 0.0))
    rig.pose.bones['FK-Head'].scale = (head_scale,) * 3
    # clignement : paupieres sup. vers le bas (local Z), ferme a l'image du clignement
    cl = 0.0
    for bf in blink_frames:
        dt = abs(t - bf)
        if dt <= 1.0:
            cl = max(cl, 1.0 - dt * 0.5)
    for s in 'LR':
        rig.pose.bones['ACT-Eyelid_Upper.' + s].location = (0.0, 0.0, BLINK_UP_DZ * cl)
    PP._upd()


def build_idle(ns, f0, f1, period=24, key_step=2, blink_frames=(15,), body_scale=1.12, **kw):
    """Cles toutes les `key_step` frames sur [f0, f1] ; retourne un dict de rapport."""
    import bpy
    rig = PP._rig(ns)
    rig.scale = (body_scale,) * 3                    # corps +12 % : la tete (deja reduite) pese moins
    if rig.animation_data is None:
        rig.animation_data_create()
    rig.animation_data.action = None
    frames = list(range(f0, f1 + 1, key_step))
    if frames[-1] != f1:
        frames.append(f1)
    for f in frames:
        pose_at(ns, f - f0, period=period, blink_frames=[b for b in blink_frames], **kw)
        for n in CTRL:
            if n in rig.pose.bones:
                _key(rig, n, f)
    act = rig.animation_data.action
    for fc in act.fcurves if hasattr(act, 'fcurves') else []:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
    bpy.context.scene.frame_set(f0)
    return dict(frames=frames, period=period, blink=list(blink_frames), action=act.name if act else None)
