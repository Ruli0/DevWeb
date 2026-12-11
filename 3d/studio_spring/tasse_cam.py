"""tasse_cam : les 9 cameras (P1..P9, + P9B insert tasse) du film « La tasse », 9:16, §2 en constantes.

Repere du plan : metres ; x droite camera, y vers la camera (sud), z haut ; converti en monde Blender par tasse_set.W (Y_b = -y). Camera principale : sud y=+1,50 m, z=1,20 m.
Axe des 180 deg : ELLE (x=-0,30) regarde vers la droite, LUI (x=+0,32) vers la gauche ; toutes les cameras restent au SUD
(y > -0,50) ; gros plans a +/-35 deg de l'axe principal, dans le meme demi-plan. Largeur de champ fixee par la focale (capteur
36 mm en HORIZONTAL, image portrait).

Usage (controle Workbench, 360x640, 1 thread) :
  nice -n 15 .venv/bin/python studio_spring/tasse_cam.py --test out/tasse/test/T
"""
from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402,I001
from mathutils import Vector  # noqa: E402

from studio_spring import tasse_set as S  # noqa: E402
from studio_spring import tasse_times as TT  # noqa: E402

EL = Vector((S.ELLE_FEET[0], S.ELLE_FEET[1], S.ELLE_HEAD_Z))
LU = Vector((S.LUI_FEET[0], S.LUI_FEET[1], S.LUI_HEAD_Z))


def _off(center, deg, dist, z):
    """Camera au SUD de `center`, decalee de `deg` degres (+ = vers +x) autour de l'axe sud, a `dist` m."""
    a = math.radians(deg)
    return Vector((center.x + dist * math.sin(a), center.y + dist * math.cos(a), z))


def _cm3(p):
    return Vector([c / 100.0 for c in p])


def _tt(name):
    pos, tgt, focal = TT.CAMS[name]
    return (_cm3(pos), _cm3(tgt), focal, None)


# nom : (position, cible, focale mm, f/ (None = net partout)) ; P1, P8, P9a, P9b = tasse_times.CAMS (source unique)
CAMS = {
    "CAM_P1": _tt("P1"),                                                  # large 3/4 (30,150,120) -> (15,-50,98) 40 mm
    # P2 insert table, mains seules : tasse D->C, cote anse
    "CAM_P2": (Vector((-0.05, 0.62, 1.10)), Vector((-0.09, -0.12, 0.82)), 36, None),
    # P3 moyen 2 pers., tasse C au 1er plan (flou), LUI net
    "CAM_P3": (Vector((-0.20, 0.80, 1.00)), Vector((0.12, -0.45, 1.04)), 50, 2.8),
    # P4 gros plan ELLE a 35 deg (cote LUI, meme demi-plan)
    "CAM_P4": (_off(EL, 35, 1.00, 1.26), EL + Vector((0, 0, 0.0)), 72, None),
    # P5 large vue haute : C et D visibles, pot au-dessus de D, tasse C vide
    "CAM_P5": (Vector((0.10, 1.05, 1.95)), Vector((0.02, -0.22, 0.88)), 40, None),
    # P6 moyen 2 pers. (coup d'eponge)
    "CAM_P6": (Vector((0.15, 1.25, 1.20)), Vector((0.02, -0.40, 1.02)), 66, None),
    # P7 gros plan LUI 3/4 profil (a -35 deg, meme demi-plan)
    "CAM_P7": (_off(LU, -35, 1.00, 1.42), LU, 72, None),
    "CAM_P8": _tt("P8"),                                                  # large vue haute 38 mm, cible (10,-25,92)
    "CAM_P9a": _tt("P9a"),                                                # large (18,95,130) -> (18,-50,95) 30 mm
    "CAM_P9b": _tt("P9b"),                                                # 2 personnes (0,85,115) -> (0,-50,112) 50 mm
}

