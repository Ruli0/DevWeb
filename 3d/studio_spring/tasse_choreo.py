"""tasse_choreo (iter.13, agent P, v5) : poses d'ELLE (Mila/Spring) et de LUI (Phil) pour « La tasse ».

SOURCE UNIQUE des temps et positions : `studio_spring/tasse_times.py` (TT). Aucun litteral de temps ici (images PAIRES = TT.EV).
Convention d'ecran (TT) : ELLE a GAUCHE, LUI a DROITE. Le code pense en repere PLAN (m : x droite ecran, y vers camera, z haut) ; chaque
point passe par `B()` = TT.W_m (x, -y, z) avant d'aller dans bpy. Les rigs restent en yaw 0 (ils regardent -Y Blender = la camera).
Consequence de la symetrie : la main ANATOMIQUE tournee vers le centre de la table est l'inverse de iter.12 ; le code garde des ROLES
(L = main cote centre, R = main cote exterieur, pour ELLE ET LUI) et `RIGSIDE` les traduit en 'L'/'R' du rig.

Roles dans choreo_tracks.json (positions MONDE Blender, m, a CHAQUE image) :
  elle_R = main d'ELLE qui glisse la tasse / prend l'eponge (cote D) ; elle_L = main d'ELLE qui essuie a gauche
  lui_L  = main de LUI qui tient le POT, puis le TORCHON (et s'essuie) ; lui_R = main libre/couvercle (pince le nez)
API : build_all(ns_elle, ns_lui) ; events() ; shot_frames() ; probe_q0(...) ; probe_q0b(...)
Test (Workbench 360x640 seulement, jamais Cycles) : python studio_spring/tasse_choreo.py --test [--q0] [--render-only] [--frames a,b]
"""
from __future__ import annotations

import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import bpy
from mathutils import Matrix, Vector

from studio_spring import tasse_times as TT

FPS = TT.FPS
N_FRAMES = TT.N
EV = TT.EV
TABLE_Z = TT.TABLE_Z / 100.0
CM = 0.01
ELLE_FEET = tuple(c * CM for c in TT.ELLE_FEET)
LUI_FEET = tuple(c * CM for c in TT.LUI_FEET)
D = tuple(c * CM for c in TT.ZONE_D)
C = tuple(c * CM for c in TT.ZONE_C)
SPONGE_XY = tuple(c * CM for c in TT.SPONGE_REST)
CUP_R, CUP_H = TT.CUP_OD * CM / 2, TT.CUP_H * CM
LUI_SCALE = TT.LUI_SCALE
CUP_HAND_GAP = 0.025                 # +2,5 cm entre la paume et le flanc de la tasse pendant la glissade (penetration doigts)
RIGSIDE = {"L": "R", "R": "L"}       # role (centre/exterieur) -> cote du rig (symetrie ecran)
OUT_TRACKS = os.path.join(ROOT, "out", "tasse", "choreo_tracks.json")
OUT_EVENTS = os.path.join(ROOT, "out", "tasse", "anim_events.json")
BASE_BLEND = os.path.join(ROOT, "out", "tasse", "tasse_base_%s.blend" % TT.times_hash())


def B(p):
    """Point/vecteur PLAN (m) -> Blender (m) : (x, -y, z) (= TT.W_m en metres)."""
    return (p[0], -p[1], p[2])


def sec(name):
    return EV[name] / float(FPS)


def fr(name_or_t):
    """Image paire d'un evenement (nom) ou d'un instant en secondes (arrondi pair)."""
    f = EV[name_or_t] if isinstance(name_or_t, str) else int(round(name_or_t * FPS))
    return f + (f & 1)


def shot_frames():
    return {k: (a, b) for k, (a, b, _l) in TT.shot_bounds().items()}


def events():
    """[{name, frame, t, shot}] = TT.events() (images paires, noms de TT.EV)."""
    return TT.events()


def _upd():
    bpy.context.view_layer.update()


def _smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


class Chan:
    """Canal interpole par morceaux (smoothstep) : points [(t_s, valeur ou tuple)]."""

    def __init__(self, pts):
        self.pts = sorted(pts, key=lambda p: p[0])

    def __call__(self, t):
        p = self.pts
        if t <= p[0][0]:
            return p[0][1]
        if t >= p[-1][0]:
            return p[-1][1]
        for (t0, a), (t1, b) in zip(p, p[1:]):
            if t0 <= t <= t1:
                u = _smooth((t - t0) / max(t1 - t0, 1e-6))
                if isinstance(a, (tuple, list)):
                    return tuple(x + (y - x) * u for x, y in zip(a, b))
                return a + (b - a) * u


# ------------------------------------------------------------------ acteurs
def place_actors(ns_elle, ns_lui):
    from studio_spring import import_phil, pose
    rig = ns_elle.rig
    pose.apply(rig, "idle_stand")
    rest = rig.matrix_world @ rig.pose.bones["master"].matrix.copy()
    fx, fy, _ = B((ELLE_FEET[0], ELLE_FEET[1], 0.0))
    pose.set_bone_world(rig, "master", Matrix.Translation((fx, fy, 0.0)) @ rest)         # yaw 0 : ELLE regarde la camera (-Y)
    lx, ly, _ = B((LUI_FEET[0], LUI_FEET[1], 0.0))
    import_phil.place(ns_lui, (lx, ly, 0.0), 0.0)
    ns_lui.rig.scale = (LUI_SCALE,) * 3
    _upd()


# ================================================================== ELLE
def _place(ns, role, pt, nrm, f0, f1, fdir=(0, 0, 1), kind="push_flat", amount=1.0, gap=3.0):
    from studio_spring import anim_hands
    return anim_hands.place_palm(ns, RIGSIDE[role], B(pt), B(nrm), f0, f1, finger_dir=B(fdir), gap_mm=gap, kind=kind, amount=amount)


