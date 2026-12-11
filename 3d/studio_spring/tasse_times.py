"""tasse_times : SOURCE UNIQUE des temps, positions et plans du film « La tasse » v4/v5 (agent S0, iter.13). PYTHON PUR, SANS bpy.

Reference : agents/iter_13/FINAL.md §2 (evenements) et §3 (geometrie). Tout agent (T, P, D, S1) importe CE module et rien d'autre
pour les temps ; aucun litteral de temps/position du film hors de ce fichier. GELE : toute modification = bump de VERSION.

Unites : IMAGES ENTIERES PAIRES a 24 img/s natifs (456 images = 19,0 s) ; positions en CM dans le repere du PLAN.

CONVENTION D'ECRAN (decision unique, tranche le desaccord T/P de l'iter.12) :
  * Repere du plan = FINAL §2 : x vers la DROITE de l'ecran, y vers la camera (sud), z haut. C'est un repere main gauche.
  * W(p) = (x, -y, z) convertit un point du plan en MONDE BLENDER (droit). Camera P1 plan (30, 150, 120) -> Blender (30, -150, 120),
    elle regarde +Y Blender ; +X Blender = DROITE de l'ecran.
  * Donc ELLE (x = -30) est a GAUCHE de l'ecran, LUI (x = +32) a DROITE (convention de T, adoptee par le FINAL). L'ecart de P
    (« +0,32 a gauche ») venait de l'oubli de W : P doit placer chaque cible/palme/pied par W(p) et laisser les rigs Spring en
    yaw 0 (ils regardent -Y Blender = vers la camera) ; un yaw de LUI vers +x plan (le tabouret, yaw +85 deg, FINAL §3) se
    tourne vers la DROITE de l'ecran.
  * Aucun module ne definit un autre W : `tasse_set.W` doit etre un alias de `tasse_times.W_m` (en metres).

CLI :  python studio_spring/tasse_times.py --check      (coherence interne + scan des 10 fichiers ; sort 1 si erreur interne)
       python studio_spring/tasse_times.py --scan       (desaccords seuls)  |  --print (tableau) | --hash
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
import os
import re
import sys

VERSION = "v5.1-2026-12"   # S1 : ELLE (-24,-36), tabouret 55, apex +1 (corrections coordinateur)

# ----------------------------------------------------------------------------------------------- base
FPS = 24
N = 456                      # images 0..455 ; duree 19,0 s
TABLE_Z = 72                 # cm ; plateau (sonde Q0 : ceinture d'ELLE +-5)

# Plans : image de debut (la fin = debut du suivant ; P9b finit a N). Longueurs 48,60,30,18,48,60,32,48,64,48.
SHOTS = {"P1": 0, "P2": 48, "P3": 108, "P4": 138, "P5": 156, "P6": 204, "P7": 264, "P8": 296, "P9a": 344, "P9b": 408}

# Evenements FINAL §2 (images globales, TOUTES paires)
EV = {"ELLE_REACH": 48, "ELLE_LIFT": 60, "F1": 72, "CUP_AT_C": 84, "WIPE_D0": 88, "CRUMB_GONE": 92, "WIPE_D1": 108,
      "LID_POP": 128, "SMILE_PEAK": 146, "POUR0": 168, "H1": 180, "POUR1": 192, "SEE_PILE": 210, "SPONGE_GRAB": 220,
      "WINDUP": 238, "F2": 252, "LUI_LOOK_TOWEL_1": 260, "NOSE": 264, "PINCH": 272, "HEADBACK": 292,
      "H2": 322, "POT_RELEASE": 326, "CLOUD_ELLE": 330, "POT_LAND": 334, "SNAKE_COIL": 336, "ELLE_EYES_SHUT": 334,
      "LUI_LOOK_ELLE": 334, "LUI_LOOK_TOWEL_2": 344, "POT_REST": 348, "BEND0": 354, "SNAKE_LOCK": 354, "LAUNCH": 360,
      "BEND1": 370, "PASS": 366, "CUP_IN": 372, "TOWEL_GRAB": 376, "RISE0": 378, "SNAKE_DAZED0": 376, "RISE1": 394,
      "SNAKE_OUT": 392, "SNAKE_OUT1": 398, "SNAKE_SLIDE1": 408, "SNAKE_GONE": 408, "DAB0": 396, "DAB1": 420,
      "ELLE_EYES_OPEN": 410, "LAUGH0": 416, "GRAINS0": 420, "LAUGH1": 446, "CUP_LIFT0": 426, "CUP_LIFT1": 434,
      "CUP_BACK_D": 450}
# Ajouts S0 tires du FINAL §3 (exposition du serpent : « dressage 36 -> 60 en P1 »)
EV.update({"SNAKE_RISE0": 36, "SNAKE_RISE1": 60})
# DERIVES (choix S0, NON imposes par le FINAL ; pairs ; modifiables avec bump de VERSION)
DERIVED = {"LID_LAND": 140, "POUR_TILT0": 158, "POUR_BACK1": 204, "SWIPE_BACK1": 276, "PILE_OFF0": 238, "PILE_OFF1": 246,
           "CUP_SET1": 94, "PUFF_NOSE0": 266}
EV.update(DERIVED)

SOUNDS = {"lid": 128, "powder": 180, "sponge": 252, "sneeze": 322, "pot_land": 334, "snake_coil": 336,   # coil : TRES bas
          "whoosh": 360, "tonk": 372, "towel": 396}
SOUND_VERY_LOW = ("snake_coil",)

GAFFES = [("F1", "ELLE"), ("H1", "LUI"), ("F2", "ELLE"), ("H2", "LUI")]           # alternance obligatoire
# (cause, effet, ecart minimal en images) : toute cause VISIBLE >= 24 img avant l'effet (reaction immediate exemptee ci-dessous)
CAUSES = [("LID_POP", "H1", 24), ("SMILE_PEAK", "H1", 24), ("SEE_PILE", "F2", 24), ("SPONGE_GRAB", "F2", 24),
          ("NOSE", "H2", 24), ("PINCH", "H2", 24), ("CLOUD_ELLE", "BEND0", 24), ("LUI_LOOK_TOWEL_1", "BEND0", 24),
          ("SNAKE_COIL", "LAUNCH", 24), ("CRUMB_GONE", "H1", 24)]
EXACT_GAPS = [("POT_RELEASE", "POT_LAND", 8), ("LAUNCH", "CUP_IN", 12), ("BEND0", "LAUNCH", 6)]   # vol pot 8, bond 12, detente 6
REACTIONS = [("POT_LAND", "SNAKE_COIL"), ("H2", "POT_RELEASE")]                  # reflexe : pas d'ecart minimal

# ----------------------------------------------------------------------------------------------- geometrie (cm, plan)
TABLE = dict(x=(-50, 50), y=(-30, 30), z=TABLE_Z)
ELLE_FEET, LUI_FEET = (-24, -36), (32, -50)
ELLE_HEAD, LUI_HEAD = (-24, -36, 122), (32, -50, 140)      # hypotheses de hauteur (a recaler sur les rigs)
ELLE_SHOULDER_R = (-20.6, -51.5, 99)                         # mesure P iter.12 (epaule droite, vers D)
LUI_HEAD_R, ELLE_HEAD_R = 13, 11                             # rayons de tete (hyp.)
ZONE_D, ZONE_C, SPONGE_REST = (2, -5), (-20, -5), (-35, -15)
CUP_OD, CUP_ID, CUP_H = 9, 8.2, 9
CUP_MOUTH_Z = TABLE_Z + CUP_H                                # 81
SPONGE_SIZE = (10, 6, 3)
POT_D, POT_L, POT_REST_Z = 6, 10, 75
STOOL = dict(xy=(66, -40), diam=30, h=55)                    # y -55..-25 ; x >= 51 : hors table
TOWEL = dict(size=(24, 16, 1.5), top_z=56.5)
LUI_REACH, LUI_SCALE = 58, 1.25                              # portee epaule->paume (hyp. LUI_SCALE 1,25)
LUI_STAND = dict(hip_z=78, shoulder_z=123, head=LUI_HEAD)
LUI_BENT = dict(lean=62, yaw=85, head=(87, -47, 107), shoulder_c=(72, -48, 99), shoulder_cam=(72, -28, 99),
                palm_towel=(66, -38, 59))
LUI_SHOULDER_L = (10, -53, 123)                              # epaule gauche debout (derivee : reproduit 82 %/92 % du FINAL)
POT_PALM_RELEASE, POT_LAND_XYZ, POT_REST_XYZ = (-14, -26, 92), (-36, -26, 75), (-43, -26, 75)
POT_FLIGHT = EV["POT_LAND"] - EV["POT_RELEASE"]              # 8 images
ARM_LIMIT = {"ELLE_D": 0.90, "LUI_TOWEL": 0.85, "POT_PALM": 0.85}
ELLE_ARM, ELLE_REACH_D_MEASURED = 51, 57.6                   # P iter.12 : 57,6 cm / 51 cm = 113 % (OUVERT, sonde Q0)

SNAKE_POLE, SNAKE_POLE_H, RAIL_H, RAIL_Y = (74, -86), 100, 100, -86
SNAKE_LEN, SNAKE_DIAM, SNAKE_HEAD_SIZE, SNAKE_HEAD_R = 120, 5, (6, 8, 5), 4
SNAKE_COILS, SNAKE_COIL_DIAM, SNAKE_REST_Z = 3, 14, (100, 115)
SNAKE_L = (83, -94, 112)                                     # point de depart du bond (L)
SNAKE_PASS_XY, SNAKE_PASS_Z, SNAKE_APEX = (32, -50), 128, 130
SNAKE_ARRIVE = (-20, -5, 81)                                 # bouche de la tasse en C
SNAKE_FLIGHT = EV["CUP_IN"] - EV["LAUNCH"]                   # 12 images
SNAKE_EXIT_Y, SNAKE_EXIT_FRAMES, SNAKE_CUP_DIVE = 30, 10, 6
G_CM = 981.0
MIN_GAP_SNAKE_PERSON = 8

# Cameras : (pos, cible, focale mm) en cm plan ; capteur 36 mm HORIZONTAL, image 9:16 (hauteur capteur 64 mm). clip_end 60 m.
CAMS = {"P1": ((30, 150, 120), (15, -50, 98), 40), "P8": ((0, 110, 185), (10, -25, 92), 38),
        "P9a": ((18, 95, 130), (18, -50, 95), 30), "P9b": ((0, 85, 115), (0, -50, 112), 50)}
CLIP_END_M = 60
MARGIN_X, MARGIN_Y = (8, 92), (12, 78)                      # % de l'image (zone sure TikTok)
# points cles projetes (nom, point plan, plage x% attendue donnee par le FINAL ou None) : verification des marges
KEY_POINTS = {
    "P1": [("tabouret_bord_droit", (81, -40, 55)), ("poteau", (74, -86, 100)), ("ELLE", (-24, -36, 122)),
           ("torchon", (66, -40, 56.5))],
    "P8": [("poteau", (74, -86, 112)), ("pot_lache", POT_PALM_RELEASE), ("tasse_C", (-20, -5, 81)), ("ELLE", (-24, -36, 122)),
           ("LUI", (32, -50, 140)), ("torchon", (66, -40, 56.5))],
    "P9a": [("tasse_C", (-20, -5, 81)), ("tete_LUI_baissee", (87, -47, 107)), ("perchoir", (83, -94, 112)),
            ("pot", POT_REST_XYZ), ("ELLE", (-24, -36, 122))],
    "P9b": [("tete_ELLE", (-24, -36, 122)), ("tete_LUI", (32, -50, 140)), ("tasse_C", (-20, -5, 81))],
}

# ----------------------------------------------------------------------------------------------- conversion ecran UNIQUE
def W(p):
    """Plan (cm) -> monde Blender (cm) : (x, -y, z). Voir la convention en tete de fichier."""
    return (p[0], -p[1], p[2])


def W_m(p):
    """Plan (cm) -> monde Blender en METRES (pour bpy)."""
    return (p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0)


def screen_side(x_cm):
    """'gauche' / 'droite' sur l'image de la camera sud (x plan croissant = vers la droite)."""
    return "gauche" if x_cm < 0 else "droite"