SHOT_CAM = {"P1": "CAM_P1", "P2": "CAM_P2", "P3": "CAM_P3", "P4": "CAM_P4", "P5": "CAM_P5", "P6": "CAM_P6",
            "P7": "CAM_P7", "P8": "CAM_P8", "P9a": "CAM_P9a", "P9b": "CAM_P9b"}
# image de controle par plan (milieu d'action) : P6 = F2, P8 = POT_LAND, P9a = en vol du serpent, P9b = tasse levee/boucle
TEST_FRAME = {"CAM_P1": 24, "CAM_P2": 80, "CAM_P3": 130, "CAM_P4": 150, "CAM_P5": 182, "CAM_P6": TT.EV["F2"],
              "CAM_P7": 284, "CAM_P8": TT.EV["POT_LAND"], "CAM_P9a": 376, "CAM_P9b": 420}


def shot_frames(name):
    a, b, _l = TT.shot_bounds()[name]
    return a, b - 1


def project_report(verbose=True):
    """Fonction pure (sans bpy) : projection steno des points cles de tasse_times.KEY_POINTS dans les marges (x 8-92 %, y 12-78 %)."""
    rows = []
    for shot, pts in TT.KEY_POINTS.items():
        cam = TT.CAMS[shot]
        for nm, p in pts:
            r = TT.project(cam, p)
            ok = r is not None and TT.MARGIN_X[0] <= r[0] <= TT.MARGIN_X[1] and TT.MARGIN_Y[0] <= r[1] <= TT.MARGIN_Y[1]
            rows.append((shot, nm, None if r is None else (round(r[0], 1), round(r[1], 1)), ok))
            if verbose:
                print("%-4s %-20s %s %s" % (shot, nm, rows[-1][2], "ok" if ok else "HORS MARGES"))
    return rows


def build_cameras(scene=None):
    sc = scene or bpy.context.scene
    out = {}
    for name, (pos_s, tgt_s, focal, fstop) in CAMS.items():
        pos, tgt = S.W(pos_s), S.W(tgt_s)
        cd = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
        cd.sensor_fit = "HORIZONTAL"
        cd.sensor_width = 36.0
        cd.lens = focal
        cd.clip_start, cd.clip_end = 0.05, float(TT.CLIP_END_M)
        cd.dof.use_dof = fstop is not None
        if fstop is not None:
            cd.dof.aperture_fstop = fstop
            cd.dof.focus_distance = (tgt - pos).length
        o = bpy.data.objects.get(name) or bpy.data.objects.new(name, cd)
        if o.name not in sc.collection.objects:
            sc.collection.objects.link(o)
        o.location = pos
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = (tgt - pos).to_track_quat("-Z", "Y")
        out[name] = o
    return out


def use_shot(shot, scene=None):
    """Active la camera du plan et la plage d'images."""
    sc = scene or bpy.context.scene
    sc.camera = bpy.data.objects[SHOT_CAM[shot]]
    sc.frame_start, sc.frame_end = shot_frames(shot)
    return sc.camera


def _test(outdir):
    from studio_spring import tasse_trajectoires as T
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    O, _ = T.build_all(proxies=True, state_path=os.path.join(here, "out", "tasse_state.json"),
                       tracks_path=os.path.join(here, "out", "tasse", "choreo_tracks.json"), clear=True)
    cams = build_cameras()
    sc = S.setup_render(engine="WORKBENCH", res=(360, 640))
    # lumiere douce pour le Workbench : soleil non necessaire (STUDIO) ; fond uni
    os.makedirs(outdir, exist_ok=True)
    for name, f in TEST_FRAME.items():
        sc.camera = cams[name]
        sc.frame_set(f)
        sc.render.filepath = os.path.join(outdir, "%s_f%03d.png" % (name, f))
        bpy.ops.render.render(write_still=True)
        print("OK", sc.render.filepath)


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test(sys.argv[sys.argv.index("--test") + 1])
    elif "--project" in sys.argv:
        project_report()
    else:
        S.build_set()
        cs = build_cameras()
        for n, o in cs.items():
            print(n, tuple(round(c * 100) for c in S.W(o.location)), "f=%dmm" % o.data.lens)
