"""tasse_choreo (iter.12, agent P) : poses d'ELLE (Mila/Spring) et de LUI (Phil) pour « La tasse » (FINAL.md §1/§2/§7).

ELLE = Mila (os `master` fixe, jamais l'objet rig), LUI = Phil (rig objet place a l'echelle 1,25). Metres, monde Blender :
x = droite camera, y vers la camera (sud), z haut. Les DEUX regardent +Y (camera principale au sud y=+1.5).
  ELLE pieds (-0.30,-0.50) ; LUI pieds (+0.32,-0.50) ; zone D (cible) (+0.02,-0.05) ; zone C (hors zone) (-0.20,-0.05) ; eponge (-0.35,-0.15).
Appelle (sans les modifier) anim_hands.place_palm / grip_pose / contact_check, anim_gaze.build_gaze, anim_smile.build_smile, phil_pose,
phil_anim (CTRL, _key, attach_hair) ; visage de Phil dans tasse_faces.

API
  build_all(ns_elle, ns_lui, table_z=TABLE_Z) -> dict   (ELLE puis LUI puis regards ; ecrit out/tasse/choreo_tracks.json)
  build_elle(ns, table_z) ; build_lui(ns, table_z) ; build_gaze_elle(ns, table_z)
  place_actors(ns_elle, ns_lui)
  probe_q0(ns_elle, ns_lui, cup_obj=None, table_z=TABLE_Z) -> dict    (sondes Q0, headless)
  EVENTS (frames reelles) : couvercle saute, versement, coup d'eponge, eternuement, lache du pot ... (aussi dans choreo_tracks.json)
Objets lus par NOM (contrat T) : CUP, POT, LID, SPONGE, PILE, PASTE ; ce module ne les deplace PAS (T le fait) sauf `provisional_props`
(test seulement). `choreo_tracks.json` donne par frame (pas 2) la paume de chaque main : T peut parenter a ces points.
CLI de test (Workbench uniquement, jamais Cycles) : python studio_spring/tasse_choreo.py --test [--q0] [--frames 80,180,250,312,340]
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

FPS = 24
TABLE_Z = 0.74                     # plateau (recale par probe_q0 sur la ceinture d'ELLE)
ELLE_FEET = (-0.30, -0.50)
LUI_FEET = (0.32, -0.50)
D = (0.02, -0.05)
C = (-0.20, -0.05)
SPONGE_XY = (-0.35, -0.15)
CUP_R, CUP_H = 0.045, 0.09
LUI_SCALE = 1.25
OUT_TRACKS = os.path.join(ROOT, "out", "tasse", "choreo_tracks.json")

# temps cles (s) -> frames paires (24 img/s) ; FINAL.md §1/§3
T = dict(
    wipe_end=1.9, reach=2.0, slide0=2.5, slide1=3.5, wipe_d0=3.7, wipe_d1=4.5,      # F1 : ELLE deplace D->C, milieu ~3,0 s (P2 2,0-4,5)
    lid_pop=5.3, proud=5.5, smile0=5.7, smile_peak=6.1, smile_end=7.2,                # couvercle saute (P3), sourire (P4)
    pour0=6.9, pour1=7.8, pour_end=8.3,                                               # H1 : verse en regardant ELLE, milieu ~7,4 s (P5)
    see_pile=8.7, grab=9.2, windup=9.9, hit=10.5, recoil=11.1,                         # F2 : coup d'eponge a 10,5 s (P6)
    nose0=11.0, pinch=11.3, headback=12.2, sneeze=13.4, throw0=13.3, release=13.6,    # H2 : poudre au nez (P7), atchoum 13,4 s, pot lache 13,6 s (P8)
    rim=14.5, end=19.0, push0=16.0, push1=17.2,                                        # hasard 14,5 s, fin (ELLE repousse la tasse en D)
)


def fr(t, even=True):
    f = int(round(t * FPS))
    return f + (f & 1) if even else f


EVENTS = {k: fr(v, even=False) for k, v in T.items()}
N_FRAMES = 456          # 19,0 s x 24 img/s NATIFS (frames 0..455) ; aucune interpolation video ensuite

# plans du FINAL.md §3 (debut s, fin s) -> frames exactes
SHOTS = {"P1": (0.0, 2.0), "P2": (2.0, 4.5), "P3": (4.5, 5.7), "P4": (5.7, 6.5), "P5": (6.5, 8.5), "P6": (8.5, 11.0),
         "P7": (11.0, 12.3), "P8": (12.3, 14.8), "P9": (14.8, 19.0)}


def shot_frames():
    """{plan: (frame_debut, frame_fin_exclue)} ; P9 finit a 456."""
    return {k: (int(round(a * FPS)), int(round(b * FPS))) for k, (a, b) in SHOTS.items()}


def events():
    """Evenements du gag avec leur IMAGE EXACTE (24 img/s natifs) : [{name, frame, t, shot, cause_from, desc}]. Lu par tasse_build
    (out/tasse/guide/timeline.json) et le son. Chaque cause visible precede la gaffe d'au moins 1 s."""
    E = [
        ("cup_slide_start", T["slide0"], "F1 ELLE accroche la tasse en D"),
        ("F1_cup_moved", T["slide1"], "F1 gaffe ELLE : tasse arrivee en C (milieu du glissement ~3,0 s)"),
        ("lid_pop", T["lid_pop"], "couvercle coince saute (cause du sourire / de la fierte de LUI)"),
        ("smile_elle", T["smile_peak"], "ELLE sourit a LUI (cause : il la regarde en versant)"),
        ("pour_start", T["pour0"], "H1 LUI incline le pot en regardant ELLE"),
        ("H1_pour_mid", 0.5 * (T["pour0"] + T["pour1"]), "H1 gaffe LUI : poudre en D, tasse vide en C (~7,4 s)"),
        ("pour_end", T["pour_end"], "pot redresse ; tas en D visible"),
        ("sponge_grab", T["grab"], "ELLE prend l'eponge (cause : tas)"),
        ("F2_sponge_hit", T["hit"], "F2 gaffe ELLE : grand coup d'eponge, pate sur le pull (10,5 s)"),
        ("nose_powder", T["nose0"], "poudre/pate au nez de LUI (cause de l'eternuement)"),
        ("nose_pinch", T["pinch"], "main libre pince le nez"),
        ("head_back", T["headback"], "tete en arriere (a-a-a)"),
        ("H2_sneeze", T["sneeze"], "H2 gaffe LUI : atchoum (13,4 s)"),
        ("pot_release", T["release"], "bras part a gauche : pot lache/lance (24 img/s natifs 0,5 s)"),
        ("hasard_pot_hits_snake", T["rim"], "V3 HASARD : le pot lance a gauche frappe le serpent (derriere eux) a 14,5 s ; il tombe dans la tasse en C (agent D/T)"),
        ("laugh", 15.6, "V3 : ils se regardent et rient, sans voir le serpent"),
        ("elle_push_cup", T["push0"], "fin : ELLE repousse la tasse en D (boucle)"),
        ("end", N_FRAMES / FPS, "coupe sur P1"),
    ]
    sf = shot_frames()
    out = []
    for n, t, d in E:
        f = min(int(round(t * FPS)), N_FRAMES - 1) if n != "end" else N_FRAMES - 1
        shot = next((k for k, (a, b) in sf.items() if a <= f < b), "P9")
        out.append(dict(name=n, frame=f, t=round(f / FPS, 3), shot=shot, desc=d))
    return out


