"""tasse_trajectoires (v4) : animation des objets du film « La tasse » (clay) + `out/tasse_state.json`.

Agent T, iter.13. TOUS les temps viennent de `tasse_times` (images PAIRES, 24 img/s, 456 images). Pas de physique Blender :
trajectoires analytiques, UNE cle LINEAR par image. Differences v3 -> v4 : plus d'equilibre sur la tasse, plus de billes dans la tasse,
plus de reprise du pot ; le pot est LACHE (vol 8 images, atterrit couche, roule) ; torchon sur tabouret pris par LUI a TOWEL_GRAB.

Les mains viennent de P (`out/tasse/choreo_tracks.json` : lui_L tient le pot avant POT_RELEASE, lui_R prend le torchon ; metres, repere du
plan). `post_choreo(O, tracks)` re-bake pot/couvercle/billes/torchon depuis ces mains ; si une piste est absente ou incoherente
(> TRACK_TOL du repli geometrique) on garde le repli et on l'ecrit dans `state["warnings"]`.

Usage : .venv/bin/python studio_spring/tasse_trajectoires.py [--state out/tasse_state.json] [--tracks out/tasse/choreo_tracks.json]
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402,I001
from mathutils import Euler, Matrix, Vector  # noqa: E402

from studio_spring import tasse_set as S  # noqa: E402
from studio_spring import tasse_times as TT  # noqa: E402

FPS = TT.FPS
G = TT.G_CM / 100.0
TZ = S.TABLE_Z
EV = TT.EV
D = Vector((S.ZONE_D[0], S.ZONE_D[1], 0.0))
C = Vector((S.ZONE_C[0], S.ZONE_C[1], 0.0))
TRACK_TOL = 0.20          # m : ecart max piste P / repli geometrique avant de refuser la piste


def m3(p):
    return Vector([c / 100.0 for c in p])


# ----------------------------------------------------------------------------------------------- geometrie (images, metres, plan)
HELD = m3(TT.LUI_FEET + (0,)) + Vector((-0.10, 0.32, 0.95))   # repli geometrique du pot tenu (devant LUI, sans piste de main)
POT_GRIP = 0.05                                    # la paume tient le pot a mi-hauteur
POUR_MOUTH = Vector((0.04, -0.05, 0.90))
POUR_TILT = math.radians(-105.0)
PALM = m3(TT.POT_PALM_RELEASE)                     # (-14,-26,92) : palme au lacher
POT_LAND = m3(TT.POT_LAND_XYZ)                     # centre du pot couche (-36,-26,75)
POT_REST = m3(TT.POT_REST_XYZ)                     # (-43,-26,75) a POT_REST
LID_LAND = Vector((0.30, -0.12, TZ))
LUI_CHEST = Vector((0.30, -0.385, 0.98))           # impact de l'eponge sur le pull (a recaler sur le rig)
TOWEL_STOOL = Vector((S.STOOL_XY[0], S.STOOL_XY[1], S.TOWEL_TOP - S.TOWEL_SIZE[2] / 2))
TOWEL_FALLBACK = [(EV["TOWEL_GRAB"], m3(TT.LUI_BENT["palm_towel"]) + Vector((0, 0, 0.01))),
                  (EV["RISE1"], Vector((0.80, -0.40, 1.00))), (EV["DAB0"], Vector((0.87, -0.40, 1.07)))]

HAND = {"lui_L": None, "lui_R": None}              # pistes P {frame: Vector} ; None = repli
WARN = []


def sm(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def seg(f, a, b):
    return sm((f - a) / float(b - a)) if b > a else float(f >= a)


def lerp(a, b, u):
    return a + (b - a) * u


def ax(theta):
    return Vector((math.sin(theta), 0.0, math.cos(theta)))


def ry(theta):
    return Euler((0, theta, 0)).to_matrix()


def _track(name, f):
    tr = HAND.get(name)
    if not tr:
        return None
    ks = sorted(tr)
    if f <= ks[0]:
        return Vector(tr[ks[0]])
    if f >= ks[-1]:
        return Vector(tr[ks[-1]])
    for a, b in zip(ks, ks[1:]):
        if a <= f <= b:
            return Vector(tr[a]).lerp(Vector(tr[b]), (f - a) / float(b - a))


# ----------------------------------------------------------------------------------------------- tasse
def cup_pose(f):
    """Tasse : D -> C (F1) ; oscillation apres le plongeon du serpent (CUP_IN..SNAKE_OUT) ; C -> D a la fin (boucle)."""
    p, z = Vector(D), 0.0
    if f >= EV["ELLE_REACH"]:
        if f < EV["ELLE_LIFT"]:
            z = 0.05 * seg(f, EV["ELLE_REACH"], EV["ELLE_LIFT"])
        elif f < EV["CUP_AT_C"]:
            u = seg(f, EV["ELLE_LIFT"], EV["CUP_AT_C"])
            p, z = D.lerp(C, u), 0.05 + 0.02 * math.sin(math.pi * u)
        elif f < EV["CUP_SET1"]:
            p, z = Vector(C), 0.05 * (1 - seg(f, EV["CUP_AT_C"], EV["CUP_SET1"]))
        else:
            p = Vector(C)
    if f >= EV["CUP_LIFT0"]:
        if f < EV["CUP_LIFT1"]:
            p, z = Vector(C), 0.05 * seg(f, EV["CUP_LIFT0"], EV["CUP_LIFT1"])
        elif f < EV["CUP_BACK_D"]:
            u = seg(f, EV["CUP_LIFT1"], EV["CUP_BACK_D"])
            p, z = C.lerp(D, u), 0.05 + 0.02 * math.sin(math.pi * u)
        else:
            p, z = Vector(D), 0.05 * (1 - seg(f, EV["CUP_BACK_D"], TT.N))
    rx = 0.0
    if EV["CUP_IN"] <= f <= EV["SNAKE_OUT"]:     # tasse oscillante +-4 deg amortie (372-392)
        s_ = f - EV["CUP_IN"]
        rx = math.radians(4.0) * math.exp(-s_ / 7.0) * math.sin(2 * math.pi * s_ / 10.0)
    return Vector((p.x, p.y, TZ + z)), Euler((rx, 0, 0)).to_matrix()


# ----------------------------------------------------------------------------------------------- pot (tenu par LUI, puis LACHE)
def _held_origin(f, theta):
    """Origine (base) du pot tenu : piste lui_L si valide, sinon repli geometrique."""
    h = _track("lui_L", f)
    if h is not None and h.length > 1e-6:
        return h - POT_GRIP * ax(theta)
    return None


def _lying_rot(roll=0.0):
    """Pot couche, axe le long de y (il roule le long de x) ; roll = angle autour de l'axe du pot (rad)."""
    return Euler((0, roll, 0)).to_matrix() @ Euler((math.radians(90), 0, 0)).to_matrix()