def _seq(ns, role, pts, f_bounds, nrm, **kw):
    """Segments successifs de `role` : pts[i] atteint a f_bounds[i+1] (f_bounds de longueur len(pts)+1, images paires)."""
    for i, p in enumerate(pts):
        _place(ns, role, p, nrm, f_bounds[i], f_bounds[i + 1], **kw)


def build_elle(ns, table_z=TABLE_Z):
    """ELLE : essuie a gauche (role L), glisse la tasse D->C par le flanc (role R, plan B), essuie D, eponge, coup, figee mains sur les yeux
    (ELLE_EYES_SHUT -> ELLE_EYES_OPEN), repose les mains, repousse la tasse C->D (CUP_LIFT0 -> CUP_BACK_D)."""
    from studio_spring import anim_scene
    z = table_z
    up = (0, 0, 1)
    rep = {}
    xr = CUP_R + 0.004 + CUP_HAND_GAP
    hz = z + 0.05
    head = tuple(c * CM for c in TT.ELLE_HEAD)
    with anim_scene._authoring(ns):
        # --- P1 : main L essuie a plat, a gauche
        _place(ns, "L", (-0.42, -0.14, z), up, 0, 2, fdir=(0, 1, 0))
        _seq(ns, "L", [(-0.32, -0.14, z), (-0.42, -0.14, z), (-0.32, -0.14, z), (-0.40, -0.14, z)], [2, 14, 26, 38, fr("ELLE_REACH")], up, fdir=(0, 1, 0))
        # --- P2 : main R passe au-dessus, accroche le flanc +x de la tasse (decalee de +2,5 cm), tire D->C
        _place(ns, "R", (D[0] + 0.02, D[1] - 0.14, z + 0.20), (1, 0, 0), 0, fr("ELLE_REACH") - 8, kind="open", amount=0.6)
        r1 = _place(ns, "R", (D[0] + xr, D[1], hz), (1, 0, 0), fr("ELLE_REACH") - 8, fr("ELLE_LIFT"), kind="push_flat")
        rep["reach_flank"] = dict(dist_mm=r1["distance_mm"], pen_mm=r1["penetration_mm_est"])
        r2 = _place(ns, "R", (C[0] + xr, C[1], hz), (1, 0, 0), fr("ELLE_LIFT"), fr("CUP_AT_C"), kind="push_flat")
        rep["slide"] = dict(dist_mm=r2["distance_mm"], pen_mm=r2["penetration_mm_est"], wrist_end=r2["wrist_end"])
        # essuie D (miette) : 2 allers-retours entre WIPE_D0 et WIPE_D1
        _place(ns, "R", (D[0] - 0.03, D[1], z), up, fr("CUP_AT_C"), fr("WIPE_D0"), fdir=(0, 1, 0), kind="open", amount=0.8)
        wb = [fr("WIPE_D0"), fr("CRUMB_GONE"), fr("WIPE_D1") - 8, fr("WIPE_D1")]
        _seq(ns, "R", [(0.06, D[1], z), (-0.03, D[1], z), (0.05, D[1], z)], wb, up, fdir=(0, 1, 0), kind="open", amount=0.8)
        # --- P6 : prend l'eponge (SEE_PILE -> SPONGE_GRAB), arme (WINDUP), coup (F2), recul (SWIPE_BACK1)
        _place(ns, "R", (SPONGE_XY[0], SPONGE_XY[1], z + 0.06), (0, 0, 1), fr("SEE_PILE"), fr("SPONGE_GRAB"), fdir=(0, 1, 0), kind="cloth", amount=0.8)
        _place(ns, "R", (-0.30, -0.22, z + 0.16), (-1, 0, 0), fr("SPONGE_GRAB"), fr("WINDUP"), kind="cloth", amount=0.8)
        r3 = _place(ns, "R", (0.16, -0.30, z + 0.17), (-1, 0, 0), fr("WINDUP"), fr("F2"), kind="cloth", amount=0.8)
        rep["sponge_hit"] = dict(wrist_end=r3["wrist_end"])
        _place(ns, "R", (-0.20, -0.30, z + 0.20), (-1, 0, 0), fr("F2"), fr("SWIPE_BACK1"), kind="cloth", amount=0.5)
        # --- ELLE FIGEE : dos des mains sur les yeux (nuage a CLOUD_ELLE) de ELLE_EYES_SHUT a ELLE_EYES_OPEN
        eye_y = head[1] + 0.13                                                                     # devant le visage (+y plan = camera)
        for role, dx in (("R", 0.045), ("L", -0.045)):
            _place(ns, role, (head[0] + dx, eye_y, head[2] - 0.02), (0, 1, 0), fr("POT_RELEASE"), fr("ELLE_EYES_SHUT"), fdir=(0, 0, 1), kind="open", amount=0.4)
        # figee : aucune cle bougee jusqu'a ELLE_EYES_OPEN
        for role, dx in (("R", 0.045), ("L", -0.045)):
            _place(ns, role, (head[0] + dx, eye_y, head[2] - 0.02), (0, 1, 0), fr("ELLE_EYES_SHUT"), fr("ELLE_EYES_OPEN") - 2, fdir=(0, 0, 1), kind="open", amount=0.4)
            _place(ns, role, (head[0] + dx * 1.6, eye_y - 0.05, z + 0.12), (0, 1, 0), fr("ELLE_EYES_OPEN") - 2, fr("LAUGH0") + 4, fdir=(0, 0, 1), kind="open", amount=0.3)
        # --- fin : repousse la tasse C->D du flanc -x (CUP_LIFT0 -> CUP_BACK_D)
        _place(ns, "R", (C[0] - xr + 0.0, C[1] - 0.12, z + 0.18), (-1, 0, 0), fr("LAUGH0") + 4, fr("CUP_LIFT0") - 4, kind="open", amount=0.6)
        _place(ns, "R", (C[0] - xr, C[1], hz), (-1, 0, 0), fr("CUP_LIFT0") - 4, fr("CUP_LIFT0"), kind="push_flat")
        _place(ns, "R", (D[0] - xr, D[1], hz), (-1, 0, 0), fr("CUP_LIFT0"), fr("CUP_BACK_D"), kind="push_flat")
        _place(ns, "R", (D[0] - 0.12, D[1] - 0.20, z + 0.12), (-1, 0, 0), fr("CUP_BACK_D"), N_FRAMES - 2, kind="open", amount=0.3)
    bpy.context.scene.frame_end = N_FRAMES - 1
    return rep


