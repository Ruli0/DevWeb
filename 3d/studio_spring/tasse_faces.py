"""tasse_faces (iter.12, agent P) : expressions du visage de PHIL (LUI) pour « La tasse », sans langue ni dents.

Leviers (rig CloudRig, positions LOCALES d'os de pose, jamais rotation_mode) :
  paupieres sup. `ACT-Eyelid_Upper.L/R` (Z local -0.012 = ferme, cf. phil_anim.BLINK_UP_DZ), paupieres inf. `ACT-Eyelid_Lower.L/R`,
  machoire `Jaw`, sourcils `MSTR-Eyebrow.L/R`, coins de bouche `ACT-MouthCorner.L/R`.
Le sens local de chaque levier est MESURE a l'execution (`calibrate`) : on bouge l'os de 1 cm local sur 3 axes et on garde l'axe dont le
deplacement MONDE va dans le sens voulu (bas pour la machoire, haut pour les sourcils/paupieres inf./coins). Aucune hypothese d'orientation.

API
  calibrate(rig) -> dict          (mesure unique ; mise en cache par rig)
  apply_face(rig, blink=0, squint=0, jaw=0, brow=0, brow_in=0, smile=0) -> None    valeurs 0..1 (brow -1..1) ; pose SANS cle
  key_face(rig, frame) -> None    insere les cles de tous les leviers
  reset_face(rig)
Regles : bouche = machoire <= 0.55 (pas de dents ni de langue visibles en clay) ; smile = coins seuls, jamais de machoire.
"""
from __future__ import annotations

import bpy
from mathutils import Vector

from studio_spring import tasse_times as TT

UP_CLOSE = -0.012          # Z local paupiere sup. fermee (phil_anim.BLINK_UP_DZ)
LOW_UP = 0.007             # paupiere inf. relevee (plissement) -- refine par calibrate (signe)
JAW_MAX = 0.020            # ouverture machoire maximale (local, ~2,5 cm monde apres echelle 1,25)
BROW_MAX = 0.010
CORNER_MAX = 0.008

LEVERS = ('ACT-Eyelid_Upper.L', 'ACT-Eyelid_Upper.R', 'ACT-Eyelid_Lower.L', 'ACT-Eyelid_Lower.R', 'Jaw',
          'MSTR-Eyebrow.L', 'MSTR-Eyebrow.R', 'ACT-MouthCorner.L', 'ACT-MouthCorner.R')
_CAL = {}


def _upd():
    bpy.context.view_layer.update()


def _axis_for(rig, bone, want_world):
    """Vecteur local unitaire (pose-bone location) dont le deplacement MONDE s'aligne le mieux sur `want_world`."""
    pb = rig.pose.bones[bone]
    old = pb.location.copy()
    pb.location = (0, 0, 0)
    _upd()
    p0 = (rig.matrix_world @ pb.matrix).translation.copy()
    best, bv = -9.0, Vector((0, 0, 0))
    for ax in range(3):
        for sg in (1.0, -1.0):
            v = Vector((0, 0, 0))
            v[ax] = sg * 0.01
            pb.location = v
            _upd()
            d = (rig.matrix_world @ pb.matrix).translation - p0
            sc = d.normalized().dot(Vector(want_world)) if d.length > 1e-7 else -9.0
            if sc > best:
                best, bv = sc, v.normalized()
    pb.location = old
    _upd()
    return bv, best


def calibrate(rig):
    key = rig.name
    if key in _CAL:
        return _CAL[key]
    reset_face(rig)
    up, dn = (0, 0, 1), (0, 0, -1)
    cal = {}
    for b in LEVERS:
        if b not in rig.pose.bones:
            continue
        if b == 'ACT-Eyelid_Upper.L' or b == 'ACT-Eyelid_Upper.R':
            want = dn                                   # fermer = vers le bas
        elif b == 'Jaw':
            want = dn
        else:
            want = up
        v, sc = _axis_for(rig, b, want)
        cal[b] = (v, round(sc, 2))
    _CAL[key] = cal
    return cal


