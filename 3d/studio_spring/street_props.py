"""Rue de nuit it.9 (agent 1B) : materiaux PBR Poly Haven box-mappes, flaques douces + anneaux de pluie, pluie en plans camera,
immeubles lointains + brume, ciel degrade pour les rayons camera, vitrines habitees, rim chaud sur Mila.
Ne rend rien. Appele par door_street.build_exterior / cam_street (interfaces publiques inchangees)."""
from __future__ import annotations

import math
import random

import bmesh
import bpy
from mathutils import Vector

PH_IDS = {
    "brick": "brick_wall_005", "plaster": "plastered_wall_02", "stone": "plaster_stone_wall_02",
    "wood": "green_rough_planks", "zinc": "metal_plate_02", "paving": "cobblestone_floor_03",
    "shutter": "painted_metal_shutter", "asphalt": "asphalt_04",
}
_CACHE = {}


# ------------------------------------------------------------------ materiaux PH en coordonnees objet
def ph_material(key, scale=1.0, tint=None, rough_min=None, bump=0.35, name=None):
    """Copie du materiau PH `PH_IDS[key]` : coordonnees OBJET (box-mapping, sans UV), normal map remplacee par un bump du
    displacement, teinte multiplicative optionnelle (nuit). Retourne un materiau reutilisable (cache par parametres)."""
    ck = (key, scale, tuple(tint) if tint else None, rough_min, bump)
    if ck in _CACHE and _CACHE[ck].name in bpy.data.materials:
        return _CACHE[ck]
    from studio_spring import cafe_assets
    base = cafe_assets.load_material(PH_IDS[key])
    m = base.copy()
    m.name = name or ("EXT_ph_%s_%s" % (key, len(_CACHE)))
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = next((n for n in nt.nodes if n.type == 'MAPPING'), None)
    if mp is None:
        mp = nt.nodes.new("ShaderNodeMapping")
        for n in nt.nodes:
            if n.type == 'TEX_IMAGE':
                nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    for l in list(nt.links):
        if l.to_node == mp and l.to_socket.name == "Vector":
            nt.links.remove(l)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    disp = None
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE':
            n.projection, n.projection_blend = 'BOX', 0.25
            n.interpolation = 'Smart'
            if n.image and "disp" in n.image.name.lower():
                disp = n
    for n in list(nt.nodes):
        if n.type == 'NORMAL_MAP':
            nt.nodes.remove(n)
    if disp is not None:
        bm = nt.nodes.new("ShaderNodeBump")
        bm.inputs["Strength"].default_value = bump
        bm.inputs["Distance"].default_value = 0.02
        nt.links.new(disp.outputs["Color"], bm.inputs["Height"])
        nt.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    if tint is not None:
        src = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].links else None
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = 'RGBA', 'MULTIPLY'
        mx.inputs["Factor"].default_value = 1.0
        mx.inputs["B"].default_value = (*tint, 1)
        if src is not None:
            nt.links.new(src, mx.inputs["A"])
        nt.links.new(mx.outputs["Result"], bsdf.inputs["Base Color"])
    if rough_min is not None:
        mr = nt.nodes.new("ShaderNodeMath")
        mr.operation = 'MAXIMUM'
        mr.inputs[1].default_value = rough_min
        if bsdf.inputs["Roughness"].links:
            nt.links.new(bsdf.inputs["Roughness"].links[0].from_socket, mr.inputs[0])
        else:
            mr.inputs[0].default_value = bsdf.inputs["Roughness"].default_value
        nt.links.new(mr.outputs[0], bsdf.inputs["Roughness"])
    _CACHE[ck] = m
    return m


def _set_mat(o, mat, slot=None):
    if o is None:
        return
    if slot is None:
        o.data.materials.clear()
        o.data.materials.append(mat)
        for p in o.data.polygons:
            p.material_index = 0
    else:
        o.data.materials[slot] = mat