# ----------------------------------------------------------------------------------------------- API
def shot_bounds():
    """{plan: (debut, fin_exclue, longueur)} dans l'ordre du film."""
    names = list(SHOTS)
    out = {}
    for i, n in enumerate(names):
        a = SHOTS[n]
        b = SHOTS[names[i + 1]] if i + 1 < len(names) else N
        out[n] = (a, b, b - a)
    return out


def shot_of(frame):
    for n, (a, b, _l) in shot_bounds().items():
        if a <= frame < b:
            return n
    raise ValueError(frame)


def events():
    """[{name, frame, t, shot}] triees par image (t en s = frame / 24)."""
    return [dict(name=k, frame=v, t=round(v / FPS, 4), shot=shot_of(min(v, N - 1))) for k, v in sorted(EV.items(), key=lambda kv: (kv[1], kv[0]))]


def sec(frame):
    return frame / FPS


def times_hash():
    """Empreinte courte (10 hex) de VERSION + base + plans + evenements + sons + geometrie ; a ecrire dans tous les JSON/.blend."""
    geo = {k: v for k, v in sorted(globals().items()) if k.isupper() and k not in ("EV", "SHOTS", "SOUNDS", "DERIVED", "VERSION") and
           isinstance(v, (int, float, tuple, dict, list, str))}
    blob = json.dumps({"v": VERSION, "fps": FPS, "n": N, "shots": SHOTS, "ev": EV, "snd": SOUNDS, "geo": geo}, sort_keys=True, default=str)
    return hashlib.sha1(blob.encode()).hexdigest()[:10]


