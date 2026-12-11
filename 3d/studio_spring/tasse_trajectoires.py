"""tasse_trajectoires : animation des objets du film « La tasse » (clay) + etat par image `out/tasse_state.json`.

Agent T, iter.12. Sans physique Blender : trajectoires analytiques, une cle par image (LINEAR) -> positions exactes a l'image.
Timeline (24 img/s, 456 images = 19,0 s) : voir EVENTS ci-dessous (alignee sur FINAL §1/§3).
Child-Of : CUP, POT, LID, SPONGE portent une contrainte `HAND` (influence 0) ; `grab()` la branche sur un os/empty de main
avec rampe de 6 images (poids 0 -> 1 a la prise, 1 -> 0 a la pose) sans saut (matrice inverse calculee a la prise).

Usage : .venv/bin/python studio_spring/tasse_trajectoires.py [--state out/tasse_state.json]
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402,I001
from mathutils import Euler, Vector  # noqa: E402

from studio_spring import tasse_set as S  # noqa: E402

FPS = S.FPS
G = 9.81
TZ = S.TABLE_Z
D = Vector((S.ZONE_D[0], S.ZONE_D[1], 0.0))
C = Vector((S.ZONE_C[0], S.ZONE_C[1], 0.0))

# ----------------------------------------------------------------------------------------------- evenements (secondes)
EV = dict(
    cup_lift=(2.4, 2.9), cup_move=(2.9, 3.5), cup_set=(3.5, 3.9),            # F1 : D -> C
    wipe_D=(3.2, 4.4), crumb_off=3.8,                                        # eponge essuie D, miette + auréole effacees
    lid_pop=5.2, lid_land=5.7,                                               # P3 : le couvercle saute
    pour_tilt=(6.6, 7.0), pour=(7.0, 8.0), pour_back=(8.0, 8.5),             # P5 : H1, tas en D
    swipe_go=(8.8, 9.6), swipe=(9.6, 10.15), swipe_back=(10.5, 11.5),        # P6 : F2, grand coup d'eponge
    pile_off=(9.6, 9.9), paste_on=10.2,
    sneeze=12.7, flight=0.5,                                                 # P8 : H2, pot lance
    rock=(13.2, 14.2), tip=(14.2, 14.8),                                     # hasard : equilibre sur le bord puis se vide
    retrieve=(15.3, 16.4),
    cup_end_lift=(17.0, 17.4), cup_end_move=(17.7, 18.5), cup_end_set=(18.5, 19.0),
)

HELD = Vector((0.22, -0.18, 0.95))                 # base du pot tenu par LUI (amorce / attente)
POT_TOP_OFF = S.POT_H
POUR_MOUTH = Vector((0.04, -0.05, 0.88))           # bouche du pot au-dessus de D pendant le versement
POUR_TILT = math.radians(-105.0)
ROCK_PIVOT = Vector((C.x + 0.045, C.y, TZ + S.CUP_H + 0.03))   # bord de la tasse (cote LUI) + rayon du pot
ROCK_OFF = 0.06                                    # point d'appui le long de l'axe du pot
ROCK_TILT = math.radians(-100.0)
TIP_TILT = math.radians(-125.0)
LID_LAND = Vector((0.30, -0.12, TZ))
LUI_CHEST = Vector((0.30, -0.385, 0.98))           # impact de l'eponge (a recaler sur le rig de Phil)


def sm(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def seg(t, a, b):
    return sm((t - a) / (b - a)) if b > a else float(t >= a)


def lerp(a, b, u):
    return a + (b - a) * u


def ax(theta):
    return Vector((math.sin(theta), 0.0, math.cos(theta)))


def f_of(t):
    return int(round(t * FPS))


# ----------------------------------------------------------------------------------------------- trajectoires (t en s)
def cup_pos(t):
    """Tasse : D -> C (F1), puis C -> D a la fin (boucle). z = base."""
    e = EV
    p = Vector(D) if t < e["cup_move"][0] else Vector(C)
    z = 0.0
    if t < e["cup_lift"][1]:
        z = 0.05 * seg(t, *e["cup_lift"])
    elif t < e["cup_move"][1]:
        u = seg(t, *e["cup_move"])
        p = D.lerp(C, u)
        z = 0.05 + 0.02 * math.sin(math.pi * u)
    elif t < e["cup_set"][1]:
        p, z = Vector(C), 0.05 * (1 - seg(t, *e["cup_set"]))
    if t >= e["cup_end_lift"][0]:
        if t < e["cup_end_move"][0]:
            p, z = Vector(C), 0.05 * seg(t, *e["cup_end_lift"])
        elif t < e["cup_end_move"][1]:
            u = seg(t, *e["cup_end_move"])
            p, z = C.lerp(D, u), 0.05 + 0.02 * math.sin(math.pi * u)
        else:
            p, z = Vector(D), 0.05 * (1 - seg(t, *e["cup_end_set"]))
    return Vector((p.x, p.y, TZ + z)), Euler((0, 0, 0))


def _pot_pivot(theta, pivot=ROCK_PIVOT):
    return pivot - ROCK_OFF * ax(theta)


ROCK_ORIGIN0 = _pot_pivot(ROCK_TILT)
POUR_ORIGIN = POUR_MOUTH - POT_TOP_OFF * ax(POUR_TILT)


def _rock_theta(s):
    return ROCK_TILT + math.radians(10.0) * math.exp(-s / 0.25) * math.sin(2 * math.pi * 2.0 * s)


def _flight_v0(p0, p1, T):
    return (p1 - p0 - Vector((0, 0, -0.5 * G * T * T))) / T


def pot_pose(t):
    """(origine du pot = centre de sa base, angle autour de Y). Origine du pot a sa base ; axe = ax(theta)."""
    e = EV
    if t < e["lid_pop"]:                                    # couvercle coince : LUI force, secousses croissantes
        a = 0.004 + 0.009 * seg(t, 3.0, 5.1)
        w = 2 * math.pi * 2.5 * t
        return HELD + Vector((a * math.cos(w), 0, a * math.sin(w))), 0.04 * a / 0.004 * math.sin(w) * 0.5
    if t < 5.6:                                             # rebond apres le saut du couvercle
        s = (t - e["lid_pop"]) / 0.4
        return HELD + Vector((0, 0, 0.03 * math.sin(math.pi * s))), 0.0
    if t < e["pour_tilt"][0]:
        return Vector(HELD), 0.0
    if t < e["pour"][0]:
        u = seg(t, *e["pour_tilt"])
        return HELD.lerp(POUR_ORIGIN, u), lerp(0.0, POUR_TILT, u)
    if t < e["pour"][1]:
        u = seg(t, *e["pour"])
        th = lerp(POUR_TILT, POUR_TILT - math.radians(8), u)
        return POUR_ORIGIN + Vector((0.004 * u, 0, 0)), th
    if t < e["pour_back"][1]:
        u = seg(t, *e["pour_back"])
        o1, th1 = POUR_ORIGIN + Vector((0.004, 0, 0)), POUR_TILT - math.radians(8)
        return o1.lerp(HELD, u), lerp(th1, 0.0, u)
    t_rel = e["sneeze"]
    if t < t_rel - 0.15:                                    # tenu ; tremble en fin d'attente (poudre au nez)
        a = 0.005 * seg(t, 12.0, 12.5)
        return HELD + Vector((a * math.sin(40 * t), 0, a * math.cos(37 * t))), 0.0
    if t < t_rel:                                           # l'eternuement arme le bras : leve + recule a droite
        u = seg(t, t_rel - 0.15, t_rel)
        return HELD + Vector((0.03 * u, 0, 0.02 * u)), lerp(0.0, math.radians(15), u)
    T = S.TOTAL_S and EV["flight"]
    if t < t_rel + T:                                       # vol balistique (24 img/s natifs)
        s = t - t_rel
        p0 = HELD + Vector((0.03, 0, 0.02))
        v0 = _flight_v0(p0, ROCK_ORIGIN0, T)
        return p0 + v0 * s + Vector((0, 0, -0.5 * G * s * s)), lerp(math.radians(15), ROCK_TILT, s / T)
    if t < e["rock"][1]:                                    # equilibre sur le bord : balancements amortis
        th = _rock_theta(t - e["rock"][0])
        return _pot_pivot(th), th
    if t < e["tip"][1]:                                     # bascule : le pot se vide dans la tasse
        u = seg(t, *e["tip"])
        th0 = _rock_theta(e["rock"][1] - e["rock"][0])
        th = lerp(th0, TIP_TILT, u)
        return _pot_pivot(th), th
    if t < e["retrieve"][0]:
        return _pot_pivot(TIP_TILT), TIP_TILT
    if t < e["retrieve"][1]:                                # LUI reprend le pot
        u = seg(t, *e["retrieve"])
        o0 = _pot_pivot(TIP_TILT)
        p = o0.lerp(HELD, u) + Vector((0, 0, 0.06 * math.sin(math.pi * u)))
        return p, lerp(TIP_TILT, 0.0, u)
    return Vector(HELD), 0.0


def lid_pose(t):
    e = EV
    if t < e["lid_pop"]:
        o, th = pot_pose(t)
        return o + POT_TOP_OFF * ax(th), Euler((0, th, 0))
    if t < e["lid_land"]:                                   # vol + saut mortel arriere
        T = e["lid_land"] - e["lid_pop"]
        s = t - e["lid_pop"]
        o, th = pot_pose(e["lid_pop"])
        p0 = o + POT_TOP_OFF * ax(th)
        v0 = _flight_v0(p0, LID_LAND, T)
        return p0 + v0 * s + Vector((0, 0, -0.5 * G * s * s)), Euler((2 * math.pi * s / T, 0, 3.0 * s))
    s = t - e["lid_land"]
    hop = 0.012 * abs(math.sin(math.pi * s / 0.18)) * math.exp(-s / 0.12) if s < 0.5 else 0.0
    return Vector((LID_LAND.x, LID_LAND.y, TZ + hop)), Euler((0, 0, 3.0 * (e["lid_land"] - e["lid_pop"]) + 0.0))


def sponge_pose(t):
    e = EV
    rest = Vector((S.SPONGE_REST[0], S.SPONGE_REST[1], TZ + S.SPONGE_SIZE[2] / 2))
    way = Vector((-0.20, -0.20, TZ + 0.035))                # detour nord : evite la tasse en C
    onD = Vector((D.x, D.y - 0.03, TZ + S.SPONGE_SIZE[2] / 2 + 0.002))
    yaw = 0.0
    if t < 2.0:                                             # ELLE essuie loin (hook)
        p = rest + Vector((0.03 * math.sin(2 * math.pi * 1.3 * t), 0.008 * math.sin(2 * math.pi * 2.6 * t), 0.008))
        return p, Euler((0, 0, 0.25 * math.sin(2 * math.pi * 1.3 * t)))
    if t < e["wipe_D"][0]:
        return Vector(rest), Euler((0, 0, 0))
    if t < e["wipe_D"][1]:                                  # P2 : essuie D apres le deplacement de la tasse
        a, b = e["wipe_D"]
        m = (t - a) / (b - a)
        if m < 0.30:
            u = sm(m / 0.30)
            p = rest.lerp(way, min(1, u * 2)) if u < 0.5 else way.lerp(onD, (u - 0.5) * 2)
        elif m < 0.75:
            w = (m - 0.30) / 0.45
            p = onD + Vector((0.035 * math.sin(2 * math.pi * 2.5 * w), 0, 0))
        else:
            u = sm((m - 0.75) / 0.25)
            p = onD.lerp(way, min(1, u * 2)) if u < 0.5 else way.lerp(rest, (u - 0.5) * 2)
        return p, Euler((0, 0, 0))
    if t < e["swipe_go"][0]:
        return Vector(rest), Euler((0, 0, 0))
    if t < e["swipe_go"][1]:                                # ELLE prend l'eponge, va vers le tas
        u = seg(t, *e["swipe_go"])
        p = rest.lerp(way, min(1, u * 2)) if u < 0.5 else way.lerp(Vector((-0.06, D.y - 0.02, TZ + 0.09)), (u - 0.5) * 2)
        return p, Euler((0, 0, 0))
    if t < e["swipe"][0] + 0.0:
        return Vector((-0.06, D.y - 0.02, TZ + 0.09)), Euler((0, 0, 0))
    if t < e["swipe"][1]:                                   # grand coup : D -> poitrine de LUI (arc)
        u = seg(t, *e["swipe"])
        a = Vector((-0.06, D.y - 0.02, TZ + 0.09))
        b = Vector(LUI_CHEST)
        p = a.lerp(b, u) + Vector((0, 0, 0.06 * math.sin(math.pi * u)))
        return p, Euler((0, 0.5 * u, -0.4 * u))
    if t < e["swipe_back"][0]:
        return Vector(LUI_CHEST), Euler((0, 0.5, -0.4))
    if t < e["swipe_back"][1]:
        u = seg(t, *e["swipe_back"])
        p = LUI_CHEST.lerp(Vector((-0.20, -0.20, TZ + 0.08)), min(1, u * 1.4)) if u < 0.7 else \
            Vector((-0.20, -0.20, TZ + 0.08)).lerp(rest, (u - 0.7) / 0.3)
        return p, Euler((0, 0.5 * (1 - u), -0.4 * (1 - u) + yaw))
    return Vector(rest), Euler((0, 0, 0))


# ----------------------------------------------------------------------------------------------- visibilites (echelles 0..1)
def _puff_scale(t, t0, t1, peak):
    if t < t0 or t > t1:
        return 0.0
    u = (t - t0) / (t1 - t0)
    return peak * sm(u / 0.35) * (1 - sm((u - 0.6) / 0.4))


PUFFS = {   # nom : (t0, t1, pic, depart, arrivee)
    "PUFF_POP": (5.2, 5.9, 1.0, Vector((0.22, -0.18, 1.06)), Vector((0.22, -0.22, 1.20))),
    "PUFF_WIPE": (10.15, 11.0, 1.7, Vector((0.30, -0.40, 1.00)), Vector((0.32, -0.43, 1.30))),
    "PUFF_NOSE": (11.1, 11.9, 0.6, Vector((0.33, -0.42, 1.34)), Vector((0.33, -0.44, 1.40))),
    "PUFF_SNEEZE": (12.7, 14.3, 2.3, Vector((0.30, -0.42, 1.38)), Vector((-0.22, -0.40, 1.28))),
    "PUFF_CUP": (14.3, 15.1, 1.4, Vector((C.x, C.y, TZ + 0.12)), Vector((C.x, C.y, TZ + 0.24))),
}


def pile_scale(t, landed_frac):
    if t < EV["pile_off"][0]:
        return landed_frac
    return landed_frac * (1 - seg(t, *EV["pile_off"]))


# ----------------------------------------------------------------------------------------------- billes
def _land_time(p0, v0, zr):
    """Temps de chute jusqu'a z = zr (>=0) pour z(t) = p0z + v0z t - g t^2/2."""
    a, b, c = -0.5 * G, v0.z, p0.z - zr
    disc = b * b - 4 * a * c
    return (-b - math.sqrt(max(disc, 0))) / (2 * a)