def _lin_anim(fcurves_owner_nt, node, sock_name, f0, v0, f1, v1):
    """Cles lineaires + extrapolation lineaire sur une valeur de noeud (boucle de pluie / anneaux)."""
    prefs = bpy.context.preferences.edit
    old = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = 'LINEAR'
    try:
        s = node.outputs[sock_name] if hasattr(node, "outputs") and sock_name in node.outputs else node.inputs[sock_name]
        s.default_value = v0
        s.keyframe_insert("default_value", frame=f0)
        s.default_value = v1
        s.keyframe_insert("default_value", frame=f1)
        s.default_value = v0
    finally:
        prefs.keyframe_new_interpolation_type = old
    ad = fcurves_owner_nt.animation_data
    for layer in ad.action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    fc.extrapolation = 'LINEAR'
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'LINEAR'


# ------------------------------------------------------------------ flaques douces + anneaux
def _puddle_material():
    m = bpy.data.materials.get("EXT_puddle_soft")
    if m:
        return m
    m = bpy.data.materials.new("EXT_puddle_soft")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    uv = nt.nodes.new("ShaderNodeUVMap")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs[0])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    # rayon normalise perturbe (bord irregulier)
    rad = nt.nodes.new("ShaderNodeMath")
    rad.operation = 'MULTIPLY_ADD'
    rad.inputs[1].default_value = 0.5
    nt.links.new(nz.outputs["Fac"], rad.inputs[0])
    nt.links.new(sep.outputs["X"], rad.inputs[2])
    sub = nt.nodes.new("ShaderNodeMath")
    sub.operation, sub.inputs[1].default_value = 'SUBTRACT', 0.25
    nt.links.new(rad.outputs[0], sub.inputs[0])
    sm = nt.nodes.new("ShaderNodeMapRange")
    sm.interpolation_type = 'SMOOTHSTEP'
    sm.inputs["From Min"].default_value = 0.55
    sm.inputs["From Max"].default_value = 0.95
    sm.inputs["To Min"].default_value = 0.9
    sm.inputs["To Max"].default_value = 0.0
    nt.links.new(sub.outputs[0], sm.inputs["Value"])
    # anneaux : fract(r*3 - T + phase)
    tv = nt.nodes.new("ShaderNodeValue")
    tv.name = "RingT"
    ph = nt.nodes.new("ShaderNodeMath")
    ph.operation = 'MULTIPLY'
    ph.inputs[1].default_value = 5.0
    nt.links.new(oi.outputs["Random"], ph.inputs[0])
    r3 = nt.nodes.new("ShaderNodeMath")
    r3.operation, r3.inputs[1].default_value = "MULTIPLY", 2.2
    nt.links.new(sep.outputs["X"], r3.inputs[0])
    a1 = nt.nodes.new("ShaderNodeMath")
    a1.operation = 'SUBTRACT'
    nt.links.new(r3.outputs[0], a1.inputs[0])
    nt.links.new(tv.outputs[0], a1.inputs[1])
    a2 = nt.nodes.new("ShaderNodeMath")
    a2.operation = 'ADD'
    nt.links.new(a1.outputs[0], a2.inputs[0])
    nt.links.new(ph.outputs[0], a2.inputs[1])
    fr = nt.nodes.new("ShaderNodeMath")
    fr.operation = 'FRACT'
    nt.links.new(a2.outputs[0], fr.inputs[0])
    band = nt.nodes.new("ShaderNodeMapRange")
    band.interpolation_type = 'SMOOTHSTEP'
    band.inputs["From Min"].default_value = 0.86
    band.inputs["From Max"].default_value = 0.93
    band.inputs["To Min"].default_value = 0.0
    band.inputs["To Max"].default_value = 1.0
    nt.links.new(fr.outputs[0], band.inputs["Value"])
    band2 = nt.nodes.new("ShaderNodeMapRange")       # extinction : l'anneau pâlit vers le bord
    band2.inputs["From Min"].default_value = 0.0
    band2.inputs["From Max"].default_value = 0.85
    band2.inputs["To Min"].default_value = 1.0
    band2.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["X"], band2.inputs["Value"])
    ring = nt.nodes.new("ShaderNodeMath")
    ring.operation = 'MULTIPLY'
    nt.links.new(band.outputs["Result"], ring.inputs[0])
    nt.links.new(band2.outputs["Result"], ring.inputs[1])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.55, 0.62, 0.8, 1)
    ringk = nt.nodes.new("ShaderNodeMath")
    ringk.operation, ringk.inputs[1].default_value = 'MULTIPLY', 0.12
    nt.links.new(ring.outputs[0], ringk.inputs[0])
    nt.links.new(ringk.outputs[0], em.inputs["Strength"])
    pb = nt.nodes.new("ShaderNodeBsdfPrincipled")
    pb.inputs["Base Color"].default_value = (0.01, 0.012, 0.02, 1)
    pb.inputs["Roughness"].default_value = 0.15
    pb.inputs["Specular IOR Level"].default_value = 0.8
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(pb.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(sm.outputs["Result"], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(add.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    _lin_anim(nt, tv, "Value", 0, 0.0, 12, 1.0)
    return m


def puddles(coll, objs, rnd, spec, curb_drop):
    """Flaques a bord doux + anneaux animes (1 objet par flaque, meme materiau, phase par Object Info Random)."""
    mat = _puddle_material()
    for i, (px, py, rr, sq, zz) in enumerate(spec):
        n = 24
        bm = bmesh.new()
        c = bm.verts.new((0, 0, 0))
        ring = [bm.verts.new((rr * 2.0 * math.cos(2 * math.pi * k / n), rr * 2.0 * sq * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]
        for k in range(n):
            bm.faces.new((c, ring[k], ring[(k + 1) % n]))
        uvl = bm.loops.layers.uv.new("UV")
        for f in bm.faces:
            for l in f.loops:
                l[uvl].uv = (0.0 if l.vert is c else 1.0, 0.0)
        me = bpy.data.meshes.new("EXT_puddle_%d" % i)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        o = bpy.data.objects.new("EXT_puddle_%d" % i, me)
        coll.objects.link(o)
        o.location = (px, py, zz)
        o.rotation_euler = (0, 0, rnd.uniform(0, 3.14))
        o.visible_shadow = False
        objs.append(o)


# ------------------------------------------------------------------ pluie (plans enfants de la camera)
def rain(scene, cam, name="EXT_rain"):
    """3 plans transparents a stries (bruit etire verticalement, defilement lineaire sur Mapping Y), visibles camera seulement."""
    out = []
    for i, (d, sx, speed, dens, gain) in enumerate(((3.6, 420.0, 9.0, 0.84, 0.42), (5.5, 360.0, 7.0, 0.82, 0.45), (8.5, 300.0, 5.0, 0.80, 0.5), (14.0, 260.0, 4.0, 0.78, 0.5))):
        m = bpy.data.materials.new("%s_m%d" % (name, i))
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        o_ = nt.nodes.new("ShaderNodeOutputMaterial")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (sx, sx / 14.0, 1.0)
        mp.inputs["Location"].default_value = (i * 3.7, 0, 0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 1.0
        nz.inputs["Detail"].default_value = 0.0
        nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value = dens
        ramp.inputs["From Max"].default_value = dens + 0.05
        nt.links.new(nz.outputs["Fac"], ramp.inputs["Value"])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0.62, 0.7, 0.9, 1)
        em.inputs["Strength"].default_value = gain
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(ramp.outputs["Result"], mix.inputs[0])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], o_.inputs["Surface"])
        # defilement vertical : Location.y descend (lineaire, extrapolation lineaire => boucle visuelle sans fin)
        prefs = bpy.context.preferences.edit
        old = prefs.keyframe_new_interpolation_type
        prefs.keyframe_new_interpolation_type = 'LINEAR'
        try:
            s = mp.inputs["Location"]
            s.default_value = (i * 3.7, 0.0, 0.0)
            s.keyframe_insert("default_value", index=1, frame=0)
            s.default_value = (i * 3.7, speed, 0.0)
            s.keyframe_insert("default_value", index=1, frame=24)
        finally:
            prefs.keyframe_new_interpolation_type = old
        for layer in nt.animation_data.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        fc.extrapolation = 'LINEAR'
                        for kp in fc.keyframe_points:
                            kp.interpolation = 'LINEAR'
        bm = bmesh.new()
        w, h = 0.75 * d, 1.30 * d
        vs = [bm.verts.new(p) for p in ((-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0))]
        bm.faces.new(vs)
        uvl = bm.loops.layers.uv.new("UV")
        for f in bm.faces:
            for l in f.loops:
                l[uvl].uv = ((l.vert.co.x / w + 1) / 2, (l.vert.co.y / h + 1) / 2)
        me = bpy.data.meshes.new("%s_%d" % (name, i))
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        o = bpy.data.objects.new("%s_%d" % (name, i), me)
        scene.collection.objects.link(o)
        o.parent = cam
        o.location = (0, 0, -d)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
        out.append(o)
    return out


# ------------------------------------------------------------------ ciel (rayons camera) : remplace le HDRI basse resolution
def sky_gradient(world):
    """Dans le monde CafeSoir (cafe_lighting) : la branche 'rayon camera' (HDRI flou en mosaique) devient un degrade bleu-nuit
    sombre + halo orange diffus de la ville. Eclairage inchange (la branche non-camera reste noire)."""
    nt = world.node_tree
    mix = next((n for n in nt.nodes if n.type == 'MIX_SHADER'), None)
    if mix is None:
        return
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Window"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.004, 0.007, 0.016, 1)
    e[1].position, e[1].color = 1.0, (0.006, 0.010, 0.028, 1)
    mid = ramp.color_ramp.elements.new(0.45)
    mid.color = (0.018, 0.026, 0.055, 1)
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    # halo orange diffus (lumiere de la ville) : gaussienne autour de (0.8, 0.55) en coordonnees fenetre
    cx = nt.nodes.new("ShaderNodeVectorMath")
    cx.operation = 'DISTANCE'
    cx.inputs[1].default_value = (0.82, 0.52, 0.0)
    nt.links.new(tc.outputs["Window"], cx.inputs[0])
    hal = nt.nodes.new("ShaderNodeMapRange")
    hal.interpolation_type = 'SMOOTHSTEP'
    hal.inputs["From Min"].default_value = 0.0
    hal.inputs["From Max"].default_value = 0.55
    hal.inputs["To Min"].default_value = 1.0
    hal.inputs["To Max"].default_value = 0.0
    nt.links.new(cx.outputs["Value"], hal.inputs["Value"])
    hcol = nt.nodes.new("ShaderNodeMix")
    hcol.data_type, hcol.blend_type = 'RGBA', 'ADD'
    nt.links.new(hal.outputs["Result"], hcol.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], hcol.inputs["A"])
    hcol.inputs["B"].default_value = (0.11, 0.05, 0.018, 1)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(hcol.outputs["Result"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], mix.inputs[2])


def install_sky_hook():
    """cafe_lighting.light_rig recree le monde apres build_exterior : on enveloppe cafe_lighting._world une fois."""
    from studio_spring import cafe_lighting
    if getattr(cafe_lighting._world, "_street_hook", False):
        return
    orig = cafe_lighting._world

    def _world(scene):
        orig(scene)
        try:
            sky_gradient(scene.world)
        except Exception as e:      # ne jamais casser le rendu pour le ciel
            print("[street_props] sky_gradient:", e)
    _world._street_hook = True
    cafe_lighting._world = _world


# ------------------------------------------------------------------ immeubles lointains + brume
def _box_quads(bm, lo, hi, mi):
    return bmesh.ops.create_cube(bm, size=1.0)


def far_city(coll, objs):
    """2 rangs d'immeubles lointains (boites sombres, fenetres emissives variees) au bout de la rue + skyline derriere la facade
    d'en face, + 2 plans de brume degrades. Aucune geometrie ne coupe le couloir de la rue."""
    rnd = random.Random(91)
    body = bpy.data.materials.get("EXT_far_body") or bpy.data.materials.new("EXT_far_body")
    if not body.use_nodes:
        body.use_nodes = True
        body.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.012, 0.016, 0.028, 1)
        body.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    pal = [((1.0, 0.55, 0.2), 5.0), ((1.0, 0.78, 0.45), 4.0), ((0.5, 0.65, 1.0), 3.0), ((1.0, 0.42, 0.16), 2.0), ((1.0, 0.86, 0.66), 3.5)]
    wmats = []
    for i, (c, s) in enumerate(pal):
        m = bpy.data.materials.get("EXT_far_win%d" % i) or bpy.data.materials.new("EXT_far_win%d" % i)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        o_ = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*c, 1)
        em.inputs["Strength"].default_value = s
        nt.links.new(em.outputs[0], o_.inputs["Surface"])
        wmats.append(m)
    from studio_spring import door_street as D

    def city(name, x0, x1, y0, y1, n, hmin, hmax, face):
        bm = bmesh.new()
        step = (y1 - y0) / n if face == 'X' else (x1 - x0) / n
        for k in range(n):
            h = rnd.uniform(hmin, hmax)
            w = step * rnd.uniform(0.9, 1.15)
            d = rnd.uniform(5, 9)
            if face == 'X':      # facade tournee vers +X (bout de rue)
                lo, hi = (x0, y0 + k * step, -1.0), (x0 + d, y0 + k * step + w, h)
                fx = lo[0] - 0.02
                _add(bm, lo, hi, 0)
                cols = max(1, int(w / 1.3))
                rows = int(h / 1.6)
                for a in range(cols):
                    for b in range(2, rows):
                        if rnd.random() < 0.45:
                            yy = lo[1] + (a + 0.5) * w / cols
                            zz = b * 1.6
                            _add(bm, (fx, yy - 0.3, zz - 0.35), (fx + 0.03, yy + 0.3, zz + 0.35), 1 + rnd.randrange(len(wmats)))
            else:                # facade tournee vers -Y (skyline derriere la facade d'en face)
                lo, hi = (x0 + k * step, y0, -1.0), (x0 + k * step + w, y0 + d, h)
                fy = hi[1] - d - 0.02 + 0.0
                _add(bm, lo, hi, 0)
                cols = max(1, int(w / 1.3))
                rows = int(h / 1.6)
                for a in range(cols):
                    for b in range(2, rows):
                        if rnd.random() < 0.4:
                            xx = lo[0] + (a + 0.5) * w / cols
                            zz = b * 1.6
                            _add(bm, (xx - 0.3, fy, zz - 0.35), (xx + 0.3, fy + 0.03, zz + 0.35), 1 + rnd.randrange(len(wmats)))
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(body)
        for m in wmats:
            me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        o.visible_shadow = False
        objs.append(o)
        return o

    def _add(bm, lo, hi, mi):
        D._add_box(bm, lo, hi, mi)

    city("EXT_far_row1", -52.0, 0, -6.0, 20.0, 9, 11, 17, 'X')
    city("EXT_far_row2", -66.0, 0, -12.0, 30.0, 11, 15, 24, 'X')
    city("EXT_far_skyline", -50.0, 5.0, 17.0, 0, 16, 11, 19, 'Y')
    # brume : 2 plans degrades (alpha), pas de volume monde
    for i, (x, op) in enumerate(((-30.0, 0.12), (-16.0, 0.05))):
        m = bpy.data.materials.new("EXT_mist%d" % i)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        o_ = nt.nodes.new("ShaderNodeOutputMaterial")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        g = nt.nodes.new("ShaderNodeMapRange")
        g.inputs["From Min"].default_value = 0.0
        g.inputs["From Max"].default_value = 0.75
        g.inputs["To Min"].default_value = op
        g.inputs["To Max"].default_value = 0.0
        nt.links.new(sep.outputs["Y"], g.inputs["Value"])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0.10, 0.12, 0.2, 1)
        em.inputs["Strength"].default_value = 1.0
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(g.outputs["Result"], mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], o_.inputs["Surface"])
        bm = bmesh.new()
        vs = [bm.verts.new(p) for p in ((x, -6, -0.3), (x, 18, -0.3), (x, 18, 14), (x, -6, 14))]
        bm.faces.new(vs)
        me = bpy.data.meshes.new("EXT_mist%d" % i)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        o = bpy.data.objects.new("EXT_mist%d" % i, me)
        coll.objects.link(o)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        objs.append(o)