# --- modeles de trajectoire (cm) utilises par les verifications
def _lerp(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def lui_head_at(f):
    """Centre de la tete de LUI : debout -> baisse (BEND0 -> BEND1, lineaire), tenue, remonte (RISE0 -> RISE1)."""
    s, b = LUI_HEAD, LUI_BENT["head"]
    if f <= EV["BEND0"]:
        return s
    if f < EV["BEND1"]:
        return _lerp(s, b, (f - EV["BEND0"]) / (EV["BEND1"] - EV["BEND0"]))
    if f <= EV["RISE0"]:
        return b
    if f < EV["RISE1"]:
        return _lerp(b, s, (f - EV["RISE0"]) / (EV["RISE1"] - EV["RISE0"]))
    return s


def snake_flight_at(f):
    """Tete du serpent pendant le bond (LAUNCH -> CUP_IN) : horizontale uniforme, z balistique ; au repos en L avant, en tasse apres."""
    if f <= EV["LAUNCH"]:
        return SNAKE_L
    if f >= EV["CUP_IN"]:
        return SNAKE_ARRIVE
    t = (f - EV["LAUNCH"]) / FPS
    T = SNAKE_FLIGHT / FPS
    u = t / T
    vz = (SNAKE_ARRIVE[2] - SNAKE_L[2] + 0.5 * G_CM * T * T) / T
    x, y, _ = _lerp(SNAKE_L, SNAKE_ARRIVE, u)
    return (x, y, SNAKE_L[2] + vz * t - 0.5 * G_CM * t * t)


def bond_params():
    T = SNAKE_FLIGHT / FPS
    dh = math.hypot(SNAKE_ARRIVE[0] - SNAKE_L[0], SNAKE_ARRIVE[1] - SNAKE_L[1])
    vz = (SNAKE_ARRIVE[2] - SNAKE_L[2] + 0.5 * G_CM * T * T) / T
    apex = SNAKE_L[2] + vz * vz / (2 * G_CM)
    f_apex = EV["LAUNCH"] + (vz / G_CM) * FPS
    # passage a x = SNAKE_PASS_XY[0]
    u = (SNAKE_L[0] - SNAKE_PASS_XY[0]) / (SNAKE_L[0] - SNAKE_ARRIVE[0])
    tp = u * T
    zp = SNAKE_L[2] + vz * tp - 0.5 * G_CM * tp * tp
    return dict(horiz_cm=dh, v_h=dh / T, vz=vz, apex=apex, f_apex=f_apex, f_pass=EV["LAUNCH"] + tp * FPS, z_pass=zp)


def _dist(a, b):
    return math.dist(a, b)


def _dist_pt_seg(p, a, b):
    ab = [y - x for x, y in zip(a, b)]
    L2 = sum(c * c for c in ab) or 1e-9
    u = max(0.0, min(1.0, sum((pc - ac) * c for pc, ac, c in zip(p, a, ab)) / L2))
    return _dist(p, tuple(ac + u * c for ac, c in zip(a, ab)))


def snake_trail(f, n=24):
    """Points du corps derriere la tete (120 cm) : historique de la tete puis alignement vers le poteau."""
    head = snake_flight_at(f)
    path = [snake_flight_at(max(0, f - j * 0.5)) for j in range(0, 80)]      # historique (demi-images)
    pole = (SNAKE_POLE[0], SNAKE_POLE[1], SNAKE_POLE_H + 10)
    path += [_lerp(SNAKE_L, pole, i / 10) for i in range(1, 11)]
    out, acc, prev = [head], 0.0, head
    for q in path[1:]:
        d = _dist(prev, q)
        if d > 0:
            acc += d
            out.append(q)
            prev = q
        if acc >= SNAKE_LEN:
            break
    return out


# --- pinhole
def project(cam, p):
    """Projection steno (plan -> % de l'image, origine haut-gauche) ; image 9:16, capteur 36 mm de large."""
    pos, tgt, focal = cam
    P, T_, X = W(pos), W(tgt), W(p)
    f = [t - q for t, q in zip(T_, P)]
    nf = math.sqrt(sum(c * c for c in f))
    f = [c / nf for c in f]
    up = (0, 0, 1)
    r = (f[1] * up[2] - f[2] * up[1], f[2] * up[0] - f[0] * up[2], f[0] * up[1] - f[1] * up[0])
    nr = math.sqrt(sum(c * c for c in r))
    r = [c / nr for c in r]
    u = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])
    d = [a - b for a, b in zip(X, P)]
    xc, yc, zc = sum(a * b for a, b in zip(d, r)), sum(a * b for a, b in zip(d, u)), sum(a * b for a, b in zip(d, f))
    if zc <= 1:
        return None
    return (100 * (0.5 + focal / 36.0 * xc / zc), 100 * (0.5 - focal / 64.0 * yc / zc))