def build_smile_elle(ns):
    from studio_spring import anim_smile
    pk = fr("SMILE_PEAK")
    a = anim_smile.build_smile(ns, pk - 14, pk + 30, pk, intensity=0.35, fall=12)        # sourire vers LUI (cause de H1)
    l0, l1 = fr("LAUGH0"), fr("LAUGH1")
    b = anim_smile.build_smile(ns, fr("ELLE_EYES_OPEN"), l1 + 10, l0 + 8, intensity=0.5, fall=l1 - l0 - 8)   # rire (sans dents : Smile 1)
    return dict(smile1=a["frames"][:2], smile2=b["frames"][:2])


def _lui_head_plan():
    return tuple(c * CM for c in TT.LUI_HEAD)


def build_gaze_elle(ns, table_z=TABLE_Z, seed=3):
    """Regards d'ELLE (clamp 26 deg par anim_gaze). Jamais le serpent (derriere eux)."""
    from studio_spring import anim_gaze
    z = table_z
    lui = _lui_head_plan()
    away = (-0.80, -0.20, 1.10)                                   # tete detournee (mains sur les yeux)
    tg = [(0, (-0.40, -0.14, z)),
          (fr("ELLE_REACH") - 8, (D[0], D[1], z + 0.06)),         # voit la miette
          (fr("ELLE_LIFT"), (D[0], D[1], z + 0.05)),
          (fr("CUP_AT_C"), (C[0], C[1], z + 0.05)),
          (fr("WIPE_D0"), (D[0], D[1], z)),
          (fr("WIPE_D1"), lui),
          (fr("LID_POP"), lui), (fr("SMILE_PEAK"), lui),
          (fr("POUR1"), (D[0], D[1], z + 0.04)),
          (fr("SEE_PILE"), (D[0], D[1], z + 0.02)),
          (fr("SPONGE_GRAB"), (SPONGE_XY[0], SPONGE_XY[1], z)),
          (fr("WINDUP"), (D[0], D[1], z + 0.02)),
          (fr("F2"), (0.22, -0.34, z + 0.25)),
          (fr("LUI_LOOK_TOWEL_1"), lui), (fr("NOSE"), lui), (fr("H2"), lui),
          (fr("CLOUD_ELLE"), away),
          (fr("ELLE_EYES_OPEN"), lui),
          (fr("CUP_LIFT0") - 6, (C[0], C[1], z + 0.05)),
          (fr("CUP_BACK_D"), lui)]
    info = anim_gaze.build_gaze(ns, 0, N_FRAMES - 2, [(f, B(p)) for f, p in tg], blink=True, saccades=True, head_follow=0.5, seed=seed)
    return info


# ================================================================== LUI (Phil)
PALM_BACK = 0.10          # poignet = paume - 0,10 m le long des doigts


