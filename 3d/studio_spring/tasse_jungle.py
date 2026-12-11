"""tasse_jungle : decor tropical colombien en CLAY pour « La tasse » v3 (agent D, iter.12).

Terrasse en bois sur pilotis + balustrade, vallee degagee derriere (collines/montagnes etagees, riviere, palmiers,
bananiers, ciel clair). Formes simples, couleurs plates distinctes (une couleur par couche pour la profondeur).
Repere : monde Blender (droit) ; plan->Blender = tasse_set.W(p) = (x, -y, z). Camera principale a Blender (0,-1.5,1.2) qui
regarde +Y : le decor est donc a Y_b > 0 (derriere le couple, ELLE/LUI a Y_b = +0,50, table Y_b -0,30..+0,30).
Aucune coordonnee de tasse_set n'est modifiee ; FLOOR et WALL de tasse_set sont seulement masques (hide_render/viewport).

Contraintes de visibilite (calculees, voir rapport D) : le sommet de balustrade est a z 0,80 (sous l'oeil 1,2 m) ; on voit donc
la vallee a partir de y_b ~ 7 m ; sol de vallee z -0,15 ; collines moyennes y 11-14 ; montagnes lointaines y 15,5-17
(distance camera <= 19 m car clip_end des cameras T = 20 m ; `fix_cameras()` releve le clip par securite).

Noms (categories de tasse_clay.NAME_RULES) : terrace_* , palm_* (troncs), leaf_* (palmes/bananier), hill_* (collines,
montagnes, sol de vallee), river_*, sky_*.

Usage : tasse_jungle.build_jungle(scene) apres tasse_set.build_set() ; test :
  nice -n 15 .venv/bin/python studio_spring/tasse_jungle.py --test out/tasse/test/D
"""
from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bpy  # noqa: E402,I001
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

from studio_spring import tasse_set as S  # noqa: E402
from studio_spring import tasse_times as TT  # noqa: E402

# ----------------------------------------------------------------------------------------------- constantes (m, Blender)
DECK_X = (-2.2, 2.2)
DECK_Y = (-1.8, 1.00)              # front (camera) -> bord arriere (vallee)
RAIL_Y, RAIL_TOP, RAIL_MID = -TT.RAIL_Y / 100.0, TT.RAIL_H / 100.0, 0.50      # plan y=-86 -> Blender +0,86 ; h 1,00
POLE_SNAKE = Vector(TT.W_m(TT.SNAKE_POLE + (0,)))   # poteau du serpent (0,74 ; 0,86), h 1,00 : a DROITE, derriere LUI
PALM_LEFT_BASE = Vector((-0.78, 1.55, 0.0))   # palmier decoratif a gauche
VALLEY_Z = -0.15
SKY_Y = 18.0

COL = {  # couleurs plates distinctes (une par couche)
    "deck": (0.66, 0.46, 0.26), "pilotis": (0.40, 0.27, 0.16), "rail": (0.82, 0.64, 0.38),
    "trunk": (0.52, 0.36, 0.20), "frond": (0.10, 0.58, 0.16), "banana": (0.50, 0.78, 0.18),
    "valley": (0.40, 0.70, 0.25), "hill_near": (0.22, 0.55, 0.22), "hill_mid": (0.14, 0.46, 0.40),
    "mount_far": (0.42, 0.56, 0.80), "mount_far2": (0.56, 0.68, 0.88), "river": (0.12, 0.62, 0.92),
    "sky": (0.66, 0.88, 1.00), "cloud": (0.98, 0.99, 1.00), "slope": (0.30, 0.52, 0.20),
}


def _mat(key):
    return S.mat("JUNGLE_" + key, COL[key])


def _mesh_obj(name, bm, mat, smooth=True):
    return S._obj_from_bm(name, bm, mat, smooth)


def _box(name, size, key, loc):
    return S.box(name, size, _mat(key), loc)


def _cyl(name, r, h, key, loc, segs=14):
    """Cylindre vertical dont la base est a loc (z = bas)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    o = _mesh_obj(name, bm, _mat(key))
    o.location = loc
    return o


def _cone(name, rx, ry, h, key, loc, segs=18, top=0.12, z0=0.0):
    """Colline/montagne : tronc de cone elliptique a sommet arrondi (rayon haut = top * rayon bas)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=1.0, radius2=top, depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    bmesh.ops.scale(bm, vec=(rx, ry, 1.0), verts=bm.verts)
    o = _mesh_obj(name, bm, _mat(key))
    o.location = (loc[0], loc[1], z0)
    return o