def _rig(ns):
    return getattr(ns, "rig", ns)


def _upd():
    bpy.context.view_layer.update()


def _smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


class Chan:
    """Canal interpole par morceaux (lissage smoothstep) : points [(t_s, valeur ou tuple)]."""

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


# ------------------------------------------------------------------ scene d'acteurs
def place_actors(ns_elle, ns_lui):
    from studio_spring import import_phil, pose
    rig = ns_elle.rig
    pose.apply(rig, "idle_stand")
    rest = rig.matrix_world @ rig.pose.bones["master"].matrix.copy()
    B = Matrix.Translation((ELLE_FEET[0], ELLE_FEET[1], 0.0)) @ Matrix.Rotation(math.radians(180.0), 4, "Z")   # ELLE regarde +Y
    pose.set_bone_world(rig, "master", B @ rest)
    import_phil.place(ns_lui, (LUI_FEET[0], LUI_FEET[1], 0.0), 180.0)
    ns_lui.rig.scale = (LUI_SCALE,) * 3
    _upd()


# ================================================================== ELLE
def _place(ns, side, pt, nrm, f0, f1, fdir=(0, 0, 1), kind="push_flat", amount=1.0, gap=3.0):
    from studio_spring import anim_hands
    return anim_hands.place_palm(ns, side, pt, nrm, f0, f1, finger_dir=fdir, gap_mm=gap, kind=kind, amount=amount)