def _lui_specs(z):
    """Canaux de LUI (plan, m ; t en s). L = main cote centre (pot puis torchon), R = main exterieure (couvercle puis nez)."""
    s = sec
    pot0 = (0.11, -0.24, z + 0.08)
    pot1 = (0.10, -0.30, z + 0.26)
    towel = tuple(c * CM for c in TT.LUI_BENT["palm_towel"])
    rel = tuple(c * CM for c in TT.POT_PALM_RELEASE)
    face = (0.32, -0.40, 1.36)                                      # devant son visage debout (torchon)
    lp = Chan([(0.0, (pot0[0] - 0.04, pot0[1], pot0[2])), (1.0, (pot1[0] - 0.04, pot1[1], pot1[2])), (s("LID_POP"), (pot1[0] - 0.04, pot1[1], pot1[2])),
               (s("SMILE_PEAK"), (0.10, -0.30, z + 0.22)),
               (s("POUR0"), (0.02, -0.18, z + 0.26)), (s("H1"), (0.02, -0.12, z + 0.20)), (s("POUR1"), (0.12, -0.30, z + 0.20)),
               (s("HEADBACK") - 1.0, (0.28, -0.34, z + 0.12)),
               (s("H2") - 0.1, (0.22, -0.28, z + 0.14)),                       # arme le jet
               (s("POT_RELEASE"), rel),                                         # lache : palme (-14,-26,92) (82 % de la portee)
               (s("POT_RELEASE") + 0.3, (-0.22, -0.28, 0.90)),
               (s("POT_LAND") + 0.2, (0.20, -0.30, 0.86)),                      # bras revient le long du corps
               (s("BEND1") - 0.1, (0.55, -0.36, 0.62)),
               (s("TOWEL_GRAB"), towel),
               (s("RISE0") + 0.2, (0.60, -0.38, 0.70)),
               (s("RISE1"), face),
               (s("DAB0"), face), (s("DAB0") + 0.4, (face[0] + 0.03, face[1], face[2] - 0.02)),
               (s("DAB0") + 0.8, (face[0] - 0.03, face[1], face[2])), (s("DAB1"), face),
               (s("LAUGH1"), (0.34, -0.34, 1.05)), (s("CUP_BACK_D"), (0.34, -0.34, 0.95))])
    lroll = Chan([(0.0, 0.0), (s("POUR0") - 0.4, 0.0), (s("POUR0") + 0.2, 100.0), (s("H1"), 110.0), (s("POUR1"), 0.0)])
    rp = Chan([(0.0, (pot0[0] + 0.05, pot0[1], pot0[2])), (1.0, (pot1[0] + 0.03, pot1[1], pot1[2] + 0.07)),
               (s("LID_POP") - 0.45, (pot1[0] + 0.03, pot1[1], pot1[2] + 0.07)),
               (s("LID_POP") - 0.35, (pot1[0] + 0.04, pot1[1], pot1[2] + 0.075)), (s("LID_POP") - 0.25, (pot1[0] + 0.03, pot1[1], pot1[2] + 0.07)),
               (s("LID_POP"), (0.20, -0.32, z + 0.55)),
               (s("LID_POP") + 0.6, (0.28, -0.34, z + 0.40)),
               (s("POUR0"), (0.22, -0.34, z + 0.30)),
               (s("POUR1"), (0.26, -0.34, z + 0.14)),
               (s("NOSE"), (0.30, -0.36, z + 0.12)),
               (s("PINCH"), (0.30, -0.42, z + 0.50)),
               (s("HEADBACK"), (0.30, -0.42, z + 0.52)),
               (s("H2") - 0.1, (0.30, -0.42, z + 0.52)),
               (s("H2") + 0.3, (0.40, -0.36, z + 0.20)),
               (s("BEND0"), (0.42, -0.34, 0.80)),
               (s("BEND1"), (0.42, -0.40, 0.62)),
               (s("RISE1"), (0.42, -0.36, 0.80)),
               (s("LAUGH1"), (0.40, -0.34, 0.90))])
    rroll = Chan([(0.0, 0.0), (s("PINCH") - 0.3, 0.0), (s("PINCH"), 60.0), (s("H2") + 0.3, 60.0), (s("H2") + 0.9, 0.0)])
    lean = Chan([(0.0, 6.0), (1.0, 10.0), (s("LID_POP") - 0.2, 12.0), (s("LID_POP") + 0.2, 2.0),
                 (s("POUR0"), 14.0), (s("H1"), 18.0), (s("POUR1"), 12.0),
                 (s("SEE_PILE"), 22.0), (s("F2") - 0.2, 24.0), (s("F2") + 0.2, 14.0),
                 (s("PINCH"), 14.0), (s("HEADBACK"), 4.0), (s("H2") - 0.05, 2.0), (s("H2") + 0.15, 28.0), (s("H2") + 1.0, 10.0),
                 (s("BEND0"), 6.0), (s("BEND1"), float(TT.LUI_BENT["lean"])), (s("RISE0"), float(TT.LUI_BENT["lean"])),
                 (s("RISE1"), 8.0), (s("LAUGH1"), 6.0), (19.0, 6.0)])
    yaw = Chan([(0.0, 0.0), (s("SMILE_PEAK") - 0.2, 0.0), (s("SMILE_PEAK") + 0.6, -22.0), (s("POUR1"), -22.0), (s("SEE_PILE"), -8.0),
                (s("F2"), -8.0), (s("LUI_LOOK_TOWEL_1") + 0.2, 20.0), (s("NOSE"), 0.0), (s("H2") - 0.1, 0.0), (s("H2") + 0.15, -30.0),
                (s("LUI_LOOK_ELLE"), -20.0), (s("BEND0") - 0.2, 5.0), (s("BEND1"), float(TT.LUI_BENT["yaw"])), (s("RISE0"), float(TT.LUI_BENT["yaw"])),
                (s("RISE1"), 0.0), (19.0, 0.0)])
    towel_xyz = (TT.STOOL["xy"][0] * CM, TT.STOOL["xy"][1] * CM, TT.TOWEL["top_z"] * CM)
    ell = tuple(c * CM for c in TT.ELLE_HEAD)
    lid_xyz = (0.10, -0.30, z + 0.34)
    look = Chan([(0.0, (0.10, -0.15, z + 0.20)), (1.0, lid_xyz), (s("LID_POP") - 0.1, lid_xyz), (s("LID_POP") + 0.1, (0.20, -0.32, z + 0.60)),
                 (s("LID_POP") + 0.5, (0.0, 1.5, 1.45)),
                 (s("SMILE_PEAK") + 0.2, ell), (s("POUR1") + 0.1, ell),
                 (s("POUR1") + 0.4, (D[0], D[1], z + 0.03)),
                 (s("SEE_PILE") + 0.5, (-0.25, -0.30, z + 0.20)),
                 (s("F2") + 0.1, (0.22, -0.34, z + 0.10)),
                 (s("LUI_LOOK_TOWEL_1"), towel_xyz),                                    # torchon des F2 (image 260)
                 (s("NOSE"), (0.30, -0.40, z + 0.30)),
                 (s("HEADBACK"), (0.30, 0.2, 2.2)), (s("H2") + 0.1, (0.30, -0.10, z)),
                 (s("LUI_LOOK_ELLE"), ell),                                              # 334 : voit ELLE aveuglee
                 (s("LUI_LOOK_TOWEL_2"), towel_xyz),                                    # 344 : le torchon (il se baisse a 354)
                 (s("BEND1"), towel_xyz), (s("TOWEL_GRAB"), towel_xyz),
                 (s("RISE1") - 0.3, ell), (s("RISE1"), ell), (s("LAUGH0"), ell), (19.0, ell)])
    shut = 1.0
    expr = Chan([(0.0, (0.0, 0.0, 0.0, 0.0, 0.0)), (0.5, (0.0, 0.5, 0.15, -0.6, 0.0)), (s("LID_POP") - 0.1, (0.0, 0.5, 0.15, -0.6, 0.0)),
                 (s("LID_POP") + 0.2, (0.0, 0.0, 0.25, 0.8, 0.5)), (s("LID_POP") + 0.6, (0.0, 0.0, 0.0, 0.4, 0.8)),
                 (s("POUR0"), (0.0, 0.0, 0.0, 0.3, 0.5)), (s("POUR1"), (0.0, 0.0, 0.0, 0.2, 0.2)), (s("SEE_PILE"), (0.0, 0.0, 0.1, 0.9, 0.0)),
                 (s("F2"), (0.0, 0.3, 0.3, 0.6, 0.0)), (s("F2") + 0.5, (0.0, 0.2, 0.0, -0.3, 0.0)),
                 (s("NOSE") + 0.2, (0.0, 0.7, 0.1, -0.4, 0.0)), (s("HEADBACK"), (0.0, 0.5, 0.45, 0.6, 0.0)),
                 (s("H2") - 0.1, (0.0, 0.7, 0.5, 0.6, 0.0)), (s("H2") + 0.05, (1.0, 1.0, 0.5, -0.8, 0.0)),
                 (s("H2") + 0.6, (0.6, 0.6, 0.1, -0.3, 0.0)), (s("LUI_LOOK_ELLE"), (0.0, 0.0, 0.1, 0.6, 0.0)),
                 (s("BEND0"), (0.0, 0.2, 0.0, 0.3, 0.0)), (s("TOWEL_GRAB"), (0.0, 0.3, 0.0, 0.0, 0.0)),
                 (s("DAB0") - 0.1, (0.0, 0.0, 0.0, 0.4, 0.0)), (s("DAB0") + 0.1, (shut, 0.5, 0.0, 0.0, 0.0)),      # yeux fermes sous le torchon
                 (s("DAB1") - 0.1, (shut, 0.5, 0.0, 0.0, 0.0)), (s("DAB1") + 0.1, (0.0, 0.0, 0.0, 0.5, 0.4)),
                 (s("LAUGH0"), (0.0, 0.3, 0.2, 0.5, 0.7)), (s("LAUGH0") + 0.5, (0.0, 0.5, 0.4, 0.5, 0.9)),
                 (s("LAUGH1"), (0.0, 0.4, 0.3, 0.4, 0.8)), (19.0, (0.0, 0.0, 0.0, 0.4, 0.5))])
    hp = Chan([(0.0, 0.0), (s("HEADBACK") - 0.4, 0.0), (s("HEADBACK"), -16.0), (s("H2") - 0.05, -18.0), (s("H2") + 0.12, 26.0), (s("H2") + 0.9, 4.0),
               (s("H2") + 1.6, 0.0)] + [(s("LAUGH0") + 0.3 * k, (5.0 if k % 2 == 0 else -3.0)) for k in range(int((s("LAUGH1") - s("LAUGH0")) / 0.3))]
              + [(s("LAUGH1") + 0.4, 0.0)])
    return dict(L=lp, Lroll=lroll, R=rp, Rroll=rroll, lean=lean, yaw=yaw, look=look, expr=expr, hpitch=hp)


