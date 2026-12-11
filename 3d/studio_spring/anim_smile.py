"""anim_smile : micro-sourire ferme de Mila (it.8, B3). Keyframes sur frames PAIRES (24 fps, on twos).

Melange de la pose `Spring.facials_spread` « Smile 1 » (la plus discrete ; bouche fermee, pas de dents) restreinte aux controles
mouth_corner_*, cheek_ctrl_*, nose_ctrl et au bas des paupieres (`eyelid_low_ctrl_L/R`, leger plissement). Les controles de levres
(lip_up_ctrl, lip_low_ctrl, mouth_ctrl) restent a anim_speak ; `look` reste a anim_gaze (jamais touche ici).

API
  build_smile(ns, f0, f1, peak, intensity=0.35, fall=12) -> dict
      f0 : debut (neutre) ; peak : frame du sommet ; f1 : fin de l'action (neutre garanti a min(f1, peak+fall)).
      poids effectif = intensity * GAIN (GAIN calibre par mesure : 0.35 -> >= 6 mm, 0.6 -> >= 8 mm de montee des coins).
  smile_metrics(ns, intensity) -> dict(corner_up_mm_L/R)   # mesure analytique, sans rendu
"""
from __future__ import annotations

import bpy

from studio_spring import anim_speak as _S
from studio_spring import face_speak

POSE = "Smile 1"
PREFIXES = ("mouth_corner_", "cheek_ctrl_L", "cheek_ctrl_R", "nose_ctrl", "eyelid_low_ctrl_L", "eyelid_low_ctrl_R")
POSE2 = "Smile 2"       # it.9 : couche 2 = bouche entrouverte (levres), plissement des paupieres basses / joues / nez
PREFIXES2_EYES = ("eyelid_low_ctrl_1", "eyelid_low_ctrl_2", "eyelid_low_ctrl_3", "nose_frown", "nostril")
PREFIXES2_LIPS = ("lip_", "mouth_up_ctrl", "mouth_str_ctrl")
L2_EYES = 0.45       # poids de la couche 2 (paupieres/nez) relatif au poids de la couche 1
L2_LIPS = 0.12       # poids des levres (entrouvertes, dents peu visibles)
INTENSITY_SCALE = 1.0    # appel historique intensity=0.35 -> intensite effective ~0.5 (sourire credible, pas pince)
GAIN = 2.3           # calibre par smile_metrics : 0.35 -> >= 6 mm (L et R), 0.6 -> >= 10 mm (Smile 1 pleine = 8.2 mm)


def _rig(ns):
    return getattr(ns, "rig", ns)


def _channels(rig):
    return _S._diff_channels(rig, POSE, PREFIXES)


def _apply(rig, w):
    _S._blend_pose_bones(rig, POSE, w * GAIN, PREFIXES)
    bpy.context.view_layer.update()


def _corner_z(rig, side):
    return (rig.matrix_world @ rig.pose.bones["mouth_corner_" + side].matrix).translation.z


def smile_metrics(ns, intensity=0.35):
    """Montee des coins (mm, monde, controle mouth_corner_L/R) a l'intensite donnee, par rapport au neutre."""
    rig = _rig(ns)
    face_speak.rest(rig)
    bpy.context.view_layer.update()
    z0 = {s: _corner_z(rig, s) for s in "LR"}
    _apply(rig, intensity)
    out = {"corner_up_mm_" + s: round((_corner_z(rig, s) - z0[s]) * 1000, 2) for s in "LR"}
    _apply(rig, 0.0)
    return out


def _speech_keyed(rig):
    """Vrai si anim_speak a deja cle les levres (plan parle : la couche levres du sourire est coupee)."""
    ad = rig.animation_data
    if not ad or not ad.action:
        return False
    for layer in ad.action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    if 'pose.bones["lip_low_ctrl"]' in fc.data_path and len(fc.keyframe_points) > 4:
                        return True
    return False


def build_smile(ns, f0, f1, peak, intensity=0.35, fall=12, lips=None):
    rig = _rig(ns)
    intensity = intensity * INTENSITY_SCALE
    f0, f1, peak = (int(x) + (int(x) & 1) for x in (f0, f1, peak))
    assert f0 < peak <= f1, (f0, peak, f1)
    _S._action(rig)
    face_speak._load()
    chans = _channels(rig)
    if lips is None:
        lips = not _speech_keyed(rig)
    pre2 = PREFIXES2_EYES + (PREFIXES2_LIPS if lips else ())
    chans2 = _S._diff_channels(rig, POSE2, pre2)
    allc = sorted(set(chans) | set(chans2))
    end = min(f1, peak + (fall + (fall & 1)))
    sched = {}
    for f in range(f0, peak + 1, 2):
        u = (f - f0) / float(peak - f0)
        sched[f] = _S._smooth(u)
    for f in range(peak, end + 1, 2):
        u = (f - peak) / float(max(end - peak, 2))
        sched[f] = 1.0 - _S._smooth(u)
    if f1 > end:
        sched[f1] = 0.0
    for f, a in sorted(sched.items()):
        _S._blend_pose_bones(rig, POSE, a * intensity * GAIN, PREFIXES)
        _S._blend_pose_bones(rig, POSE2, a * intensity * GAIN * L2_EYES, PREFIXES2_EYES)
        if lips:
            _S._blend_pose_bones(rig, POSE2, a * intensity * GAIN * L2_LIPS, PREFIXES2_LIPS)
        for b, prop in allc:
            _S.key(rig, b, prop, f)
    _S._blend_pose_bones(rig, POSE, 0.0, PREFIXES)
    _S._blend_pose_bones(rig, POSE2, 0.0, pre2)
    bpy.context.view_layer.update()
    bpy.context.scene.frame_end = max(bpy.context.scene.frame_end, f1)
    return {"f0": f0, "f1": f1, "peak": peak, "end_neutral": end, "intensity": intensity, "lips": lips, "channels": len(allc),
            "frames": sorted(sched), "weights": {f: round(a * intensity * GAIN, 3) for f, a in sched.items()}}