def build_elle(ns, table_z=TABLE_Z, quiet=True):
    """Poses d'ELLE : essuie a gauche (L), deplace la tasse D->C (R, glissade a plat §7), essuie D, prend l'eponge, coup, repousse la tasse.
    Chaque segment = place_palm (cles paires, constantes) ; retourne les paumes cles + rapport de contact."""
    from studio_spring import anim_scene, anim_hands
    z = table_z
    up = (0, 0, 1)
    rep = {}
    with anim_scene._authoring(ns):
        # --- P1 : main G a plat qui essuie loin (gauche de la table), 2 va-et-vient
        _place(ns, "L", (-0.40, -0.14, z), up, 0, 2, fdir=(0, 1, 0))
        ts = [0.2, 0.55, 0.9, 1.25, 1.6, T["wipe_end"]]
        xs = [-0.30, -0.42, -0.30, -0.42, -0.32, -0.36]
        for a, b, x in zip([0.0] + ts[:-1], ts, xs):
            _place(ns, "L", (x, -0.14, z), up, fr(a) if a else 2, fr(b), fdir=(0, 1, 0))
        # main D au repos le long du corps jusqu'a P2 (pose courante conservee)
        # --- P2 : main D passe AU-DESSUS de la tasse, accroche le flanc +X, tire D->C (glissade a plat), puis essuie D
        xr = CUP_R + 0.004                                   # contact flanc
        hz = z + 0.05
        _place(ns, "R", (D[0] + 0.02, D[1] - 0.14, z + 0.20), (1, 0, 0), 0, fr(T["reach"] - 0.5), fdir=(0, 0, 1), kind="open", amount=0.6)
        r1 = _place(ns, "R", (D[0] + xr, D[1], hz), (1, 0, 0), fr(T["reach"] - 0.5), fr(T["slide0"]), fdir=(0, 0, 1), kind="push_flat")
        rep["reach_flank"] = dict(dist_mm=r1["distance_mm"], pen_mm=r1["penetration_mm_est"])
        r2 = _place(ns, "R", (C[0] + xr, C[1], hz), (1, 0, 0), fr(T["slide0"]), fr(T["slide1"]), fdir=(0, 0, 1), kind="push_flat")
        rep["slide"] = dict(dist_mm=r2["distance_mm"], pen_mm=r2["penetration_mm_est"], wrist_end=r2["wrist_end"])
        _place(ns, "R", (D[0] - 0.03, D[1], z), up, fr(T["slide1"]), fr(T["wipe_d0"]) + 4, fdir=(0, 1, 0), kind="open", amount=0.8)
        for k, x in enumerate((0.06, -0.02, 0.06, -0.03)):
            a = fr(T["wipe_d0"]) + 4 + 4 * k
            _place(ns, "R", (x, D[1], z), up, a, a + 4, fdir=(0, 1, 0), kind="open", amount=0.8)
        # --- P6 : la main D (R) prend l'eponge a gauche, coup vers LUI, recule
        g0 = fr(T["see_pile"])
        _place(ns, "R", (SPONGE_XY[0], SPONGE_XY[1], z + 0.06), (0, 0, 1), g0, fr(T["grab"]), fdir=(0, 1, 0), kind="cloth", amount=0.8)
        _place(ns, "R", (-0.30, -0.22, z + 0.16), (-1, 0, 0), fr(T["grab"]), fr(T["windup"]), fdir=(0, 0, 1), kind="cloth", amount=0.8)
        r3 = _place(ns, "R", (0.16, -0.30, z + 0.17), (-1, 0, 0), fr(T["windup"]), fr(T["hit"]), fdir=(0, 0, 1), kind="cloth", amount=0.8)
        rep["sponge_hit"] = dict(wrist_end=r3["wrist_end"])
        _place(ns, "R", (-0.20, -0.30, z + 0.20), (-1, 0, 0), fr(T["hit"]), fr(T["recoil"]) + 2, fdir=(0, 0, 1), kind="cloth", amount=0.5)
        # --- fin : ELLE repousse la tasse C->D du flanc -X (boucle), puis repos
        _place(ns, "R", (C[0] - xr - 0.02, C[1] - 0.12, z + 0.18), (-1, 0, 0), fr(T["recoil"]) + 2, fr(T["push0"]) - 4, fdir=(0, 0, 1), kind="open", amount=0.6)
        _place(ns, "R", (C[0] - xr, C[1], hz), (-1, 0, 0), fr(T["push0"]) - 4, fr(T["push0"]), fdir=(0, 0, 1), kind="push_flat")
        _place(ns, "R", (D[0] - xr, D[1], hz), (-1, 0, 0), fr(T["push0"]), fr(T["push1"]), fdir=(0, 0, 1), kind="push_flat")
        _place(ns, "R", (D[0] - 0.12, D[1] - 0.20, z + 0.12), (-1, 0, 0), fr(T["push1"]), fr(T["push1"]) + 14, fdir=(0, 0, 1), kind="open", amount=0.3)
    bpy.context.scene.frame_end = max(bpy.context.scene.frame_end, fr(T["end"]))
    return rep


def build_smile_elle(ns):
    """Sourire vers LUI (P4) puis sourire doux final (sans dents : Smile 1 seul, intensite 0.35)."""
    from studio_spring import anim_smile
    a = anim_smile.build_smile(ns, fr(T["smile0"]) - 6, fr(T["smile_end"]) + 6, fr(T["smile_peak"]), intensity=0.35, fall=12)
    b = anim_smile.build_smile(ns, fr(15.6), fr(T["end"]), fr(16.4), intensity=0.3, fall=16)
    return dict(smile1=a["frames"][:2], smile2=b["frames"][:2])


def lui_head_world(ns_lui, f=None):
    rig = ns_lui.rig
    return rig.matrix_world @ ((rig.pose.bones["FK-Head"].head + rig.pose.bones["FK-Head"].tail) * 0.5)