def lui_pose(ns, sp, t, z):
    """Pose LUI a l'instant t (s) sans cle. Les points `sp` sont en PLAN : convertis par B()."""
    from studio_spring import phil_pose as PP
    from studio_spring import tasse_faces
    rig = PP._rig(ns)
    PP._reset(rig)
    fwd, left = PP._frame(rig)
    hips = rig.matrix_world @ rig.data.bones["MSTR-Spine_Hips"].head_local
    axis = Vector((0, 0, 1)).cross(fwd).normalized()
    PP._rotate_about(rig, "MSTR-Spine_Chest", Vector(hips), axis, math.radians(sp["lean"](t)))
    PP._rotate_about(rig, "MSTR-Spine_Chest", Vector(hips), Vector((0, 0, 1)), math.radians(sp["yaw"](t)))   # + = vers +x (torchon), - = vers ELLE
    PP.look_at(rig, B(sp["look"](t)), head_strength=0.9, max_head_deg=45.0)
    hp = sp["hpitch"](t)
    if abs(hp) > 0.01:
        hb = rig.data.bones["FK-Head"]
        piv = Vector(rig.matrix_world @ hb.head_local)
        cur = PP._wmat(rig, "FK-Head")
        rgt = (cur.to_3x3() @ Vector((1, 0, 0))).normalized()
        PP._rotate_about(rig, "FK-Head", piv, rgt, math.radians(hp))
    rig.pose.bones["FK-Head"].scale = (0.8,) * 3
    rests = PP._rests(rig)
    fdir = Vector(B((0, 1, 0)))                         # doigts vers la camera = avant du rig (-Y Blender)
    yawr = math.radians(sp["yaw"](t))
    fdir = Matrix.Rotation(yawr, 3, "Z") @ fdir          # les doigts suivent le torse tourne
    for role in ("L", "R"):
        s = RIGSIDE[role]
        palm = Vector(B(sp[role](t)))
        wrist = palm - fdir * PALM_BACK
        roll = sp[role + "roll"](t) * (1 if s == "L" else -1)
        PP._place_arm(rig, s, wrist, tuple(fdir), roll, rests[s], pole_out=0.35, pole_back=0.4, pole_up=0.2)
    PP._upd()
    b, sq, j, br, sm = sp["expr"](t)
    tasse_faces.apply_face(rig, blink=b, squint=sq, jaw=j, brow=br, smile=sm)


