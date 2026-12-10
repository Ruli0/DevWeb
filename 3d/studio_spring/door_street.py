"""Porte d'entree + exterieur de nuit (it.8, agent A3). Ne rend rien.

Repere MONDE (apres le decalage de build_cafe : SHIFT = -MILA_SPOT = (-0.4,-0.9,0)).
  * La salle est a y < Y1+SHIFT.y ; le mur du fond (porte + fenetre) est a y = 3.1..3.3 ; la RUE est a y > 3.3 (+Y).
  * Mila (Spring regarde -Y) arrive de la rue en marchant vers -Y, pousse la porte (qui s'ouvre vers l'INTERIEUR,
    donc vers -Y) et entre. Axe de la porte : x = -1.85, ouverture libre x -2.23..-1.47, hauteur 2.03.
API
  build_exterior(scene) -> ns   trottoir, chaussee mouillee, facade d'en face, lampadaire, bokeh, ciel HDRI
  build_door(scene)     -> ns   battant (gond a gauche, x min) ; ns.leaf pivote sur Z autour du gond
  animate_door(ns, f0, f1, open_deg=70, start_deg=0)   cles sur frames PAIRES, interpolation CONSTANTE, sans rebond
  door_targets(ns, deg=0.0) -> {'push_world','push_normal','handle_world','clear_corridor', 'push_fn'}
  cam_street(scene, res=(720,1280)) -> camera (vue rue, 3/4 cote trottoir)
  CAM_STREET : constantes de la camera (loc, target, lens) pour A2 / build_night
"""
from __future__ import annotations

import math
import os
from types import SimpleNamespace

import bpy
import bmesh
from mathutils import Vector

from studio_spring import cafe_layout as L

SHIFT = Vector((-L.MILA_SPOT.x, -L.MILA_SPOT.y, 0.0))
WALL_EXT_Y = L.Y1 + L.WALL + SHIFT.y          # 3.3 : face exterieure du mur de façade
DOOR_X0 = L.DOOR_X0 + SHIFT.x                 # -2.30 (bord gauche de l'ouverture brute)
DOOR_X1 = L.DOOR_X1 + SHIFT.x                 # -1.40
DOOR_CX = (DOOR_X0 + DOOR_X1) / 2             # -1.85
JAMB = 0.07                                   # epaisseur des montants (cafe_layout)
OPEN_X0, OPEN_X1 = DOOR_X0 + JAMB, DOOR_X1 - JAMB      # -2.23 .. -1.47
OPEN_H = L.DOOR_H - JAMB                      # 2.03
HINGE_X = OPEN_X0 + 0.0225 + 0.002            # axe du gond (cylindre r = T/2, ne mord jamais le montant)
LEAF_W = (OPEN_X1 - 0.003) - HINGE_X          # largeur gond -> bord libre
LEAF_H = OPEN_H - 0.006
LEAF_T = 0.045
LEAF_Y = (L.Y1 + SHIFT.y) + (L.WALL / 2)      # 3.2 : plan median du mur / du battant
PUSH_Z = 0.95
PUSH_U = 0.50                                 # abscisse locale (m depuis le gond) du point de poussee
HANDLE_U = LEAF_W - 0.07

SIDEWALK_Y1 = 5.1
CURB_DROP = 0.14
ROAD_Y1 = 9.6
FACADE_Y = 10.2
LAMP_POS = Vector((-4.3, 4.75, 0.0))
LAMP_XS = (-4.3, 7.0, -10.5, -16.8)                  # lampadaires espaces le long du bord de trottoir (le 1er = ns.lamp)
GX = 42.0                                     # demi-longueur de la rue (la rue file au loin, vers -X)

# camera de rue : 3/4 depuis le trottoir, cote +X, regarde Mila qui arrive vers la porte
CAM_STREET = dict(loc=(3.1, 5.3, 1.2), target=(-1.95, 3.9, 1.0), lens=34.0, fstop=2.4)

_MAT_CACHE = {}


# ------------------------------------------------------------------ helpers
def _coll(scene, name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


def _principled(name, color, rough, metal=0.0, **extra):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    for k, v in extra.items():
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
    return m


def _emissive(name, color, strength):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def _wet_surface(name, base_dark, base_light, scale, rough_lo=0.16, rough_hi=0.55, bump=0.25, brick=False,
                 paver=False):
    """Materiau mouille procedural : couleur + rugosite modulees par du bruit (flaques = rugosite basse >= 0,15)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 6.0
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    # couleur
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*base_dark, 1)
    ramp.color_ramp.elements[1].color = (*base_light, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    col = ramp.outputs["Color"]
    if brick:
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.inputs["Scale"].default_value = 3.2
        br.inputs["Mortar Size"].default_value = 0.018
        br.inputs["Color1"].default_value = (*base_light, 1)
        br.inputs["Color2"].default_value = (*base_dark, 1)
        br.inputs["Mortar"].default_value = (0.01, 0.009, 0.009, 1)
        nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
        col = br.outputs["Color"]
    nt.links.new(col, bsdf.inputs["Base Color"])
    # rugosite : bruit remappe (flaques/zones seches)
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["From Min"].default_value = 0.35
    rr.inputs["From Max"].default_value = 0.65
    rr.inputs["To Min"].default_value = rough_lo
    rr.inputs["To Max"].default_value = rough_hi
    rr.clamp = True
    nt.links.new(nz.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump
    bmp.inputs["Distance"].default_value = 0.01
    nt.links.new(nz.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.6
    if paver:
        # paves : briques claires/sombres irregulieres, joints creux ; rugosite plus basse dans les joints mouilles
        pv = nt.nodes.new("ShaderNodeTexBrick")
        pv.inputs["Scale"].default_value = scale
        pv.inputs["Mortar Size"].default_value = 0.035
        pv.inputs["Mortar Smooth"].default_value = 0.4
        pv.inputs["Bias"].default_value = 0.0
        pv.inputs["Brick Width"].default_value = 0.5
        pv.inputs["Row Height"].default_value = 0.25
        pv.inputs["Color1"].default_value = (*base_light, 1)
        pv.inputs["Color2"].default_value = (*base_dark, 1)
        pv.inputs["Mortar"].default_value = (0.006, 0.006, 0.007, 1)
        nt.links.new(mp.outputs["Vector"], pv.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1.0
        nt.links.new(pv.outputs["Color"], mix.inputs[6])
        nt.links.new(ramp.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = 'ADD'
        nt.links.new(nz.outputs["Fac"], add.inputs[0])
        nt.links.new(pv.outputs["Fac"], add.inputs[1])
        nt.links.new(add.outputs[0], bmp.inputs["Height"])
        bmp.inputs["Strength"].default_value = 0.8
    return m


def _add_box(bm, lo, hi, mi=0, bevel=0.0):
    """Boite alignee (coordonnees locales) ajoutee a un bmesh, material_index mi."""
    g = bmesh.ops.create_cube(bm, size=1.0)
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    s = [abs(hi[i] - lo[i]) for i in range(3)]
    verts = g["verts"]
    for v in verts:
        v.co = Vector((v.co.x * s[0] + c[0], v.co.y * s[1] + c[1], v.co.z * s[2] + c[2]))
    faces = {f for v in verts for f in v.link_faces}
    for f in faces:
        f.material_index = mi
    if bevel > 0:
        edges = list({e for f in faces for e in f.edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect='EDGES')
    return verts


def _add_cyl(bm, center, r, depth, mi, axis='Z', seg=14):
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=depth)
    for v in g["verts"]:
        p = v.co.copy()
        if axis == 'Y':
            p = Vector((p.x, p.z, p.y))
        elif axis == 'X':
            p = Vector((p.z, p.y, p.x))
        v.co = p + Vector(center)
    for f in {f for v in g["verts"] for f in v.link_faces}:
        f.material_index = mi


def _mesh_obj(name, bm, mats, coll, loc=(0, 0, 0)):
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o.location = loc
    return o


def _box_obj(name, lo, hi, mat, coll, bevel=0.0):
    bm = bmesh.new()
    _add_box(bm, lo, hi, 0, bevel)
    return _mesh_obj(name, bm, [mat], coll)


def _uv_box(o, scale=1.0):
    me = o.data
    uv = me.uv_layers.new(name="UV")
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for li in poly.loop_indices:
            p = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (p[a] * scale, p[b] * scale)


def _sky(scene):
    """HDRI nuit pond_bridge_night. Ne remplace pas un monde deja pourvu d'un Environment Texture (A2)."""
    w = scene.world
    if w is not None and w.node_tree is not None and any(n.type == 'TEX_ENVIRONMENT' for n in w.node_tree.nodes):
        return w
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "assets", "polyhaven", "hdris", "pond_bridge_night")
    path = next((os.path.join(root, f) for f in sorted(os.listdir(root)) if f.lower().endswith((".hdr", ".exr"))), None) \
        if os.path.isdir(root) else None
    w = bpy.data.worlds.new("NightSky")
    scene.world = w
    nt = w.node_tree
    if nt is None:
        w.use_nodes = True
        nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    if path:
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(path, check_existing=True)
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.35
    else:
        bg.inputs["Color"].default_value = (0.004, 0.007, 0.02, 1)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return w