def _trunk(name, base, height, lean, key="trunk", r0=0.085, r1=0.05, n=8, bend=0.0):
    """Tronc de palmier : cylindres empiles en cone, incline de `lean` (dx, dy) au sommet, courbe `bend`."""
    bm = bmesh.new()
    rings = []
    for i in range(n + 1):
        u = i / n
        c = Vector((lean[0] * u + bend * math.sin(math.pi * u), lean[1] * u, height * u))
        r = r0 + (r1 - r0) * u
        ring = [bm.verts.new(c + Vector((r * math.cos(a), r * math.sin(a), 0))) for a in [2 * math.pi * k / 12 for k in range(12)]]
        rings.append(ring)
    for i in range(n):
        for k in range(12):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % 12], rings[i + 1][(k + 1) % 12], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = _mesh_obj(name, bm, _mat(key))
    o.location = base
    return o, Vector((lean[0], lean[1], height))


def _leaf(name, length, width, lift, droop, key, loc, yaw_deg, roll_deg=0.0, segs=10):
    """Feuille/palme = plan courbe (bande effilee) le long de +X local ; leve de `lift` puis retombe de `droop`."""
    bm = bmesh.new()
    prev = None
    for i in range(segs + 1):
        u = i / segs
        x = length * u
        z = lift * u - droop * u * u
        w = width * 0.5 * (math.sin(math.pi * (0.12 + 0.88 * u)) ** 0.75) if u < 1 else 0.0
        a = bm.verts.new((x, -w, z))
        m = bm.verts.new((x, 0, z + 0.012))
        b = bm.verts.new((x, w, z))
        if prev:
            bm.faces.new((prev[0], prev[1], m, a))
            bm.faces.new((prev[1], prev[2], b, m))
        prev = (a, m, b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = _mesh_obj(name, bm, _mat(key), smooth=True)
    sol = o.modifiers.new("solid", "SOLIDIFY")
    sol.thickness = 0.008
    o.location = loc
    o.rotation_euler = (math.radians(roll_deg), 0.0, math.radians(yaw_deg))
    return o


def _palm_crown(prefix, top, n=8, length=1.25, width=0.20, lift=0.35, droop=0.95, yaw0=0.0, key="frond"):
    objs = []
    for k in range(n):
        yaw = yaw0 + k * 360.0 / n
        objs.append(_leaf("%s_%d" % (prefix, k), length * (0.9 + 0.2 * ((k * 5) % 3) / 2), width, lift, droop, key, top, yaw))
    return objs


def _banana(prefix, base, n=6, key="banana"):
    objs = []
    stem, _ = _trunk(prefix + "_stem", base, 0.55, (0.0, 0.0), key="trunk", r0=0.06, r1=0.045, n=3)
    objs.append(stem)
    top = Vector(base) + Vector((0, 0, 0.55))
    for k in range(n):
        yaw = -25 + k * 230.0 / (n - 1)          # eventail vers l'arriere/les cotes, jamais vers la camera
        objs.append(_leaf("%s_%d" % (prefix, k), 0.95, 0.30, 0.55, 0.95, key, top, yaw))
    return objs


def _river(name, y0, y1, z, key="river", seg=28):
    """Ruban sinueux d'axe +Y ; largeur croissante avec la distance (compense la perspective rasante)."""
    bm = bmesh.new()
    prev = None
    for i in range(seg + 1):
        u = i / seg
        y = y0 + (y1 - y0) * u
        cx = 3.2 * math.sin(u * 5.2 + 0.6) - 1.0
        w = 1.0 + 1.4 * u
        zz = ground_z(y) + 0.012
        a, b = bm.verts.new((cx - w, y, zz)), bm.verts.new((cx + w, y, zz))
        if prev:
            bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    return _mesh_obj(name, bm, _mat(key), smooth=False)


GROUND_PROFILE = [(1.00, -2.60), (3.0, -2.40), (5.0, -0.30), (6.5, -0.10), (10.0, 0.30), (14.0, 0.70), (SKY_Y - 0.6, 1.00)]


def ground_z(y):
    """Altitude du sol de vallee a la distance y : rampe qui MONTE vers le fond (versant d'en face) : la lisse a 1,00 m cache
    tout ce qui est a plus de 4,8 deg sous l'horizon ; un sol plat a z -0,15 serait invisible."""
    pr = GROUND_PROFILE
    if y <= pr[0][0]:
        return pr[0][1]
    for (y0, z0), (y1, z1) in zip(pr, pr[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return pr[-1][1]


def _ground(name, key="valley"):
    bm = bmesh.new()
    prev = None
    for y, z in GROUND_PROFILE:
        a, b = bm.verts.new((-16, y, z)), bm.verts.new((16, y, z))
        if prev:
            bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    return _mesh_obj(name, bm, _mat(key), smooth=False)


def fix_cameras(clip_end=60.0):
    """tasse_cam fixe clip_end=20 m : trop juste pour le fond. A rappeler apres tasse_cam.build_cameras()."""
    for c in bpy.data.cameras:
        c.clip_end = max(c.clip_end, clip_end)


def build_jungle(scene=None):
    """Ajoute le decor tropical a la scene courante (tasse_set.build_set deja fait). Retourne dict nom -> objet."""
    sc = scene or bpy.context.scene
    O = {}
    # --- terrasse : dalle + lames (alternance de deux hauteurs) + pilotis + balustrade
    x0, x1 = DECK_X
    y0, y1 = DECK_Y
    O["terrace_deck"] = _box("terrace_deck", (x1 - x0, y1 - y0, 0.12), "deck", ((x0 + x1) / 2, (y0 + y1) / 2, -0.06))
    n_pl = 18
    pw = (x1 - x0) / n_pl
    for i in range(n_pl):                                  # lames le long de Y (jointives, leger relief)
        o = _box("terrace_plank_%02d" % i, (pw - 0.012, y1 - y0, 0.01), "deck", (x0 + pw * (i + 0.5), (y0 + y1) / 2, 0.003))
        O[o.name] = o
    for i, (px, py) in enumerate([(-2.0, -1.6), (0.0, -1.6), (2.0, -1.6), (-2.0, 0.8), (0.0, 0.8), (2.0, 0.8), (-1.0, -0.2), (1.0, -0.2)]):
        O["terrace_pilotis_%d" % i] = _cyl("terrace_pilotis_%d" % i, 0.075, 2.6, "pilotis", (px, py, -2.62 + 0.0), 10)
    O["terrace_beam_a"] = _box("terrace_beam_a", (x1 - x0, 0.10, 0.12), "pilotis", (0, 0.8, -0.18))
    O["terrace_beam_b"] = _box("terrace_beam_b", (x1 - x0, 0.10, 0.12), "pilotis", (0, -1.6, -0.18))
    # balustrade (arriere) : poteaux + 2 lisses ; petit retour lateral a gauche/droite
    for i, px in enumerate([POLE_SNAKE.x + 0.5 * k for k in range(-5, 3) if k != 0]):
        O["terrace_post_%d" % i] = _box("terrace_post_%d" % i, (0.07, 0.07, RAIL_TOP), "rail", (px, RAIL_Y, RAIL_TOP / 2))
    O["terrace_post_snake"] = _cyl("terrace_post_snake", 0.05, RAIL_TOP, "rail", (POLE_SNAKE.x, POLE_SNAKE.y, 0.0), 16)
    O["terrace_rail_top"] = _box("terrace_rail_top", (x1 - x0, 0.10, 0.05), "rail", (0, RAIL_Y, RAIL_TOP + 0.025))
    O["terrace_rail_mid"] = _box("terrace_rail_mid", (x1 - x0, 0.05, 0.04), "rail", (0, RAIL_Y, RAIL_MID))
    for sx in (-1, 1):
        O["terrace_post_side_%d" % sx] = _box("terrace_post_side_%d" % sx, (0.07, 0.07, RAIL_TOP), "rail", (sx * 2.15, 0.04, RAIL_TOP / 2))
        O["terrace_rail_side_%d" % sx] = _box("terrace_rail_side_%d" % sx, (0.10, 0.82, 0.05), "rail", (sx * 2.15, 0.45, RAIL_TOP + 0.025))

    # --- vallee : sol, riviere, collines etagees, montagnes lointaines (couleurs distinctes par couche)
    O["hill_valley"] = _ground("hill_valley")
    O["river_main"] = _river("river_main", 9.0, SKY_Y - 1.0, 0.0)
    mid = [(-10, 12.0, 5.0, 0.9), (10.5, 12.5, 5.0, 1.0), (-4.5, 15.0, 4.0, 0.7), (5.0, 15.2, 4.0, 0.8)]   # cotes : le centre reste degage (riviere)
    for i, (x, y, r, h) in enumerate(mid):
        O["hill_mid_%d" % i] = _cone("hill_mid_%d" % i, r, r * 0.5, h + 2.6, "hill_mid", (x, y), 20, 0.08, z0=ground_z(y) - 2.6 + 0.0)
    far = [(-12, 16.2, 7.5, 2.4), (-5.5, 16.6, 6.5, 2.7), (1.5, 16.4, 7.0, 2.5), (8.5, 16.7, 7.0, 2.8), (15, 16.4, 7.0, 2.4)]
    for i, (x, y, r, h) in enumerate(far):
        O["hill_far_%d" % i] = _cone("hill_far_%d" % i, r, r * 0.35, h, "mount_far" if i % 2 == 0 else "mount_far2", (x, y), 22, 0.05, z0=0.0)
    # --- ciel : grand plan plat + 3 nuages (volumes aplatis)
    # ciel = couleur de fond du monde (plan eclaire par le Workbench : gris terne) ; seuls les nuages sont des objets
    for i, (cx, cz, s) in enumerate([(-3.5, 3.4, 1.0), (4.0, 3.9, 1.3), (0.5, 4.6, 0.8)]):
        for j, (dx, sc_) in enumerate([(-0.9, 0.7), (0.0, 1.0), (0.9, 0.75)]):
            o = S.ico("sky_cloud_%d_%d" % (i, j), 1.0, _mat("cloud"), (cx + dx * s * 1.2, SKY_Y - 1.0, cz + 0.15 * (j == 1)), 2, (1.5 * s * sc_, 0.5, 0.55 * s * sc_))
            O[o.name] = o

    # --- vegetation : palmiers (troncs + palmes), bananiers ; le tronc du serpent est PALM_LEFT_BASE
    t, tip = _trunk("palm_trunk_snake", PALM_LEFT_BASE, 2.7, (-0.12, 0.05), r0=0.09, r1=0.055, bend=0.06)
    O[t.name] = t
    for o in _palm_crown("leaf_palm_snake", PALM_LEFT_BASE + tip + Vector((0, 0, 0.0)), n=8, length=1.15, width=0.19, lift=0.30, droop=0.85, yaw0=10):
        O[o.name] = o
    # palmier de cadre a droite (hors couple), et petit palmier a gauche, plus loin
    for tag, base, h, lean in (("r", Vector((1.35, 1.9, 0.0)), 3.1, (0.15, 0.0)), ("l", Vector((-1.75, 2.6, 0.0)), 3.4, (0.20, 0.0)), ("far", Vector((0.2, 5.5, -0.15)), 3.6, (0.0, 0.0))):
        t, tip = _trunk("palm_trunk_%s" % tag, base, h, lean, r0=0.10, r1=0.06, bend=0.05)
        O[t.name] = t
        for o in _palm_crown("leaf_palm_%s" % tag, base + tip, n=8, length=1.3, width=0.22, lift=0.35, droop=0.95, yaw0=25):
            O[o.name] = o
    for tag, base in (("a", Vector((0.95, 1.6, 0.0))), ("b", Vector((-1.35, 1.5, 0.0))), ("c", Vector((1.9, 3.4, -0.1)))):
        for o in _banana("leaf_banana_" + tag, base):
            O[o.name] = o

    # --- fond de monde et rendu
    if sc.world is None:
        sc.world = bpy.data.worlds.new("W")
    sc.world.color = COL["sky"]
    return O


# ----------------------------------------------------------------------------------------------- test
def _test(outdir):
    from studio_spring import tasse_cam as C
    from studio_spring import tasse_trajectoires as T
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    O, _ = T.build_all(proxies=True, state_path=os.path.join(here, "out", "tasse_state.json"))
    J = build_jungle()
    cams = C.build_cameras()
    fix_cameras()
    sc = S.setup_render(engine="WORKBENCH", res=(360, 640))
    sc.world.color = COL["sky"]
    os.makedirs(outdir, exist_ok=True)
    print("objets decor :", len(J))
    for name, f in (("CAM_P1", 24), ("CAM_P8", 330)):
        sc.camera = cams[name]
        sc.frame_set(f)
        sc.render.filepath = os.path.join(outdir, "jungle_%s_f%03d.png" % (name, f))
        bpy.ops.render.render(write_still=True)
        print("OK", sc.render.filepath)


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test(sys.argv[sys.argv.index("--test") + 1])