def build_lui(ns, table_z=TABLE_Z):
    from studio_spring import phil_anim, import_phil, tasse_faces
    rig = ns.rig
    sp = _lui_specs(table_z)
    hair_n = import_phil.attach_hair_to_head(ns)
    if rig.animation_data is None:
        rig.animation_data_create()
    rig.animation_data.action = None
    tasse_faces.calibrate(rig)
    dense = set(range(fr("H2") - 8, fr("POT_LAND") + 4)) | set(range(fr("BEND0") - 2, fr("BEND1") + 2)) | set(range(fr("RISE0"), fr("RISE1") + 1))
    frames = sorted(set(range(0, N_FRAMES, 2)) | dense | {N_FRAMES - 1})
    for f in frames:
        lui_pose(ns, sp, f / FPS, table_z)
        for n in phil_anim.CTRL:
            if n in rig.pose.bones:
                phil_anim._key(rig, n, f)
        tasse_faces.key_face(rig, f)
    n = 0
    act = rig.animation_data.action
    if act is not None:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = "LINEAR"
                            n += 1
    return dict(hair_attached=hair_n, keys=len(frames), linear_keys=n)


# ================================================================== pistes + assemblage
def smooth_keys(*nss):
    """24 img/s NATIFS : cles anim_* (paires, CONSTANT) -> LINEAR, AVANT le regard (comme build_night._smooth_keys)."""
    n = 0
    for ns in nss:
        ad = ns.rig.animation_data
        act = ad.action if ad else None
        if act is None:
            continue
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = "LINEAR"
                            n += 1
    return n


def tracks(ns_elle, ns_lui, step=1):
    """Paumes MONDE (Blender, m) a CHAQUE image (step=1) : roles elle_R/elle_L/lui_L/lui_R (voir en-tete)."""
    sc = bpy.context.scene
    out = dict(elle_R=[], elle_L=[], lui_L=[], lui_R=[], frames=[], roles={"elle_R": "rig L", "elle_L": "rig R", "lui_L": "rig R", "lui_R": "rig L"})
    r, p = ns_elle.rig, ns_lui.rig
    hidden = [o for o in list(getattr(ns_elle, "hair_objs", [])) + list(getattr(ns_lui, "hair_objs", [])) if not o.hide_viewport]
    for o in hidden:
        o.hide_viewport = True
    fdir0 = Vector(B((0, 1, 0)))
    for f in range(0, N_FRAMES, step):
        sc.frame_set(f)
        out["frames"].append(f)
        for role in ("R", "L"):
            out["elle_" + role].append([round(x, 4) for x in (r.matrix_world @ r.pose.bones["hand_def_" + RIGSIDE[role]].head)])
            w = p.matrix_world @ p.pose.bones["IK-MSTR-Wrist." + RIGSIDE[role]].head
            out["lui_" + role].append([round(x, 4) for x in (w + fdir0 * PALM_BACK)])
    return out


def build_all(ns_elle, ns_lui, table_z=TABLE_Z, track_step=1):
    sc = bpy.context.scene
    place_actors(ns_elle, ns_lui)
    rep = {}
    sc.frame_end = N_FRAMES - 1
    rep["elle"] = build_elle(ns_elle, table_z)
    rep["smile"] = build_smile_elle(ns_elle)
    rep["lui"] = build_lui(ns_lui, table_z)
    rep["smooth"] = smooth_keys(ns_elle, ns_lui)
    rep["gaze"] = {k: v for k, v in build_gaze_elle(ns_elle, table_z).items() if k in ("max_eye_deg", "n_keys")}
    tr = tracks(ns_elle, ns_lui, step=track_step)
    h = TT.times_hash()
    ev = events()
    tr.update(events=ev, shots=shot_frames(), table_z=table_z, times_hash=h, cup_hand_gap_m=CUP_HAND_GAP, frame_count=N_FRAMES)
    os.makedirs(os.path.dirname(OUT_TRACKS), exist_ok=True)
    json.dump(tr, open(OUT_TRACKS, "w"))
    json.dump(dict(times_hash=h, fps=FPS, n_frames=N_FRAMES, events=ev), open(OUT_EVENTS, "w"), indent=1)
    rep["tracks"] = OUT_TRACKS
    return rep


# ================================================================== sondes Q0 / Q0b (headless, pas de rendu)
def _arm_len(rig, side):
    W = lambda n, w="head": rig.matrix_world @ getattr(rig.pose.bones[n], w)
    sh = W("arm_def_" + side)
    return (W("hand_def_" + side) - sh).length


def probe_q0(ns_elle, ns_lui, cup_obj=None, table_z=TABLE_Z, frames=()):
    """Q0 : portee ELLE->D (flanc de la tasse) en % du bras (bras = distance epaule-main au repos, mesure), ceinture vs plateau,
    penetration doigts/tasse aux `frames`."""
    from studio_spring import anim_hands
    r = ns_elle.rig
    _upd()
    W = lambda n, w="head": r.matrix_world @ getattr(r.pose.bones[n], w)
    side = RIGSIDE["R"]
    sh = W("arm_def_" + side)
    arm = (W("hand_def_" + side) - sh).length
    tgt = Vector(B((D[0] + CUP_R + 0.004, D[1], table_z + 0.05)))
    reach = (sh - tgt).length
    out = dict(shoulder=[round(x, 3) for x in sh], arm_len_m=round(arm, 3), reach_to_D_m=round(reach, 3), reach_pct=round(100 * reach / arm, 1),
               pelvis_z=round(W("pelvis_ctrl").z, 3) if "pelvis_ctrl" in r.pose.bones else None, table_z=table_z)
    pen = {}
    if cup_obj is not None:
        for f in frames:
            bpy.context.scene.frame_set(f)
            _upd()
            for s in "RL":
                cc = anim_hands.contact_check(ns_elle, cup_obj, s)
                pen.setdefault(s, {})[f] = (cc["distance_mm"], cc["penetration_mm_est"])
    out["cup_contact_mm(dist,pen)"] = pen
    return out