# ------------------------------------------------------------------ facades PBR + gouttieres + affiches
def objs_all():
    return [o for o in bpy.data.objects if o.name.startswith("EXT_")]


def dress_materials(ns_objs, WALL_Y, cafe_segments, door_cx):
    """Applique les materiaux Poly Haven aux objets existants et ajoute habillage du mur de façade du cafe."""
    by = {o.name: o for o in ns_objs}
    brick = ph_material("brick", 0.85, tint=(0.5, 0.4, 0.4), rough_min=0.45)
    plaster = ph_material("plaster", 0.7, tint=(0.28, 0.31, 0.42))
    plaster_w = ph_material("plaster", 0.7, tint=(0.36, 0.30, 0.27))
    stone = ph_material("stone", 0.8, tint=(0.4, 0.4, 0.46))
    paving = ph_material("paving", 1.1, tint=(0.38, 0.4, 0.5), rough_min=0.16)
    asphalt = ph_material("asphalt", 0.6, tint=(0.7, 0.7, 0.75), rough_min=0.12)
    for n, mt in (("EXT_facade", brick), ("EXT_neighbor_R", brick), ("EXT_neighbor_L", plaster), ("EXT_upper_floor", plaster_w),
                  ("EXT_sidewalk", paving), ("EXT_sidewalk_far", paving), ("EXT_road", asphalt),
                  ("EXT_plinth_L", stone), ("EXT_plinth_R", stone), ("EXT_cornice_L", stone), ("EXT_cornice_C", stone),
                  ("EXT_cornice_R", stone)):
        _set_mat(by.get(n), mt)
    # volets : bois PH teinte par la couleur du volet d'origine ; rideaux metalliques : PH painted_metal_shutter
    roll = ph_material("shutter", 0.9, tint=(0.35, 0.37, 0.4), rough_min=0.3)
    for o in objs_all():
        if o.type != 'MESH':
            continue
        for i, mt in enumerate(o.data.materials):
            if mt is None:
                continue
            if mt.name.startswith("EXT_shutter_"):
                c = tuple(min(1.0, v * 5.0) for v in mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3])
                o.data.materials[i] = ph_material("wood", 1.4, tint=c, rough_min=0.5)
            elif mt.name == "EXT_roller":
                o.data.materials[i] = roll
    return dict(brick=brick, plaster=plaster_w, stone=stone, paving=paving, asphalt=asphalt)