def _lying_origin(center, rot):
    return center - (S.POT_H / 2) * (rot @ Vector((0, 0, 1)))


def pot_pose(f):
    """(origine = centre de la base, matrice 3x3) du pot a l'image f."""
    e = EV
    th = 0.0
    if f < e["LID_POP"]:                                     # couvercle coince : LUI force, secousses croissantes
        a = 0.004 + 0.009 * seg(f, 72, e["LID_POP"] - 2)
        w = 2 * math.pi * 2.5 * f / FPS
        o = HELD + Vector((a * math.cos(w), 0, a * math.sin(w)))
        th = 0.04 * a / 0.004 * math.sin(w) * 0.5
    elif f < e["LID_POP"] + 10:                              # rebond apres le saut du couvercle
        o, th = HELD + Vector((0, 0, 0.03 * math.sin(math.pi * (f - e["LID_POP"]) / 10.0))), 0.0
    elif f < e["POUR_TILT0"]:
        o = Vector(HELD)
    elif f < e["POUR0"]:
        u = seg(f, e["POUR_TILT0"], e["POUR0"])
        po = POUR_MOUTH - S.POT_H * ax(POUR_TILT)
        o, th = HELD.lerp(po, u), lerp(0.0, POUR_TILT, u)
    elif f < e["POUR1"]:
        u = seg(f, e["POUR0"], e["POUR1"])
        po = POUR_MOUTH - S.POT_H * ax(POUR_TILT)
        o, th = po + Vector((0.004 * u, 0, 0)), lerp(POUR_TILT, POUR_TILT - math.radians(8), u)
    elif f < e["POUR_BACK1"]:
        u = seg(f, e["POUR1"], e["POUR_BACK1"])
        th1 = POUR_TILT - math.radians(8)
        o1 = POUR_MOUTH - S.POT_H * ax(POUR_TILT) + Vector((0.004, 0, 0))
        o, th = o1.lerp(HELD, u), lerp(th1, 0.0, u)
    elif f < e["H2"] - 8:                                    # tenu ; tremble (poudre au nez)
        a = 0.005 * seg(f, e["NOSE"], e["H2"] - 8)
        o = HELD + Vector((a * math.sin(40 * f / FPS), 0, a * math.cos(37 * f / FPS)))
    elif f < e["POT_RELEASE"]:                               # l'eternuement arme le bras : le pot monte et part vers la palme
        u = seg(f, e["H2"] - 8, e["POT_RELEASE"])
        o, th = HELD.lerp(PALM - POT_GRIP * ax(math.radians(15)), u), lerp(0.0, math.radians(15), u)
    elif f < e["POT_LAND"]:                                  # vol balistique de 8 images (natif 24 img/s)
        T = e["POT_LAND"] - e["POT_RELEASE"]
        s_ = (f - e["POT_RELEASE"]) / FPS
        Ts = T / FPS
        rot1 = _lying_rot()
        p0 = PALM - POT_GRIP * ax(math.radians(15))
        p1 = _lying_origin(POT_LAND, rot1)
        v0 = (p1 - p0 - Vector((0, 0, -0.5 * G * Ts * Ts))) / Ts
        u = (f - e["POT_RELEASE"]) / float(T)
        r0, r1 = ry(math.radians(15)).to_quaternion(), rot1.to_quaternion()
        return p0 + v0 * s_ + Vector((0, 0, -0.5 * G * s_ * s_)), r0.slerp(r1, u).to_matrix()
    else:                                                    # atterrit couche, rebond, roule jusqu'a POT_REST
        s_ = f - e["POT_LAND"]
        u = seg(f, e["POT_LAND"], e["POT_REST"])
        c = POT_LAND.lerp(POT_REST, u)
        hop = 0.012 * abs(math.sin(math.pi * s_ / 5.0)) * math.exp(-s_ / 4.0) if s_ < 12 else 0.0
        roll = -(POT_REST.x - POT_LAND.x) / (S.POT_D / 2) * u * -1.0
        rot = _lying_rot(roll)
        return _lying_origin(c + Vector((0, 0, hop)), rot), rot
    if f < e["POUR_BACK1"] or f < e["POT_RELEASE"]:
        ho = _held_origin(f, th)
        if ho is not None and f >= 72:
            o = ho
    return o, ry(th)