def probe_q0b(ns_elle, ns_lui):
    """Q0b : portee LUI->torchon (palm_towel, a TOWEL_GRAB), palme du pot (a POT_RELEASE), tete baissee (z) a BEND1+ ; en % de LUI_REACH
    (distance epaule -> paume cible, epaule mesuree sur le rig) et valeurs brutes."""
    sc = bpy.context.scene
    p = ns_lui.rig
    out = {}
    for name, f, role, target in (("torchon", fr("TOWEL_GRAB"), "L", tuple(c * CM for c in TT.LUI_BENT["palm_towel"])),
                                  ("pot", fr("POT_RELEASE"), "L", tuple(c * CM for c in TT.POT_PALM_RELEASE))):
        sc.frame_set(f)
        _upd()
        s = RIGSIDE[role]
        sh = p.matrix_world @ p.pose.bones["FK-UpperArm." + s].head
        wr = p.matrix_world @ p.pose.bones["IK-MSTR-Wrist." + s].head
        d = (sh - (Vector(B(target)))).length
        out[name] = dict(shoulder=[round(x, 3) for x in sh], dist_shoulder_palm_m=round(d, 3), pct_of_58=round(100 * d / (TT.LUI_REACH * CM), 1),
                         wrist_to_target_mm=round(1000 * (wr + Vector(B((0, 1, 0))) * PALM_BACK - Vector(B(target))).length))
    sc.frame_set(fr("BEND1"))
    _upd()
    hd = p.matrix_world @ ((p.pose.bones["FK-Head"].head + p.pose.bones["FK-Head"].tail) * 0.5)
    out["tete_baissee_z_m"] = round(hd.z, 3)
    out["tete_baissee_xy_plan_cm"] = [round(hd.x * 100), round(-hd.y * 100)]
    return out


# ================================================================== accessoires provisoires + TEST (Workbench 360x640, nice, 1 process)
def provisional_props(table_z=TABLE_Z):
    objs = {}

    def cyl(name, r, h, loc):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=24)
        o = bpy.context.object
        o.name = name
        return o

    def box(name, sx, sy, sz, loc):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        o = bpy.context.object
        o.name = name
        o.scale = (sx, sy, sz)
        return o
    z = table_z
    if "TABLE" not in bpy.data.objects:
        box("TABLE", 1.0, 0.6, 0.04, (0, 0.0, z - 0.02))
    if "STOOL" not in bpy.data.objects:
        sx, sy = TT.STOOL["xy"]
        o = cyl("STOOL", TT.STOOL["diam"] * CM / 2, TT.STOOL["h"] * CM, B((sx * CM, sy * CM, TT.STOOL["h"] * CM / 2)))
    spec = dict(CUP=lambda: cyl("CUP", CUP_R, CUP_H, B((D[0], D[1], z + CUP_H / 2))),
                POT=lambda: cyl("POT", 0.03, 0.10, B((0.1, -0.3, z + 0.3))),
                LID=lambda: cyl("LID", 0.032, 0.02, B((0.1, -0.3, z + 0.36))),
                SPONGE=lambda: box("SPONGE", 0.10, 0.06, 0.03, B((SPONGE_XY[0], SPONGE_XY[1], z + 0.015))),
                TOWEL=lambda: box("TOWEL", 0.24, 0.16, 0.015, B((TT.STOOL["xy"][0] * CM, TT.STOOL["xy"][1] * CM, TT.TOWEL["top_z"] * CM - 0.0075))),
                PILE=lambda: cyl("PILE", 0.03, 0.02, (D[0], 5.0, 0)),
                PASTE=lambda: cyl("PASTE", 0.04, 0.005, (0.3, 5.0, 0)))
    for k, fn in spec.items():
        objs[k] = bpy.data.objects.get(k) or fn()
    return objs