def cafe_front(coll, objs, mats, WALL_Y, segs):
    """Habillage exterieur du mur du cafe : soubassement pierre (0-0.85 m) + enduit au-dessus (boites collees a la face de la
    façade, ouvertures laissees libres)."""
    from studio_spring import door_street as D
    bm_s, bm_p = bmesh.new(), bmesh.new()
    for (x0, x1, z0, z1) in segs:
        t = 0.025
        if z0 < 0.85:
            D._add_box(bm_s, (x0, WALL_Y, z0), (x1, WALL_Y + t, min(z1, 0.85)), 0)
        if z1 > 0.85:
            D._add_box(bm_p, (x0, WALL_Y, max(z0, 0.85)), (x1, WALL_Y + t, z1), 0)
    for nm, bm, mt in (("EXT_cafe_stone", bm_s, mats["stone"]), ("EXT_cafe_plaster", bm_p, mats["plaster"])):
        me = bpy.data.meshes.new(nm)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mt)
        o = bpy.data.objects.new(nm, me)
        coll.objects.link(o)
        objs.append(o)


def gutters_and_signs(coll, objs, mats, WALL_Y, door_cx, cx0, cx1, tube, principled):
    """Gouttieres/descentes zinc (PH metal), affiches, numero de rue."""
    from studio_spring import door_street as D
    zinc = ph_material("zinc", 0.9, tint=(0.8, 0.82, 0.9), rough_min=0.35)
    objs.append(tube("EXT_gutter_C", [[(cx0, WALL_Y + 0.17, 6.55), (cx1, WALL_Y + 0.17, 6.55)]], 0.035, zinc, coll, res=3))
    objs.append(tube("EXT_gutter_R", [[(cx1, WALL_Y + 0.2, 6.2), (14.0, WALL_Y + 0.2, 6.2)]], 0.035, zinc, coll, res=3))
    objs.append(tube("EXT_downpipe_C", [[(cx1 + 0.1, WALL_Y + 0.12, 6.5), (cx1 + 0.1, WALL_Y + 0.12, 0.1)]], 0.04, zinc, coll, res=3))
    objs.append(tube("EXT_downpipe_L", [[(-9.5, WALL_Y + 0.1, 7.0), (-9.5, WALL_Y + 0.1, 0.1)]], 0.04, zinc, coll, res=3))
    # affiches (papier colle sur le mur, vieilli) + numero de rue
    rnd = random.Random(5)
    for i, (x, z, w, h, col) in enumerate(((-3.25, 1.5, 0.42, 0.6, (0.35, 0.05, 0.04)), (-3.0, 1.2, 0.3, 0.42, (0.09, 0.14, 0.22)),
                                            (-5.2, 1.7, 0.4, 0.55, (0.28, 0.24, 0.12)), (2.7, 1.55, 0.36, 0.5, (0.13, 0.18, 0.12)))):
        m = principled("EXT_poster_%d" % i, col, 0.55)
        bm = bmesh.new()
        D._add_box(bm, (x - w / 2, WALL_Y + 0.025, z - h / 2), (x + w / 2, WALL_Y + 0.032, z + h / 2), 0)
        # bandeau clair = titre de l'affiche
        D._add_box(bm, (x - w / 2 + 0.04, WALL_Y + 0.032, z + h / 2 - 0.14), (x + w / 2 - 0.04, WALL_Y + 0.036, z + h / 2 - 0.06), 1)
        me = bpy.data.meshes.new("EXT_poster_%d" % i)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        me.materials.append(principled("EXT_poster_title", (0.55, 0.5, 0.4), 0.5))
        o = bpy.data.objects.new("EXT_poster_%d" % i, me)
        coll.objects.link(o)
        objs.append(o)
    plate = principled("EXT_numplate", (0.02, 0.03, 0.08), 0.35)
    objs.append(D._box_obj("EXT_numplate", (door_cx + 0.55, WALL_Y, 1.75), (door_cx + 0.85, WALL_Y + 0.02, 1.95), plate, coll, bevel=0.003))
    cu = bpy.data.curves.new("EXT_num_text", "FONT")
    cu.body, cu.size = "12", 0.13
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    cu.extrude = 0.002
    cu.materials.append(principled("EXT_num_white", (0.7, 0.7, 0.66), 0.4))
    tx = bpy.data.objects.new("EXT_num_text", cu)
    coll.objects.link(tx)
    tx.location = (door_cx + 0.7, WALL_Y + 0.023, 1.85)
    tx.rotation_euler = (math.radians(90), 0, math.radians(180))
    objs.append(tx)