class Bead:
    def __init__(self, obj, t0, p0, v0, zr, hide_after=0.35, keep=False):
        self.obj, self.t0, self.p0, self.v0, self.zr = obj, t0, p0, v0, zr
        self.T = _land_time(p0, v0, zr)
        self.t_land = t0 + self.T
        self.t_hide = None if keep else self.t_land + hide_after

    def pos(self, t):
        s = min(max(t - self.t0, 0.0), self.T)
        return self.p0 + self.v0 * s + Vector((0, 0, -0.5 * G * s * s))

    def scale(self, t):
        if t < self.t0:
            return 0.0
        if self.t_hide is not None and t >= self.t_hide:
            return 0.0
        return 1.0


def make_beads(O):
    rnd = random.Random(12)
    beads = []
    # pour 1 : bouche du pot au-dessus de D, 70 billes entre 7.0 et 8.0 s
    idx = 0
    n1 = 70
    for k in range(n1):
        ts = 7.0 + 1.0 * k / n1
        o, th = pot_pose(ts)
        mouth = o + POT_TOP_OFF * ax(th)
        p0 = mouth + Vector((rnd.uniform(-0.006, 0.006), rnd.uniform(-0.008, 0.008), -0.01))
        v0 = Vector((rnd.gauss(-0.10, 0.04), rnd.gauss(0, 0.03), -0.1))
        b = Bead(O["BEAD_%03d" % idx], ts, p0, v0, TZ + S.BEAD_R)
        # ramener l'atterrissage dans le rayon du tas (3 cm) pour la lisibilite
        lx, ly = b.pos(b.t_land).x - D.x, b.pos(b.t_land).y - D.y
        r = math.hypot(lx, ly)
        if r > 0.03:
            sc_ = 0.03 / r
            v0 = Vector((v0.x - lx * (1 - sc_) / b.T, v0.y - ly * (1 - sc_) / b.T, v0.z))
            b = Bead(O["BEAD_%03d" % idx], ts, p0, v0, TZ + S.BEAD_R)
        beads.append(b)
        idx += 1
    pile_beads = list(beads)
    # pour 2 : 40 billes dans la tasse (C), 14.3 -> 14.8 s
    n2 = 40
    for k in range(n2):
        ts = 14.25 + 0.55 * k / n2
        o, th = pot_pose(ts)
        mouth = o + POT_TOP_OFF * ax(th)
        p0 = mouth + Vector((0, rnd.uniform(-0.008, 0.008), -0.012))
        v0 = Vector((rnd.gauss(-0.06, 0.03), rnd.gauss(0, 0.02), -0.1))
        b = Bead(O["BEAD_%03d" % idx], ts, p0, v0, TZ + 0.008 + S.BEAD_R)
        lx, ly = b.pos(b.t_land).x - C.x, b.pos(b.t_land).y - C.y
        r = math.hypot(lx, ly)
        if r > 0.03:
            sc_ = 0.03 / r
            v0 = Vector((v0.x - lx * (1 - sc_) / b.T, v0.y - ly * (1 - sc_) / b.T, v0.z))
            b = Bead(O["BEAD_%03d" % idx], ts, p0, v0, TZ + 0.008 + S.BEAD_R)
        beads.append(b)
        idx += 1
    cup_beads = beads[n1:]
    # poudre des cheveux d'ELLE (fin) : 3 grains tombent sur la table en C pendant que la tasse est soulevee (17.2 -> 17.6)
    hair = []
    for k in range(3):
        ts = 17.15 + 0.12 * k
        p0 = Vector((S.ELLE_FEET[0] + 0.03 + 0.01 * k, S.ELLE_FEET[1] + 0.05, S.ELLE_HEAD_Z + 0.08))
        tgt = Vector((C.x + (k - 1) * 0.012, C.y + 0.01 * (k - 1), TZ + S.BEAD_R))
        T = 0.62
        v0 = Vector(((tgt.x - p0.x) / T, (tgt.y - p0.y) / T, (tgt.z - p0.z + 0.5 * G * T * T) / T))
        b = Bead(O["BEADH_%d" % k], ts, p0, v0, TZ + S.BEAD_R, keep=True)
        hair.append(b)
    return pile_beads, cup_beads, hair