def lid_pose(f):
    e = EV
    if f < e["LID_POP"]:
        o, R = pot_pose(f)
        return o + S.POT_H * (R @ Vector((0, 0, 1))), R
    if f < e["LID_LAND"]:                                   # vol + saut mortel arriere
        T = (e["LID_LAND"] - e["LID_POP"]) / FPS
        s_ = (f - e["LID_POP"]) / FPS
        o, R = pot_pose(e["LID_POP"])
        p0 = o + S.POT_H * (R @ Vector((0, 0, 1)))
        v0 = (LID_LAND - p0 - Vector((0, 0, -0.5 * G * T * T))) / T
        return p0 + v0 * s_ + Vector((0, 0, -0.5 * G * s_ * s_)), Euler((2 * math.pi * s_ / T, 0, 3.0 * s_)).to_matrix()
    s_ = (f - e["LID_LAND"]) / FPS
    hop = 0.012 * abs(math.sin(math.pi * s_ / 0.18)) * math.exp(-s_ / 0.12) if s_ < 0.5 else 0.0
    return Vector((LID_LAND.x, LID_LAND.y, TZ + hop)), Euler((0, 0, 3.0 * (e["LID_LAND"] - e["LID_POP"]) / FPS)).to_matrix()


# ----------------------------------------------------------------------------------------------- eponge
SP_Z = S.SPONGE_SIZE[2] / 2
SP_REST = Vector((S.SPONGE_REST[0], S.SPONGE_REST[1], TZ + SP_Z))
SP_WAY = Vector((-0.20, -0.20, TZ + 0.035))                 # detour nord : evite la tasse en C
SP_ON_D = Vector((D.x, D.y - 0.03, TZ + SP_Z + 0.002))
SP_WIND = Vector((-0.06, D.y - 0.02, TZ + 0.09))