def build_gaze_elle(ns, table_z=TABLE_Z, seed=3):
    """Regards d'ELLE (clamp 26 deg gere par anim_gaze, yeux relatifs a la tete). Point 'LUI' = tete de Phil debout (0.30,-0.40,1.48)."""
    from studio_spring import anim_gaze
    z = table_z
    lui = (0.30, -0.42, 1.48)
    tg = [(0, (-0.40, -0.14, z)),                        # essuie
          (fr(1.7), (D[0], D[1], z + 0.06)),             # voit la miette
          (fr(T["reach"]), (D[0], D[1], z + 0.05)),
          (fr(T["slide1"]), (C[0], C[1], z + 0.05)),
          (fr(T["wipe_d0"]), (D[0], D[1], z)),
          (fr(4.6), lui),                                # lui lance un coup d'oeil (couvercle)
          (fr(T["lid_pop"]), lui),
          (fr(T["smile0"]), lui),                        # sourire a LUI (cause de son regard)
          (fr(T["pour1"]), (D[0], D[1], z + 0.04)),      # il verse a cote : elle voit le tas
          (fr(T["see_pile"]), (D[0], D[1], z + 0.02)),
          (fr(T["grab"]), (SPONGE_XY[0], SPONGE_XY[1], z)),
          (fr(T["windup"]), (D[0], D[1], z + 0.02)),
          (fr(T["hit"]), (0.22, -0.34, z + 0.25)),       # elle regarde sa cible : son pull
          (fr(T["recoil"]), lui),
          (fr(T["nose0"]), lui),
          (fr(T["sneeze"]), lui),
          (fr(T["release"]) + 6, lui),                  # V3 : elle regarde LUI (jamais le serpent, derriere eux)
          (fr(T["rim"]), lui),
          (fr(15.2), lui),
          (fr(T["push0"]), (C[0], C[1], z + 0.05)),
          (fr(T["push1"]) + 6, lui)]
    return anim_gaze.build_gaze(ns, 0, fr(T["end"]), tg, blink=True, saccades=True, head_follow=0.5, seed=seed)


# ================================================================== LUI (Phil)
PALM_BACK = 0.10          # poignet = paume - 0,10 m le long des doigts (main de Phil x1,25, a verifier a l'image)