# ----------------------------------------------------------------------------------------------- verifications internes
def check_internal():
    errs, warns, info = [], [], []
    bounds = shot_bounds()
    tot = sum(v[2] for v in bounds.values())
    if tot != N:
        errs.append("plans : somme %d != %d" % (tot, N))
    info.append("plans %s = %d img" % ("+".join(str(v[2]) for v in bounds.values()), tot))
    if list(SHOTS.values()) != sorted(SHOTS.values()):
        errs.append("plans non croissants")
    for n, (a, b, l) in bounds.items():
        if a % 2 or b % 2 or l % 2:
            errs.append("plan %s : borne impaire (%d,%d)" % (n, a, b))
    for k, v in list(EV.items()) + [("SND_" + k, v) for k, v in SOUNDS.items()]:
        if v % 2:
            errs.append("evenement %s = %d IMPAIR" % (k, v))
        if not 0 <= v < N:
            errs.append("evenement %s = %d hors 0..%d" % (k, v, N - 1))
    # chaine ELLE/LUI/ELLE/LUI
    fr = [(EV[k], who) for k, who in GAFFES]
    if [w for _f, w in fr] != ["ELLE", "LUI", "ELLE", "LUI"]:
        errs.append("alternance ELLE/LUI/ELLE/LUI rompue")
    if [f for f, _ in fr] != sorted(f for f, _ in fr):
        errs.append("gaffes non chronologiques")
    gaps = [fr[i + 1][0] - fr[i][0] for i in range(3)]
    for g in gaps:
        if g < 60:
            errs.append("ecart entre gaffes %d < 60 img" % g)
    info.append("gaffes %s ecarts %s (>= 60)" % ([f for f, _ in fr], gaps))
    for c, e, mn in CAUSES:
        d = EV[e] - EV[c]
        (errs if d < mn else info).append("cause %s -> %s : %d img%s" % (c, e, d, " < %d !" % mn if d < mn else ""))
    for a, b, n in EXACT_GAPS:
        if EV[b] - EV[a] != n:
            errs.append("ecart %s -> %s = %d (attendu %d)" % (a, b, EV[b] - EV[a], n))
    if not EV["ELLE_EYES_OPEN"] > EV["SNAKE_GONE"] >= EV["SNAKE_SLIDE1"]:
        errs.append("ELLE ouvre les yeux avant la sortie du serpent")
    if not EV["ELLE_EYES_SHUT"] >= EV["CLOUD_ELLE"] or not EV["SNAKE_COIL"] >= EV["POT_LAND"]:
        errs.append("ordre nuage/yeux fermes ou bruit/enroulement rompu")
    if not (EV["POT_LAND"] < EV["POT_REST"] <= EV["BEND0"]):
        errs.append("pot immobile apres le debut de la baisse")
    # chaque gaffe dans le bon plan (P2, P5, P6, P8)
    want = {"F1": "P2", "H1": "P5", "F2": "P6", "H2": "P8", "LAUNCH": "P9a", "CUP_IN": "P9a", "ELLE_EYES_OPEN": "P9b", "SNAKE_COIL": "P8"}
    for k, p in want.items():
        if shot_of(EV[k]) != p:
            errs.append("%s (img %d) tombe en %s, attendu %s" % (k, EV[k], shot_of(EV[k]), p))
    # portees
    sh = LUI_BENT["shoulder_cam"]
    r1 = _dist(sh, LUI_BENT["palm_towel"]) / LUI_REACH
    r2 = _dist(LUI_SHOULDER_L, POT_PALM_RELEASE) / LUI_REACH
    old = _dist(LUI_SHOULDER_L, (-20, -20, 94)) / LUI_REACH
    for nm, r, lim in (("LUI -> torchon", r1, ARM_LIMIT["LUI_TOWEL"]), ("LUI palme du pot", r2, ARM_LIMIT["POT_PALM"])):
        (errs if r > lim else info).append("portee %s = %.1f %% (<= %d %%)" % (nm, 100 * r, 100 * lim))
    info.append("ancienne palme (-20,-20,94) = %.0f %% (FINAL : 92 %%)" % (100 * old))
    d_elle = _dist(ELLE_SHOULDER_R, (ZONE_D[0] - CUP_OD / 2, ZONE_D[1], TABLE_Z + 4.5))
    warns.append("portee ELLE -> D : mesure P iter.12 %.1f/%d = %.0f %% ; geometrie S0 %.1f cm = %.0f %% (> 90 %% : OUVERT, sonde Q0 ; "
                 "reco ELLE (-27,-40))" % (ELLE_REACH_D_MEASURED, ELLE_ARM, 100 * ELLE_REACH_D_MEASURED / ELLE_ARM, d_elle, 100 * d_elle / ELLE_ARM))
    # bond
    b = bond_params()
    info.append("bond : %.1f cm horiz, %.0f cm/s, vz %.0f, apex %.1f (img %.1f), passe x=32 a %.1f cm img %.1f" %
                (b["horiz_cm"], b["v_h"], b["vz"], b["apex"], b["f_apex"], b["z_pass"], b["f_pass"]))
    if abs(b["apex"] - SNAKE_APEX) > 1.0 or abs(b["z_pass"] - SNAKE_PASS_Z) > 1.5 or abs(b["f_pass"] - EV["PASS"]) > 1.0:
        errs.append("bond incoherent avec FINAL (apex %.1f/%d, passe %.1f/%d a img %.1f/%d)" %
                    (b["apex"], SNAKE_APEX, b["z_pass"], SNAKE_PASS_Z, b["f_pass"], EV["PASS"]))
    if abs(b["f_apex"] - 363.5) > 1.2:
        warns.append("apex a l'image %.1f (FINAL dit 363,5)" % b["f_apex"])
    # distance serpent / tete de LUI (centre-centre + surface), tete puis corps
    dmin, fmin, gmin, gbody = 1e9, None, 1e9, 1e9
    for f in range(EV["BEND0"], 381, 1):
        h = snake_flight_at(f)
        d = _dist(h, lui_head_at(f))
        if d < dmin:
            dmin, fmin = d, f
        gmin = min(gmin, d - LUI_HEAD_R - SNAKE_HEAD_R)
        for q in snake_trail(f):
            gbody = min(gbody, _dist(q, lui_head_at(f)) - LUI_HEAD_R - SNAKE_DIAM / 2)
    info.append("serpent/tete LUI : centre-centre min %.1f cm a img %s (FINAL ~26) ; ecart de surface tete %.1f / corps %.1f cm (>= %d)" %
                (dmin, fmin, gmin, gbody, MIN_GAP_SNAKE_PERSON))
    if min(gmin, gbody) < 6:
        errs.append("serpent trop pres de LUI : surface tete %.1f / corps %.1f < 6 cm" % (gmin, gbody))
    elif min(gmin, gbody) < MIN_GAP_SNAKE_PERSON:
        warns.append("serpent/LUI MARGINAL : surface tete %.1f / corps %.1f cm < %d (FINAL) ; modele : tete LUI r %d (hyp.), tete serpent r %d, "
                     "baisse lineaire 354-370 ; a trancher par la sonde Q0b (ne pas retarder BEND0)" % (gmin, gbody, MIN_GAP_SNAKE_PERSON, LUI_HEAD_R, SNAKE_HEAD_R))
    ge = min(_dist(q, ELLE_HEAD) - ELLE_HEAD_R - SNAKE_DIAM / 2 for f in range(EV["SNAKE_COIL"], EV["ELLE_EYES_OPEN"], 2) for q in snake_trail(f)[:1] + [snake_flight_at(f)])
    info.append("serpent/ELLE : ecart de surface min %.1f cm (>= %d)" % (ge, MIN_GAP_SNAKE_PERSON))
    if ge < MIN_GAP_SNAKE_PERSON:
        errs.append("serpent trop pres d'ELLE : %.1f cm" % ge)
    # tete dans la tasse : jeu
    jeu = (CUP_ID - 5.5) / 2
    info.append("tete Ø5,5 dans ouverture %.1f : jeu %.2f cm par cote" % (CUP_ID, jeu))
    # pot
    pr = (POT_REST_XYZ[0], POT_REST_XYZ[1])
    dc = _dist(pr, ZONE_C) - CUP_OD / 2 - POT_D / 2
    ex, ey = POT_L / 2, POT_D / 2                                    # pot couche, axe le long de x
    sx, sy = SPONGE_SIZE[0] / 2, SPONGE_SIZE[1] / 2
    gx = max(0, abs(pr[0] - SPONGE_REST[0]) - ex - sx)
    gy = max(0, abs(pr[1] - SPONGE_REST[1]) - ey - sy)
    ge2 = math.hypot(gx, gy)
    (info if dc >= 5 else errs).append("pot au repos : ecart a la tasse C %.1f cm (>= 5)" % dc)
    (info if ge2 >= 5 else warns).append("pot au repos : ecart a l'eponge %.1f cm (FINAL exige >= 5 ; y -26 donnerait %.0f)" % (ge2, ge2 + 2))
    fall = POT_PALM_RELEASE[2] - POT_LAND_XYZ[2]
    info.append("pot : vol %d img, chute %d cm (chute libre = %.1f img : trajectoire lancee, pas de chute libre)" %
                (POT_FLIGHT, fall, FPS * math.sqrt(2 * fall / G_CM)))
    if POT_FLIGHT != 8:
        errs.append("vol du pot %d img != 8" % POT_FLIGHT)
    # tabouret hors table, tete de serpent sort par y +30 en 10 img
    sx0 = STOOL["xy"][0] - STOOL["diam"] / 2
    (info if sx0 >= TABLE["x"][1] else errs).append("tabouret : x >= %g (table jusqu'a %d)" % (sx0, TABLE["x"][1]))
    if LUI_BENT["head"][2] > 110:
        errs.append("tete de LUI baissee > 1,10 m")
    # marges steno
    for shot, pts in KEY_POINTS.items():
        for nm, p in pts:
            q = project(CAMS[shot], p)
            if q is None:
                errs.append("%s/%s derriere la camera" % (shot, nm))
                continue
            ok = MARGIN_X[0] <= q[0] <= MARGIN_X[1] and MARGIN_Y[0] <= q[1] <= MARGIN_Y[1]
            (info if ok else warns).append("%s %-18s x %5.1f %%  y %5.1f %%%s" % (shot, nm, q[0], q[1], "" if ok else "  HORS marge x 8-92 / y 12-78"))
    return errs, warns, info