def shop_windows(objs):
    """Vitrines voisines : interieur habite (comptoir, etageres, ampoules chaudes) au lieu d'un rectangle blanc."""
    m = bpy.data.materials.get("EXT_shop_interior")
    if m is None:
        m = bpy.data.materials.new("EXT_shop_interior")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        o_ = nt.nodes.new("ShaderNodeOutputMaterial")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        e = ramp.color_ramp
        e.elements[0].position, e.elements[0].color = 0.0, (0.02, 0.012, 0.008, 1)
        e.elements[1].position, e.elements[1].color = 1.0, (0.55, 0.3, 0.12, 1)
        e.elements.new(0.3).color = (0.08, 0.04, 0.02, 1)
        e.elements.new(0.55).color = (0.30, 0.16, 0.07, 1)
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        wv = nt.nodes.new("ShaderNodeTexWave")           # etageres : bandes horizontales
        wv.wave_type, wv.bands_direction = 'BANDS', 'Z'
        wv.inputs["Scale"].default_value = 6.0
        wv.inputs["Distortion"].default_value = 0.4
        nt.links.new(tc.outputs["Generated"], wv.inputs["Vector"])
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'
        mul.inputs["Factor"].default_value = 0.85
        nt.links.new(ramp.outputs["Color"], mul.inputs["A"])
        nt.links.new(wv.outputs["Color"], mul.inputs["B"])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.3
        nt.links.new(mul.outputs["Result"], em.inputs["Color"])
        nt.links.new(em.outputs[0], o_.inputs["Surface"])
    bulb = bpy.data.materials.get("EXT_shop_bulb")
    if bulb is None:
        bulb = bpy.data.materials.new("EXT_shop_bulb")
        bulb.use_nodes = True
        nt = bulb.node_tree
        nt.nodes.clear()
        o_ = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (1.0, 0.72, 0.38, 1)
        em.inputs["Strength"].default_value = 14.0
        nt.links.new(em.outputs[0], o_.inputs["Surface"])
    added = []
    for o in list(objs):
        if o.name.startswith("EXT_shopwin_"):
            _set_mat(o, m)
            lo = [min((o.matrix_world @ Vector(c))[i] for c in o.bound_box) for i in range(3)]
            hi = [max((o.matrix_world @ Vector(c))[i] for c in o.bound_box) for i in range(3)]
            y = lo[1] - 0.12
            for k in range(3):
                bm = bmesh.new()
                bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.045)
                me = bpy.data.meshes.new("EXT_shopbulb_%s_%d" % (o.name[-4:], k))
                bm.to_mesh(me)
                bm.free()
                me.materials.append(bulb)
                b = bpy.data.objects.new(me.name, me)
                o.users_collection[0].objects.link(b)
                b.location = (lo[0] + (hi[0] - lo[0]) * (k + 0.5) / 3, y + 0.0, hi[2] - 0.22)
                b.visible_shadow = False
                added.append(b)
    objs += added