def reset_face(rig):
    for b in LEVERS:
        if b in rig.pose.bones:
            rig.pose.bones[b].location = (0.0, 0.0, 0.0)
    _upd()


def apply_face(rig, blink=0.0, squint=0.0, jaw=0.0, brow=0.0, brow_in=0.0, smile=0.0):
    """blink : paupieres sup. fermees (0..1) ; squint : plissement (sup. a demi + inf. relevees) ; jaw : 0..1 (borne a 0.55 : pas de dents) ;
    brow : -1 (fronce/baisse) .. +1 (leve) ; smile : coins seuls (0..1). Pas de cle."""
    cal = calibrate(rig)
    pb = rig.pose.bones
    jaw = max(0.0, min(0.55, jaw))
    close = max(blink, 0.55 * squint)
    for s in 'LR':
        if 'ACT-Eyelid_Upper.' + s in pb:
            pb['ACT-Eyelid_Upper.' + s].location = (0.0, 0.0, UP_CLOSE * close)
        if 'ACT-Eyelid_Lower.' + s in cal:
            v = cal['ACT-Eyelid_Lower.' + s][0]
            pb['ACT-Eyelid_Lower.' + s].location = v * (LOW_UP * max(squint, 0.4 * blink))
        if 'MSTR-Eyebrow.' + s in cal:
            v = cal['MSTR-Eyebrow.' + s][0]
            pb['MSTR-Eyebrow.' + s].location = v * (BROW_MAX * brow)
        if 'ACT-MouthCorner.' + s in cal:
            v = cal['ACT-MouthCorner.' + s][0]
            pb['ACT-MouthCorner.' + s].location = v * (CORNER_MAX * smile)
    if 'Jaw' in cal:
        pb['Jaw'].location = cal['Jaw'][0] * (JAW_MAX * jaw)
    _upd()


def key_face(rig, frame):
    for b in LEVERS:
        if b in rig.pose.bones:
            rig.pose.bones[b].keyframe_insert('location', frame=frame, group=b)


# expressions nommees (valeurs pour apply_face)
EXPR = {
    'neutral':  dict(),
    'effort':   dict(squint=0.5, brow=-0.6, jaw=0.15),                 # couvercle coince : grimace fiere
    'proud':    dict(smile=0.8, brow=0.4),                              # fierte apres l'ouverture
    'pour':     dict(smile=0.4, brow=0.2),                              # verse en regardant ELLE
    'surprise': dict(brow=1.0, jaw=0.3),
    'itch':     dict(squint=0.7, brow=-0.4, jaw=0.1),                  # poudre au nez
    'pre_sneeze': dict(squint=0.5, brow=0.6, jaw=0.45),                # « a-a-a... » : tete en arriere
    'sneeze':   dict(blink=1.0, squint=1.0, brow=-0.8, jaw=0.5),       # yeux serres, bouche ouverte (pas de dents lisibles en clay)
    'sheepish': dict(smile=0.5, brow=0.5),                             # fin : sourire doux
}


def expression(rig, name, k=1.0, **over):
    """Applique l'expression `name` a l'intensite k (0..1) ; `over` ecrase des valeurs (apres mise a l'echelle)."""
    kw = {a: (v * k) for a, v in EXPR[name].items()}
    kw.update(over)
    apply_face(rig, **kw)


# budget visage de Phil (FINAL §6 Q4 : plans de face cumules <= 3 s) : images ou LUI est visible de face avec le visage lisible.
FACE_SHOTS = ("P7", "P9b")           # gros plan nez/atchoum, puis rire a deux (tete ~160 px)
FACE_BUDGET_S = 3.0


def face_budget():
    """{plan: secondes, 'total': s, 'ok': bool} d'apres TT.shot_bounds()."""
    sb = TT.shot_bounds()
    d = {k: sb[k][2] / float(TT.FPS) for k in FACE_SHOTS}
    d["total"] = sum(d.values())
    d["ok"] = d["total"] <= FACE_BUDGET_S
    return d