# ------------------------------------------------------------------ exterieur
_RNG_SEED = 8


def _tube(name, polylines, r, mat, coll, loc=(0, 0, 0), cyclic=False, res=2, rot=(0, 0, 0)):
    """Courbe POLY(s) avec epaisseur (bevel) : cadres de velo, rampes, neon... `polylines` = liste de listes de points."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = '3D'
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = r, res, True
    for pts in polylines:
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (p[0], p[1], p[2], 1.0)
        sp.use_cyclic_u = cyclic
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    coll.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    return o


def _circle_pts(cx, cy, cz, r, n=22, plane='XZ'):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = r * math.cos(a), r * math.sin(a)
        pts.append((cx + c, cy, cz + s) if plane == 'XZ' else (cx, cy + c, cz + s))
    return pts


def _glow_sphere(name, loc, r, color, strength, coll, power=3.0):
    """Halo : sphere visible camera seulement, intensite = (1 - facing)^p (centre brillant, bord transparent)."""
    m = bpy.data.materials.get(name + "_m")
    if m is None:
        m = bpy.data.materials.new(name + "_m")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        mixs = nt.nodes.new("ShaderNodeMixShader")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*color, 1)
        em.inputs["Strength"].default_value = strength
        # it.11 3A' : poids = (normale . vue)^p : 1 au centre, 0 au bord -> aucun contour de sphere/disque visible
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        dt = nt.nodes.new("ShaderNodeVectorMath")
        dt.operation = 'DOT_PRODUCT'
        nt.links.new(geo.outputs["Normal"], dt.inputs[0])
        nt.links.new(geo.outputs["Incoming"], dt.inputs[1])
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation, inv.use_clamp = 'ABSOLUTE', True
        nt.links.new(dt.outputs["Value"], inv.inputs[0])
        pw = nt.nodes.new("ShaderNodeMath")
        pw.operation, pw.inputs[1].default_value = 'POWER', power + 1.0
        nt.links.new(inv.outputs[0], pw.inputs[0])
        nt.links.new(pw.outputs[0], mixs.inputs[0])
        nt.links.new(tr.outputs[0], mixs.inputs[1])
        nt.links.new(em.outputs[0], mixs.inputs[2])
        nt.links.new(mixs.outputs[0], out.inputs["Surface"])
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r)
    o = _mesh_obj(name, bm, [m], coll, loc=loc)
    o.visible_shadow = False
    o.visible_diffuse = False
    return o


# palette de vitres allumees : (couleur, intensite)
_WIN_PAL = {"amber": ((1.0, 0.52, 0.2), 4.0), "yellow": ((1.0, 0.78, 0.42), 3.2), "soft": ((1.0, 0.86, 0.68), 2.4),
            "tv": ((0.45, 0.62, 1.0), 2.2), "dim": ((1.0, 0.45, 0.16), 1.1), "lamp": ((1.0, 0.6, 0.28), 6.0)}
_SHUT = {"green": (0.045, 0.085, 0.06), "grey": (0.09, 0.1, 0.11), "brown": (0.1, 0.055, 0.035),
         "blue": (0.05, 0.075, 0.13)}


def _window(coll, x, z, w, h, mode="dark", shutter=None, yw=None, closed=False, curtain=False):
    """Fenetre sur le mur de façade (face +Y) : cadre, linteau, appui, vitre (allumee/eteinte), volets/rideau."""
    yw = WALL_EXT_Y if yw is None else yw
    frame = _principled("EXT_wframe", (0.2, 0.19, 0.17), 0.6)
    sill = _principled("EXT_sill", (0.16, 0.15, 0.14), 0.7)
    if mode in _WIN_PAL:
        col, st = _WIN_PAL[mode]
        glass = _emissive("EXT_win_" + mode, col, st)
    else:
        glass = _principled("EXT_win_dark", (0.01, 0.014, 0.02), 0.05, **{"Specular IOR Level": 0.8})
    shm = None
    if shutter:
        shm = _principled("EXT_shutter_" + shutter, _SHUT[shutter], 0.55)
    curt = _principled("EXT_curtain", (0.45, 0.3, 0.2), 0.9)
    bm = bmesh.new()
    x0, x1, z0, z1 = x - w / 2, x + w / 2, z - h / 2, z + h / 2
    _add_box(bm, (x0, yw, z0), (x1, yw + 0.02, z1), 1)                          # vitre (renfoncee)
    t = 0.05
    for lo, hi in (((x0 - t, yw, z0 - t), (x0, yw + 0.07, z1 + t)), ((x1, yw, z0 - t), (x1 + t, yw + 0.07, z1 + t)),
                   ((x0, yw, z0 - t), (x1, yw + 0.07, z0)), ((x0, yw, z1), (x1, yw + 0.07, z1 + t))):
        _add_box(bm, lo, hi, 0)
    _add_box(bm, (x - 0.012, yw, z0), (x + 0.012, yw + 0.06, z1), 0)           # meneau
    _add_box(bm, (x0, yw, z1 - h * 0.28), (x1, yw + 0.06, z1 - h * 0.28 + 0.022), 0)   # imposte
    _add_box(bm, (x0 - 0.09, yw, z0 - t - 0.05), (x1 + 0.09, yw + 0.13, z0 - t), 2)    # appui
    _add_box(bm, (x0 - 0.08, yw, z1 + t), (x1 + 0.08, yw + 0.05, z1 + t + 0.06), 2)    # linteau
    mats = [frame, glass, sill]
    if curtain:
        _add_box(bm, (x0, yw + 0.025, z0 + h * 0.35), (x1 - w * 0.35, yw + 0.04, z1), 3)   # rideau tire d'un cote
        mats.append(curt)
    if shm is not None:
        mats.append(shm)
        k = len(mats) - 1
        if closed:
            _add_box(bm, (x0 - 0.01, yw + 0.075, z0 - 0.01), (x, yw + 0.1, z1 + 0.01), k)
            _add_box(bm, (x, yw + 0.075, z0 - 0.01), (x1 + 0.01, yw + 0.1, z1 + 0.01), k)
        else:   # volets ouverts a plat contre le mur
            _add_box(bm, (x0 - w / 2 - t - 0.02, yw, z0 - t), (x0 - t - 0.02, yw + 0.03, z1 + t), k)
            _add_box(bm, (x1 + t + 0.02, yw, z0 - t), (x1 + w / 2 + t + 0.02, yw + 0.03, z1 + t), k)
    return _mesh_obj("EXT_win_%d_%d" % (round(x * 10), round(z * 10)), bm, mats, coll)


def _bike(coll, x, y, along=1.0):
    """Velo appuye contre le mur : roues, cadre, guidon, selle (courbes a epaisseur)."""
    tire = _principled("EXT_bike_tire", (0.01, 0.01, 0.01), 0.7)
    paint = _principled("EXT_bike_paint", (0.35, 0.03, 0.025), 0.3, metal=0.6)
    steel = _principled("EXT_bike_steel", (0.5, 0.5, 0.52), 0.3, metal=1.0)
    out = []
    R, wb = 0.34, 1.0
    wheels = _tube("EXT_bike_wheels", [_circle_pts(-wb / 2, 0, R, R, 26), _circle_pts(wb / 2, 0, R, R, 26)], 0.016, tire, coll,
                   cyclic=True)
    rim = _tube("EXT_bike_rims", [_circle_pts(-wb / 2, 0, R, R - 0.03, 20), _circle_pts(wb / 2, 0, R, R - 0.03, 20)], 0.006, steel, coll,
                cyclic=True, res=1)
    fr = [[(-wb / 2, 0, R), (-0.05, 0, 0.36), (0.12, 0, 0.82), (-0.3, 0, 0.74), (-wb / 2, 0, R)],
          [(-0.05, 0, 0.36), (wb / 2, 0, R), (0.42, 0, 0.86), (0.12, 0, 0.82)],
          [(0.42, 0, 0.86), (0.5, 0, 1.0), (0.3, 0.0, 1.02)], [(0.5, -0.2, 0.99), (0.5, 0.2, 0.99)],
          [(-0.3, 0, 0.74), (-0.3, 0, 0.86), (-0.38, 0, 0.88), (-0.2, 0, 0.88)]]
    frame = _tube("EXT_bike_frame", fr, 0.014, paint, coll, res=2)
    for o in (wheels, rim, frame):
        o.location = (x, y, 0.0)
        o.rotation_euler = (math.radians(-12), 0, math.radians(along))   # penche vers le mur (-Y)
        out.append(o)
    return out


def _car(coll, x, y, yaw_deg=0.0, color=(0.02, 0.05, 0.09)):
    """Voiture garee (silhouette simple : caisse, habitacle effile, vitres, 4 roues, feux rouges)."""
    paint = _principled("EXT_car_paint", color, 0.12, metal=0.5, **{"Coat Weight": 1.0, "Coat Roughness": 0.04})
    glass = _principled("EXT_car_glass", (0.005, 0.007, 0.01), 0.04)
    tire = _principled("EXT_car_tire", (0.012, 0.012, 0.012), 0.7)
    lamp = _emissive("EXT_car_tail", (1.0, 0.03, 0.02), 7.0)
    park = _emissive("EXT_car_front", (1.0, 0.75, 0.45), 0.8)
    chrome = _principled("EXT_car_trim", (0.5, 0.5, 0.5), 0.2, metal=1.0)
    bm = bmesh.new()
    L_, W_ = 4.2, 1.78
    _add_box(bm, (-L_ / 2, -W_ / 2, 0.22), (L_ / 2, W_ / 2, 0.92), 0, bevel=0.1)            # caisse
    g = _add_box(bm, (-1.15, -W_ / 2 + 0.07, 0.92), (1.05, W_ / 2 - 0.07, 1.38), 0)         # habitacle
    for v in g:
        if v.co.z > 1.2:
            v.co.x = v.co.x * 0.72 + 0.12
            v.co.y *= 0.9
    _add_box(bm, (-1.0, -W_ / 2 + 0.065, 0.94), (0.92, W_ / 2 - 0.065, 1.32), 1)            # vitres (enveloppe)
    for sx, mi in ((-L_ / 2 + 0.02, 2), (L_ / 2 - 0.02, 5)):      # feux arriere rouges / veilleuses avant
        _add_box(bm, (sx - 0.02, -W_ / 2 + 0.12, 0.62), (sx + 0.02, -W_ / 2 + 0.5, 0.74), mi)
        _add_box(bm, (sx - 0.02, W_ / 2 - 0.5, 0.62), (sx + 0.02, W_ / 2 - 0.12, 0.74), mi)
    _add_box(bm, (-L_ / 2 + 0.01, -0.3, 0.45), (-L_ / 2 + 0.03, 0.3, 0.5), 4)               # pare-chocs/plaque
    for wx in (-1.3, 1.3):
        for sy in (-1, 1):
            _add_cyl(bm, (wx, sy * (W_ / 2 - 0.12), 0.31), 0.31, 0.22, 3, axis='Y', seg=16)
    o = _mesh_obj("EXT_car", bm, [paint, glass, lamp, tire, chrome, park], coll, loc=(x, y, -CURB_DROP + 0.0))
    o.rotation_euler = (0, 0, math.radians(yaw_deg))
    return o


def nightdrop(scene, coll, objs):
    """Fond de rue nuit (it.11) pour le plan S2 : plan emissif bleu nuit + quelques fenetres chaudes floues, derriere EXT_facade.
    Masque au rendu par defaut ; cafe_lighting.set_shot_lighting l'allume pour S2 / cam_door_in seulement."""
    m = bpy.data.materials.get("EXT_nightdrop_m") or bpy.data.materials.new("EXT_nightdrop_m")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o_ = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.035, 0.05, 0.10, 1)
    ramp.color_ramp.elements[1].color = (0.02, 0.045, 0.13, 1)
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 9.0
    nt.links.new(tc.outputs["Generated"], vo.inputs["Vector"])
    st = nt.nodes.new("ShaderNodeMapRange")
    st.inputs["From Min"].default_value = 0.03
    st.inputs["From Max"].default_value = 0.0
    nt.links.new(vo.outputs["Distance"], st.inputs["Value"])
    warm = nt.nodes.new("ShaderNodeMix")
    warm.data_type = "RGBA"
    warm.inputs[7].default_value = (0.22, 0.12, 0.05, 1)    # it.11 3A' : fenetres chaudes lointaines tamisees (tache blanche dans la vitre S2)
    nt.links.new(st.outputs["Result"], warm.inputs[0])
    nt.links.new(ramp.outputs["Color"], warm.inputs[6])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 0.9
    nt.links.new(warm.outputs[2], em.inputs["Color"])
    nt.links.new(em.outputs[0], o_.inputs["Surface"])
    bm = bmesh.new()
    y = FACADE_Y + 0.45
    vs = [bm.verts.new(p) for p in ((-9, y, -0.4), (9, y, -0.4), (9, y, 9), (-9, y, 9))]
    bm.faces.new(vs)
    uvl = bm.loops.layers.uv.new("UV")
    me = bpy.data.meshes.new("EXT_nightdrop")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new("EXT_nightdrop", me)
    coll.objects.link(o)
    o.hide_render = True
    o.visible_shadow = o.visible_diffuse = False       # glossy visible : la vitre (transmission rugueuse) voit ce fond
    objs.append(o)