# ----------------------------------------------------------------------------------------------- Child-Of (mains)
def add_hand_constraint(obj):
    c = obj.constraints.new("CHILD_OF")
    c.name = "HAND"
    c.influence = 0.0
    return c


def grab(obj, target, subtarget, f_on, f_off, ramp=6):
    """Parente `obj` a la main (empty ou os) entre f_on et f_off : influence 0 -> 1 sur `ramp` images, 1 -> 0 a la pose.
    Matrice inverse calculee a la prise (pas de saut). A appeler APRES bake_all()."""
    c = obj.constraints.get("HAND") or add_hand_constraint(obj)
    c.target, c.subtarget = target, subtarget
    sc = bpy.context.scene
    sc.frame_set(f_on)
    c.influence = 1.0
    bpy.context.view_layer.update()
    tm = target.matrix_world @ (target.pose.bones[subtarget].matrix if subtarget else Euler().to_matrix().to_4x4())
    c.inverse_matrix = tm.inverted()
    for f, w in ((f_on - ramp, 0.0), (f_on, 1.0), (f_off, 1.0), (f_off + ramp, 0.0)):
        c.influence = w
        c.keyframe_insert("influence", frame=f)
    return c


# ----------------------------------------------------------------------------------------------- bake
def _re(e):
    """Euler du plan -> Euler monde (miroir y : x et z changent de signe)."""
    return Euler((-e.x, e.y, -e.z))