def _lui_specs(z):
    """Canaux de LUI (t en s). Positions = CENTRE DE PAUME monde ; roll deg (+ = paume vers l'interieur du corps) ; expr = (blink,squint,jaw,brow,smile)."""
    pot0 = (0.11, -0.24, z + 0.08)       # pot pose sur la table a gauche de LUI, avant de le lever
    pot1 = (0.10, -0.30, z + 0.26)       # pot leve, devant le torse
    twist = [(0.0, pot0), (1.0, pot1), (1.5, (0.10, -0.30, z + 0.27)), (T["lid_pop"] - 0.5, (0.10, -0.30, z + 0.26))]
    lp = Chan([(0.0, (pot0[0] - 0.04, pot0[1], pot0[2])), (1.0, (pot1[0] - 0.04, pot1[1], pot1[2])), (T["lid_pop"], (pot1[0] - 0.04, pot1[1], pot1[2])),
               (T["smile0"], (0.10, -0.30, z + 0.22)),
               (T["pour0"], (0.02, -0.18, z + 0.26)), (T["pour1"], (0.02, -0.12, z + 0.20)), (T["pour_end"], (0.12, -0.30, z + 0.20)),
               (T["nose0"] - 0.6, (0.28, -0.34, z + 0.12)),                       # accoude : pot repose sur le bord de table cote LUI, main dessus
               (T["throw0"] - 0.1, (0.22, -0.28, z + 0.14)),                       # arme le jet
               (T["release"], (-0.20, -0.20, z + 0.20)),                           # bras part a GAUCHE (-x) : pot lance
               (T["release"] + 0.5, (-0.30, -0.22, z + 0.20)), (T["release"] + 1.5, (-0.05, -0.30, z + 0.15)), (16.0, (0.12, -0.30, z + 0.10))])
    lroll = Chan([(0.0, 0.0), (T["pour0"] - 0.4, 0.0), (T["pour0"] + 0.2, 100.0), (T["pour1"], 110.0), (T["pour_end"], 0.0)])
    rp = Chan([(0.0, (pot0[0] + 0.05, pot0[1], pot0[2])), (1.0, (pot1[0] + 0.03, pot1[1], pot1[2] + 0.07)),
               (T["lid_pop"] - 0.45, (pot1[0] + 0.03, pot1[1], pot1[2] + 0.07)),
               (T["lid_pop"] - 0.35, (pot1[0] + 0.04, pot1[1], pot1[2] + 0.075)), (T["lid_pop"] - 0.25, (pot1[0] + 0.03, pot1[1], pot1[2] + 0.07)),
               (T["lid_pop"], (0.20, -0.32, z + 0.55)),                           # le couvercle saute : bras en l'air
               (T["lid_pop"] + 0.6, (0.28, -0.34, z + 0.40)),
               (T["pour0"], (0.22, -0.34, z + 0.30)),
               (T["pour_end"], (0.26, -0.34, z + 0.14)),                           # pose le couvercle sur le bord
               (T["nose0"], (0.30, -0.36, z + 0.12)),
               (T["pinch"], (0.30, -0.42, z + 0.50)),                              # main libre au nez (pince)
               (T["headback"], (0.30, -0.42, z + 0.52)),
               (T["sneeze"] - 0.1, (0.30, -0.42, z + 0.52)),
               (T["sneeze"] + 0.3, (0.30, -0.36, z + 0.20)),
               (16.0, (0.34, -0.34, z + 0.10))])
    rroll = Chan([(0.0, 0.0), (T["pinch"] - 0.3, 0.0), (T["pinch"], 60.0), (T["sneeze"] + 0.3, 60.0), (T["sneeze"] + 0.9, 0.0)])
    lean = Chan([(0.0, 6.0), (1.0, 10.0), (T["lid_pop"] - 0.2, 12.0), (T["lid_pop"] + 0.2, 2.0),      # recule a l'ouverture
                 (T["pour0"], 14.0), (T["pour1"], 18.0), (T["pour_end"], 12.0),
                 (T["see_pile"], 22.0), (T["hit"] - 0.2, 24.0), (T["hit"] + 0.2, 14.0),                 # accoude au bord : penche
                 (T["pinch"], 14.0), (T["headback"], 4.0), (T["sneeze"] - 0.05, 2.0), (T["sneeze"] + 0.15, 28.0), (T["sneeze"] + 1.0, 12.0), (15.0, 8.0), (18.0, 6.0)])
    yaw = Chan([(0.0, 0.0), (T["smile0"] - 0.2, 0.0), (T["smile0"] + 0.4, -22.0), (T["pour_end"], -22.0), (T["see_pile"], -8.0),
                (T["hit"], -8.0), (T["nose0"], 0.0), (T["sneeze"] - 0.1, 0.0), (T["sneeze"] + 0.15, -30.0), (T["sneeze"] + 1.0, -20.0), (15.0, -15.0), (18.0, -15.0)])
    lid_xyz = (0.10, -0.30, z + 0.34)                 # regard : le couvercle
    ell = (-0.30, -0.42, 1.18)                          # tete d'ELLE
    look = Chan([(0.0, (0.10, -0.15, z + 0.20)), (1.0, lid_xyz), (T["lid_pop"] - 0.1, lid_xyz), (T["lid_pop"] + 0.1, (0.20, -0.32, z + 0.60)),
                 (T["lid_pop"] + 0.5, (0.0, 0.5, 1.45)),                                    # fier : regarde le monde (camera)
                 (T["smile0"] + 0.2, ell), (T["pour1"] + 0.1, ell),                         # il regarde ELLE (ne voit pas la tasse)
                 (T["pour_end"] + 0.3, (D[0], D[1], z + 0.03)),                               # puis le tas
                 (T["see_pile"] + 0.5, (-0.25, -0.30, z + 0.20)),                             # voit l'eponge arriver
                 (T["hit"] + 0.1, (0.22, -0.34, z + 0.10)),                                   # regarde son pull
                 (T["nose0"], (0.30, -0.40, z + 0.30)),                                       # louche vers son nez
                 (T["headback"], (0.30, 0.2, 2.2)), (T["sneeze"] + 0.1, (0.30, -0.10, z)), 
                 (T["release"] + 0.8, ell), (18.0, ell)])          # V3 : jamais le serpent (derriere eux) : il regarde ELLE
    expr_pts = [(0.0, (0.0, 0.0, 0.0, 0.0, 0.0)), (0.5, (0.0, 0.5, 0.15, -0.6, 0.0)), (T["lid_pop"] - 0.1, (0.0, 0.5, 0.15, -0.6, 0.0)),
                (T["lid_pop"] + 0.2, (0.0, 0.0, 0.25, 0.8, 0.5)), (T["proud"] + 0.4, (0.0, 0.0, 0.0, 0.4, 0.8)),
                (T["pour0"], (0.0, 0.0, 0.0, 0.3, 0.5)), (T["pour_end"], (0.0, 0.0, 0.0, 0.2, 0.2)), (T["see_pile"], (0.0, 0.0, 0.1, 0.9, 0.0)),
                (T["hit"], (0.0, 0.3, 0.3, 0.6, 0.0)), (T["hit"] + 0.5, (0.0, 0.2, 0.0, -0.3, 0.0)),
                (T["nose0"] + 0.2, (0.0, 0.7, 0.1, -0.4, 0.0)), (T["headback"], (0.0, 0.5, 0.45, 0.6, 0.0)),
                (T["sneeze"] - 0.1, (0.0, 0.7, 0.5, 0.6, 0.0)), (T["sneeze"] + 0.05, (1.0, 1.0, 0.5, -0.8, 0.0)),
                (T["sneeze"] + 0.6, (0.6, 0.6, 0.1, -0.3, 0.0)), (T["release"] + 1.3, (0.0, 0.0, 0.0, 0.5, 0.0)),
                (15.2, (0.0, 0.0, 0.0, 0.4, 0.5)), (15.6, (0.0, 0.5, 0.35, 0.5, 0.9)), (17.6, (0.0, 0.5, 0.35, 0.5, 0.9)), (18.4, (0.0, 0.0, 0.0, 0.4, 0.6))]
    expr = Chan(expr_pts)
    hp = Chan([(0.0, 0.0), (T["headback"] - 0.4, 0.0), (T["headback"], -16.0), (T["sneeze"] - 0.05, -18.0), (T["sneeze"] + 0.12, 26.0), (T["sneeze"] + 0.9, 4.0), (T["sneeze"] + 1.6, 0.0)]
              + [(15.6 + 0.3 * k, (5.0 if k % 2 == 0 else -3.0)) for k in range(8)] + [(18.2, 0.0)])   # rire : hochements (dessin anime)
    return dict(L=lp, Lroll=lroll, R=rp, Rroll=rroll, lean=lean, yaw=yaw, look=look, expr=expr, hpitch=hp, pot0=pot0, pot1=pot1)


