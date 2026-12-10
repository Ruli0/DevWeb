"""Animation idle de Phil (it.11, agent 3C) : respiration, tete, bras qui essuie le comptoir, clignement.

build_idle(ns, f0, f1, period=24, head_scale=0.8, body_scale=1.25, ...) pose Phil (phil_pose.barista_idle) a chaque cle puis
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


def set_proportions(rig, head_scale=0.8, shoulder_lift=0.025, chest_w=1.06):
    """Tete plus petite (echelle pose de FK-Head autour du cou), epaules relevees, torse un peu plus large."""
    pb = rig.pose.bones
    pb['FK-Head'].scale = (head_scale,) * 3
    for s in 'LR':
        sh = pb['FK-Shoulder.' + s]
        sh.location = (0.0, 0.0, 0.0)
    PP._upd()


def counter_gaze(rig, ph):
    """Point monde sur le comptoir devant Phil (regard baisse sur le plateau), leger balayage lateral."""
    top, box = PP._defaults_layout()
    base = rig.matrix_world.translation
    return (box[0] + 0.15, base.y - 0.30 + 0.10 * math.sin(ph + 0.8), top + 0.03)   # bord client du comptoir, devant la tete


def eyes_follow_head(rig, down_deg=6.0, side_deg=0.0, dist=1.5):
    """Regard = axe avant de la tete (iris centre dans l'orbite) abaisse de down_deg : la tete porte le regard vers le comptoir,
    l'iris reste visible (un regard tres excentre cache l'iris derriere le contour de l'oeil)."""
    hb = rig.data.bones['FK-Head']
    cur = PP._wmat(rig, 'FK-Head')
    rest = rig.matrix_world @ hb.matrix_local
    fwd0, _ = PP._frame(rig)
    fwd = ((cur.to_3x3() @ rest.to_3x3().inverted()) @ fwd0).normalized()
    up = Vector((0, 0, 1))
    axis = up.cross(fwd).normalized()
    from mathutils import Matrix
    fwd = (Matrix.Rotation(math.radians(-down_deg), 3, axis) @ fwd)
    fwd = (Matrix.Rotation(math.radians(side_deg), 3, up) @ fwd).normalized()
    eye_c = (PP._wmat(rig, 'FK-Head').translation) + up * 0.0
    m = PP._wmat(rig, 'MSTR-TGT-Eyes')
    m.translation = Vector(rig.matrix_world @ (hb.head_local + hb.tail_local) * 0.5) + fwd * dist
    PP._set_world(rig, 'MSTR-TGT-Eyes', m)


def pose_at(ns, t, period=24, wipe_amp=0.06, breath=0.012, head_scale=0.8, blink_frames=(), shoulder_lift=0.02,
            head_deg=6.0, head_turn_deg=26.0, gaze=None, head_strength=0.9, eye_down_deg=6.0):
    """Pose Phil a l'instant t (frames, phase = t/period) sans keyframer.
    Idle : tete +-head_deg (lacet monde) + tangage +-3 deg ; bras +-wipe_amp m (6 cm) ; regard sur le comptoir ; bouche fermee."""
    rig = PP._rig(ns)
    ph = 2 * math.pi * t / period
    breath_v = math.sin(ph)                           # 1 cycle de respiration par periode
    PP.barista_idle(rig, lean_deg=5.0 + 1.5 * breath_v, look=(gaze or counter_gaze(rig, ph)), head_strength=head_strength)
    # tete : tournee de head_turn_deg vers la camera (3/4, pupilles visibles) + balancement +-6 deg autour de l'axe vertical + hochement +-3 deg (pivot = base de la tete)
    hb = rig.data.bones['FK-Head']
    piv = Vector(rig.matrix_world @ hb.head_local)
    PP._rotate_about(rig, 'FK-Head', piv, Vector((0, 0, 1)), math.radians(head_turn_deg + head_deg * math.sin(ph + 0.4)))
    fwd, left = PP._frame(rig)
    PP._rotate_about(rig, 'FK-Head', piv, left, math.radians(0.5 * head_deg) * math.sin(2 * ph + 1.0))
    # chest monte/descend (respiration) + epaules relevees
    _shift_world(rig, 'MSTR-Spine_Chest', (0, 0, breath * breath_v + shoulder_lift))
    # bras : va-et-vient +-wipe_amp (6 cm) sur Y et leger X ; le gauche est dephase et plus petit
    for s, a, p0 in (('R', 1.0, 0.0), ('L', 0.8, 1.9)):
        wyk, wxk = wipe_amp * a * math.sin(ph + p0), 0.015 * a * math.sin(2 * ph + p0)
        d = (wxk, wyk, 0.0)
        _shift_world(rig, 'IK-MSTR-Wrist.' + s, d)
        _shift_world(rig, 'IK-POLE-Arm.' + s, (d[0] * 0.5, d[1] * 0.5, 0.0))
    rig.pose.bones['FK-Head'].scale = (head_scale,) * 3
    PP._upd()
    eyes_follow_head(rig, down_deg=eye_down_deg, side_deg=4.0 * math.sin(ph + 2.0))
    # bouche fermee : machoire et leviers de levres a zero
    for n in ('Jaw', 'MSTR-Mouth', 'MSTR-Mouth_Lower'):
        if n in rig.pose.bones:
            rig.pose.bones[n].location = (0.0, 0.0, 0.0)
    # clignement : paupieres sup. vers le bas (local Z), ferme a l'image du clignement
    cl = 0.0
    for bf in blink_frames:
        dt = abs(t - bf)
        if dt <= 1.0:
            cl = max(cl, 1.0 - dt * 0.5)
    for s in 'LR':
        rig.pose.bones['ACT-Eyelid_Upper.' + s].location = (0.0, 0.0, BLINK_UP_DZ * cl)
    PP._upd()


def build_idle(ns, f0, f1, period=24, key_step=2, blink_frames=(15,), body_scale=1.25, **kw):
    """Cles toutes les `key_step` frames sur [f0, f1] ; retourne un dict de rapport."""
    import bpy
    rig = PP._rig(ns)
    rig.scale = (body_scale,) * 3                    # corps x1,25 : la tete (deja reduite) pese moins
    from studio_spring import import_phil
    hair_n = import_phil.attach_hair_to_head(ns)     # cheveux suivent l'os de tete (sinon ils flottent derriere)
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
    return dict(hair_attached=hair_n, frames=frames, period=period, blink=list(blink_frames), action=act.name if act else None)