def _key(obj, path, frame, value):
    setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame)


def bake_all(O):
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    except Exception:
        pass
    sc = bpy.context.scene
    n = S.TOTAL_FRAMES
    for nm in ("CUP", "POT", "LID", "SPONGE"):
        add_hand_constraint(O[nm])
    pile_b, cup_b, hair_b = make_beads(O)
    all_b = pile_b + cup_b + hair_b
    n_pile_total = len(pile_b)
    # bille posee en D : fraction cumulee ; remplissage tasse
    lands_pile = sorted(b.t_land for b in pile_b)
    lands_cup = sorted(b.t_land for b in cup_b)

    def frac(lands, t):
        return sum(1 for x in lands if x <= t) / max(len(lands), 1)

    for f in range(n + 1):
        t = f / FPS
        o, e = cup_pos(t)
        O["CUP"].location, O["CUP"].rotation_euler = S.W(o), _re(e)
        O["CUP"].keyframe_insert("location", frame=f)
        o, th = pot_pose(t)
        O["POT"].location, O["POT"].rotation_euler = S.W(o), Euler((0, th, 0))
        O["POT"].keyframe_insert("location", frame=f)
        O["POT"].keyframe_insert("rotation_euler", frame=f)
        o, e = lid_pose(t)
        O["LID"].location, O["LID"].rotation_euler = S.W(o), _re(e)
        O["LID"].keyframe_insert("location", frame=f)
        O["LID"].keyframe_insert("rotation_euler", frame=f)
        o, e = sponge_pose(t)
        O["SPONGE"].location, O["SPONGE"].rotation_euler = S.W(o), _re(e)
        O["SPONGE"].keyframe_insert("location", frame=f)
        O["SPONGE"].keyframe_insert("rotation_euler", frame=f)
        # tas : croit avec les billes posees, balaye par l'eponge
        fr = frac(lands_pile, t)
        ps = pile_scale(t, fr)
        O["PILE"].scale = (0.35 + 0.65 * ps if ps > 0 else 0.0,) * 2 + (max(ps, 0.0),)
        O["PILE"].keyframe_insert("scale", frame=f)
        # pate sur le pull de LUI (apres le coup) ; reste jusqu'a la fin
        pv = seg(t, EV["paste_on"], EV["paste_on"] + 0.25)
        O["PASTE"].scale = (1.5 * pv, 0.45 * pv, 1.2 * pv)
        O["PASTE"].keyframe_insert("scale", frame=f)
        # remplissage de la tasse
        cf = frac(lands_cup, t)
        O["CUP_FILL"].scale = (0.2 + 0.8 * cf if cf > 0 else 0.0,) * 2 + (cf,)
        O["CUP_FILL"].keyframe_insert("scale", frame=f)
        # miette + auréole : effacees a l'essuyage ; reviennent sous la tasse a la fin (boucle)
        vis = 1.0 if t < EV["crumb_off"] or t >= EV["cup_end_move"][1] else 0.0
        for nm in ("MOTE", "STAIN"):
            O[nm].scale = (vis, vis, vis)
            O[nm].keyframe_insert("scale", frame=f)
        # nuages
        for nm, (t0, t1, pk, a, b) in PUFFS.items():
            s = _puff_scale(t, t0, t1, pk)
            u = max(0.0, min(1.0, (t - t0) / (t1 - t0)))
            O[nm].location = S.W(a.lerp(b, sm(u)))
            O[nm].scale = (s, s, s)
            O[nm].rotation_euler = (0, 0, 1.7 * u)
            O[nm].keyframe_insert("location", frame=f)
            O[nm].keyframe_insert("scale", frame=f)
            O[nm].keyframe_insert("rotation_euler", frame=f)
    # billes : une cle par image pendant le vol (+ marges)
    for b in all_b:
        f0 = max(f_of(b.t0) - 1, 0)
        f1 = min(f_of(b.t_land) + 1, n)
        for f in range(f0, f1 + 1):
            t = f / FPS
            b.obj.location = S.W(b.pos(t))
            b.obj.scale = (b.scale(t),) * 3
            b.obj.keyframe_insert("location", frame=f)
            b.obj.keyframe_insert("scale", frame=f)
        if b.t_hide is not None:
            fh = f_of(b.t_hide)
            for f in (fh - 1, fh):
                b.obj.scale = (1.0 if f < fh else 0.0,) * 3
                b.obj.keyframe_insert("scale", frame=min(f, n))
        # etat de depart : invisible avant la premiere cle
        b.obj.scale = (0, 0, 0)
        b.obj.keyframe_insert("scale", frame=0) if f0 > 0 else None
    sc.frame_set(0)
    return all_b


