"""Décor minimal du café (it.5) a l'echelle de Mila (1,37 m). Ne rend rien.

Repere : +Y = fond de salle, +X = droite du plan large, Mila regarde -Y.
build_cafe(scene, assets_loader=cafe_assets) -> SimpleNamespace(root, objs, anchors, metrics)
ATTENTION : le decor est translate de -mila_spot ; `mila_spot` = (0,0,0) (Mila reste a l'origine).
poly_count(cafe) -> int
"""
from __future__ import annotations

import math
import time
from types import SimpleNamespace

import bmesh
import bpy
from mathutils import Vector

# ---- dimensions (m) ----
X0, X1, Y0, Y1, H = -3.2, 3.6, -3.5, 4.0, 2.9          # salle
WALL = 0.2
COUNTER_X0, COUNTER_X1, COUNTER_Y0, COUNTER_Y1 = 1.9, 2.55, 0.6, 3.2
COUNTER_TOP = 0.92
WIN_X0, WIN_X1, WIN_Z0, WIN_Z1 = -0.5, 2.5, 0.85, 2.45
DOOR_X0, DOOR_X1, DOOR_H = -1.9, -1.0, 2.1
MILA_SPOT = Vector((0.4, 0.9, 0.0))


# ------------------------------------------------------------------ helpers
def _mat(name, color, rough=0.85, metal=0.0, emission=None, strength=1.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if emission is not None:
        n = nt.nodes.new("ShaderNodeEmission")
        n.inputs["Color"].default_value = (*emission, 1)
        n.inputs["Strength"].default_value = strength
        nt.links.new(n.outputs["Emission"], out.inputs["Surface"])
    else:
        n = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n.inputs["Base Color"].default_value = (*color, 1)
        n.inputs["Roughness"].default_value = rough
        n.inputs["Metallic"].default_value = metal
        nt.links.new(n.outputs["BSDF"], out.inputs["Surface"])
    return m


def _box_uv(bm, scale):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for lp in f.loops:
            p = lp.vert.co
            lp[uv].uv = (p[a] * scale, p[b] * scale)


def _box(name, lo, hi, mat, coll, uv_scale=1.0, bevel=0.0):
    """Boite alignee aux axes de (lo) a (hi), coordonnees monde (objet a l'origine)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    s = [abs(hi[i] - lo[i]) for i in range(3)]
    for v in bm.verts:
        v.co = Vector((v.co.x * s[0] + c[0], v.co.y * s[1] + c[1], v.co.z * s[2] + c[2]))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES')
    bm.normal_update()
    _box_uv(bm, uv_scale)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def _cyl(name, center, r, h, mat, coll, axis='Z', seg=24):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    for v in bm.verts:
        p = v.co.copy()
        if axis == 'Y':
            p = Vector((p.x, p.z, p.y))
        elif axis == 'X':
            p = Vector((p.z, p.y, p.x))
        v.co = p + Vector(center)
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def _plane(name, x0, x1, y, z0, z1, mat, coll):
    """Plan vertical (normale -Y) a Y=y."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [], [(0, 3, 2, 1)])
    me.update()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def _bbox(objs):
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in objs:
        mw = o.matrix_basis
        for c in o.bound_box:
            w = mw @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def _place(objs, cx, cy, zbot, rot_z=0.0):
    """Pose un groupe d'objets sans parent : centre xy de la bbox -> (cx,cy), bas -> zbot."""
    if rot_z:
        for o in objs:
            o.rotation_euler = (0, 0, rot_z)
    lo, hi = _bbox(objs)
    d = Vector((cx - (lo.x + hi.x) / 2, cy - (lo.y + hi.y) / 2, zbot - lo.z))
    for o in objs:
        o.location = o.location + d
    return _bbox(objs)


def _instance(src, name, coll):
    o = bpy.data.objects.new(name, src.data)   # mesh + materiaux partages (instance liee)
    coll.objects.link(o)
    return o


def _drop(objs):
    for o in objs:
        me = o.data
        bpy.data.objects.remove(o)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


def _by_name(objs, key):
    return next(o for o in objs if o.name.startswith(key) and not o.name.endswith("_lid"))


def _seat_height(o):
    """Hauteur d'assise = z max des sommets assez eloignes de l'axe (rayon > 0,15)."""
    zs = [v.co.z for v in o.data.vertices if math.hypot(v.co.x, v.co.y) > 0.15]
    return max(zs) if zs else 0.0


# ------------------------------------------------------------------ build
def build_cafe(scene, assets_loader=None):
    if assets_loader is None:
        from studio_spring import cafe_assets as assets_loader
    t0 = time.time()
    root = bpy.data.collections.new("CAFE")
    scene.collection.children.link(root)
    objs = []
    add = objs.append

    wood = assets_loader.load_material("dark_wood")
    floor_m = assets_loader.load_material("plank_flooring_04")
    plaster = _mat("CAFE_plaster", (0.20, 0.14, 0.11), 0.9)
    plaster_d = _mat("CAFE_ceiling", (0.09, 0.07, 0.06), 0.95)
    door_black = _mat("CAFE_door_dark", (0.02, 0.012, 0.007), 1.0)
    metal = _mat("CAFE_espresso", (0.07, 0.06, 0.055), 0.32, metal=0.55)
    copper = _mat("CAFE_copper", (0.55, 0.28, 0.12), 0.3, metal=1.0)
    win_em = _mat("CAFE_window_night", (0, 0, 0), emission=(0.04, 0.10, 0.40), strength=2.0)

    # --- salle : sol, plafond, murs (mur avant absent)
    add(_box("Floor", (X0 - WALL, Y0, -0.05), (X1 + WALL, Y1 + WALL, 0.0), floor_m, root, uv_scale=0.6))
    add(_box("Ceiling", (X0 - WALL, Y0, H), (X1 + WALL, Y1 + WALL, H + 0.1), plaster_d, root))
    add(_box("Wall_right", (X1, Y0, 0), (X1 + WALL, Y1 + WALL, H), plaster, root))
    add(_box("Wall_left", (X0 - WALL, Y0, 0), (X0, Y1 + WALL, H), plaster, root))
    yb0, yb1 = Y1, Y1 + WALL
    add(_box("Wall_back_L", (X0 - WALL, yb0, 0), (DOOR_X0, yb1, H), plaster, root))
    add(_box("Wall_back_doorhead", (DOOR_X0, yb0, DOOR_H), (DOOR_X1, yb1, H), plaster, root))
    add(_box("Wall_back_mid", (DOOR_X1, yb0, 0), (WIN_X0, yb1, H), plaster, root))
    add(_box("Wall_back_below_window", (WIN_X0, yb0, 0), (WIN_X1, yb1, WIN_Z0), plaster, root))
    add(_box("Wall_back_above_window", (WIN_X0, yb0, WIN_Z1), (WIN_X1, yb1, H), plaster, root))
    add(_box("Wall_back_R", (WIN_X1, yb0, 0), (X1 + WALL, yb1, H), plaster, root))

    # --- fenetre : ouverture 3,0 m, cadre, 2 montants, plan emissif bleu nuit
    fw = 0.06
    add(_box("Window_sill", (WIN_X0 - 0.05, Y1 - 0.12, WIN_Z0 - 0.04), (WIN_X1 + 0.05, yb1, WIN_Z0), wood, root))
    add(_box("Window_frame_top", (WIN_X0, Y1 + 0.02, WIN_Z1 - fw), (WIN_X1, Y1 + 0.14, WIN_Z1), wood, root))
    add(_box("Window_frame_left", (WIN_X0, Y1 + 0.02, WIN_Z0), (WIN_X0 + fw, Y1 + 0.14, WIN_Z1), wood, root))
    add(_box("Window_frame_right", (WIN_X1 - fw, Y1 + 0.02, WIN_Z0), (WIN_X1, Y1 + 0.14, WIN_Z1), wood, root))
    for i, xm in enumerate((WIN_X0 + (WIN_X1 - WIN_X0) / 3, WIN_X0 + 2 * (WIN_X1 - WIN_X0) / 3), 1):
        add(_box("Window_mullion_%d" % i, (xm - 0.035, Y1 + 0.02, WIN_Z0), (xm + 0.035, Y1 + 0.14, WIN_Z1), wood, root))
    add(_plane("Window_night", WIN_X0 - 0.1, WIN_X1 + 0.1, yb1 + 0.3, WIN_Z0 - 0.1, WIN_Z1 + 0.1, win_em, root))
    objs[-1].name = "Window_night"
    # --- porte : cadre + noir chaud derriere
    add(_box("Door_frame_L", (DOOR_X0, Y1 - 0.02, 0), (DOOR_X0 + 0.07, yb1, DOOR_H), wood, root))
    add(_box("Door_frame_R", (DOOR_X1 - 0.07, Y1 - 0.02, 0), (DOOR_X1, yb1, DOOR_H), wood, root))
    add(_box("Door_frame_top", (DOOR_X0, Y1 - 0.02, DOOR_H - 0.07), (DOOR_X1, yb1, DOOR_H), wood, root))
    add(_box("Door_dark", (DOOR_X0, yb1, 0), (DOOR_X1, yb1 + 0.3, DOOR_H), door_black, root))

    # --- comptoir : corps + plateau (1 chanfrein)
    add(_box("Counter_body", (COUNTER_X0, COUNTER_Y0, 0.0), (COUNTER_X1, COUNTER_Y1, COUNTER_TOP - 0.04), wood, root, uv_scale=0.8))
    add(_box("Counter_top", (COUNTER_X0 - 0.07, COUNTER_Y0 - 0.03, COUNTER_TOP - 0.04),
             (COUNTER_X1, COUNTER_Y1 + 0.03, COUNTER_TOP), wood, root, uv_scale=0.8, bevel=0.012))
    # espresso : boite + 2 cylindres (groupes)
    ex, ey = 2.25, 2.7
    add(_box("Espresso_body", (ex - 0.225, ey - 0.275, COUNTER_TOP), (ex + 0.225, ey + 0.275, COUNTER_TOP + 0.45), metal, root))
    add(_cyl("Espresso_boiler", (ex, ey, COUNTER_TOP + 0.45), 0.14, 0.10, copper, root, axis='Z', seg=24))
    add(_box("Espresso_tray", (ex - 0.26, ey - 0.25, COUNTER_TOP), (ex - 0.14, ey + 0.25, COUNTER_TOP + 0.03), copper, root))
    for i, dy in enumerate((-0.12, 0.12), 1):
        add(_cyl("Espresso_group_%d" % i, (ex - 0.225 - 0.04, ey + dy, COUNTER_TOP + 0.20), 0.035, 0.08, metal, root, axis='X', seg=16))

    # --- modeles PH
    coll = root
    # tabourets x3 (instances liees)
    stool0 = assets_loader.load_model("bar_chair_round_01", coll)[0]
    stools = [stool0] + [_instance(stool0, "bar_chair_round_01.%03d" % i, coll) for i in (1, 2)]
    for s, y, rz in zip(stools, (1.2, 2.0, 2.8), (0.3, -0.2, 0.5)):
        s.scale = (0.88, 0.88, 0.88)          # assise 0,751 -> 0,66 m (echelle de Mila)
        _place([s], 1.48, y, 0.0, rz)
    objs += stools
    # table ronde
    table = assets_loader.load_model("round_wooden_table_02", coll)[0]
    _place([table], -1.6, 1.9, 0.0)
    objs.append(table)
    # tea set : tasse+soucoupe sur le comptoir, theiere sur la table
    ts = assets_loader.load_model("tea_set_01", coll)
    cup = _by_name(ts, "tea_set_01_cup_small_01")
    saucer = _by_name(ts, "tea_set_01_saucer_circular_04")
    pot = [o for o in ts if o.name.startswith("tea_set_01_teapot_01")]
    _drop([o for o in ts if o not in [cup, saucer] + pot])
    cup_x, cup_y = 2.05, 1.25
    slo, shi = _place([saucer], cup_x, cup_y, COUNTER_TOP)
    _place([cup], cup_x, cup_y, shi.z - 0.002, rot_z=math.radians(-50))
    _place(pot, -1.6, 1.9, 0.746 + 0.0)
    objs += [cup, saucer] + pot
    # suspension
    lamp = assets_loader.load_model("hanging_industrial_lamp", coll)[0]
    lamp.location = (2.2, 1.6, H - 0.015)
    objs.append(lamp)
    # plante sur l'appui de fenetre
    plant = assets_loader.load_model("potted_plant_04", coll)
    _place(plant, 0.2, Y1 - 0.02, WIN_Z0)
    objs += plant
    # etagere murale (face -X) derriere le comptoir, 2 bouteilles sur le comptoir
    shelf_all = assets_loader.load_model("wooden_display_shelves_01", coll)
    shelf = [o for o in shelf_all if o.name == "wooden_display_shelves_01"]
    _drop([o for o in shelf_all if o not in shelf])
    _place(shelf, X1 - 0.19, 1.9, 0.0, rot_z=math.radians(-90))
    objs += shelf
    wb = assets_loader.load_model("wine_bottles_01", coll)
    keep = [o for o in wb if o.name.endswith(("alsace", "burgundy"))]
    _drop([o for o in wb if o not in keep])
    for o, y in zip(keep, (3.05, 3.15)):
        _place([o], 2.25, y, COUNTER_TOP)
    objs += keep

    # --- metriques mesurees
    def top(o):
        return _bbox([o])[1].z
    sx = Vector((1.0, 0, 0))
    stool_seat = _seat_height(stool0) * 0.88
    metrics = {
        "stool_seat": round(stool_seat, 3),
        "stool_total_h": round(top(stool0) - _bbox([stool0])[0].z, 3),
        "stool_scale": 0.88,
        "table_top": round(top(table), 3),
        "counter_top": COUNTER_TOP,
        "window_width": WIN_X1 - WIN_X0,
        "window_mullions": sum(1 for o in objs if o.name.startswith("Window_mullion")),
        "cup_gap_to_saucer": round(_bbox([cup])[0].z - _bbox([saucer])[1].z, 4),
        "saucer_gap_to_counter": round(_bbox([saucer])[0].z - COUNTER_TOP, 4),
    }
    anchors = {
        "mila_spot": MILA_SPOT.copy(),
        "table_cup": Vector((cup_x, cup_y, COUNTER_TOP)),
        "window_center": Vector(((WIN_X0 + WIN_X1) / 2, Y1, (WIN_Z0 + WIN_Z1) / 2)),
        "bar_top_center": Vector(((COUNTER_X0 + COUNTER_X1) / 2, (COUNTER_Y0 + COUNTER_Y1) / 2, COUNTER_TOP)),
        "door_center": Vector(((DOOR_X0 + DOOR_X1) / 2, Y1, DOOR_H / 2)),
        "phil_spot": Vector((2.64, 1.25, 0.0)),
        "camera_wide": Vector((1.3, -3.2, 1.25)),
        "camera_cup": Vector((1.3, 0.55, 1.28)),
    }
    # Spring ne se deplace pas (poses IK en monde, meshes non parentes) : le decor est
    # translate pour que mila_spot soit l'ORIGINE (Mila reste a (0,0,0)).
    shift = -MILA_SPOT
    for o in objs:
        o.location = o.location + shift
    for k in anchors:
        anchors[k] = anchors[k] + shift
    cafe = SimpleNamespace(root=root, objs=objs, anchors=anchors, metrics=metrics)
    metrics["build_s"] = round(time.time() - t0, 2)
    metrics["polys"] = poly_count(cafe)
    return cafe


def poly_count(cafe) -> int:
    return sum(len(o.data.polygons) for o in cafe.objs if o.type == 'MESH')