def lui_pose(ns, sp, t, z):
    """Pose LUI a l'instant t (s) sans cle."""
    from studio_spring import phil_pose as PP
    from studio_spring import tasse_faces
    rig = PP._rig(ns)
    PP._reset(rig)
    fwd, left = PP._frame(rig)
    hips = rig.matrix_world @ rig.data.bones["MSTR-Spine_Hips"].head_local
    axis = Vector((0, 0, 1)).cross(fwd).normalized()
    PP._rotate_about(rig, "MSTR-Spine_Chest", Vector(hips), axis, math.radians(sp["lean"](t)))
    PP._rotate_about(rig, "MSTR-Spine_Chest", Vector(hips), Vector((0, 0, 1)), math.radians(-sp["yaw"](t)))   # + = vers -x (ELLE) ; signe corrige apres image f176
    PP.look_at(rig, sp["look"](t), head_strength=0.9, max_head_deg=45.0)
    hp = sp["hpitch"](t)
    if abs(hp) > 0.01:
        hb = rig.data.bones["FK-Head"]
        piv = Vector(rig.matrix_world @ hb.head_local)
        cur = PP._wmat(rig, "FK-Head")
        rgt = (cur.to_3x3() @ (Vector((1, 0, 0)))).normalized()
        PP._rotate_about(rig, "FK-Head", piv, rgt, math.radians(hp))
    rig.pose.bones["FK-Head"].scale = (0.8,) * 3
    rests = PP._rests(rig)
    fdir = (0, 1, 0)
    for s, ch, rl in (("L", "L", "Lroll"), ("R", "R", "Rroll")):
        palm = Vector(sp[ch](t))
        wrist = palm - Vector(fdir) * PALM_BACK
        roll = sp[rl](t) * (1 if s == "L" else -1)
        PP._place_arm(rig, s, wrist, fdir, roll, rests[s], pole_out=0.35, pole_back=0.4, pole_up=0.2)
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
    frames = sorted(set(list(range(0, fr(T["end"]) + 1, 2)) + list(range(fr(T["sneeze"] - 0.3, even=False), fr(T["sneeze"] + 1.3, even=False) + 1))
                        + list(range(fr(T["release"] - 0.3, even=False), fr(T["release"] + 0.6, even=False) + 1))))
    for f in frames:
        lui_pose(ns, sp, f / FPS, table_z)
        for n in phil_anim.CTRL:
            if n in rig.pose.bones:
                phil_anim._key(rig, n, f)
        tasse_faces.key_face(rig, f)
    act = rig.animation_data.action
    n = 0
    if act is not None:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = "LINEAR"
                            n += 1
    return dict(hair_attached=hair_n, keys=len(frames), linear_keys=n, spec_keys=sorted(sp.keys()))


# ================================================================== assemblage + pistes
def tracks(ns_elle, ns_lui, table_z=TABLE_Z, step=2):
    """Paumes monde par frame (pas `step`) pour T (parentage) : ELLE main D/G (hand_def), LUI main G/D (poignet + 0,10 devant)."""
    sc = bpy.context.scene
    out = dict(elle_R=[], elle_L=[], lui_L=[], lui_R=[], frames=[])
    r, p = ns_elle.rig, ns_lui.rig
    for f in range(0, fr(T["end"]) + 1, step):
        sc.frame_set(f)
        out["frames"].append(f)
        for s in "RL":
            out["elle_" + s].append([round(x, 4) for x in (r.matrix_world @ r.pose.bones["hand_def_" + s].head)])
            w = (p.matrix_world @ p.pose.bones["IK-MSTR-Wrist." + s].head)
            out["lui_" + s].append([round(x, 4) for x in (w + Vector((0, PALM_BACK, 0)))])
    return out


def smooth_keys(*nss):
    """24 img/s NATIFS : les modules anim_* cle sur les paires en CONSTANT -> LINEAR (comme build_night._smooth_keys), AVANT le regard."""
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