def _props(coll, objs, cx0, cx1):
    """Mobilier de rue : velo, banc, poubelle, bouche d'incendie, bornes, voiture, bouches de vapeur. Rien sur x -2.4..-1.0."""
    metal = _principled("EXT_iron", (0.025, 0.03, 0.03), 0.55, metal=0.8)
    wood = _principled("EXT_bench_wood", (0.12, 0.065, 0.03), 0.6)
    red = _principled("EXT_hydrant", (0.4, 0.03, 0.02), 0.35, metal=0.3)
    objs += _bike(coll, 0.6, 3.52, along=0.0)
    # banc (au pied d'un voisin)
    bm = bmesh.new()
    for i in range(4):
        _add_box(bm, (-0.7, -0.22 + i * 0.1, 0.44), (0.7, -0.14 + i * 0.1, 0.47), 0, 0.004)
    for i in range(3):
        _add_box(bm, (-0.7, 0.2 + 0.03 * i, 0.5 + i * 0.12), (0.7, 0.23 + 0.03 * i, 0.58 + i * 0.12), 0, 0.004)
    for sx in (-0.62, 0.62):
        _add_box(bm, (sx - 0.025, -0.22, 0.0), (sx + 0.025, 0.24, 0.47), 1)
    objs.append(_mesh_obj("EXT_bench", bm, [wood, metal], coll, loc=(-7.4, 3.78, 0.0)))
    # poubelle
    bm = bmesh.new()
    _add_cyl(bm, (0, 0, 0.45), 0.2, 0.9, 0, seg=16)
    _add_cyl(bm, (0, 0, 0.93), 0.215, 0.06, 0, seg=16)
    objs.append(_mesh_obj("EXT_bin", bm, [_principled("EXT_bin_metal", (0.05, 0.055, 0.06), 0.5, metal=0.7)], coll, loc=(-5.3, 3.65, 0.0)))
    # bouche d'incendie
    bm = bmesh.new()
    _add_cyl(bm, (0, 0, 0.36), 0.1, 0.72, 0, seg=14)
    _add_cyl(bm, (0, 0, 0.76), 0.12, 0.06, 0, seg=14)
    _add_cyl(bm, (0, 0, 0.82), 0.07, 0.08, 0, seg=12)
    _add_cyl(bm, (0, 0, 0.5), 0.045, 0.34, 0, axis='X', seg=10)
    objs.append(_mesh_obj("EXT_hydrant", bm, [red], coll, loc=(-6.3, SIDEWALK_Y1 - 0.3, 0.0)))
    # bornes
    for i, bx in enumerate((-9.0, 7.5)):
        bm = bmesh.new()
        _add_cyl(bm, (0, 0, 0.4), 0.06, 0.8, 0, seg=10)
        objs.append(_mesh_obj("EXT_bollard_%d" % i, bm, [metal], coll, loc=(bx, SIDEWALK_Y1 - 0.25, 0.0)))
    objs.append(_car(coll, -6.5, 6.55, 180.0))
    objs.append(_car(coll, -13.5, 6.6, 0.0, color=(0.12, 0.02, 0.02)))


