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
TOE_L = 0.16         # cheville -> bout d'orteil (pivot du déroulé)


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
            # le pivot (bout de l'orteil) reste fixe au sol : la cheville est reculée du déroulé
            a -= TOE_L * (math.cos(pitch) - 1) - 0.05 * math.sin(pitch)
        return a, z, pitch
    u = (t - DUTY) / (1 - DUTY)                    # transfert
    e = _smooth(u)
    off0 = -(TOE_L * (math.cos(TOE_OFF_PITCH) - 1) - 0.05 * math.sin(TOE_OFF_PITCH))   # continuité avec la fin d'appui
    a = -STRIDE + 2 * STRIDE * e + off0 * (1 - e)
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


STANCE_ABD = deg(1.0)    # écartement des cuisses (jambes jamais en ciseaux)
TOE_OUT = deg(8)         # légère rotation externe des pieds
LAT_K = 1.0              # gain/signe de la correction latérale (vérifié par mesure)
LAT_PASSES = 3
BOUNCE = 0.005           # amplitude du rebond (1 cm crête à crête)


def _key_pose(ctx, n, corr, corx=None):
    corx = corx or {}
    f0 = ctx.frames[0]
    for i in range(0, n + 1):
        f, p = f0 + i, 2 * math.pi * i / n
        hips_ry = deg(-6) * math.sin(p)            # hanche gauche avance quand sin>0
        hips_dz = HIPS_DROP + BOUNCE * math.cos(2 * p)
        key_loc(ctx, "hips", f, x=-0.012 * math.cos(p), y=hips_dz)
        key_rot(ctx, "hips", f, y=hips_ry)
        key_rot(ctx, "spine", f, x=deg(3), y=deg(7) * math.sin(p))
        key_rot(ctx, "chest", f, y=deg(7) * math.sin(p))
        for s, ph, sg in (("L", 0.0, 1), ("R", 0.5, -1)):
            t = ((i / n - 0.25 + ph) % 1.0)         # contact gauche à p = pi/2
            a, z, pitch = _foot_target(t)
            z += corr.get((s, i), 0.0)
            hy = sg * HIP_X * math.sin(hips_ry)
            tx, sx, tib = _leg_ik(hy, 0.95 + hips_dz, -a, z)
            key_rot(ctx, f"thigh.{s}", f, x=tx, z=-sg * STANCE_ABD + corx.get((s, i), 0.0))
            key_rot(ctx, f"shin.{s}", f, x=sx)
            key_rot(ctx, f"foot.{s}", f, x=pitch - tib, y=-sg * TOE_OUT)


def _sole_x(ctx, s):
    """abscisse monde (latérale) du centre de la semelle."""
    import bpy
    o = bpy.data.objects.get(f"Foot_Sole_{s}") or bpy.data.objects.get(f"Foot_{s}")
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    mw = e.matrix_world
    x = sum((mw @ v.co).x for v in me.vertices) / max(1, len(me.vertices))
    e.to_mesh_clear()
    return x


def _shoe_minz(ctx, s):
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()
    m = 9.0
    for nm in (f"Foot_{s}", f"Foot_Sole_{s}"):
        o = bpy.data.objects.get(nm)
        if o is None:
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        mw = e.matrix_world
        m = min(m, min((mw @ v.co).z for v in me.vertices))
        e.to_mesh_clear()
    return m


def animate(ctx):
    """Passe 1 : cinématique analytique. Passes 2-3 : mesure du min z des sommets chaussure/semelle (depsgraph)
    et correction de la hauteur de cheville cible -> appui à z=0, aucune interpénétration du sol."""
    f0, f1 = ctx.frames
    n = f1 - f0
    corr = {}
    corx = {}
    LAT_SIGN = {"L": LAT_K, "R": LAT_K}
    _key_pose(ctx, n, corr, corx)
    for it in range(LAT_PASSES):                   # passe latérale : le pied d'appui ne dérive pas en x
        sc = ctx.scene
        meas = {}
        for i in range(0, n + 1):
            sc.frame_set(f0 + i)
            for s in "LR":
                meas[(s, i)] = _sole_x(ctx, s)
        for s in "LR":
            tgt = sum(meas[(s, i)] for i in range(n)) / n
            for i in range(0, n + 1):
                corx[(s, i)] = corx.get((s, i), 0.0) + LAT_SIGN[s] * (meas[(s, i)] - tgt) / 0.9
        _key_pose(ctx, n, corr, corx)
    for _ in range(3):
        sc = ctx.scene
        for i in range(0, n + 1):
            sc.frame_set(f0 + i)
            for s in "LR":
                t = ((i / n - 0.25 + (0.0 if s == "L" else 0.5)) % 1.0)
                mz = _shoe_minz(ctx, s)
                if t < DUTY or mz < 0:             # appui : posé ; transfert : jamais sous le sol
                    corr[(s, i)] = corr.get((s, i), 0.0) - mz
        _key_pose(ctx, n, corr, corx)
    sc.frame_set(f0)