def build_all(ns_elle, ns_lui, table_z=TABLE_Z):
    sc = bpy.context.scene
    place_actors(ns_elle, ns_lui)
    rep = {}
    sc.frame_end = N_FRAMES - 1
    rep["elle"] = build_elle(ns_elle, table_z)
    rep["smile"] = build_smile_elle(ns_elle)
    rep["lui"] = build_lui(ns_lui, table_z)
    rep["smooth"] = smooth_keys(ns_elle, ns_lui)
    rep["gaze"] = {k: v for k, v in build_gaze_elle(ns_elle, table_z).items() if k in ("eye_err", "max_eye_deg", "n_keys")}
    tr = tracks(ns_elle, ns_lui, table_z)
    tr["events"] = EVENTS
    tr["timeline"] = events()
    tr["shots"] = shot_frames()
    tr["table_z"] = table_z
    os.makedirs(os.path.dirname(OUT_TRACKS), exist_ok=True)
    json.dump(tr, open(OUT_TRACKS, "w"))
    rep["tracks"] = OUT_TRACKS
    return rep


# ================================================================== sondes Q0 (headless, pas de rendu)
def _bvh_of(obj):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    eo = obj.evaluated_get(dg)
    me = eo.to_mesh()
    mw = eo.matrix_world
    b = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    eo.to_mesh_clear()
    return b


def probe_q0(ns_elle, ns_lui, cup_obj=None, table_z=TABLE_Z, frames=()):
    """Sondes Q0 : (1) portee ELLE->D (m, % bras) ; (2) ceinture d'ELLE vs plateau ; (3) penetration doigts/tasse (mm) aux `frames` donnees
    (la tasse etant posee/animee par l'appelant) ; (4) hauteur des epaules/coudes de LUI. Lit les cles deja posees (frame_set)."""
    from studio_spring import anim_hands
    r = ns_elle.rig
    out = {}
    _upd()
    W = lambda n, w="head": r.matrix_world @ getattr(r.pose.bones[n], w)
    sh = W("arm_def_R")
    arm_len = (W("forearm_def_R", "tail") - W("forearm_def_R")).length + (W("forearm_def_R") - sh).length
    reach = (sh - Vector((D[0] + CUP_R + 0.004, D[1], table_z + 0.05))).length
    out["shoulder_R"] = [round(x, 3) for x in sh]
    out["arm_len_m"] = round(arm_len, 3)
    out["reach_to_D_flank_m"] = round(reach, 3)
    out["reach_pct_arm"] = round(100 * reach / arm_len, 1)
    pel = W("pelvis_ctrl") if "pelvis_ctrl" in r.pose.bones else None
    out["pelvis_z"] = round(pel.z, 3) if pel is not None else None
    out["table_z"] = table_z
    pen = {}
    if cup_obj is not None and frames:
        for f in frames:
            bpy.context.scene.frame_set(f)
            _upd()
            for s in "RL":
                cc = anim_hands.contact_check(ns_elle, cup_obj, s)
                pen.setdefault(s, {})[f] = (cc["distance_mm"], cc["penetration_mm_est"])
    out["cup_contact_mm(dist,pen)"] = pen
    return out


# ================================================================== accessoires provisoires (TEST seulement)
def provisional_props(table_z=TABLE_Z):
    """Cree TABLE + CUP/POT/LID/SPONGE/PILE/PASTE (cubes/cylindres) SEULEMENT s'ils n'existent pas (contrat T) ; retourne le dict."""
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
    spec = dict(CUP=lambda: cyl("CUP", CUP_R, CUP_H, (D[0], D[1], z + CUP_H / 2)),
                POT=lambda: cyl("POT", 0.03, 0.10, (0.1, -0.3, z + 0.3)),
                LID=lambda: cyl("LID", 0.032, 0.02, (0.1, -0.3, z + 0.36)),
                SPONGE=lambda: box("SPONGE", 0.10, 0.06, 0.03, (SPONGE_XY[0], SPONGE_XY[1], z + 0.015)),
                PILE=lambda: cyl("PILE", 0.03, 0.02, (D[0], D[1], -5.0)),
                PASTE=lambda: cyl("PASTE", 0.04, 0.005, (0.3, -0.4, -5.0)))
    for k, fn in spec.items():
        objs[k] = bpy.data.objects.get(k) or fn()
    return objs


