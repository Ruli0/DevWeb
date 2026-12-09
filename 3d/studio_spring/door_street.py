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

# camera de rue : 3/4 depuis le trottoir, cote +X, regarde Mila qui arrive vers la porte
CAM_STREET = dict(loc=(0.95, 6.2, 1.05), target=(-1.85, 3.75, 0.85), lens=32.0, fstop=4.0)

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


def _wet_surface(name, base_dark, base_light, scale, rough_lo=0.16, rough_hi=0.55, bump=0.25, brick=False):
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
def build_exterior(scene) -> SimpleNamespace:
    coll = _coll(scene, "EXTERIOR")
    objs = []
    # le noir derriere la porte (cafe_layout) est remplace par la vraie rue
    for o in bpy.data.objects:
        if o.name.startswith("Door_dark"):
            o.hide_render = True
            o.hide_viewport = True
        elif o.name.startswith("Window_night"):
            o.visible_camera = False     # le plan bleu depasse dans la rue ; il garde son role de lumiere interieure

    paving = _wet_surface("EXT_paving", (0.035, 0.034, 0.036), (0.10, 0.095, 0.09), 9.0, 0.17, 0.5, 0.3)
    asphalt = _wet_surface("EXT_asphalt", (0.012, 0.012, 0.014), (0.045, 0.045, 0.05), 5.0, 0.15, 0.45, 0.35)
    kerb = _principled("EXT_kerb", (0.12, 0.115, 0.11), 0.4)
    brick = _wet_surface("EXT_facade_brick", (0.05, 0.028, 0.022), (0.17, 0.075, 0.05), 2.0, 0.45, 0.8, 0.2, brick=True)

    X0, X1 = -14.0, 14.0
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

    # lampadaire : mat + bras + tete emissive + UNE lumiere chaude
    pole_m = _principled("EXT_lamppost", (0.015, 0.02, 0.02), 0.45, metal=0.8)
    head_m = _emissive("EXT_lamp_head", (1.0, 0.72, 0.4), 12.0)
    bm = bmesh.new()
    _add_cyl(bm, (0, 0, 1.9), 0.045, 3.8, 0, seg=12)
    _add_cyl(bm, (0, 0, 0.12), 0.09, 0.24, 0, seg=12)
    _add_box(bm, (-0.03, -0.03, 3.72), (0.78, 0.03, 3.8), 0)
    lp = _mesh_obj("EXT_lamppost", bm, [pole_m], coll, loc=tuple(LAMP_POS))
    bm = bmesh.new()
    _add_cyl(bm, (0, 0, 0), 0.11, 0.08, 0, seg=16)
    head = _mesh_obj("EXT_lamp_head", bm, [head_m], coll, loc=tuple(LAMP_POS + Vector((0.78, 0, 3.66))))
    ld = bpy.data.lights.new("EXT_streetlamp", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = 260.0, (1.0, 0.68, 0.36), 0.12
    light = bpy.data.objects.new("EXT_streetlamp", ld)
    coll.objects.link(light)
    light.location = LAMP_POS + Vector((0.78, 0, 3.55))
    objs += [lp, head, light]

    # bokeh : petites spheres emissives lointaines (hors focale), loin dans la rue et sur la facade
    bokeh = []
    spec = [((-7.5, FACADE_Y - 0.6, 3.1), (1.0, 0.55, 0.22), 0.09, 18.0),
            ((-2.4, FACADE_Y - 0.6, 4.6), (1.0, 0.8, 0.5), 0.07, 16.0),
            ((3.5, FACADE_Y - 0.6, 1.9), (0.5, 0.7, 1.0), 0.08, 14.0),
            ((8.0, ROAD_Y1 + 0.3, 3.3), (1.0, 0.45, 0.2), 0.10, 18.0)]
    for i, (p, col, r, st) in enumerate(spec):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=r)
        o = _mesh_obj("EXT_bokeh_%d" % i, bm, [_emissive("EXT_bokeh_m%d" % i, col, st)], coll, loc=p)
        bokeh.append(o)
    objs += bokeh

    _sky(scene)
    tris = sum(len(o.data.polygons) for o in objs if o.type == 'MESH')
    return SimpleNamespace(coll=coll, objs=objs, lamp=light, windows=wins, bokeh=bokeh,
                           n_objects=len(objs), n_polys=tris, n_emissive=len(wins) + len(bokeh) + 1)


# ------------------------------------------------------------------ porte
def build_door(scene) -> SimpleNamespace:
    coll = _coll(scene, "DOOR")
    paint = _principled("DOOR_paint", (0.02, 0.07, 0.06), 0.42)
    glass = _principled("DOOR_glass", (0.85, 0.92, 0.95), 0.04, **{"Transmission Weight": 1.0, "IOR": 1.45})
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
    return cam