# ------------------------------------------------------------------ rim chaud sur Mila
def street_light(scene):
    """Lampe chaude (lampadaire d'angle) qui eclaire Mila de 3/4 arriere cote camera + reflet sur le sol mouille.
    Spot large suivi sur le trottoir devant la porte. Retourne les objets lumiere."""
    out = []
    tgt = bpy.data.objects.get("EXT_rim_target") or bpy.data.objects.new("EXT_rim_target", None)
    if tgt.name not in scene.objects:
        scene.collection.objects.link(tgt)
    tgt.location = (-1.75, 4.35, 1.05)
    for nm, loc, watts, col, size, blend in (("EXT_rim_street", (2.2, 6.3, 3.3), 230.0, (1.0, 0.62, 0.30), 55.0, 0.9),
                                              ("EXT_rim_back", (-0.6, 6.4, 2.2), 60.0, (1.0, 0.7, 0.4), 70.0, 1.0)):
        ld = bpy.data.lights.get(nm) or bpy.data.lights.new(nm, "SPOT")
        ld.energy, ld.color = watts, col
        ld.spot_size, ld.spot_blend, ld.shadow_soft_size = math.radians(size), blend, 0.35
        o = bpy.data.objects.get(nm) or bpy.data.objects.new(nm, ld)
        if o.name not in scene.objects:
            scene.collection.objects.link(o)
        o.location = loc
        if not o.constraints:
            c = o.constraints.new("TRACK_TO")
            c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
        out.append(o)
    return out