def _dressing(coll, objs, wins):
    """Façades, fenetres, enseigne, lampadaires, vie : appele par build_exterior."""
    import random
    rnd = random.Random(_RNG_SEED)
    cx0, cx1 = L.X0 - L.WALL + SHIFT.x, L.X1 + L.WALL + SHIFT.x
    # --- fenetres : cafe (etage), voisin gauche, voisin droit
    spec = [  # (x, z, w, h, mode, volet)
        (-3.0, 4.0, 0.8, 1.35, "amber", "green_open"), (-0.75, 4.0, 0.8, 1.35, "dark", "grey_closed"),
        (0.95, 4.0, 0.8, 1.35, "tv", None), (2.55, 4.0, 0.8, 1.35, "dark", None),
        (-3.1, 5.75, 0.7, 1.1, "yellow", None), (-0.9, 5.75, 0.7, 1.1, "dark", None),
        (0.9, 5.75, 0.7, 1.1, "amber", "brown_open"), (2.5, 5.75, 0.7, 1.1, "dim", "blue_closed"),
        # voisin gauche (x < -3.8)
        (-5.0, 4.0, 0.85, 1.4, "soft", "grey_open"), (-7.0, 4.0, 0.85, 1.4, "dark", "green_closed"),
        (-9.0, 4.0, 0.85, 1.4, "lamp", None), (-11.0, 4.0, 0.85, 1.4, "amber", "brown_open"),
        (-13.0, 4.0, 0.85, 1.4, "dark", None),
        (-5.0, 6.1, 0.85, 1.3, "dim", None), (-7.0, 6.1, 0.85, 1.3, "yellow", "blue_open"),
        (-9.0, 6.1, 0.85, 1.3, "dark", "grey_closed"), (-11.0, 6.1, 0.85, 1.3, "tv", None), (-13.0, 6.1, 0.85, 1.3, "amber", None),
        # voisin droit (x > 3.4)
        (4.5, 4.0, 0.85, 1.4, "yellow", None), (6.5, 4.0, 0.85, 1.4, "dark", "brown_closed"),
        (8.5, 4.0, 0.85, 1.4, "amber", "green_open"), (10.5, 4.0, 0.85, 1.4, "soft", None),
        (4.5, 5.6, 0.8, 1.1, "dark", None), (6.5, 5.6, 0.8, 1.1, "lamp", None), (8.5, 5.6, 0.8, 1.1, "dim", "grey_open"),
    ]
    for i, (x, z, w, h, mode, sh) in enumerate(spec):
        shutter, closed = None, False
        if sh:
            shutter, kind = sh.split("_")
            closed = kind == "closed"
        wins.append(_window(coll, x, z, w, h, mode=mode, shutter=shutter, closed=closed,
                            curtain=(shutter is None and mode in _WIN_PAL and i % 3 == 0)))
    # balcon au-dessus de la porte (porte-fenetre + garde-corps) : n'empiete pas sur le couloir (z > 2.9)
    iron = _principled("EXT_iron", (0.025, 0.03, 0.03), 0.45, metal=0.8)
    stone = _principled("EXT_stone", (0.1, 0.095, 0.09), 0.6)
    bx = DOOR_CX
    bm = bmesh.new()
    _add_box(bm, (bx - 0.8, WALL_EXT_Y, 2.9), (bx + 0.8, WALL_EXT_Y + 0.42, 3.04), 0, 0.008)
    objs.append(_mesh_obj("EXT_balcony_slab", bm, [stone], coll))
    rails = [[(bx - 0.78, WALL_EXT_Y + 0.4, 3.04), (bx - 0.78, WALL_EXT_Y + 0.4, 3.95), (bx + 0.78, WALL_EXT_Y + 0.4, 3.95),
              (bx + 0.78, WALL_EXT_Y + 0.4, 3.04)],
             [(bx - 0.78, WALL_EXT_Y + 0.4, 3.04), (bx - 0.78, WALL_EXT_Y, 3.04 + 0.9)],
             [(bx + 0.78, WALL_EXT_Y + 0.4, 3.04), (bx + 0.78, WALL_EXT_Y, 3.04 + 0.9)]]
    for i in range(1, 12):
        xx = bx - 0.78 + i * 1.56 / 12
        rails.append([(xx, WALL_EXT_Y + 0.4, 3.04), (xx, WALL_EXT_Y + 0.4, 3.95)])
    objs.append(_tube("EXT_balcony_rail", rails, 0.009, iron, coll, res=1))
    objs.append(_window(coll, bx, 4.2, 0.9, 1.5, mode="yellow", shutter=None, curtain=True))
    # corniches + soubassements pierre sur les voisins (relief)
    for nm, a, b, ztop in (("L", -GX, cx0 + 0.15, 7.2), ("C", cx0, cx1, 6.8), ("R", cx1 - 0.15, GX, 6.4)):
        objs.append(_box_obj("EXT_cornice_" + nm, (a, WALL_EXT_Y - 0.05, ztop - 0.12), (b, WALL_EXT_Y + 0.16, ztop + 0.08), stone, coll))
        if nm != "C":
            objs.append(_box_obj("EXT_plinth_" + nm, (a, WALL_EXT_Y, -0.4), (b, WALL_EXT_Y + 0.05, 0.45), stone, coll))
    # gouttiere : tuyau vertical a la jonction
    objs.append(_tube("EXT_drainpipe", [[(cx0 - 0.08, WALL_EXT_Y + 0.06, 0.0), (cx0 - 0.08, WALL_EXT_Y + 0.06, 7.0)]], 0.035, iron, coll))
    # --- devantures ombrees/eclairees des voisins
    lit = _emissive("EXT_shop_glass", (1.0, 0.7, 0.38), 3.0)
    lit2 = _emissive("EXT_shop_glass_b", (0.9, 0.82, 0.6), 2.2)
    roller = _principled("EXT_roller", (0.07, 0.075, 0.08), 0.5, metal=0.7)
    awn1 = _principled("EXT_awning_a", (0.30, 0.03, 0.03), 0.7)
    awn2 = _principled("EXT_awning_b", (0.03, 0.12, 0.09), 0.7)
    for (x0_, x1_, mat, aw) in ((-6.6, -4.6, lit, awn1), (4.1, 6.3, lit2, awn2)):
        sx = (x0_ + x1_) / 2
        objs.append(_box_obj("EXT_shopwin_%d" % round(sx * 10), (x0_, WALL_EXT_Y, 0.5), (x1_, WALL_EXT_Y + 0.02, 2.2), mat, coll))
        for nm, lo, hi in (("a", (x0_ - 0.06, WALL_EXT_Y, 0.45), (x0_, WALL_EXT_Y + 0.07, 2.28)),
                           ("b", (x1_, WALL_EXT_Y, 0.45), (x1_ + 0.06, WALL_EXT_Y + 0.07, 2.28)),
                           ("c", (x0_, WALL_EXT_Y, 2.2), (x1_, WALL_EXT_Y + 0.07, 2.28)),
                           ("d", (x0_, WALL_EXT_Y, 0.42), (x1_, WALL_EXT_Y + 0.07, 0.5))):
            objs.append(_box_obj("EXT_shopfr_%s%d" % (nm, round(sx * 10)), lo, hi, iron, coll))
        bm = bmesh.new()   # store en pente (marquise)
        g = _add_box(bm, (x0_ - 0.15, WALL_EXT_Y, 2.3), (x1_ + 0.15, WALL_EXT_Y + 0.8, 2.36), 0)
        for v in g:
            if v.co.y > WALL_EXT_Y + 0.4:
                v.co.z -= 0.28
        objs.append(_mesh_obj("EXT_awning_%d" % round(sx * 10), bm, [aw], coll))
    for (x0_, x1_) in ((-10.4, -7.6), (-13.6, -12.6)):    # rideaux metalliques baisses (stries)
        o = _box_obj("EXT_roller_%d" % round(x0_ * 10), (x0_, WALL_EXT_Y, 0.0), (x1_, WALL_EXT_Y + 0.07, 2.5), roller, coll)
        objs.append(o)
    # --- enseigne neon du cafe : "CAFE" au-dessus de la porte + potence avec tasse
    neon = _emissive("EXT_neon", (1.0, 0.42, 0.14), 9.0)
    back = _principled("EXT_sign_back", (0.01, 0.012, 0.014), 0.5)
    objs.append(_box_obj("EXT_sign_board", (DOOR_CX - 0.62, WALL_EXT_Y, 2.28), (DOOR_CX + 0.62, WALL_EXT_Y + 0.035, 2.66), back, coll, bevel=0.006))
    cu = bpy.data.curves.new("EXT_sign_text", "FONT")
    cu.body = "CAFÉ"
    cu.size = 0.25
    cu.space_character = 1.35
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    cu.extrude, cu.bevel_depth, cu.bevel_resolution = 0.004, 0.006, 2
    cu.materials.append(neon)
    tx = bpy.data.objects.new("EXT_sign_text", cu)
    coll.objects.link(tx)
    tx.location = (DOOR_CX, WALL_EXT_Y + 0.045, 2.47)
    tx.rotation_euler = (math.radians(90), 0, math.radians(180))      # lisible depuis la rue (+Y)
    objs.append(tx)
    # potence : bras + disque + tasse neon (plan YZ, visible de face le long du trottoir)
    px = DOOR_CX + 1.0
    objs.append(_tube("EXT_blade_arm", [[(px, WALL_EXT_Y, 2.75), (px, WALL_EXT_Y + 0.62, 2.75), (px, WALL_EXT_Y + 0.62, 2.68)],
                                         [(px, WALL_EXT_Y + 0.05, 2.75), (px, WALL_EXT_Y + 0.55, 2.6)]], 0.008, iron, coll, res=1))
    cup = [[(px, WALL_EXT_Y + 0.5, 2.5), (px, WALL_EXT_Y + 0.5, 2.38), (px, WALL_EXT_Y + 0.58, 2.31), (px, WALL_EXT_Y + 0.68, 2.31),
            (px, WALL_EXT_Y + 0.76, 2.38), (px, WALL_EXT_Y + 0.76, 2.5), (px, WALL_EXT_Y + 0.5, 2.5)],
           [(px, WALL_EXT_Y + 0.76, 2.46), (px, WALL_EXT_Y + 0.84, 2.46), (px, WALL_EXT_Y + 0.84, 2.38), (px, WALL_EXT_Y + 0.77, 2.38)],
           [(px, WALL_EXT_Y + 0.56, 2.6), (px, WALL_EXT_Y + 0.58, 2.66), (px, WALL_EXT_Y + 0.56, 2.72)],
           [(px, WALL_EXT_Y + 0.68, 2.6), (px, WALL_EXT_Y + 0.7, 2.66), (px, WALL_EXT_Y + 0.68, 2.72)]]
    objs.append(_tube("EXT_blade_cup", cup, 0.006, neon, coll, res=1))
    sl = bpy.data.lights.new("EXT_sign_light", "POINT")
    sl.energy, sl.color, sl.shadow_soft_size = 14.0, (1.0, 0.5, 0.22), 0.15
    slo = bpy.data.objects.new("EXT_sign_light", sl)
    coll.objects.link(slo)
    slo.location = (DOOR_CX + 0.4, WALL_EXT_Y + 0.55, 2.5)
    objs.append(slo)
    objs.append(_glow_sphere("EXT_sign_halo", (DOOR_CX, WALL_EXT_Y + 0.12, 2.47), 0.4, (1.0, 0.42, 0.14), 0.18, coll, power=4.0))
    # --- lampadaires espaces (le premier = ns.lamp, 260 W)
    pole_m = _principled("EXT_lamppost", (0.015, 0.02, 0.02), 0.45, metal=0.8)
    head_m = _emissive("EXT_lamp_head", (1.0, 0.72, 0.4), 14.0)
    lamps = []
    for i, lx in enumerate(LAMP_XS):
        P_ = Vector((lx, LAMP_POS.y, 0.0))
        bm = bmesh.new()
        _add_cyl(bm, (0, 0, 0.18), 0.1, 0.36, 0, seg=14)
        _add_cyl(bm, (0, 0, 0.42), 0.065, 0.1, 0, seg=14)
        _add_cyl(bm, (0, 0, 1.9), 0.042, 3.0, 0, seg=12)
        _add_cyl(bm, (0, 0, 3.45), 0.06, 0.08, 0, seg=12)
        _add_cyl(bm, (0, 0, 3.55), 0.15, 0.04, 0, seg=14)
        o = _mesh_obj("EXT_lamppost" if i == 0 else "EXT_lamppost_%d" % i, bm, [pole_m], coll, loc=tuple(P_))
        bm = bmesh.new()   # lanterne : verre emissif + toit conique
        _add_cyl(bm, (0, 0, 0), 0.12, 0.26, 0, seg=14)
        head = _mesh_obj("EXT_lamp_head" if i == 0 else "EXT_lamp_head_%d" % i, bm, [head_m], coll, loc=tuple(P_ + Vector((0, 0, 3.72))))
        bm = bmesh.new()
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=0.15, radius2=0.02, depth=0.12)
        roof = _mesh_obj("EXT_lamp_roof_%d" % i, bm, [pole_m], coll, loc=tuple(P_ + Vector((0, 0, 3.92))))
        ld = bpy.data.lights.new("EXT_streetlamp" if i == 0 else "EXT_streetlamp_%d" % i, "POINT")
        ld.energy, ld.color, ld.shadow_soft_size = (260.0 if i == 0 else 190.0), (1.0, 0.68, 0.36), 0.12
        light = bpy.data.objects.new(ld.name, ld)
        coll.objects.link(light)
        light.location = P_ + Vector((0, 0, 3.6))
        halo = _glow_sphere("EXT_lamp_halo_%d" % i, tuple(P_ + Vector((0, 0, 3.72))), 0.8, (1.0, 0.62, 0.28), 0.10, coll, power=4.0)
        halo2 = _glow_sphere("EXT_lamp_halo2_%d" % i, tuple(P_ + Vector((0, 0, 3.72))), 0.22, (1.0, 0.75, 0.45), 3.0, coll, power=3.0)
        roof.visible_camera = False      # it.11 : toit defocalise = « soucoupe » noire flottante
        # it.11 3A' : plus de spheres de halo (disques gris/« soucoupes » defocalises, prouve par rendu S1 sans halo) ; la lanterne emissive suffit
        bpy.data.objects.remove(halo)
        bpy.data.objects.remove(halo2)
        objs += [o, head, roof, light]
        lamps.append(light)
    # --- mobilier de rue, voiture
    _props(coll, objs, cx0, cx1)
    # --- chaussee : marquage + flaques a reflets + feuilles
    paint_m = _principled("EXT_roadpaint", (0.5, 0.5, 0.45), 0.3)
    y_mid = (SIDEWALK_Y1 + 0.16 + ROAD_Y1) / 2 + 0.1
    bm = bmesh.new()
    xx = -GX + 0.5
    while xx < GX - 1:
        _add_box(bm, (xx, y_mid - 0.06, -CURB_DROP), (xx + 1.6, y_mid + 0.06, -CURB_DROP + 0.004), 0)
        xx += 4.2
    objs.append(_mesh_obj("EXT_road_dashes", bm, [paint_m], coll))
    from studio_spring import street_props as SP
    SP.puddles(coll, objs, rnd, ((-0.2, 4.95, 0.42, 0.5, 0.003), (-3.0, 4.35, 0.5, 0.6, 0.003), (1.6, 4.0, 0.36, 0.5, 0.003),
                                 (-5.6, 4.75, 0.55, 0.45, 0.003), (-1.0, 6.2, 1.2, 0.45, -CURB_DROP + 0.003),
                                 (-6.0, 7.1, 1.6, 0.4, -CURB_DROP + 0.003), (3.0, 7.4, 1.3, 0.45, -CURB_DROP + 0.003),
                                 (-10.0, 5.9, 1.1, 0.5, -CURB_DROP + 0.003)), CURB_DROP)
    # feuilles mortes (hors couloir central de Mila x -2.2..-1.1 : aucune sur son chemin)
    lm = [_principled("EXT_leaf_a", (0.22, 0.09, 0.02), 0.6), _principled("EXT_leaf_b", (0.28, 0.16, 0.03), 0.6),
          _principled("EXT_leaf_c", (0.12, 0.07, 0.03), 0.6)]
    bm = bmesh.new()
    n_leaf = 0
    while n_leaf < 70:
        lx = rnd.uniform(-8.5, 5.0)
        ly = rnd.choice([rnd.uniform(WALL_EXT_Y + 0.1, WALL_EXT_Y + 0.6), rnd.uniform(SIDEWALK_Y1 - 0.5, SIDEWALK_Y1 + 0.5),
                         rnd.uniform(WALL_EXT_Y + 0.1, SIDEWALK_Y1 - 0.1)])
        if -2.3 < lx < -1.0 and ly < SIDEWALK_Y1 - 0.5:
            continue
        zz = 0.003 if ly < SIDEWALK_Y1 + 0.02 else (-CURB_DROP + 0.003)
        a = rnd.uniform(0, math.pi)
        sz = rnd.uniform(0.035, 0.06)
        pts = []
        for ux, uy in ((-1, 0), (0, -0.55), (1, 0), (0, 0.55)):
            pts.append(bm.verts.new((lx + sz * (ux * math.cos(a) - uy * math.sin(a)), ly + sz * (ux * math.sin(a) + uy * math.cos(a)), zz)))
        f = bm.faces.new(pts)
        f.material_index = rnd.randrange(3)
        n_leaf += 1
    objs.append(_mesh_obj("EXT_leaves", bm, lm, coll))
    # vapeur de bouche d'egout : petit volume localise (limite), pres du caniveau
    vol = bpy.data.materials.new("EXT_steam")
    vol.use_nodes = True
    nt = vol.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (0.75, 0.72, 0.7, 1)
    pv.inputs["Density"].default_value = 0.0
    pv.inputs["Anisotropy"].default_value = 0.3
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 3.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.45
    ramp.inputs["From Max"].default_value = 0.75
    ramp.inputs["To Max"].default_value = 0.9
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Value"])
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = 'LINEAR'
    nt.links.new(tc.outputs["Generated"], grad.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = 'MULTIPLY'
    nt.links.new(ramp.outputs[0], mul.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation, inv.inputs[0].default_value = 'SUBTRACT', 1.0
    nt.links.new(sep.outputs[2], inv.inputs[1])
    nt.links.new(inv.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], pv.inputs["Density"])
    nt.links.new(pv.outputs[0], out.inputs["Volume"])
    bm = bmesh.new()
    _add_box(bm, (-0.7, -0.7, 0.0), (0.7, 0.7, 2.4), 0)
    steam = _mesh_obj("EXT_steam", bm, [vol], coll, loc=(-6.6, 7.0, -CURB_DROP))
    steam.visible_shadow = False
    steam.hide_render = True          # +40 % de temps de rendu mesure : off par defaut (ns.steam.hide_render=False pour l'activer)
    steam["steam_density_scale"] = 1.0
    pv.inputs["Density"].default_value = 0.0
    objs.append(steam)
    return lamps


# ------------------------------------------------------------------ build_exterior
def build_exterior(scene, steam=False) -> SimpleNamespace:
    coll = _coll(scene, "EXTERIOR")
    objs = []
    # le noir derriere la porte (cafe_layout) est remplace par la vraie rue
    for o in bpy.data.objects:
        if o.name.startswith("Door_dark"):
            o.hide_render = True
            o.hide_viewport = True
        elif o.name.startswith("Window_night"):
            o.visible_camera = False     # le plan bleu depasse dans la rue ; il garde son role de lumiere interieure

    paving = _wet_surface("EXT_paving", (0.03, 0.03, 0.034), (0.15, 0.14, 0.13), 3.2, 0.1, 0.42, 0.3, paver=True)
    asphalt = _wet_surface("EXT_asphalt", (0.012, 0.012, 0.014), (0.05, 0.05, 0.056), 6.0, 0.07, 0.4, 0.35)
    kerb = _principled("EXT_kerb", (0.03, 0.03, 0.034), 0.92)
    brick = _wet_surface("EXT_facade_brick", (0.05, 0.028, 0.022), (0.17, 0.075, 0.05), 2.0, 0.45, 0.8, 0.2, brick=True)

    X0, X1 = -GX, GX
    sw = _box_obj("EXT_sidewalk", (X0, WALL_EXT_Y, -0.4), (X1, SIDEWALK_Y1, 0.0), paving, coll)
    # trottoir : dessus a z=0 (meme niveau que le sol du cafe), seuil continu
    kb = _box_obj("EXT_kerb", (X0, SIDEWALK_Y1, -CURB_DROP - 0.4), (X1, SIDEWALK_Y1 + 0.16, 0.0), kerb, coll, bevel=0.012)
    rd = _box_obj("EXT_road", (X0, SIDEWALK_Y1 + 0.16, -CURB_DROP - 0.5), (X1, ROAD_Y1, -CURB_DROP), asphalt, coll)
    sw2 = _box_obj("EXT_sidewalk_far", (X0, ROAD_Y1, -0.4), (X1, FACADE_Y, 0.0), paving, coll)
    fc = _box_obj("EXT_facade", (X0, FACADE_Y, -0.4), (X1, FACADE_Y + 0.4, 7.5), brick, coll)
    for o in (sw, kb, rd, sw2, fc):
        _uv_box(o)
    objs += [sw, kb, rd, sw2, fc]

    # prolongement de la façade (voisins + etage au-dessus du cafe) pour ne jamais voir le ciel derriere le cafe
    plaster = _principled("EXT_plaster", (0.11, 0.085, 0.07), 0.85)
    plaster2 = _principled("EXT_plaster_b", (0.07, 0.085, 0.10), 0.85)
    cx0, cx1 = L.X0 - L.WALL + SHIFT.x, L.X1 + L.WALL + SHIFT.x
    fy0, fy1 = WALL_EXT_Y - 0.25, WALL_EXT_Y
    near = [_box_obj("EXT_upper_floor", (cx0, fy0, L.H), (cx1, fy1, 6.8), plaster, coll),
            _box_obj("EXT_neighbor_L", (X0, fy0, -0.4), (cx0 + 0.15, fy1, 7.2), plaster2, coll),
            _box_obj("EXT_neighbor_R", (cx1 - 0.15, fy0, -0.4), (X1, fy1, 6.4), brick, coll)]
    for o in near:
        _uv_box(o)
    objs += near

    # fenetres allumees de la facade d'en face (3 plans emissifs tres doux, une seule paroi plate)
    win_m = _emissive("EXT_window_warm", (1.0, 0.55, 0.22), 0.4)
    wins = []
    for i, (wx, wz) in enumerate(((-3.2, 2.2), (0.6, 4.3), (5.2, 2.4))):
        wo = _box_obj("EXT_window_%d" % i, (wx - 0.55, FACADE_Y - 0.02, wz - 0.7), (wx + 0.55, FACADE_Y, wz + 0.7), win_m, coll)
        wins.append(wo)
    objs += wins

    # facade/enseigne/lampadaires/mobilier/vie
    lamps = _dressing(coll, objs, wins)
    light = lamps[0]
    steam_o = next(o for o in objs if o.name == "EXT_steam")
    steam_o.hide_render = not steam

    # bokeh : petites spheres emissives lointaines (hors focale), loin dans la rue et sur la facade
    bokeh = []
    spec = [((-7.5, FACADE_Y - 0.6, 3.1), (1.0, 0.55, 0.22), 0.09, 18.0),
            ((-2.4, FACADE_Y - 0.6, 4.6), (1.0, 0.8, 0.5), 0.07, 16.0),
            ((3.5, FACADE_Y - 0.6, 1.9), (0.5, 0.7, 1.0), 0.08, 14.0),
            ((8.0, ROAD_Y1 + 0.3, 3.3), (1.0, 0.45, 0.2), 0.10, 18.0)]
    # lumieres lointaines : la rue file vers -X (bokeh de fond, hors profondeur de champ)
    rb = [(-17.0, 4.8, 3.9), (-21, 6.0, 0.9), (-24, 4.5, 3.4), (-27, 8.2, 1.4), (-29, 5.2, 4.2), (-32, 7.0, 2.6), (-35, 4.9, 3.7),
          (-38, 6.5, 0.8), (-40, 5.5, 3.0), (-22, 9.0, 4.8), (-30, 9.6, 3.2), (-36, 9.0, 5.2)]
    cols = [(1.0, 0.55, 0.22), (1.0, 0.8, 0.5), (0.6, 0.75, 1.0), (1.0, 0.25, 0.15), (0.4, 1.0, 0.6), (1.0, 0.45, 0.2)]
    for i, (bx_, by_, bz_) in enumerate(rb):
        spec.append(((bx_, by_, bz_), cols[i % len(cols)], 0.12 + 0.03 * (i % 3), 40.0 + 5 * (i % 4)))
    for i, (p, col, r, st) in enumerate(spec):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=r)
        o = _mesh_obj("EXT_bokeh_%d" % i, bm, [_emissive("EXT_bokeh_m%d" % i, col, st)], coll, loc=p)
        bokeh.append(o)
    objs += bokeh

    _sky(scene)
    nightdrop(scene, coll, objs)
    # it.9 : materiaux PBR PH, vitrines habitees, villes lointaines, brume, gouttieres/affiches, ciel degrade, rim chaud
    from studio_spring import street_props as SP
    mats = SP.dress_materials(objs, WALL_EXT_Y, None, DOOR_CX)
    segs = []
    for o in bpy.data.objects:
        if o.name.startswith("Wall_back_") and o.type == 'MESH':
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            segs.append((min(p.x for p in bb), max(p.x for p in bb), min(p.z for p in bb), max(p.z for p in bb)))
    # it.11 : l'enduit ne doit JAMAIS recouvrir l'ouverture de la porte (panneau noir vu a travers la vitre en S2)
    clipped = []
    for (x0, x1, z0, z1) in segs:
        if x1 > DOOR_X0 + 0.01 and x0 < DOOR_X1 - 0.01 and z0 < L.DOOR_H:
            if x0 < DOOR_X0:
                clipped.append((x0, DOOR_X0, z0, z1))
            if x1 > DOOR_X1:
                clipped.append((DOOR_X1, x1, z0, z1))
            if z1 > L.DOOR_H:
                clipped.append((max(x0, DOOR_X0), min(x1, DOOR_X1), L.DOOR_H, z1))
        else:
            clipped.append((x0, x1, z0, z1))
    SP.cafe_front(coll, objs, mats, WALL_EXT_Y, clipped)
    SP.gutters_and_signs(coll, objs, mats, WALL_EXT_Y, DOOR_CX, L.X0 - L.WALL + SHIFT.x, L.X1 + L.WALL + SHIFT.x, _tube, _principled)
    SP.shop_windows(objs)
    SP.far_city(coll, objs)
    SP.install_sky_hook()
    objs += SP.street_light(scene)
    tris = sum(len(o.data.polygons) for o in objs if o.type == 'MESH')
    return SimpleNamespace(coll=coll, objs=objs, lamp=light, lamps=lamps, steam=steam_o, windows=wins, bokeh=bokeh,
                           n_objects=len(objs), n_polys=tris, n_emissive=len(wins) + len(bokeh) + 1)