# ================================================================== TEST (Workbench 360x640, nice, 1 process)
def _bake_props(objs, tr, table_z):
    """Fait suivre CUP/POT/LID/SPONGE/PILE/PASTE provisoires aux paumes (TEST seulement ; en prod c'est tasse_trajectoires de T)."""
    z = table_z
    fs = tr["frames"]
    for o in objs.values():
        o.animation_data_clear()
    R, Lm, PL, PR = tr["elle_R"], tr["elle_L"], tr["lui_L"], tr["lui_R"]
    sp = _lui_specs(z)

    def key(o, f, loc=None, rot=None, scale=None):
        if loc is not None:
            o.location = loc
            o.keyframe_insert("location", frame=f)
        if rot is not None:
            o.rotation_euler = rot
            o.keyframe_insert("rotation_euler", frame=f)
        if scale is not None:
            o.scale = scale
            o.keyframe_insert("scale", frame=f)
    xr = CUP_R + 0.004
    cx, cy = D
    f_s0, f_s1, f_p0, f_p1 = fr(T["slide0"]), fr(T["slide1"]), fr(T["push0"]), fr(T["push1"])
    rel = fr(T["release"], even=False)
    rim_f = fr(T["rim"], even=False)
    for i, f in enumerate(fs):
        t = f / FPS
        # tasse
        if f < f_s0:
            cx, cy = D
        elif f <= f_s1:
            cx, cy = R[i][0] - xr, R[i][1]
        elif f < f_p0:
            cx, cy = C
        elif f <= f_p1:
            cx, cy = R[i][0] + xr, R[i][1]
        else:
            cx, cy = D
        key(objs["CUP"], f, (cx, cy, z + CUP_H / 2))
        # pot : main G de LUI, incline par Lroll ; puis lance
        pl = PL[i]
        if f <= rel:
            key(objs["POT"], f, (pl[0], pl[1], pl[2]), (0, math.radians(-sp["Lroll"](t) * 0.9), 0))
            pot_rel = (pl[0], pl[1], pl[2])
        else:
            u = min(1.0, (f - rel) / max(1.0, rim_f - rel))
            tx, ty, tz = C[0] + 0.02, C[1] - 0.01, z + CUP_H + 0.05
            x = pot_rel[0] + (tx - pot_rel[0]) * u
            y = pot_rel[1] + (ty - pot_rel[1]) * u
            zz = pot_rel[2] + (tz - pot_rel[2]) * u + 0.25 * 4 * u * (1 - u)
            key(objs["POT"], f, (x, y, zz), (0, math.radians(-90 * u), 0))
        # couvercle : sur le pot jusqu'a lid_pop, puis dans la main D de LUI
        if t < T["lid_pop"]:
            key(objs["LID"], f, (pl[0] + 0.0, pl[1], pl[2] + 0.07))
        else:
            key(objs["LID"], f, (PR[i][0], PR[i][1], PR[i][2] + 0.03))
        # eponge
        if t < T["grab"]:
            key(objs["SPONGE"], f, (SPONGE_XY[0], SPONGE_XY[1], z + 0.015))
        elif t < T["recoil"] + 0.2:
            key(objs["SPONGE"], f, (R[i][0], R[i][1], R[i][2]))
        else:
            key(objs["SPONGE"], f, (SPONGE_XY[0] + 0.05, SPONGE_XY[1], z + 0.015))
        # tas / pate
        key(objs["PILE"], f, (D[0], D[1], z + 0.012 if t > T["pour0"] + 0.5 else -5.0))
        key(objs["PASTE"], f, (0.30, -0.45, 0.95) if t > T["hit"] + 0.05 else (0.3, -0.4, -5.0))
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
    d = Vector(target) - Vector(loc)
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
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
    ap.add_argument("--frames", default="72,176,252,322,348")
    ap.add_argument("--outdir", default=os.path.join(ROOT, "out", "tasse", "test", "P"))
    ap.add_argument("--table-z", type=float, default=TABLE_Z)
    ap.add_argument("--cams", default="wide,table")
    a = ap.parse_args(argv)
    from studio_spring import import_spring, import_phil, pose, face_speak, phil_outfit
    t0 = time.time()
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
    objs = provisional_props(a.table_z)
    place_actors(ns_e, ns_l)
    print("load %.0fs" % (time.time() - t0))
    if a.q0:
        print("Q0 pre", probe_q0(ns_e, ns_l, objs["CUP"], a.table_z))
    rep = build_all(ns_e, ns_l, a.table_z)
    print("build %.0fs" % (time.time() - t0), json.dumps(rep, default=str)[:1500])
    tr = json.load(open(OUT_TRACKS))
    _bake_props(objs, tr, a.table_z)
    frames = [int(x) for x in a.frames.split(",")]
    if a.q0:
        print("Q0 post", probe_q0(ns_e, ns_l, objs["CUP"], a.table_z, frames=[fr(T["reach"]), fr(T["slide0"]), (fr(T["slide0"]) + fr(T["slide1"])) // 2, fr(T["slide1"])]))
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "MATERIAL"
    sc.render.resolution_x, sc.render.resolution_y = 360, 640
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    cams = dict(wide=_cam("TEST_wide", (0.0, 1.9, 1.30), (0.0, -0.25, 0.95), 32, sc),
                table=_cam("TEST_table", (0.0, 1.0, 1.25), (0.0, -0.2, 0.80), 40, sc),
                lui=_cam("TEST_lui", (0.55, 0.8, 1.55), (0.30, -0.4, 1.45), 55, sc),
                top=_cam("TEST_top", (0.0, 0.9, 2.1), (0.0, -0.2, 0.75), 38, sc))
    os.makedirs(a.outdir, exist_ok=True)
    for f in frames:
        for cn in a.cams.split(","):
            _render(sc, cams[cn], f, os.path.join(a.outdir, "f%03d_%s.png" % (f, cn)))
    print("done %.0fs" % (time.time() - t0))


if __name__ == "__main__":
    main_test(sys.argv[1:] if "--" not in sys.argv else sys.argv[sys.argv.index("--") + 1:])