# ----------------------------------------------------------------------------------------------- SCAN des 10 fichiers
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["tasse_set.py", "tasse_trajectoires.py", "tasse_cam.py", "tasse_choreo.py", "tasse_faces.py", "tasse_jungle.py",
         "tasse_serpent.py", "tasse_build.py", "tasse_guide.py", "tasse_sound.py"]


def _ev_name_near(t_s):
    f = round(t_s * FPS)
    k = min(EV, key=lambda n: abs(EV[n] - f))
    return k, EV[k], f


def _assign(tree, name):
    for n in tree.body:
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name) and t.id == name:
                    return n
    return None


def _lit(node):
    try:
        return ast.literal_eval(node)
    except Exception:
        return None


def _entries(tree, name):
    """[(cle, valeur litterale, ligne)] d'un dict(...) / {...} / liste de tuples / liste module."""
    a = _assign(tree, name)
    if a is None:
        return []
    v = a.value
    out = []
    if isinstance(v, ast.Call):
        for kw in v.keywords:
            out.append((kw.arg, _lit(kw.value), kw.value.lineno))
    elif isinstance(v, ast.Dict):
        for k, val in zip(v.keys, v.values):
            out.append((_lit(k), _lit(val), val.lineno))
    elif isinstance(v, (ast.List, ast.Tuple)):
        for i, e in enumerate(v.elts):
            out.append((i, _lit(e), e.lineno))
    return out


def _fmt_t(x):
    if isinstance(x, tuple):
        return "(" + ", ".join("%g" % c for c in x) + ") s"
    return "%g s" % x


def _to_frames(x, even=False):
    def one(c):
        f = int(round(c * FPS))
        return f + (f & 1) if even else f
    return tuple(one(c) for c in x) if isinstance(x, tuple) else one(x)


def _fmt_fr(v):
    return "(" + "-".join(str(c) for c in v) + ") img" if isinstance(v, tuple) else "%d img" % v


def _ev(*names):
    return tuple(EV[n] for n in names) if len(names) > 1 else EV[names[0]]


# Cibles v4 : fichier -> variable -> {cle: (frames cible (int/tuple) | None = supprimer, etiquette)}
def _targets():
    E = EV
    D = DERIVED
    return {
        ("tasse_choreo.py", "T", True): {
            "reach": (E["ELLE_REACH"], "ELLE_REACH"), "slide0": (E["ELLE_LIFT"], "ELLE_LIFT"), "slide1": (E["CUP_AT_C"], "CUP_AT_C"),
            "wipe_d0": (E["WIPE_D0"], "WIPE_D0"), "wipe_d1": (E["WIPE_D1"], "WIPE_D1"), "lid_pop": (E["LID_POP"], "LID_POP"),
            "smile_peak": (E["SMILE_PEAK"], "SMILE_PEAK"), "pour0": (E["POUR0"], "POUR0"), "pour1": (E["POUR1"], "POUR1"),
            "see_pile": (E["SEE_PILE"], "SEE_PILE"), "grab": (E["SPONGE_GRAB"], "SPONGE_GRAB"), "windup": (E["WINDUP"], "WINDUP"),
            "hit": (E["F2"], "F2"), "nose0": (E["NOSE"], "NOSE"), "pinch": (E["PINCH"], "PINCH"), "headback": (E["HEADBACK"], "HEADBACK"),
            "sneeze": (E["H2"], "H2"), "release": (E["POT_RELEASE"], "POT_RELEASE"),
            "rim": (None, "SUPPRIMER (hasard v3 pot/serpent ; v4 : POT_REST 348)"),
            "push0": (E["CUP_LIFT0"], "CUP_LIFT0 (ELLE soulève la tasse)"), "push1": (E["CUP_BACK_D"], "CUP_BACK_D"),
            "end": (N, "N = 456"),
        },
        ("tasse_trajectoires.py", "EV", False): {
            "cup_lift": ((E["ELLE_REACH"], E["ELLE_LIFT"]), "ELLE_REACH->ELLE_LIFT"),
            "cup_move": ((E["ELLE_LIFT"], E["CUP_AT_C"]), "ELLE_LIFT->CUP_AT_C (milieu = F1 72)"),
            "cup_set": ((E["CUP_AT_C"], D["CUP_SET1"]), "CUP_AT_C->derive 94"),
            "wipe_D": ((E["WIPE_D0"], E["WIPE_D1"]), "WIPE_D0->WIPE_D1"), "crumb_off": (E["CRUMB_GONE"], "CRUMB_GONE"),
            "lid_pop": (E["LID_POP"], "LID_POP"), "lid_land": (D["LID_LAND"], "derive LID_LAND"),
            "pour_tilt": ((D["POUR_TILT0"], E["POUR0"]), "POUR_TILT0->POUR0"), "pour": ((E["POUR0"], E["POUR1"]), "POUR0->POUR1 (H1 180 au milieu)"),
            "pour_back": ((E["POUR1"], D["POUR_BACK1"]), "POUR1->derive 204"),
            "swipe_go": ((E["SPONGE_GRAB"], E["WINDUP"]), "SPONGE_GRAB->WINDUP"), "swipe": ((E["WINDUP"], E["F2"]), "WINDUP->F2 (coup a 252)"),
            "swipe_back": ((E["F2"], D["SWIPE_BACK1"]), "F2->derive 276"),
            "pile_off": ((D["PILE_OFF0"], D["PILE_OFF1"]), "derive 238-246"), "paste_on": (E["F2"], "F2"),
            "sneeze": (E["H2"], "H2"), "flight": (POT_FLIGHT, "vol du pot = 8 img (en img, pas en s)"),
            "rock": (None, "SUPPRIMER (equilibre sur le bord : v4)"), "tip": (None, "SUPPRIMER (bascule/billes : v4)"),
            "retrieve": (None, "SUPPRIMER (LUI ne reprend plus le pot)"),
            "cup_end_lift": ((E["CUP_LIFT0"], E["CUP_LIFT1"]), "CUP_LIFT0->CUP_LIFT1"),
            "cup_end_move": ((E["CUP_LIFT1"], E["CUP_BACK_D"]), "CUP_LIFT1->CUP_BACK_D"), "cup_end_set": ((E["CUP_BACK_D"], N), "CUP_BACK_D->456"),
        },
        ("tasse_serpent.py", "EV", False): {
            "appear": ((E["SNAKE_RISE0"], E["SNAKE_RISE1"]), "dressage P1 SNAKE_RISE0->RISE1 (le serpent est deja sur le poteau)"),
            "rise": (None, "SUPPRIMER (fusionne dans le dressage 36-60)"), "sway": (None, "balancement croissant AVANT 336 seulement : (60, 336)"),
            "recoil": (None, "SUPPRIMER (aucune reaction aux gaffes)"), "recoil_back": (None, "SUPPRIMER"), "tension": (None, "SUPPRIMER"),
            "windup": ((E["SNAKE_COIL"], E["SNAKE_LOCK"]), "enroulement tenu SNAKE_COIL->SNAKE_LOCK (recul vers L)"),
            "attack": (E["LAUNCH"], "LAUNCH"), "impact": (None, "SUPPRIMER (plus de choc pot/serpent)"), "in_cup": (E["CUP_IN"], "CUP_IN"),
            "tail_wag": ((E["CUP_IN"], E["SNAKE_OUT"]), "CUP_IN->SNAKE_OUT"), "leave_cup": (E["SNAKE_OUT"], "SNAKE_OUT"),
            "off_table": ((E["SNAKE_OUT1"], E["SNAKE_SLIDE1"]), "SNAKE_OUT1->SNAKE_SLIDE1"), "gone": (E["SNAKE_GONE"], "SNAKE_GONE"),
        },
        ("tasse_guide.py", "EXPECTED", False): {
            "F1": (E["F1"], "F1"), "H1": (E["H1"], "H1"), "F2": (E["F2"], "F2"), "H2": (E["H2"], "H2"),
            "hasard": (E["LAUNCH"], "LAUNCH 360 (hasard = alignement tasse ; tests +-2 img : 72,180,252,322,360,366,372)"),
        },
    }