def _path(a, b, via, u):
    return a.lerp(via, min(1, u * 2)) if u < 0.5 else via.lerp(b, (u - 0.5) * 2)


def sponge_pose(f):
    e = EV
    I = Matrix.Identity(3)
    if f < 48:                                              # ELLE essuie loin (hook)
        t = f / FPS
        return SP_REST + Vector((0.03 * math.sin(2 * math.pi * 1.3 * t), 0.008 * math.sin(2 * math.pi * 2.6 * t), 0.008)), \
            Euler((0, 0, 0.25 * math.sin(2 * math.pi * 1.3 * t))).to_matrix()
    w0, w1 = e["WIPE_D0"], e["WIPE_D1"]
    if w0 - 8 <= f < w1:                                    # P2 : essuie D apres le passage de la tasse en C
        if f < w0:
            return _path(SP_REST, SP_ON_D, SP_WAY, seg(f, w0 - 8, w0)), I
        m = (f - w0) / float(w1 - w0)
        if m < 0.55:
            return SP_ON_D + Vector((0.035 * math.sin(2 * math.pi * 2.5 * m / 0.55), 0, 0)), I
        return _path(SP_ON_D, SP_REST, SP_WAY, seg(m, 0.55, 1.0)), I
    if e["SPONGE_GRAB"] <= f < e["WINDUP"]:                 # ELLE prend l'eponge et va vers le tas
        return _path(SP_REST, SP_WIND, SP_WAY, seg(f, e["SPONGE_GRAB"], e["WINDUP"])), I
    if e["WINDUP"] <= f < e["F2"]:                          # grand coup : tas -> poitrine de LUI (arc)
        u = seg(f, e["WINDUP"], e["F2"])
        return SP_WIND.lerp(LUI_CHEST, u) + Vector((0, 0, 0.06 * math.sin(math.pi * u))), Euler((0, 0.5 * u, -0.4 * u)).to_matrix()
    if e["F2"] <= f < e["F2"] + 6:
        return Vector(LUI_CHEST), Euler((0, 0.5, -0.4)).to_matrix()
    if e["F2"] + 6 <= f < e["SWIPE_BACK1"]:
        u = seg(f, e["F2"] + 6, e["SWIPE_BACK1"])
        via = Vector((-0.20, -0.20, TZ + 0.08))
        p = LUI_CHEST.lerp(via, min(1, u * 1.4)) if u < 0.7 else via.lerp(SP_REST, (u - 0.7) / 0.3)
        return p, Euler((0, 0.5 * (1 - u), -0.4 * (1 - u))).to_matrix()
    return Vector(SP_REST), I


# ----------------------------------------------------------------------------------------------- torchon
def towel_pose(f):
    """Torchon : sur le tabouret jusqu'a TOWEL_GRAB ; puis suit la main droite de LUI (lui_R) ; repli : trajet geometrique."""
    I = Matrix.Identity(3)
    if f < EV["TOWEL_GRAB"]:
        return Vector(TOWEL_STOOL), I
    h = _track("lui_R", f)
    if h is None:
        pts = TOWEL_FALLBACK
        if f >= pts[-1][0]:
            p = pts[-1][1]
        else:
            for (fa, pa), (fb, pb) in zip(pts, pts[1:]):
                if fa <= f <= fb:
                    p = pa.lerp(pb, seg(f, fa, fb))
                    break
        return Vector(p) if f >= pts[0][0] + 6 else TOWEL_STOOL.lerp(Vector(p), seg(f, pts[0][0], pts[0][0] + 6)), I
    p = h + Vector((0, 0, 0.0))
    return TOWEL_STOOL.lerp(p, seg(f, EV["TOWEL_GRAB"], EV["TOWEL_GRAB"] + 6)), I


# ----------------------------------------------------------------------------------------------- nuages / visibilites
def _puff_scale(f, f0, f1, peak):
    if f < f0 or f > f1:
        return 0.0
    u = (f - f0) / float(f1 - f0)
    return peak * sm(u / 0.35) * (1 - sm((u - 0.6) / 0.4))


