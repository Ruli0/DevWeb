"""cafe_decor (it.8, agent A2) : decor riche du cafe (plantes, etageres, cadres, guirlande, textures).

add_decor(cafe, scene) -> ns   (SimpleNamespace : coll, objs, bulbs, volume, anchors, metrics)
Uniquement des assets deja dans assets/polyhaven (cafe_assets.ensure_assets les garantit ; aucun appel reseau si presents).
Repere : meme que cafe_layout apres translation (-MILA_SPOT) : Mila a l'origine, +Y fond de salle, mur du fond y=3.1.
Zones INTERDITES au decor (couloir de Mila / porte / portemanteau), en repere monde final :
  - chemin : x -2.0..1.5, y 0..3.0 ; porte : x -2.3..-1.4 (+ balayage du battant x -2.4..-1.2, y > 2.1)
  - zone portemanteau : mur gauche x < -2.7, y -0.6..1.8
Ne modifie pas cafe_layout ; appeler APRES cafe_layout.build_cafe + cafe_materials.apply_cafe_materials.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

import bpy
from mathutils import Vector

from studio_spring import cafe_assets, cafe_layout as L

SHIFT = -L.MILA_SPOT                    # le decor du layout est decale de -mila_spot
BULB_MAX = 8                            # sources emissives visibles max (guirlande + appliques)
NEW_ASSETS = ["potted_plant_02", "calathea_orbifolia_01", "hanging_picture_frame_02", "industrial_wall_sconce"]
# it.9 (1C) : plan large du bar. Tous CC0 Poly Haven, 1k, deja en cache (cafe_assets.ensure_assets les garantit).
BAR_ASSETS = ["CashRegister_01", "standing_chalkboard_01", "croissant", "carrot_cake", "brass_pot_01", "ceramic_vase_01",
              "wicker_basket_01", "wooden_bowl_01", "jug_01", "mantel_clock_01", "vintage_oil_lamp", "vintage_electric_kettle",
              "wine_bottles_01", "tea_set_01", "bar_chair_round_01", "potted_plant_04"]
BAR_TEXTURES = {"brick": "red_brick_03", "zinc": "metal_plate", "plaster": "painted_plaster_wall", "tiles": "long_white_tiles",
                "wood": "wood_table_worn"}


# ---------------------------------------------------------------- utilitaires
def _wc(x, y, z=0.0):
    """Coordonnees du layout (avant translation) -> monde final."""
    return Vector((x + SHIFT.x, y + SHIFT.y, z))


def _shift_all(objs):
    for o in objs:
        o.location = o.location + SHIFT


def _tint(mat_name, factor):
    m = bpy.data.materials.get(mat_name)
    if not m or not m.node_tree:
        return
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED" and not n.inputs["Base Color"].is_linked:
            v = list(n.inputs["Base Color"].default_value)
            n.inputs["Base Color"].default_value = (v[0] * factor, v[1] * factor, v[2] * factor, 1.0)


def _texture_plaster():
    """Platre : variation de teinte + bump bruite, plus sombre (ambiance bar). Procedural, aucune image."""
    m = bpy.data.materials.get("CAFE_plaster")
    if not m or not m.node_tree or m.get("decor_textured"):
        return
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    base = tuple(bsdf.inputs["Base Color"].default_value)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.2, 2.2, 2.2)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.7
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (base[0] * 0.40, base[1] * 0.38, base[2] * 0.36, 1)
    ramp.color_ramp.elements[1].color = (base[0] * 0.80, base[1] * 0.74, base[2] * 0.68, 1)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    m["decor_textured"] = True


def _emissive_mat(name, color, strength):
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


def _group_copy(parts, coll, tag):
    """Instances liees (mesh partage) d'un groupe d'objets ; conserve les transformations relatives."""
    out = []
    for p in parts:
        o = bpy.data.objects.new("%s_%s" % (p.name, tag), p.data)
        o.matrix_basis = p.matrix_basis.copy()
        coll.objects.link(o)
        out.append(o)
    return out


def _place_group(parts, cx, cy, zbot, rot_z=0.0, scale=1.0):
    """Echelle puis pose un groupe : centre xy de la bbox -> (cx, cy), bas -> zbot (layout, avant shift)."""
    for o in parts:
        o.scale = (scale,) * 3
        o.location = Vector((0, 0, 0))
        o.rotation_euler = (0, 0, 0)
    # echelle/rotation autour de l'origine commune du groupe (les parts partagent l'origine du modele)
    for o in parts:
        o.location = Vector((0, 0, 0))
        o.rotation_euler = (0, 0, rot_z)
    lo, hi = L._bbox(parts)
    d = Vector((cx - (lo.x + hi.x) / 2, cy - (lo.y + hi.y) / 2, zbot - lo.z))
    for o in parts:
        o.location = o.location + d
    return L._bbox(parts)


# ---------------------------------------------------------------- construction
def add_decor(cafe, scene) -> SimpleNamespace:
    cafe_assets.ensure_assets(NEW_ASSETS)
    root = bpy.data.collections.new("DECOR")
    scene.collection.children.link(root)
    objs, bulbs = [], []
    wood = bpy.data.materials.get("dark_wood") or cafe_assets.load_material("dark_wood")
    iron = L._mat("DECOR_iron", (0.03, 0.03, 0.03), 0.5, metal=0.8)
    cord = L._mat("DECOR_cord", (0.01, 0.01, 0.01), 0.7)
    X0, X1, Y0, Y1, H = L.X0, L.X1, L.Y0, L.Y1, L.H

    # ---- murs : platre texture + lambris bois sombre (mur gauche, fond gauche et droit)
    _texture_plaster()
    panel_z, rail = 1.0, 0.045
    e = 0.015   # le filet depasse de 1,5 cm dans la salle
    for name, lo, hi, rl_d, rh_d in (
        ("Wainscot_left", (X0, Y0, 0.0), (X0 + 0.05, Y1, panel_z), (0, 0), (e, 0)),
        ("Wainscot_back_L", (X0, Y1 - 0.05, 0.0), (L.DOOR_X0 - 0.07, Y1, panel_z), (0, -e), (0, 0)),
        ("Wainscot_back_R", (L.WIN_X1, Y1 - 0.05, 0.0), (X1, Y1, panel_z), (0, -e), (0, 0)),
        ("Wainscot_right_front", (X1 - 0.05, Y0, 0.0), (X1, 0.9, panel_z), (-e, 0), (0, 0)),
    ):
        objs.append(L._box(name, lo, hi, wood, root, uv_scale=0.9))
        objs.append(L._box(name + "_rail", (lo[0] + rl_d[0], lo[1] + rl_d[1], panel_z),
                           (hi[0] + rh_d[0], hi[1] + rh_d[1], panel_z + rail), wood, root, uv_scale=0.9))
    # poutres de plafond (au-dessus de toute tete)
    for i, y in enumerate((-1.2, 0.6, 2.5)):
        objs.append(L._box("Beam_%d" % i, (X0, y - 0.07, H - 0.14), (X1, y + 0.07, H), wood, root, uv_scale=0.7))

    # ---- plantes
    p2 = cafe_assets.load_model("potted_plant_02", root)
    _place_group(p2, -2.85, 3.05, 0.0, rot_z=0.6, scale=0.85)           # coin gauche, au fond (hors couloir)
    objs += p2
    cal = cafe_assets.load_model("calathea_orbifolia_01", root)
    _place_group(cal, 3.05, 3.65, 0.0, scale=1.5)                        # coin droit derriere le comptoir
    objs += cal
    # etagere murale gauche du fond (instance de celle du layout) + plantes dessus
    shelf = next((o for o in cafe.objs if o.name == "wooden_display_shelves_01"), None)
    shelf_top = 1.56
    if shelf is not None:
        sh = L._instance(shelf, "decor_shelf_back", root)
        sh.rotation_euler = (0, 0, 0)
        sh.location = (-2.65, Y1 - 0.05 - 0.185, 0.0)       # contre le lambris, face -Y
        # recale le bas a z=0 (meme origine que le modele du layout)
        lo, hi = L._bbox([sh])
        sh.location = sh.location + Vector((-(lo.x + hi.x) / 2 + (-2.65), (Y1 - 0.05 - 0.002) - hi.y, -lo.z))
        shelf_top = L._bbox([sh])[1].z
        objs.append(sh)
        cal2 = _group_copy(cal, root, "shelf")
        _place_group(cal2, -2.75, Y1 - 0.25, shelf_top, scale=1.0)
        objs += cal2
    # petites plantes sur l'appui de fenetre (instances du plant_04 du layout)
    pl4 = [o for o in cafe.objs if o.name.startswith("potted_plant_04")]
    for i, x in enumerate((1.0, 1.8)):
        g = _group_copy(pl4, root, "sill%d" % i)
        _place_group(g, x, Y1 + 0.03, L.WIN_Z0, rot_z=0.8 * i, scale=0.8)
        objs += g

    # ---- cadres (mur gauche)
    fr = cafe_assets.load_model("hanging_picture_frame_02", root)
    for i, (y, z) in enumerate(((3.05, 1.95), (-0.45, 1.85))):
        o = fr[0] if i == 0 else L._instance(fr[0], "hanging_picture_frame_02.%03d" % i, root)
        o.rotation_euler = (0, 0, math.pi / 2)            # face vers +X (le mur gauche est a x=X0)
        lo, hi = L._bbox([o])
        o.location = Vector((X0 + 0.02 - lo.x, y - (lo.y + hi.y) / 2, z - (lo.z + hi.z) / 2))
        objs.append(o)

    # ---- appliques (fond, entre porte et fenetre) : 1 sur le mur du fond, 1 sur le mur gauche
    sc_src = cafe_assets.load_model("industrial_wall_sconce", root)[0]
    sc_a = sc_src
    sc_a.rotation_euler = (0, 0, 0)
    lo, hi = L._bbox([sc_a])
    sc_a.location = Vector((-0.75 - (lo.x + hi.x) / 2, Y1 - 0.0 - lo.y, 1.85 - (lo.z + hi.z) / 2))
    sc_b = L._instance(sc_src, "industrial_wall_sconce.001", root)
    sc_b.rotation_euler = (0, 0, math.pi / 2)
    lo, hi = L._bbox([sc_b])
    sc_b.location = Vector((X0 + 0.05 - lo.x, 3.05 - (lo.y + hi.y) / 2, 1.5 - (lo.z + hi.z) / 2))   # sous le cadre, au fond
    objs += [sc_a, sc_b]
    sconce_pts = [Vector(((L._bbox([o])[0].x + L._bbox([o])[1].x) / 2, (L._bbox([o])[0].y + L._bbox([o])[1].y) / 2,
                          L._bbox([o])[1].z - 0.06)) for o in (sc_a, sc_b)]

    # ---- guirlande : cable en chainette au-dessus de la fenetre + 6 ampoules emissives chaudes
    gx0, gx1, gz, sag, gy = L.WIN_X0 - 0.35, L.WIN_X1 + 0.35, 2.68, 0.22, Y1 - 0.12
    n = 6
    pts = []
    for i in range(25):
        t = i / 24
        pts.append((gx0 + (gx1 - gx0) * t, gy, gz - sag * 4 * t * (1 - t)))
    cu = bpy.data.curves.new("garland_cord", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 0.004, 2
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (c[0], c[1], c[2], 1)
    co = bpy.data.objects.new("garland_cord", cu)
    cu.materials.append(cord)
    root.objects.link(co)
    objs.append(co)
    bulb_m = _emissive_mat("DECOR_bulb", (1.0, 0.62, 0.28), 22.0)
    bulb_pos = []
    for i in range(n):
        t = (i + 0.5) / n
        x, z = gx0 + (gx1 - gx0) * t, gz - sag * 4 * t * (1 - t) - 0.04
        me = bpy.data.meshes.new("garland_bulb_%d" % i)
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.028)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(bulb_m)
        b = bpy.data.objects.new("garland_bulb_%d" % i, me)
        b.location = (x, gy, z)
        root.objects.link(b)
        b.visible_shadow = False
        objs.append(b)
        bulbs.append(b)
        bulb_pos.append(Vector((x, gy - 0.05, z)))

    # ---- it.9 : bar (comptoir zinc, machine, tasses, etageres, ampoules Edison, desordre) + textures PBR + suppression planche
    bar = _bar_set(cafe, root, objs)
    bulbs_edison = bar["edison"]

    # ---- decale tout le decor (meme translation que le layout) ; la courbe suit (objet a l'origine)
    _shift_all(objs)
    bulb_pos = [p + SHIFT for p in bulb_pos]
    sconce_pts = [Vector((p.x, p.y, p.z)) for p in sconce_pts]  # deja en repere avant shift (bbox calculee avant)
    sconce_pts = [p + SHIFT for p in sconce_pts]

    # ---- volume LIMITE : boite de brume legere devant la fenetre (pas de volume monde)
    vol = _volume_box(root, L.WIN_X0 + SHIFT.x, L.WIN_X1 + SHIFT.x, Y1 + SHIFT.y - 1.1, Y1 + SHIFT.y - 0.05,
                      L.WIN_Z0, L.WIN_Z1 + 0.35)
    bar_haze = _volume_box(root, 1.3 + SHIFT.x, 3.55 + SHIFT.x, 0.3 + SHIFT.y, 3.6 + SHIFT.y, 0.1, 2.8, density=0.012,
                           name="bar_haze")

    # materiaux : meme regle que le layout (rugosite plancher, desaturation legere)
    from studio_spring import cafe_materials
    cafe_materials.apply_cafe_materials(SimpleNamespace(objs=[o for o in objs if o.type == "MESH" and o not in bulbs]))
    for o in bpy.data.objects:                      # it.11 3A' : abat-jour industriel lisse (silhouette polygonale en S2)
        if o.type == "MESH" and o.name.startswith("hanging_industrial_lamp") and not any(m.type == "SUBSURF" for m in o.modifiers):
            for pl in o.data.polygons:
                pl.use_smooth = True
            md = o.modifiers.new("smooth_it11", "SUBSURF")
            md.levels, md.render_levels = 1, 2
    for o in objs:
        if o.type == "MESH":
            o.hide_render = False

    assert len(bulbs) <= BULB_MAX
    metrics = {"objs": len(objs), "polys": sum(len(o.data.polygons) for o in objs if o.type == "MESH"),
               "bulbs": len(bulbs), "emissive_total": len(bulbs)}
    anchors = {
        "bulbs": bulb_pos,
        "edison": [p + SHIFT for p in bar["edison_pts"]],
        "oil": bar["oil_pt"] + SHIFT,
        "backbar": bar["backbar_pt"] + SHIFT,
        "sconces": sconce_pts,
        "shelf_top": shelf_top,
        "rack_wall_x": X0 + SHIFT.x,
        "rack_zone": ((X0 + SHIFT.x, -0.6), (X0 + SHIFT.x + 0.9, 1.8)),
        "window_center": cafe.anchors["window_center"],
    }
    metrics["distinct_props"] = len({o.name.split(".")[0].rsplit("_", 1)[0] if o.name[-1].isdigit() else o.name.split(".")[0] for o in objs})
    metrics["bar_objs"] = bar["count"]
    return SimpleNamespace(coll=root, objs=objs, bulbs=bulbs + bulbs_edison, volume=vol, anchors=anchors, metrics=metrics,
                           bar_haze=bar_haze, removed=bar["removed"], doormat=bar["doormat"])


def _volume_box(coll, x0, x1, y0, y1, z0, z1, density=0.045, name="decor_haze"):
    me = bpy.data.meshes.new(name)
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    me.update()
    m = bpy.data.materials.new("DECOR_" + name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv = nt.nodes.new("ShaderNodeVolumeScatter")
    pv.inputs["Density"].default_value = density
    pv.inputs["Anisotropy"].default_value = 0.35
    pv.inputs["Color"].default_value = (1.0, 0.86, 0.7, 1)
    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o.visible_shadow = False
    o.hide_render = True          # active par set_shot_lighting selon le plan
    return o


def self_check(ns) -> dict:
    """Mesures : aucun objet du decor dans le couloir de Mila ni sur le cadre de porte."""
    bad = []
    for o in ns.objs:
        if o.type != "MESH" or o in (ns.volume, ns.bar_haze):
            continue
        lo, hi = L._bbox([o])
        in_path = hi.x > -2.0 and lo.x < 1.5 and hi.y > 0.0 and lo.y < 3.0 and lo.z < 1.6
        in_door = hi.x > -2.32 and lo.x < -1.25 and hi.y > 2.1 and lo.z < 2.2
        if (in_path or in_door) and not o.name.startswith(("Beam", "garland", "Doormat", "Footrail", "Counter_plinth")):
            bad.append((o.name, [round(v, 2) for v in lo], [round(v, 2) for v in hi]))
    return {"in_forbidden_zone": bad}


# =====================================================================  it.9 (1C) : plan large du bar
def _pbr(key, tint=None, fac=0.5, rough_min=0.0, name=None):
    """Materiau PBR Poly Haven (CC0) copie + teinte eventuelle ; appele UNE fois par cle (cache par nom)."""
    aid = BAR_TEXTURES.get(key, key)
    nm = name or ("BAR_" + key)
    m = bpy.data.materials.get(nm)
    if m is not None:
        return m
    base = cafe_assets.load_material(aid)
    m = base.copy()
    m.name = nm
    if tint:
        from studio_spring import cafe_materials
        cafe_materials._tint_material(m, tint, fac)
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED" and not n.inputs["Roughness"].is_linked and n.inputs["Roughness"].default_value < rough_min:
            n.inputs["Roughness"].default_value = rough_min
    return m


def _set_mat(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)


def _flat_mat(name, color, rough=0.6, metal=0.0):
    return L._mat(name, color, rough, metal=metal)


def _glass_mat():
    m = bpy.data.materials.get("BAR_glass")
    if m:
        return m
    m = bpy.data.materials.new("BAR_glass")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    g = nt.nodes.new("ShaderNodeBsdfGlass")
    g.inputs["Color"].default_value = (0.9, 0.95, 0.93, 1)
    g.inputs["Roughness"].default_value = 0.08
    g.inputs["IOR"].default_value = 1.45
    nt.links.new(g.outputs["BSDF"], out.inputs["Surface"])
    return m


def _paper_mat():
    """Journal : image generee (colonnes de texte gris + gros titre), sans fichier."""
    m = bpy.data.materials.get("BAR_newspaper")
    if m:
        return m
    import numpy as np
    w, h = 256, 384
    a = np.full((h, w, 3), (0.80, 0.76, 0.66), np.float32)
    rng = np.random.default_rng(7)
    a[20:52, 12:w - 12] = 0.12                                  # titre
    for col in range(3):
        x0 = 12 + col * 80
        for y in range(70, h - 16, 7):
            ln = rng.integers(50, 70)
            a[y:y + 3, x0:x0 + ln] = 0.35
    a[70:150, 150:240] = (0.45, 0.43, 0.40)                     # photo
    im = bpy.data.images.new("BAR_newspaper_img", w, h)
    im.pixels.foreach_set(np.dstack([a[::-1], np.ones((h, w), np.float32)]).ravel())
    im.pack()
    m = bpy.data.materials.new("BAR_newspaper")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = im
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    return m


def _rug_mat():
    """Tapis uni sobre (it.11) : brun-gris desature, grain fin, aucune rayure."""
    m = bpy.data.materials.get("BAR_rug")
    if m:
        return m
    m = bpy.data.materials.new("BAR_rug")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 160.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[0].default_value = 0.12
    mix.inputs[6].default_value = (0.17, 0.095, 0.07, 1)
    mix.inputs[7].default_value = (0.12, 0.075, 0.06, 1)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.3
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.95
    return m


def _doormat_mat():
    m = bpy.data.materials.get("BAR_doormat")
    if m:
        return m
    m = bpy.data.materials.new("BAR_doormat")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 90.0
    nz.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.012, 0.009, 0.006, 1)
    ramp.color_ramp.elements[1].color = (0.075, 0.052, 0.032, 1)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.6
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.95
    return m


def _sphere(name, center, r, mat, coll, sz=1.0, seg=16):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
    for v in bm.verts:
        v.co.z *= sz
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = Vector(center)
    coll.objects.link(o)
    for p in me.polygons:
        p.use_smooth = True
    return o


def _jar(coll, name, x, y, zb, r=0.05, h=0.16, beans=True):
    glass, lid = _glass_mat(), _flat_mat("BAR_lid", (0.5, 0.4, 0.22), 0.4, 1.0)
    bean = _flat_mat("BAR_beans", (0.06, 0.035, 0.02), 0.55)
    parts = [L._cyl(name, (x, y, zb + h / 2), r, h, glass, coll, seg=20),
             L._cyl(name + "_lid", (x, y, zb + h + 0.01), r * 1.03, 0.02, lid, coll, seg=20)]
    if beans:
        parts.append(L._cyl(name + "_beans", (x, y, zb + 0.06 + 0.005), r * 0.9, 0.12, bean, coll, seg=14))
    return parts


def _books(coll, tag, x, y, zb, n, axis_y=True, lean=0.0, seed=1):
    """Pile/rang de livres (boites mates de teintes variees), sens +Y (axis_y) ; retourne les objets."""
    import random
    rnd = random.Random(seed)
    cols = [(0.30, 0.06, 0.05), (0.08, 0.16, 0.12), (0.34, 0.22, 0.08), (0.10, 0.10, 0.20), (0.40, 0.34, 0.24), (0.22, 0.08, 0.10)]
    out, pos = [], 0.0
    for i in range(n):
        t = rnd.uniform(0.022, 0.04)
        hh = rnd.uniform(0.17, 0.24)
        dd = rnd.uniform(0.13, 0.17)
        m = _flat_mat("BAR_book%d" % (i % 6), cols[(i + seed) % 6], 0.75)
        lo = (x - dd / 2, y + pos, zb)
        hi = (x + dd / 2, y + pos + t, zb + hh)
        o = L._box("%s_%d" % (tag, i), lo, hi, m, coll)
        out.append(o)
        pos += t + 0.002
    if lean and out:                                      # le dernier livre penche
        o = out[-1]
        o.rotation_euler = (0, 0, 0)
    return out


def _flat_stack(coll, tag, x, y, zb, n, w=0.22, d=0.16, seed=3):
    import random
    rnd = random.Random(seed)
    out, z = [], zb
    for i in range(n):
        t = rnd.uniform(0.025, 0.04)
        m = _flat_mat("BAR_book%d" % ((i + seed) % 6), [(0.30, 0.06, 0.05), (0.08, 0.16, 0.12), (0.34, 0.22, 0.08), (0.10, 0.10, 0.20), (0.40, 0.34, 0.24), (0.22, 0.08, 0.10)][(i + seed) % 6], 0.75)
        o = L._box("%s_%d" % (tag, i), (x - w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z + t), m, coll)
        o.rotation_euler = (0, 0, rnd.uniform(-0.2, 0.2))
        out.append(o)
        z += t
    return out


def _place_at(parts, cx, cy, zb, rot=0.0, scale=1.0):
    """Echelle puis pose le groupe : centre xy de la bbox -> (cx,cy), bas -> zb (repere layout avant decalage)."""
    lo, hi = _place_group(parts, cx, cy, zb, rot_z=rot, scale=scale)
    return lo, hi


def _load(aid, coll, keep=None):
    parts = cafe_assets.load_model(aid, coll)
    if keep is not None:
        drop = [o for o in parts if not keep(o)]
        L._drop(drop)
        parts = [o for o in parts if o not in drop]
    return parts


def _bar_set(cafe, root, objs):
    """Comptoir zinc + carrelage, machines, tasses, desordre, etageres garnies, ampoules Edison, paillasson, textures PBR.
    Retourne dict(edison, edison_pts, oil_pt, backbar_pt, removed, doormat, count). Repere layout (avant decalage)."""
    cafe_assets.ensure_assets(BAR_ASSETS + list(BAR_TEXTURES.values()))
    n0 = len(objs)
    add = objs.append
    ext = objs.extend
    CT = L.COUNTER_TOP
    removed = []
    # ---- 1) planche claire du mur d'entree : etagere de coin supprimee (lue en bord de planche pres de la porte, S2 0040)
    rm = [o for o in objs if o.name == "decor_shelf_back" or o.name.endswith("_shelf")]
    removed = [o.name for o in rm]
    objs[:] = [o for o in objs if o not in rm]
    for o in rm:
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o)
        if me is not None and me.users == 0 and me.name in bpy.data.meshes:
            bpy.data.meshes.remove(me)

    # le plancher PH a un vrai deplacement (+1,2 cm) qui enterre tout objet plat (tapis, paillasson) : bump seul
    fm = bpy.data.materials.get("plank_flooring_04")
    if fm is not None:
        fm.displacement_method = "BUMP"
    # ---- 2) textures PBR : brique (fond droit, mur droit), zinc (plateau), carrelage metro (face du comptoir), platre peint
    brick = _pbr("brick", "#5A3A2C", 0.35, 0.55)
    zinc = _pbr("zinc", "#B7BDC2", 0.45, 0.32)
    tiles = _pbr("tiles", "#1F3A2E", 0.82, 0.3)
    plast = _pbr("plaster", "#6B5640", 0.45, 0.7)
    by = {o.name: o for o in cafe.objs}
    for nm in ("Wall_back_mid", "Wall_back_R", "Wall_right", "Wall_back_below_window"):
        if nm in by:
            _set_mat(by[nm], brick)
    for nm in ("Wall_back_L", "Wall_back_above_window", "Wall_back_doorhead"):
        if nm in by:
            _set_mat(by[nm], plast)
    if "Counter_top" in by:
        _set_mat(by["Counter_top"], zinc)
    if "Counter_body" in by:
        _set_mat(by["Counter_body"], tiles)

    # ---- 3) tabourets : deja la (3, layout). Tasses/soucoupes empilees, theiere, gateaux
    cupm = lambda: _load("tea_set_01", root, keep=lambda o: o.name.startswith(("tea_set_01_cup_small_01", "tea_set_01_saucer_circular_04",
                                                                              "tea_set_01_plate_large_circular_03")))
    ts = cupm()
    cup_src = next(o for o in ts if o.name.startswith("tea_set_01_cup_small_01"))
    sau_src = next(o for o in ts if o.name.startswith("tea_set_01_saucer_circular_04"))
    plate_src = next(o for o in ts if o.name.startswith("tea_set_01_plate_large_circular_03"))
    for o in (cup_src, sau_src, plate_src):
        o.rotation_euler = (0, 0, 0)
        o.location = (0, 0, 0)
    # pile de 4 tasses (cote client) + 3 soucoupes
    cup_h = L._bbox([cup_src])[1].z - L._bbox([cup_src])[0].z
    stackA = []
    for i in range(4):
        c = cup_src if i == 0 else L._instance(cup_src, "cup_stack_%d" % i, root)
        stackA.append(c)
    for i, c in enumerate(stackA):
        _place_at([c], 2.08, 1.95, CT + 0.045 * i, rot=0.4 * i)
    ext(stackA)
    stackB = []
    for i in range(3):
        c = sau_src if i == 0 else L._instance(sau_src, "saucer_stack_%d" % i, root)
        stackB.append(c)
        _place_at([c], 2.12, 2.2, CT + 0.016 * i)
    ext(stackB)
    # cake + croissant sur plateau (cote client)
    pl = plate_src
    _place_at([pl], 2.1, 1.62, CT)
    add(pl)
    cake = _load("carrot_cake", root)
    cb = _place_at(cake, 2.1, 1.62, CT + 0.017)
    ext(cake)
    cr = _load("croissant", root)
    _place_at(cr, 2.02, 0.5 + 0.1, CT + 0.0, rot=0.5)
    ext(cr)
    # ---- 4) caisse enregistreuse (cote Phil, bout du comptoir proche), bouilloire, moulin, lampe a huile
    reg = _load("CashRegister_01", root)
    _place_at(reg, 2.33, 2.05, CT, rot=math.radians(-90), scale=0.55)
    ext(reg)
    kettle = _load("vintage_electric_kettle", root)
    _place_at(kettle, 2.42, 0.72, CT, rot=math.radians(-60), scale=0.75)
    ext(kettle)
    lamp = _load("vintage_oil_lamp", root)
    lamp_lo, lamp_hi = _place_at(lamp, 2.0, 0.78, CT, scale=0.45)
    ext(lamp)
    oil_pt = Vector((2.0, 0.78, CT + 0.2))
    # moulin : corps + trémie ambree
    steel = _flat_mat("BAR_steel", (0.09, 0.09, 0.095), 0.35, 1.0)
    amber = _flat_mat("BAR_amber", (0.35, 0.16, 0.05), 0.2)
    g = [L._box("Grinder_body", (2.2, 3.01, CT), (2.34, 3.15, CT + 0.2), steel, root, bevel=0.01),
         L._cyl("Grinder_hopper", (2.27, 3.08, CT + 0.34), 0.055, 0.2, amber, root, seg=16)]
    g[1].scale = (1.0, 1.0, 1.0)
    ext(g)
    # ---- 5) desordre naturel : journal, tasse oubliee, carnet, soucoupe
    paper = L._box("Newspaper", (-0.11, -0.175, 0.0), (0.11, 0.175, 0.012), _paper_mat(), root)
    paper.rotation_euler = (0, 0, 0.35)
    paper.location = Vector((2.12, 2.72, CT))
    add(paper)
    sau2 = L._instance(sau_src, "mug_forgotten_saucer", root)
    _, shi = _place_at([sau2], 1.99, 1.05, CT)
    mug_src = L._instance(cup_src, "mug_forgotten", root)
    _place_at([mug_src], 1.99, 1.05, shi.z - 0.002, rot=2.1)
    ext([sau2, mug_src])
    ext(_flat_stack(root, "Notebooks", 2.35, 1.82, CT, 3, w=0.15, d=0.11, seed=2))
    # ---- 6) bocaux de grains (plateau cote Phil) et jarres
    for i, y in enumerate((1.6, 1.75, 1.9)):
        ext(_jar(root, "Jar_%d" % i, 2.55 - 0.1, y + 0.0, CT, r=0.045, h=0.15))
    # ---- 7) etagere du fond (derriere Phil) garnie : tiers z ~ .04/.415/.79/1.165/1.557, 3 colonnes (-0.35,0,+0.35 sur Y)
    shelf = next((o for o in cafe.objs if o.name == "wooden_display_shelves_01"), None)
    wood_dark = _pbr("wood", "#3A2616", 0.45, 0.5, name="BAR_walnut")
    if shelf is not None:
        _set_mat(shelf, wood_dark)
    SX, SY = 3.41 - 0.02, 1.9       # face du meuble (le centre du meuble est x=3.41)
    tiers = [0.04, 0.415, 0.79, 1.165, 1.557]
    cols = [SY - 0.35, SY, SY + 0.35]                    # y (layout) des 3 colonnes
    wb = cafe_assets.load_model("wine_bottles_01", root)
    names = {o.name.replace("wine_bottles_01_", "").split(".")[0]: o for o in wb}
    def bottle(key, y, z, k=None):
        src = names[key]
        o = src if k is None else L._instance(src, "wine_%s_%s" % (key, k), root)
        o.rotation_euler = (0, 0, 0)
        o.location = (0, 0, 0)
        _place_at([o], SX, y, z, scale=0.95)
        return o
    bl = [bottle("champagne", cols[0] - 0.08, tiers[1]), bottle("burgundy", cols[0] + 0.08, tiers[1]),
          bottle("bordeaux", cols[2] - 0.08, tiers[1]), bottle("alsace", cols[2] + 0.08, tiers[1])]
    ext(bl)
    for k, (key, y) in enumerate((("bordeaux", cols[1] - 0.08), ("champagne", cols[1] + 0.08))):
        bl.append(bottle(key, y, tiers[2], k="s%d" % k))
    ext(bl[4:])
    basket = _load("wicker_basket_01", root)
    _place_at(basket, SX, cols[0], tiers[0], rot=math.radians(90), scale=0.85)
    ext(basket)
    pot = _load("brass_pot_01", root)
    _place_at(pot, SX, cols[1], tiers[0], scale=0.8)
    ext(pot)
    vase = _load("ceramic_vase_01", root)
    _place_at(vase, SX, cols[2], tiers[0], scale=0.65)
    ext(vase)
    ext(_flat_stack(root, "ShelfBooks_a", SX, cols[0], tiers[3], 4, seed=5))
    for i, y in enumerate((cols[1] - 0.1, cols[1], cols[1] + 0.1)):
        ext(_jar(root, "ShelfJar_%d" % i, SX, y, tiers[3], r=0.04, h=0.14))
    bowl = _load("wooden_bowl_01", root)
    _place_at(bowl, SX, cols[2], tiers[3], scale=0.8)
    ext(bowl)
    jug = _load("jug_01", root)
    _place_at(jug, SX, cols[0], tiers[2], rot=math.radians(90), scale=0.8)
    ext(jug)
    ext(_books(root, "ShelfRow", SX, cols[2] - 0.12, tiers[2], 6, seed=4))
    clock = _load("mantel_clock_01", root, keep=lambda o: o.name in ("mantel_clock_01", "mantel_clock_01_glass"))
    _place_at(clock, SX, cols[1], tiers[2], rot=math.radians(90), scale=0.28)
    ext(clock)
    pl4 = [o for o in cafe.objs if o.name.startswith("potted_plant_04")]
    g = _group_copy(pl4, root, "backbar")
    _place_group(g, SX, cols[1], tiers[4], rot_z=0.5, scale=1.0)
    ext(g)
    backbar_pt = Vector((3.0, 1.9, 2.35))

    # ---- 8) 3 ampoules Edison suspendues (cordon noir + douille laiton + ampoule emissive chaude)
    cordm = _flat_mat("BAR_cord", (0.01, 0.01, 0.01), 0.7)
    brass = _flat_mat("BAR_brass", (0.55, 0.38, 0.14), 0.3, 1.0)
    glow = _emissive_mat("BAR_edison", (1.0, 0.58, 0.22), 20.0)
    edison, e_pts = [], []
    for i, (y, zb) in enumerate(((0.95, 2.05), (1.75, 1.95), (2.6, 2.1))):
        x = 1.75
        top = L.H
        c = L._cyl("Edison_cord_%d" % i, (x, y, (top + zb + 0.1) / 2), 0.003, top - zb - 0.1, cordm, root, seg=6)
        s_ = L._cyl("Edison_socket_%d" % i, (x, y, zb + 0.085), 0.022, 0.07, brass, root, seg=12)
        b = _sphere("Edison_bulb_%d" % i, (x, y, zb), 0.036, glow, root, sz=1.35, seg=14)
        b.visible_shadow = False
        ext([c, s_, b])
        edison.append(b)
        e_pts.append(Vector((x, y, zb - 0.02)))
    # ---- 8b) repose-pieds laiton + plinthe bois le long du comptoir (cote client)
    rail = L._cyl("Footrail", (1.82, 1.9, 0.17), 0.018, 2.3, brass, root, axis='Y', seg=12)
    add(rail)
    for i, y in enumerate((0.85, 1.9, 2.95)):
        add(L._box("Footrail_support_%d" % i, (1.82 - 0.012, y - 0.012, 0.0), (1.82 + 0.012, y + 0.012, 0.17), brass, root))
    add(L._box("Counter_plinth", (1.88, 0.6, 0.0), (1.91, 3.2, 0.09), wood_dark, root))
    # ---- 9) bande de comptoir : ardoise menu (standing_chalkboard) + calathea avant-droit + plantes sur etageres flottantes murales
    slate = _load("standing_chalkboard_01", root)
    _place_at(slate, 3.15, -0.5, 0.0, rot=math.radians(-70), scale=0.5)
    ext(slate)
    cal_src = [o for o in objs if o.name.startswith("calathea_orbifolia_01")]
    cal_src = [o for o in cal_src if not o.name.endswith("_shelf")]
    if cal_src:
        gc = _group_copy(cal_src, root, "front")
        _place_group(gc, 3.2, -1.0, 0.0, rot_z=1.2, scale=1.25)
        ext(gc)
    for j, (zz, nb) in enumerate(((1.52, 4), (1.9, 5))):          # 2 etageres flottantes sur le mur droit
        sh = L._box("Floating_shelf_%d" % j, (3.3, -1.5, zz), (3.6, -0.3, zz + 0.035), wood_dark, root)
        add(sh)
        ext(_books(root, "FloatBooks_%d" % j, 3.45, -1.4, zz + 0.035, nb, seed=10 + j))
    g2 = _group_copy(pl4, root, "float")
    _place_group(g2, 3.45, -0.55, 1.52 + 0.035, rot_z=0.9, scale=0.85)
    ext(g2)
    v2 = _group_copy(vase, root, "float")
    _place_group(v2, 3.45, -0.65, 1.9 + 0.035, scale=0.55)
    ext(v2)
    fr = cafe_assets.load_model("hanging_picture_frame_02", root)
    for i, (y, z) in enumerate(((1.55, 2.0), (2.35, 1.85))):
        o = fr[0] if i == 0 else L._instance(fr[0], "hanging_picture_frame_02.r%d" % i, root)
        o.rotation_euler = (0, 0, -math.pi / 2)
        lo, hi = L._bbox([o])
        o.location = Vector((L.X1 - 0.02 - hi.x, y - (lo.y + hi.y) / 2, z - (lo.z + hi.z) / 2))
        add(o)
    # tapis SOUS les tabourets, le long du comptoir (it.11 4B : plus isole au milieu de la salle)
    add(L._box("Rug_border", (1.03, 0.45, 0.0), (1.87, 1.45, 0.008), _flat_mat("BAR_rug_border", (0.09, 0.06, 0.05), 0.95), root, bevel=0.003))
    add(L._box("Rug", (1.07, 0.49, 0.0), (1.83, 1.41, 0.012), _rug_mat(), root, bevel=0.004))
    # it.11 : mur d'entree (vu en S2) : 2 cadres a cote de la porte (mur beige sans detail)
    fr_m = _flat_mat("ENTRY_frame", (0.05, 0.03, 0.02), 0.5)
    for i, (cx, cz, w, h, col) in enumerate(((-2.65, 1.75, 0.34, 0.44, (0.30, 0.12, 0.07)), (-2.2, 2.0, 0.22, 0.28, (0.10, 0.17, 0.20)))):
        add(L._box("Entry_frame_%d" % i, (cx - w / 2, L.Y1 - 0.045, cz - h / 2), (cx + w / 2, L.Y1 - 0.005, cz + h / 2), fr_m, root, bevel=0.003))
        add(L._box("Entry_canvas_%d" % i, (cx - w / 2 + 0.03, L.Y1 - 0.055, cz - h / 2 + 0.03), (cx + w / 2 - 0.03, L.Y1 - 0.045, cz + h / 2 - 0.03),
                   _flat_mat("ENTRY_canvas_%d" % i, col, 0.8), root))
    # ---- 10) entree : paillasson + (S2) lumiere de la porte
    dm = L._box("Doormat", (-1.78, 3.35, 0.0), (-1.12, 3.82, 0.012), _doormat_mat(), root, bevel=0.004)
    add(dm)
    return dict(edison=edison, edison_pts=e_pts, oil_pt=oil_pt, backbar_pt=backbar_pt, removed=removed, doormat=dm,
                count=len(objs) - n0)