# ------------------------------------------------------------------ porte
def build_door(scene) -> SimpleNamespace:
    coll = _coll(scene, "DOOR")
    paint = _principled("DOOR_paint", (0.02, 0.07, 0.06), 0.42)
    glass = bpy.data.materials.get("DOOR_glass")
    if glass is None:      # it.11 : vitre = transparent 90 % + reflet leger (la transmission rugueuse lisait un blanc brule devant la nuit)
        glass = bpy.data.materials.new("DOOR_glass")
        glass.use_nodes = True
        gn = glass.node_tree
        gn.nodes.clear()
        go = gn.nodes.new("ShaderNodeOutputMaterial")
        gt = gn.nodes.new("ShaderNodeBsdfTransparent")
        gg = gn.nodes.new("ShaderNodeBsdfGlossy")
        gg.inputs["Roughness"].default_value = 0.15
        gm = gn.nodes.new("ShaderNodeMixShader")
        gm.inputs[0].default_value = 0.035   # it.11 3A' : reflet 3,5 % (lampe interieure reflétée = tache blanche)
        gn.links.new(gt.outputs[0], gm.inputs[1])
        gn.links.new(gg.outputs[0], gm.inputs[2])
        gn.links.new(gm.outputs[0], go.inputs["Surface"])
    brass = _principled("DOOR_brass", (0.62, 0.42, 0.16), 0.28, metal=1.0)
    W, H, T = LEAF_W, LEAF_H, LEAF_T
    x0 = 0.0
    bm = bmesh.new()
    st = 0.085
    _add_cyl(bm, (0, 0, H / 2), T / 2, H, 0, seg=14)                             # montant gond cylindrique
    _add_box(bm, (x0, -T / 2, 0), (x0 + st, T / 2, H), 0, 0.004)                 # montant gond
    _add_box(bm, (W - st, -T / 2, 0), (W, T / 2, H), 0, 0.004)                   # montant libre
    _add_box(bm, (x0 + st, -T / 2, 0), (W - st, T / 2, 1.05), 0, 0.004)          # panneau bas plein (zone de poussee)
    _add_box(bm, (x0 + st, -T / 2, H - 0.11), (W - st, T / 2, H), 0, 0.004)      # traverse haute
    _add_box(bm, (x0 + st, -0.006, 1.05), (W - st, 0.006, H - 0.11), 1)          # vitre
    # poignee barre verticale des deux cotes (2 pattes + barre)
    for s in (-1, 1):
        yb = s * (T / 2 + 0.05)
        _add_cyl(bm, (HANDLE_U, yb, 1.0), 0.011, 0.38, 2, axis='Z', seg=10)
        for zz in (0.86, 1.14):
            _add_cyl(bm, (HANDLE_U, s * (T / 2 + 0.025), zz), 0.008, 0.05, 2, axis='Y', seg=8)
    leaf = _mesh_obj("DOOR_leaf", bm, [paint, glass, brass], coll)
    _uv_box(leaf)
    hinge = Vector((HINGE_X, LEAF_Y, 0.0))
    leaf.location = hinge
    ns = SimpleNamespace(coll=coll, leaf=leaf, hinge=hinge, width=W, height=H, thickness=T,
                         objs=[leaf], start_deg=0.0, open_deg=70.0)
    return ns