ELLE_FACE = m3(TT.ELLE_HEAD) + Vector((0, 0.04, 0))
LUI_FACE = m3(TT.LUI_HEAD) + Vector((-0.02, 0.08, -0.02))
PUFFS = {   # nom : (img0, img1, pic, depart, arrivee)
    "PUFF_POP": (EV["LID_POP"], EV["LID_POP"] + 17, 1.0, Vector((0.22, -0.18, 1.06)), Vector((0.22, -0.22, 1.20))),
    "PUFF_WIPE": (EV["F2"], EV["F2"] + 24, 1.7, Vector((0.30, -0.40, 1.00)), Vector((0.32, -0.43, 1.30))),
    "PUFF_NOSE": (EV["PUFF_NOSE0"], EV["PUFF_NOSE0"] + 20, 0.6, LUI_FACE, LUI_FACE + Vector((0, -0.01, 0.06))),
    "PUFF_SNEEZE": (EV["H2"], EV["H2"] + 24, 2.3, LUI_FACE, ELLE_FACE),     # arrive sur ELLE a CLOUD_ELLE (330)
}


def pile_scale(f, frac):
    return frac * (1 - seg(f, EV["PILE_OFF0"], EV["PILE_OFF1"]))


# ----------------------------------------------------------------------------------------------- billes
def _land_time(p0, v0, zr):
    a, b, c = -0.5 * G, v0.z, p0.z - zr
    disc = b * b - 4 * a * c
    return (-b - math.sqrt(max(disc, 0))) / (2 * a)


class Bead:
    """Bille : parabole depuis l'image f0 ; cache 0,35 s apres l'atterrissage sauf keep."""

    def __init__(self, obj, f0, p0, v0, zr, hide_after=8, keep=False):
        self.obj, self.f0, self.p0, self.v0, self.zr = obj, f0, p0, v0, zr
        self.T = _land_time(p0, v0, zr)
        self.f_land = f0 + self.T * FPS
        self.f_hide = None if keep else self.f_land + hide_after

    def pos(self, f):
        s_ = min(max((f - self.f0) / FPS, 0.0), self.T)
        return self.p0 + self.v0 * s_ + Vector((0, 0, -0.5 * G * s_ * s_))

    def scale(self, f):
        if f < self.f0 or (self.f_hide is not None and f >= self.f_hide):
            return 0.0
        return 1.0


def _clamp_land(b, center, rad, mk):
    lp = b.pos(b.f_land)
    lx, ly = lp.x - center.x, lp.y - center.y
    r = math.hypot(lx, ly)
    if r > rad:
        k = rad / r
        v0 = Vector((b.v0.x - lx * (1 - k) / b.T, b.v0.y - ly * (1 - k) / b.T, b.v0.z))
        return mk(v0)
    return b


def make_beads(O):
    rnd = random.Random(12)
    beads, idx = [], 0
    n1 = 70                                                  # versement : tas en D, POUR0 -> POUR1
    for k in range(n1):
        fs = EV["POUR0"] + (EV["POUR1"] - EV["POUR0"]) * k / n1
        o, R = pot_pose(fs)
        mouth = o + S.POT_H * (R @ Vector((0, 0, 1)))
        p0 = mouth + Vector((rnd.uniform(-0.006, 0.006), rnd.uniform(-0.008, 0.008), -0.01))
        v0 = Vector((rnd.gauss(-0.10, 0.04), rnd.gauss(0, 0.03), -0.1))
        obj = O["BEAD_%03d" % idx]
        mk = lambda v, fs=fs, p0=p0, obj=obj: Bead(obj, fs, p0, v, TZ + S.BEAD_R)
        beads.append(_clamp_land(mk(v0), D, 0.03, mk))
        idx += 1
    pile = list(beads)
    n2 = 25                                                  # v4 : 25 billes s'echappent du pot a l'atterrissage (POT_LAND), restent au sol
    spill = []
    for k in range(n2):
        fs = EV["POT_LAND"] + 0.4 * k
        o, R = pot_pose(fs)
        c = o + (S.POT_H / 2) * (R @ Vector((0, 0, 1)))
        p0 = c + Vector((rnd.uniform(-0.02, 0.02), rnd.uniform(-0.02, 0.02), 0.03))
        v0 = Vector((rnd.gauss(0, 0.12), rnd.gauss(0, 0.12), 0.1))
        obj = O["BEAD_%03d" % idx]
        spill.append(Bead(obj, fs, p0, v0, TZ + S.BEAD_R, keep=True))
        idx += 1
    hair = []                                                # fin : 3 grains tombent des cheveux d'ELLE sur la table en C (GRAINS0)
    for k in range(3):
        fs = EV["GRAINS0"] + 3 * k
        eh = m3(TT.ELLE_HEAD)
        p0 = Vector((eh.x + 0.03 + 0.01 * k, eh.y + 0.03, eh.z + 0.08))
        tgt = Vector((C.x + (k - 1) * 0.012, C.y + 0.01 * (k - 1), TZ + S.BEAD_R))
        T = 0.5
        v0 = Vector(((tgt.x - p0.x) / T, (tgt.y - p0.y) / T, (tgt.z - p0.z + 0.5 * G * T * T) / T))
        hair.append(Bead(O["BEADH_%d" % k], fs, p0, v0, TZ + S.BEAD_R, keep=True))
    return pile, spill, hair