# ------------------------------------------------------------------ ombre de contact sous les pieds de Mila (S1)
def contact_shadows(scene, rig, bones=("sole_ctrl_L", "sole_ctrl_R"), size=(0.17, 0.30), strength=0.6):
    """Deux taches sombres douces posees au sol, suivant les semelles par contrainte COPY_LOCATION (X,Y seulement ; le rig n'est pas modifie).
    Visibles camera seulement. Idempotent."""
    out = []
    mat = bpy.data.materials.get("EXT_footshadow_m")
    if mat is None:
        mat = bpy.data.materials.new("EXT_footshadow_m")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        o_ = nt.nodes.new("ShaderNodeOutputMaterial")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        vm = nt.nodes.new("ShaderNodeVectorMath")
        vm.operation = "DISTANCE"
        vm.inputs[1].default_value = (0.5, 0.5, 0.0)
        nt.links.new(tc.outputs["UV"], vm.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 0.5
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = strength, 0.0
        mr.interpolation_type = "SMOOTHSTEP"
        nt.links.new(vm.outputs["Value"], mr.inputs["Value"])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        bl = nt.nodes.new("ShaderNodeBsdfDiffuse")
        bl.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1)
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(mr.outputs["Result"], mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(bl.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], o_.inputs["Surface"])
    for b in bones:
        nm = "EXT_footshadow_" + b[-1]
        o = bpy.data.objects.get(nm)
        if o is None:
            bm = bmesh.new()
            vs = [bm.verts.new((x * size[0], y * size[1], 0.0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f = bm.faces.new(vs)
            uv = bm.loops.layers.uv.new("UV")
            for lp, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                lp[uv].uv = (u, v)
            me = bpy.data.meshes.new(nm)
            bm.to_mesh(me)
            bm.free()
            me.materials.append(mat)
            o = bpy.data.objects.new(nm, me)
            scene.collection.objects.link(o)
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
            c = o.constraints.new("COPY_LOCATION")
            c.target, c.subtarget = rig, b
            c.use_z = False
            o.location.z = 0.004
        out.append(o)
    return out