def _rot_leaf(ns, deg):
    ns.leaf.rotation_euler = (0.0, 0.0, -math.radians(deg))


def animate_door(ns, f0, f1, open_deg=70.0, start_deg=0.0):
    """Cles sur frames paires, interpolation constante, courbe douce (smoothstep) sans rebond ni depassement."""
    f0, f1 = int(f0) // 2 * 2, int(f1) // 2 * 2
    ns.start_deg, ns.open_deg = float(start_deg), float(open_deg)
    ob = ns.leaf
    prefs = bpy.context.preferences.edit
    old = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = 'CONSTANT'
    try:
        _rot_leaf(ns, start_deg)
        ob.keyframe_insert("rotation_euler", index=2, frame=f0 - 2 if f0 >= 2 else f0)
        for f in range(f0, f1 + 1, 2):
            t = (f - f0) / max(1, (f1 - f0))
            s = t * t * (3 - 2 * t)
            _rot_leaf(ns, start_deg + (open_deg - start_deg) * s)
            ob.keyframe_insert("rotation_euler", index=2, frame=f)
    finally:
        prefs.keyframe_new_interpolation_type = old
    ad = ob.animation_data
    for layer in ad.action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'CONSTANT'
    return dict(f0=f0, f1=f1, unique_images=(f1 - f0) // 2 + 1)


def door_targets(ns, deg=0.0) -> dict:
    """Points de contact pour un battant ouvert de `deg` degres (0 = ferme). `push_fn(deg)` pour toute autre ouverture.
    clear_corridor = tranche x libre dans l'ouverture quand le battant est ouvert a ns.open_deg (sommets reels)."""
    def at(d):
        th = -math.radians(d)
        u = Vector((math.cos(th), math.sin(th), 0.0))
        n = Vector((u.y, -u.x, 0.0))            # normale de poussee (vers l'interieur : -Y a 0 deg)
        face = -n * (ns.thickness / 2)          # face cote rue
        push = ns.hinge + u * PUSH_U + face + Vector((0, 0, PUSH_Z))
        handle = ns.hinge + u * HANDLE_U + face + (-n) * 0.05 + Vector((0, 0, 1.0))
        return push, n, handle
    push, n, handle = at(deg)
    od = ns.open_deg
    th = -math.radians(od)
    xs = []
    c, s = math.cos(th), math.sin(th)
    for v in ns.leaf.data.vertices:
        p = v.co
        xs.append(ns.hinge.x + p.x * c - p.y * s)
    leaf_max_x = max(xs)
    return dict(push_world=push, push_normal=n, handle_world=handle,
                clear_corridor=(round(leaf_max_x, 3), round(OPEN_X1, 3)),
                push_fn=lambda d: at(d)[:2], hinge_world=ns.hinge.copy())


# ------------------------------------------------------------------ camera
def cam_street(scene, res=(720, 1280), name="cam_street"):
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.sensor_width = CAM_STREET["lens"], 36
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = CAM_STREET["loc"]
    tgt = Vector(CAM_STREET["target"])
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cd.dof.use_dof = True
    cd.dof.focus_distance = (tgt - cam.location).length
    cd.dof.aperture_fstop = CAM_STREET["fstop"]
    scene.render.resolution_x, scene.render.resolution_y = res
    from studio_spring import street_props as SP
    SP.rain(scene, cam)
    return cam


def street_light(scene):
    """Lampe chaude de rim sur Mila (deja appelee par build_exterior) : implementation dans street_props."""
    from studio_spring import street_props as SP
    return SP.street_light(scene)