# ----------------------------------------------------------------------------------------------- Child-Of (mains)
def add_hand_constraint(obj):
    c = obj.constraints.new("CHILD_OF")
    c.name = "HAND"
    c.influence = 0.0
    return c


def grab(obj, target, subtarget, f_on, f_off, ramp=6):
    """Parente `obj` a la main (empty ou os) de f_on a f_off : influence 0 -> 1 sur `ramp` images, 1 -> 0 a la pose.
    Matrice inverse calculee a la prise (pas de saut). A appeler APRES bake_all()."""
    c = obj.constraints.get("HAND") or add_hand_constraint(obj)
    c.target, c.subtarget = target, subtarget
    sc = bpy.context.scene
    sc.frame_set(f_on)
    c.influence = 1.0
    bpy.context.view_layer.update()
    tm = target.matrix_world @ (target.pose.bones[subtarget].matrix if subtarget else Matrix.Identity(4))
    c.inverse_matrix = tm.inverted()
    for f, w in ((f_on - ramp, 0.0), (f_on, 1.0), (f_off, 1.0), (f_off + ramp, 0.0)):
        c.influence = w
        c.keyframe_insert("influence", frame=f)
    return c


# ----------------------------------------------------------------------------------------------- bake
_M = Matrix.Diagonal((1, -1, 1))


def _rotw(R):
    """Rotation du plan (3x3) -> quaternion monde (miroir y : M R M)."""
    return (_M @ R @ _M).to_quaternion()


def _set_pose(obj, o, R):
    obj.location = S.W(o)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = _rotw(R)
    obj.keyframe_insert("location", frame=bpy.context.scene.frame_current)