def _bake_props(objs, tr, table_z):
    """TEST seulement : CUP/POT/SPONGE/TOWEL... suivent les paumes (en prod : tasse_trajectoires de T)."""
    z = table_z
    fs = tr["frames"]
    for o in objs.values():
        o.animation_data_clear()
    R, PL = tr["elle_R"], tr["lui_L"]
    xr = CUP_R + 0.004 + CUP_HAND_GAP
    land = Vector(B(tuple(c * CM for c in TT.POT_LAND_XYZ)))
    rest = Vector(B(tuple(c * CM for c in TT.POT_REST_XYZ)))
    rel_f, land_f, rest_f = EV["POT_RELEASE"], EV["POT_LAND"], EV["POT_REST"]
    pot_rel = None

    def key(o, f, loc):
        o.location = loc
        o.keyframe_insert("location", frame=f)
    for i, f in enumerate(fs):
        if f < EV["ELLE_LIFT"]:
            cx, cy = B((D[0], D[1], 0))[:2]
        elif f <= EV["CUP_AT_C"]:
            cx, cy = R[i][0] - xr, R[i][1]
        elif f < EV["CUP_LIFT0"]:
            cx, cy = B((C[0], C[1], 0))[:2]
        elif f <= EV["CUP_BACK_D"]:
            cx, cy = R[i][0] + xr, R[i][1]
        else:
            cx, cy = B((D[0], D[1], 0))[:2]
        key(objs["CUP"], f, (cx, cy, z + CUP_H / 2))
        pl = Vector(PL[i])
        if f <= rel_f:
            key(objs["POT"], f, pl)
            pot_rel = pl.copy()
        elif f <= land_f:
            u = (f - rel_f) / float(land_f - rel_f)
            p = pot_rel.lerp(land, u)
            p.z += 0.25 * 4 * u * (1 - u)
            key(objs["POT"], f, p)
        else:
            u = min(1.0, (f - land_f) / float(max(1, rest_f - land_f)))
            key(objs["POT"], f, land.lerp(rest, u))
        if f < EV["LID_POP"]:
            key(objs["LID"], f, (pl.x, pl.y, pl.z + 0.07))
        else:
            key(objs["LID"], f, (tr["lui_R"][i][0], tr["lui_R"][i][1], tr["lui_R"][i][2] + 0.03))
        if f < EV["SPONGE_GRAB"]:
            key(objs["SPONGE"], f, B((SPONGE_XY[0], SPONGE_XY[1], z + 0.015)))
        elif f < EV["SWIPE_BACK1"]:
            key(objs["SPONGE"], f, R[i])
        else:
            key(objs["SPONGE"], f, B((SPONGE_XY[0] + 0.05, SPONGE_XY[1], z + 0.015)))
        if f >= EV["TOWEL_GRAB"]:
            key(objs["TOWEL"], f, PL[i])
        key(objs["PILE"], f, B((D[0], D[1], z + 0.012)) if f > EV["POUR0"] + 12 else (D[0], 5.0, 0))
        key(objs["PASTE"], f, (0.30, -0.45, 0.95) if f > EV["F2"] else (0.3, 5.0, 0))
    for o in objs.values():
        ad = o.animation_data
        if ad and ad.action:
            for layer in ad.action.layers:
                for strip in layer.strips:
                    for cb in strip.channelbags:
                        for fc in cb.fcurves:
                            for kp in fc.keyframe_points:
                                kp.interpolation = "LINEAR"


def _cam(name, loc, target, lens, sc):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    co = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(co)
    co.location = loc
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return co


def _render(sc, cam, frame, path):
    sc.camera = cam
    sc.frame_set(frame)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main_test(argv):
    import argparse
    import time
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--q0", action="store_true")
    ap.add_argument("--render-only", action="store_true", help="ouvre out/tasse/tasse_base_<hash>.blend (anime) sans reconstruire")
    ap.add_argument("--frames", default="%d,%d,%d,%d,%d,%d" % (EV["F1"], EV["H1"], EV["F2"], EV["H2"], EV["BEND1"], EV["DAB0"] + 4))
    ap.add_argument("--outdir", default=os.path.join(ROOT, "out", "tasse", "test", "P"))
    ap.add_argument("--cams", default="wide")
    a = ap.parse_args(argv)
    t0 = time.time()
    sc = None
    if a.render_only and os.path.exists(BASE_BLEND):
        bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
        sc = bpy.context.scene
        print("open base %.0fs" % (time.time() - t0))
    else:
        from studio_spring import import_spring, import_phil, pose, face_speak, phil_outfit
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        ns_e = import_spring.append_spring(sc)
        pose.apply(ns_e.rig, "idle_stand")
        face_speak.rest(ns_e.rig)
        ns_l = import_phil.append_phil(sc)
        try:
            phil_outfit.dress(ns_l)
        except Exception as e:
            print("dress KO", e)
        sc.render.fps = FPS
        objs = provisional_props()
        place_actors(ns_e, ns_l)
        print("load %.0fs" % (time.time() - t0))
        q0pre = probe_q0(ns_e, ns_l, objs["CUP"]) if a.q0 else None
        if q0pre:
            print("Q0 pre", q0pre)
        rep = build_all(ns_e, ns_l)
        print("build %.0fs" % (time.time() - t0), json.dumps(rep, default=str)[:1200])
        tr = json.load(open(OUT_TRACKS))
        _bake_props(objs, tr, TABLE_Z)
        if a.q0:
            print("Q0 post", probe_q0(ns_e, ns_l, objs["CUP"], TABLE_Z, frames=[EV["ELLE_REACH"], EV["ELLE_LIFT"], EV["F1"], EV["CUP_AT_C"]]))
            print("Q0b", probe_q0b(ns_e, ns_l))
        sc.render.engine = "BLENDER_WORKBENCH"
        try:
            bpy.ops.wm.save_as_mainfile(filepath=BASE_BLEND)
            print("base sauvee", BASE_BLEND)
        except Exception as e:
            print("save KO", e)
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "MATERIAL"
    sc.render.resolution_x, sc.render.resolution_y = 360, 640
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 1
    cams = {}
    for k, (pos, tgt, lens) in TT.CAMS.items():
        cams[k] = _cam("TEST_" + k, TT.W_m(pos), TT.W_m(tgt), lens, sc)
    cams["wide"] = _cam("TEST_wide", TT.W_m((0, 190, 130)), TT.W_m((0, -25, 95)), 32, sc)
    cams["table"] = _cam("TEST_table", TT.W_m((0, 100, 125)), TT.W_m((0, -20, 80)), 40, sc)
    cams["lui"] = _cam("TEST_lui", TT.W_m((55, 80, 155)), TT.W_m((30, -40, 145)), 55, sc)
    os.makedirs(a.outdir, exist_ok=True)
    for f in [int(x) for x in a.frames.split(",")]:
        for cn in a.cams.split(","):
            _render(sc, cams[cn], f, os.path.join(a.outdir, "v5_f%03d_%s.png" % (f, cn)))
    print("done %.0fs" % (time.time() - t0))


if __name__ == "__main__":
    main_test(sys.argv[1:] if "--" not in sys.argv else sys.argv[sys.argv.index("--") + 1:])