# ----------------------------------------------------------------------------------------------- etat par image
def _cm(v):
    return [round(c * 100, 2) for c in S.W(v)]   # retour au repere du plan (cm)


def write_state(O, path):
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    frames = []
    for f in range(S.TOTAL_FRAMES + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        t = f / FPS

        def ev(nm):
            return O[nm].evaluated_get(dg)

        def wp(nm):
            return ev(nm).matrix_world.translation

        def sv(nm):
            return float(max(ev(nm).scale))
        pot = ev("POT")
        rot_y = math.degrees(pot.matrix_world.to_euler().y)
        frames.append(dict(
            f=f, t=round(t, 4),
            cup_cm=_cm(wp("CUP")), pot_cm=_cm(wp("POT")), pot_tilt_deg=round(rot_y, 2),
            lid_cm=_cm(wp("LID")), sponge_cm=_cm(wp("SPONGE")),
            cup_zone="D" if abs(wp("CUP").x - S.ZONE_D[0]) < 0.02 else ("C" if abs(wp("CUP").x - S.ZONE_C[0]) < 0.02 else "transit"),
            visible=dict(PILE=sv("PILE") > 0.02, PASTE=sv("PASTE") > 0.02, CUP_FILL=sv("CUP_FILL") > 0.02,
                         MOTE=sv("MOTE") > 0.5, STAIN=sv("STAIN") > 0.5, LID_ON_POT=t < EV["lid_pop"],
                         **{k: sv(k) > 0.05 for k in PUFFS}),
            pile_scale=round(sv("PILE"), 3), puff_scale={k: round(sv(k), 3) for k in PUFFS},
            materials=dict(ELLE="poudree" if t >= 13.0 else "propre", LUI="poudre_pate" if t >= EV["paste_on"] else "propre",
                           TABLE="tas" if O["PILE"].evaluated_get(dg).scale.z > 0.02 else "propre"),
        ))
    out = dict(fps=FPS, frames_total=S.TOTAL_FRAMES, units="cm", axes="x droite camera, y vers camera, z haut",
               table=dict(w=100, d=60, z_top=70), zone_D=_cm(D), zone_C=_cm(C), events=EV, frames=frames)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(out, fh)
    return out


def build_all(proxies=True, state_path=None):
    O = S.build_set(proxies=proxies)
    bake_all(O)
    out = write_state(O, state_path) if state_path else None
    return O, out


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sp = os.path.join(here, "out", "tasse_state.json")
    if "--state" in sys.argv:
        sp = sys.argv[sys.argv.index("--state") + 1]
    O, st = build_all(state_path=sp)
    fr = st["frames"]
    for nm, f in (("D debut", 0), ("tasse lev.", 70), ("tasse C", 100), ("lid pop", 125), ("verse", 180), ("tas", 205),
                  ("coup", 240), ("vol", 310), ("equilibre", 330), ("vide", 365), ("reprise", 400), ("fin", 456)):
        r = fr[f]
        print("%-10s f%3d cup%s pot%s tilt%6.1f eponge%s tas%s pate%s" % (nm, f, r["cup_cm"], r["pot_cm"], r["pot_tilt_deg"], r["sponge_cm"],
                                                                     r["visible"]["PILE"], r["visible"]["PASTE"]))
    print("etat ecrit :", sp, len(fr), "images")