def bake_all(O):
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    except Exception:
        pass
    sc = bpy.context.scene
    n = TT.N
    for nm in ("CUP", "POT", "LID", "SPONGE", "TOWEL"):
        if not O[nm].constraints.get("HAND"):
            add_hand_constraint(O[nm])
    pile_b, spill_b, hair_b = make_beads(O)
    all_b = pile_b + spill_b + hair_b
    lands_pile = sorted(b.f_land for b in pile_b)

    def frac(lands, f):
        return sum(1 for x in lands if x <= f) / max(len(lands), 1)

    for f in range(n + 1):
        sc.frame_set(f)
        for nm, fn in (("CUP", cup_pose), ("POT", pot_pose), ("LID", lid_pose), ("SPONGE", sponge_pose), ("TOWEL", towel_pose)):
            o, R = fn(f)
            ob = O[nm]
            ob.location = S.W(o)
            ob.rotation_mode = "QUATERNION"
            ob.rotation_quaternion = _rotw(R)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("rotation_quaternion", frame=f)
        ps = pile_scale(f, frac(lands_pile, f))
        O["PILE"].scale = (0.35 + 0.65 * ps if ps > 0 else 0.0,) * 2 + (max(ps, 0.0),)
        O["PILE"].keyframe_insert("scale", frame=f)
        pv = seg(f, EV["F2"], EV["F2"] + 6)                  # pate sur le pull de LUI apres le coup (F2), jusqu'a la fin
        O["PASTE"].scale = (1.5 * pv, 0.45 * pv, 1.2 * pv)
        O["PASTE"].keyframe_insert("scale", frame=f)
        vis = 1.0 if f < EV["CRUMB_GONE"] or f >= EV["CUP_BACK_D"] else 0.0   # miette + auréole : reviennent sous la tasse (boucle)
        for nm in ("MOTE", "STAIN"):
            O[nm].scale = (vis, vis, vis)
            O[nm].keyframe_insert("scale", frame=f)
        for nm, (f0, f1, pk, a, b) in PUFFS.items():
            s_ = _puff_scale(f, f0, f1, pk)
            u = max(0.0, min(1.0, (f - f0) / float(f1 - f0)))
            O[nm].location = S.W(a.lerp(b, sm(u)))
            O[nm].scale = (s_, s_, s_)
            O[nm].rotation_euler = (0, 0, 1.7 * u)
            for pth in ("location", "scale", "rotation_euler"):
                O[nm].keyframe_insert(pth, frame=f)
    for b in all_b:
        f0 = max(int(b.f0) - 1, 0)
        f1 = min(int(math.ceil(b.f_land)) + 1, n)
        for f in range(f0, f1 + 1):
            b.obj.location = S.W(b.pos(f))
            b.obj.scale = (b.scale(f),) * 3
            b.obj.keyframe_insert("location", frame=f)
            b.obj.keyframe_insert("scale", frame=f)
        if b.f_hide is not None:
            fh = int(round(b.f_hide))
            for f, v in ((fh - 1, 1.0), (fh, 0.0)):
                b.obj.scale = (v,) * 3
                b.obj.keyframe_insert("scale", frame=min(f, n))
        if f0 > 0:
            b.obj.scale = (0, 0, 0)
            b.obj.keyframe_insert("scale", frame=0)
    sc.frame_set(0)
    return all_b


# ----------------------------------------------------------------------------------------------- pistes de P
def load_tracks(path):
    """choreo_tracks.json -> HAND (metres, plan). Refuse une piste incoherente avec le repli (TRACK_TOL)."""
    HAND["lui_L"] = HAND["lui_R"] = None
    del WARN[:]
    if not path or not os.path.exists(path):
        WARN.append("pas de choreo_tracks.json : replis geometriques (pot tenu en HELD, torchon trajet fixe)")
        return
    d = json.load(open(path))
    frs = d.get("frames") or []
    for key in ("lui_L", "lui_R"):
        tr = {f: Vector(p) for f, p in zip(frs, d.get(key, [])) if any(abs(c) > 1e-6 for c in p)}
        HAND[key] = tr or None
    # coherence
    h = _track("lui_L", EV["POUR1"] - 10)
    if h is not None and (h - HELD).length > TRACK_TOL + 0.25:
        WARN.append("lui_L a POUR0-ish = %s, loin du pot tenu %s : piste ignoree" % (tuple(round(c, 2) for c in h), tuple(HELD)))
        HAND["lui_L"] = None
    h = _track("lui_R", EV["TOWEL_GRAB"])
    if h is not None and (h - TOWEL_STOOL).length > TRACK_TOL:
        WARN.append("lui_R a TOWEL_GRAB = %s, a %.0f cm du torchon : piste ignoree (P doit viser le torchon %s) -> repli"
                    % (tuple(round(c, 2) for c in h), 100 * (h - TOWEL_STOOL).length, tuple(round(c, 2) for c in TOWEL_STOOL)))
        HAND["lui_R"] = None
    elif h is None:
        WARN.append("pas de piste lui_R : torchon en repli")


def _clear_anim(O):
    for o in O.values():
        o.animation_data_clear()
        for c in list(o.constraints):
            o.constraints.remove(c)


def post_choreo(O, tracks_path=None, state_path=None):
    """Re-bake depuis les mains de P : pot (lui_L avant POT_RELEASE), couvercle, billes, torchon (lui_R des TOWEL_GRAB)."""
    load_tracks(tracks_path)
    _clear_anim(O)
    bake_all(O)
    return write_state(O, state_path) if state_path else None


