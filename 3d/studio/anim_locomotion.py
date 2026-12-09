"""AGENTS ANIMATION 1 : locomotion (cycle de marche en place sur ctx.frames, 1 cycle bouclable).
Propriétaire unique. Possède les os : root, hips, spine, chest, thigh.*, shin.*, foot.*.
Ne touche PAS à shoulder/upperarm/forearm/hand/neck/head (anim_secondary.py). Contrat : animate(ctx).

Axes (vérifiés par script, os verticaux pointant vers le bas pour les jambes) :
  thigh/shin/foot rot x POSITIF = balance vers +Y (arrière du personnage) ; négatif = vers l'avant (-Y).
  hips rot y POSITIF = hanche gauche (+X) recule ; loc y = déplacement vertical ; loc z+ = avant ; loc x = latéral.
  spine/chest rot x POSITIF = buste penché vers l'avant ; rot y positif = épaule gauche recule.
IK analytique de jambe (plan sagittal, loi des cosinus), genou toujours plié vers l'avant."""
import math
from .common import key_rot, key_loc, deg

LT = 0.43            # longueur cuisse = tibia
HIP_X = 0.09
STRIDE = 0.18        # amplitude avant/arrière de la cheville (m)
DUTY = 0.58          # fraction du cycle en appui
HIPS_DROP = -0.04    # abaissement moyen du bassin (jambes jamais tendues)
ANKLE_H = 0.09
HEEL_STRIKE_PITCH = deg(-12)
TOE_OFF_PITCH = deg(25)


def _smooth(t):
    return t * t * (3 - 2 * t)


def _foot_target(t):
    """t = phase de ce pied dans [0,1), 0 = attaque du talon. Retourne (avance, hauteur cheville, pitch monde du pied)."""
    if t < DUTY:                                   # appui
        s = t / DUTY
        a = STRIDE * (1 - 2 * s)
        if s < 0.15:                               # talon -> pied à plat
            k = 1 - s / 0.15
            pitch = HEEL_STRIKE_PITCH * k
            z = ANKLE_H + 0.010 * k
        elif s < 0.55:
            pitch, z = 0.0, ANKLE_H
        else:                                      # déroulé : talon se lève, pivot sur l'orteil
            k = (s - 0.55) / 0.45
            pitch = TOE_OFF_PITCH * k * k
            z = 0.04 + 0.16 * math.sin(pitch) + 0.05 * math.cos(pitch)
        return a, z, pitch
    u = (t - DUTY) / (1 - DUTY)                    # transfert
    e = _smooth(u)
    a = -STRIDE + 2 * STRIDE * e
    z0 = 0.04 + 0.16 * math.sin(TOE_OFF_PITCH) + 0.05 * math.cos(TOE_OFF_PITCH)
    z1 = ANKLE_H + 0.010
    z = z0 + (z1 - z0) * e + 0.055 * math.sin(math.pi * u)
    pitch = TOE_OFF_PITCH + (HEEL_STRIKE_PITCH - TOE_OFF_PITCH) * _smooth(min(1.0, u * 1.3))
    return a, z, pitch


def _leg_ik(hy, hz, ay, az):
    """Hanche (hy,hz) et cheville (ay,az) dans le plan (Y arrière +, Z haut). Retourne (thigh_x, shin_x, angle_tibia_monde)."""
    dx, dz = ay - hy, hz - az
    d = min(math.hypot(dx, dz), 0.995 * 2 * LT)
    phi = math.atan2(dx, dz)                       # angle depuis la verticale basse vers +Y
    alpha = math.acos(d / (2 * LT))                # genou vers l'avant (-Y)
    return phi - alpha, 2 * alpha, phi + alpha


def animate(ctx):
    f0, f1 = ctx.frames
    n = f1 - f0
    for i in range(0, n + 1):
        f, p = f0 + i, 2 * math.pi * i / n
        hips_ry = deg(-6) * math.sin(p)            # hanche gauche avance quand sin>0
        hips_dz = HIPS_DROP + 0.010 * math.cos(2 * p)
        key_loc(ctx, "hips", f, x=-0.012 * math.cos(p), y=hips_dz)
        key_rot(ctx, "hips", f, y=hips_ry, z=deg(2.5) * math.cos(p) * 0)  # (pas d'inclinaison latérale)
        key_rot(ctx, "spine", f, x=deg(3), y=deg(7) * math.sin(p))
        key_rot(ctx, "chest", f, y=deg(7) * math.sin(p))
        for s, ph, sg in (("L", 0.0, 1), ("R", 0.5, -1)):
            t = ((i / n - 0.25 + ph) % 1.0)         # contact gauche à p = pi/2
            a, z, pitch = _foot_target(t)
            hy = sg * HIP_X * math.sin(hips_ry)
            tx, sx, tib = _leg_ik(hy, 0.95 + hips_dz, -a, z)
            key_rot(ctx, f"thigh.{s}", f, x=tx)
            key_rot(ctx, f"shin.{s}", f, x=sx)
            key_rot(ctx, f"foot.{s}", f, x=pitch - tib)