def _scan_table(path, tree, rel, out):
    for (fname, var, even), table in _targets().items():
        if fname != rel:
            continue
        ents = {k: (v, ln) for k, v, ln in _entries(tree, var)}
        for k, (tgt, lab) in table.items():
            if k not in ents:
                continue
            v, ln = ents[k]
            if v is None or isinstance(v, str):
                continue
            if tgt is None:
                out.append((rel, ln, "%s.%s = %s" % (var, k, _fmt_t(v)), lab))
                continue
            cur = _to_frames(v, even) if k != "flight" else v
            if k == "flight":
                cur = int(round(v * FPS))
            if cur != tgt:
                out.append((rel, ln, "%s.%s = %s -> %s" % (var, k, _fmt_t(v), _fmt_fr(cur)), "%s = %s (%.2f s)" % (lab, _fmt_fr(tgt), (sum(tgt) / len(tgt) if isinstance(tgt, tuple) else tgt) / FPS)))


def _scan_shots(tree, rel, out):
    bnd = shot_bounds()
    if rel == "tasse_build.py":
        a = _assign(tree, "_BOUNDS")
        v = _lit(a.value) if a else None
        if v:
            cur = [int(round(x * FPS)) for x in v]
            want = [b[0] for b in bnd.values()] + [N]
            if cur != want:
                out.append((rel, a.lineno, "_BOUNDS = %s s (%d plans)" % (v, len(v) - 1), "plans en images %s (10 plans P1..P9a,P9b) ; lire tasse_times.shot_bounds()" % want))
        d = _assign(tree, "DESC")
        if d and isinstance(d.value, ast.List) and len(d.value.elts) != len(bnd):
            out.append((rel, d.lineno, "DESC : %d descriptions" % len(d.value.elts), "%d (ajouter P9a/P9b)" % len(bnd)))
    if rel in ("tasse_set.py",):
        a = _assign(tree, "SHOTS")
        v = _lit(a.value) if a else None
        if v:
            cur = {n: (int(round(x * FPS)), int(round(y * FPS))) for n, x, y in v}
            for n, (s0, s1) in cur.items():
                b = bnd.get(n)
                if b is None or (s0, s1) != (b[0], b[1]):
                    out.append((rel, a.lineno, "SHOTS %s = img %d-%d" % (n, s0, s1), "%s" % (("img %d-%d" % (b[0], b[1])) if b else "plan absent ; scinder en P9a/P9b")))
            out.append((rel, a.lineno, "SHOTS = liste en secondes (9 plans)", "tasse_times.shot_bounds() (images ; 10 plans)"))
    if rel == "tasse_choreo.py":
        a = _assign(tree, "SHOTS")
        v = _lit(a.value) if a else None
        if v:
            for n, (x, y) in v.items():
                b = bnd.get(n)
                if b is None or (int(round(x * FPS)), int(round(y * FPS))) != (b[0], b[1]):
                    out.append((rel, a.lineno, "SHOTS %s = img %d-%d" % (n, round(x * FPS), round(y * FPS)), "img %d-%d" % (b[0], b[1]) if b else "scinder P9 en P9a (344-408) + P9b (408-456)"))


def _scan_sound(tree, rel, out):
    if rel != "tasse_sound.py":
        return
    nm = {"lid": "lid", "powder": "powder", "sponge": "sponge", "sneeze": "sneeze", "pot_cup": "pot_land", "sigh": None}
    for k, v, ln in _entries(tree, "FALLBACK"):
        tgt = nm.get(k)
        if tgt is None:
            out.append((rel, ln, "FALLBACK[%s] = %s" % (k, v), "SUPPRIMER (le soupir n'existe plus en v4)"))
        elif v != SOUNDS[tgt]:
            out.append((rel, ln, "FALLBACK[%s] = %s" % (k, v), "SOUNDS[%s] = %d" % (tgt, SOUNDS[tgt])))
    a = _assign(tree, "SOUNDS")
    if a and isinstance(a.value, ast.Dict):
        cur = [_lit(k) for k in a.value.keys]
        if set(cur) != set(SOUNDS):
            out.append((rel, a.lineno, "SOUNDS = %s (6 sons)" % cur, "9 sons %s" % list(SOUNDS)))