# ----------------------------------------------------------------------------------------------- etat par image
def _cm(v):
    return [round(c * 100, 2) for c in S.W(v)]               # retour au repere du plan (cm)


def write_state(O, path):
    sc = bpy.context.scene
    frames = []
    for f in range(TT.N + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()

        def wp(nm):
            return O[nm].evaluated_get(dg).matrix_world.translation

        def sv(nm):
            return float(max(O[nm].evaluated_get(dg).scale))
        pm = O["POT"].evaluated_get(dg).matrix_world.to_3x3()
        axis = _M @ (pm @ Vector((0, 0, 1)))                 # axe du pot dans le repere du plan
        tilt = math.degrees(math.acos(max(-1, min(1, axis.z))))
        cx = wp("CUP").x
        frames.append(dict(
            f=f, t=round(f / FPS, 4), shot=TT.shot_of(min(f, TT.N - 1)),
            cup_cm=_cm(wp("CUP")), pot_cm=_cm(wp("POT")), pot_tilt_deg=round(tilt, 2), pot_axis=[round(c, 3) for c in axis],
            lid_cm=_cm(wp("LID")), sponge_cm=_cm(wp("SPONGE")), towel_cm=_cm(wp("TOWEL")),
            cup_zone="D" if abs(cx - S.ZONE_D[0]) < 0.02 else ("C" if abs(cx - S.ZONE_C[0]) < 0.02 else "transit"),
            visible=dict(PILE=sv("PILE") > 0.02, PASTE=sv("PASTE") > 0.02, MOTE=sv("MOTE") > 0.5, STAIN=sv("STAIN") > 0.5,
                         LID_ON_POT=f < EV["LID_POP"], **{k: sv(k) > 0.05 for k in PUFFS}),
            pile_scale=round(sv("PILE"), 3), puff_scale={k: round(sv(k), 3) for k in PUFFS},
            materials=dict(ELLE="poudree" if f >= EV["CLOUD_ELLE"] else "propre", LUI="poudre_pate" if f >= EV["F2"] else "propre",
                           TABLE="tas" if sv("PILE") > 0.02 else "propre"),
        ))
    out = dict(times_hash=TT.times_hash(), times_version=TT.VERSION, fps=FPS, frames_total=TT.N, units="cm",
               axes="x droite camera, y vers camera, z haut (plan)", table=dict(w=100, d=60, z_top=TT.TABLE_Z),
               zone_D=_cm(D), zone_C=_cm(C), events=dict(EV), shots={k: list(v) for k, v in TT.shot_bounds().items()},
               hands_from_P=dict(lui_L=bool(HAND["lui_L"]), lui_R=bool(HAND["lui_R"])), warnings=list(WARN), frames=frames)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(out, fh)
    return out


def build_all(proxies=True, state_path=None, tracks_path=None, clear="set"):
    O = S.build_set(proxies=proxies, clear=clear)
    load_tracks(tracks_path)
    bake_all(O)
    out = write_state(O, state_path) if state_path else None
    return O, out


TEST_FRAMES = [("F2 coup", 252), ("lacher du pot", 326), ("pot au sol", 334), ("tasse CUP_IN", 372), ("tasse levee", 426)]

if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d  # noqa: E731
    sp = arg("--state", os.path.join(here, "out", "tasse_state.json"))
    tp = arg("--tracks", os.path.join(here, "out", "tasse", "choreo_tracks.json"))
    O, st = build_all(state_path=sp, tracks_path=tp, clear=True)
    fr = st["frames"]
    for nm, f in TEST_FRAMES + [("debut", 0), ("pot vole 330", 330), ("pot repos", 348), ("torchon 396", 396), ("fin", 456)]:
        r = fr[f]
        print("%-14s f%3d cup%s pot%s tilt%6.1f eponge%s torchon%s tas%s pate%s" % (
            nm, f, r["cup_cm"], r["pot_cm"], r["pot_tilt_deg"], r["sponge_cm"], r["towel_cm"], r["visible"]["PILE"], r["visible"]["PASTE"]))
    print("etat ecrit :", sp, len(fr), "images | hash", st["times_hash"], "| mains P :", st["hands_from_P"])
    for w in st["warnings"]:
        print("AVERT", w)