# regles par ligne : (fichier, regex, description actuelle, valeur a adopter)
LINE_RULES = [
    ("tasse_set.py", r"TABLE_Z.*=.*0\.70", "TABLE_Z = 0,70 m", "TABLE_Z = tasse_times.TABLE_Z / 100 = 0,72 m"),
    ("tasse_set.py", r'O\["WALL"\]', "WALL construit", "retirer WALL (vue degagee) ; FLOOR reduit"),
    ("tasse_set.py", r"CAM_MAIN = \(0\.0, 1\.50, 1\.20\)", "CAM_MAIN = (0, 1,50, 1,20)", "CAMS['P1'] pos (30,150,120) cible (15,-50,98) 40 mm"),
    ("tasse_cam.py", r'"CAM_P1": \(Vector\(\(0\.45, 1\.50, 1\.20\)\), Vector\(\(0\.00, -0\.50, 0\.98\)\), 48', "P1 pos (45,150,120) cible (0,-50,98) 48 mm", "pos (30,150,120) cible (15,-50,98) 40 mm"),
    ("tasse_cam.py", r'"CAM_P8": \(Vector\(\(0\.00, 1\.10, 1\.85\)\), Vector\(\(0\.00, -0\.25, 0\.92\)\), 38', "P8 cible x = 0", "cible (10,-25,92) 38 mm (decalage +10 cm en x)"),
    ("tasse_cam.py", r'"CAM_P9": \(Vector\(\(0\.10, 1\.45, 1\.22\)\)', "P9 pos (10,145,122) cible (0,-50,100) 60 mm", "P9a pos (18,95,130) cible (18,-50,95) 30 mm"),
    ("tasse_cam.py", r'"CAM_P9B"', "P9B insert tasse pos (-12,52,102) 42 mm", "SUPPRIMER ; P9b pos (0,85,115) cible (0,-50,112) 50 mm (2 personnes)"),
    ("tasse_cam.py", r"clip_end = 0\.05, 20\.0", "clip_end = 20 m", "clip_end = tasse_times.CLIP_END_M = 60"),
    ("tasse_cam.py", r'"P9": "CAM_P9"', "SHOT_CAM : P9 seul", "SHOT_CAM : P9a -> CAM_P9a, P9b -> CAM_P9b"),
    ("tasse_cam.py", r'"CAM_P9": 400, "CAM_P9B": 420', "TEST_FRAME P9 400 / P9B 420", "P9a 376 (en vol) / P9b 420"),
    ("tasse_cam.py", r"for n, a, b in S\.SHOTS", "plages via S.SHOTS en secondes", "tasse_times.shot_bounds()"),
    ("tasse_jungle.py", r"RAIL_Y, RAIL_TOP, RAIL_MID = 1\.25, 0\.80, 0\.42", "balustrade y +1,25 m, h 0,80", "RAIL_Y = 0,86 (plan y -86), RAIL_TOP = RAIL_H/100 = 1,00 ; RAIL_MID 0,50"),
    ("tasse_jungle.py", r"TRUNK_SNAKE = Vector", "tronc/poteau du serpent (-0,78; 1,55) a GAUCHE", "poteau (74,-86) -> Blender (0,74; 0,86), h 1,00 (DROITE ; derriere LUI)"),
    ("tasse_serpent.py", r"^BODY_R = 0\.045", "rayon du corps 4,5 cm (Ø9)", "SNAKE_DIAM/200 = 0,025 (Ø5)"),
    ("tasse_serpent.py", r"^IMPACT = Vector", "IMPACT du pot sur le serpent", "SUPPRIMER (plus de choc)"),
    ("tasse_serpent.py", r"^CUP_C = Vector\(\(-0\.20, 0\.05, 0\.79\)\)", "bouche de tasse z 0,79", "W_m(SNAKE_ARRIVE) = (-0,20; 0,05; 0,81)"),
    ("tasse_serpent.py", r"^CUP_INSIDE = Vector\(\(-0\.20, 0\.05, 0\.745\)\)", "fond de tasse z 0,745", "0,81 - 0,06 (plonge de 6 cm) = 0,75"),
    ("tasse_serpent.py", r"^RAIL_Z = 0\.87", "corps pose sur la lisse z 0,87", "poteau h 1,00 : tete au repos z 1,00-1,15"),
    ("tasse_serpent.py", r"^HB = V\(", "tete d'attaque HB (-0,02; 1,22; 1,65)", "L = W_m(SNAKE_L) = (0,83; 0,94; 1,12) + trajectoire du bond"),
    ("tasse_serpent.py", r"^T0_REST = V\(", "queue au repos (-0,85; 1,25)", "3 spires Ø14 sur le poteau (74,-86)"),
    ("tasse_trajectoires.py", r"^HELD = Vector", "pot tenu en (22,-18,95)", "pot colle a lui_L (P) ; palme du lacher (-14,-26,92)"),
    ("tasse_trajectoires.py", r'"PUFF_CUP"', "PUFF_CUP", "SUPPRIMER (v4)"),
    ("tasse_trajectoires.py", r'"PUFF_POP": \(5\.2', "PUFF_POP 5,2 s", "LID_POP 128 img (5,33 s)"),
    ("tasse_trajectoires.py", r'"PUFF_WIPE": \(10\.15', "PUFF_WIPE 10,15 s", "F2 252 img (10,5 s)"),
    ("tasse_trajectoires.py", r'"PUFF_NOSE": \(11\.1', "PUFF_NOSE 11,1 s", "PUFF_NOSE0 266 img / NOSE 264"),
    ("tasse_trajectoires.py", r'"PUFF_SNEEZE": \(12\.7, 14\.3', "PUFF_SNEEZE 12,7-14,3 s", "H2 322 -> CLOUD_ELLE 330 (nuage sur ELLE) -> ~346"),
    ("tasse_trajectoires.py", r'\("coup", 240\), \("vol", 310\), \("equilibre", 330\), \("vide", 365\), \("reprise", 400\)', "images de test 240/310/330/365/400", "252 / 326 / 334 / 372 / 426 (F2, POT_RELEASE, POT_LAND, CUP_IN, CUP_LIFT0)"),
    ("tasse_choreo.py", r"^TABLE_Z = 0\.74", "TABLE_Z = 0,74", "tasse_times.TABLE_Z / 100 = 0,72"),
    ("tasse_choreo.py", r"fr\(v, even=False\)", "EVENTS : images possiblement IMPAIRES", "images paires = tasse_times.EV (fr(even=True))"),
    ("tasse_choreo.py", r'"laugh", 15\.6', "rire a 15,6 s", "LAUGH0 416 img (17,33 s) -> LAUGH1 446"),
    ("tasse_choreo.py", r"fr\(15\.6\), fr\(T\[\"end\"\]\), fr\(16\.4\)", "2e sourire d'ELLE 15,6-19,0, pic 16,4 s", "rire LAUGH0 416 -> LAUGH1 446 (yeux ouverts a 410)"),
    ("tasse_choreo.py", r"\(-0\.20, -0\.20, z \+ 0\.20\)", "palme du lacher (-20,-20,94)", "(-14,-26,92) = POT_PALM_RELEASE (82 % de 58 contre 92 %)"),
    ("tasse_choreo.py", r"fr\(1\.7\)|fr\(4\.6\)|fr\(15\.2\)", "litteral fr(1.7 / 4.6 / 15.2)", "convertir en EV : voir tasse_times (nearest : fr(1.7)=img 40, fr(4.6)=110, fr(15.2)=364 -> LUI_LOOK_ELLE 334/BEND0 354)"),
    ("tasse_choreo.py", r"^ell = |    ell = \(-0\.30, -0\.42, 1\.18\)", "tete d'ELLE (-30,-42,118)", "ELLE_HEAD = (-30,-50,122) (hyp. a recaler sur le rig)"),
    ("tasse_choreo.py", r"\(16\.0, \(0\.12, -0\.30, z \+ 0\.10\)\)|\(15\.0, 8\.0\), \(18\.0, 6\.0\)|\(15\.0, -15\.0\), \(18\.0, -15\.0\)", "repères de canaux LUI a 15,0/16,0/18,0 s", "images de tasse_times (lean 0->62 de BEND0 354 a BEND1 370, yaw -> +85, remonte RISE0 378 -> RISE1 394)"),
    ("tasse_build.py", r"^TABLE_Z, CAM_MAIN = 0\.70", "TABLE_Z = 0,70", "0,72 (tasse_times)"),
    ("tasse_build.py", r"for _i in range\(9\)", "9 plans", "boucle sur tasse_times.shot_bounds() (10 plans)"),
    ("tasse_build.py", r'ORDER = \["P%d" % i for i in range\(1, 10\)\]', "ORDER P1..P9", "ORDER = list(tasse_times.SHOTS) (P1..P8, P9a, P9b)"),
    ("tasse_build.py", r'SHOTS\["P9"\]', "SHOTS['P9'] (dernier plan)", "SHOTS['P9b'] (fin = 455)"),
    ("tasse_guide.py", r'^    "P8": \("Vue haute : atchoum', "texte P8 v3 (pot sur le bord, se vide)", "v4 : pot lache a gauche, nuage sur ELLE, serpent enroule, torchon sur le tabouret ; negatif : no bite/no blood/no gore"),
    ("tasse_guide.py", r'^    "P9": \("Fin', "texte P9 unique", "P9a (large : baisse, bond, tasse) + P9b (moyen : ELLE ouvre les yeux, rire, boucle)"),
    ("tasse_sound.py", r"DUR = 44100, 24, 19\.0|SR, FPS, DUR = 44100, 24, 19\.0", "DUR = 19.0 (litteral)", "N / FPS = tasse_times.N / tasse_times.FPS (= 19,0, a lire)"),
]
LINE_RULES = [r for r in LINE_RULES if r[0] != "tasse_choreo.py" or "^ell" not in r[1]]


def scan():
    """[(fichier, ligne, valeur actuelle, valeur a adopter)] : n'ecrit JAMAIS dans les fichiers scannes."""
    out = []
    for rel in FILES:
        path = os.path.join(HERE, rel)
        if not os.path.exists(path):
            out.append((rel, 0, "fichier absent", "a creer / ignorer"))
            continue
        src = open(path, encoding="utf-8").read()
        lines = src.splitlines()
        try:
            tree = ast.parse(src)
        except SyntaxError as e:
            out.append((rel, e.lineno or 0, "syntaxe illisible", str(e)))
            continue
        if "tasse_times" not in src:
            out.append((rel, 1, "pas d'import de tasse_times", "from studio_spring import tasse_times as TT"))
        _scan_table(path, tree, rel, out)
        _scan_shots(tree, rel, out)
        _scan_sound(tree, rel, out)
        for f, rx, cur, adopt in LINE_RULES:
            if f != rel:
                continue
            c = re.compile(rx)
            for i, ln in enumerate(lines, 1):
                if c.search(ln):
                    out.append((rel, i, cur, adopt))
                    break
        if rel == "tasse_set.py":
            for obj in ("STOOL", "TOWEL"):
                if obj not in src:
                    out.append((rel, 1, "objet %s absent" % obj, "ajouter %s : %s" % (obj, STOOL if obj == "STOOL" else TOWEL)))
        if rel == "tasse_serpent.py" and "snake_events" in src and "tasse_times" not in src:
            ln = next((i for i, l in enumerate(lines, 1) if "def snake_events" in l), 1)
            out.append((rel, ln, "snake_events() noms v3 (appear, attack, impact...)", "noms de tasse_times (SNAKE_COIL, SNAKE_LOCK, LAUNCH, PASS, CUP_IN, SNAKE_DAZED0, SNAKE_OUT, SNAKE_OUT1, SNAKE_SLIDE1, SNAKE_GONE)"))
        if rel == "tasse_faces.py" and not any(r[0] == rel for r in out if r[2] != "pas d'import de tasse_times"):
            out.append((rel, 1, "aucun litteral de temps (frames passees par tasse_choreo)", "rien a changer, sauf budget visage <= 3 s cumulees et import tasse_times"))
    return out


def print_scan(rows):
    cur = None
    for f, ln, a, b in sorted(rows, key=lambda r: (FILES.index(r[0]) if r[0] in FILES else 99, r[1])):
        if f != cur:
            print("\n== %s" % f)
            cur = f
        print("  %s:%d | actuel : %s | adopter : %s" % (f, ln, a, b))
    print("\n%d desaccord(s) dans %d fichier(s) sur %d" % (len(rows), len({r[0] for r in rows}), len(FILES)))


def main(argv):
    if "--hash" in argv:
        print(times_hash())
        return 0
    if "--print" in argv:
        for e in events():
            print("%4d  %6.3f s  %-4s %s" % (e["frame"], e["t"], e["shot"], e["name"]))
        for n, (a, b, l) in shot_bounds().items():
            print("%-4s %3d-%3d (%d)" % (n, a, b, l))
        return 0
    rc = 0
    if "--scan" not in argv:
        errs, warns, info = check_internal()
        print("tasse_times %s hash %s | FPS %d N %d TABLE_Z %d" % (VERSION, times_hash(), FPS, N, TABLE_Z))
        for s in info:
            print("  ok    " + s)
        for s in warns:
            print("  AVERT " + s)
        for s in errs:
            print("  ERREUR " + s)
        print("coherence interne : %d erreur(s), %d avertissement(s)" % (len(errs), len(warns)))
        rc = 1 if errs else 0
    rows = scan()
    print_scan(rows)
    if "--strict" in argv and rows:
        rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
