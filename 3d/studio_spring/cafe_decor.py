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
    bulb_m = _emissive_mat("DECOR_bulb", (1.0, 0.62, 0.28), 60.0)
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

    # ---- decale tout le decor (meme translation que le layout) ; la courbe suit (objet a l'origine)
    _shift_all(objs)
    bulb_pos = [p + SHIFT for p in bulb_pos]
    sconce_pts = [Vector((p.x, p.y, p.z)) for p in sconce_pts]  # deja en repere avant shift (bbox calculee avant)
    sconce_pts = [p + SHIFT for p in sconce_pts]

    # ---- volume LIMITE : boite de brume legere devant la fenetre (pas de volume monde)
    vol = _volume_box(root, L.WIN_X0 + SHIFT.x, L.WIN_X1 + SHIFT.x, Y1 + SHIFT.y - 1.1, Y1 + SHIFT.y - 0.05,
                      L.WIN_Z0, L.WIN_Z1 + 0.35)

    # materiaux : meme regle que le layout (rugosite plancher, desaturation legere)
    from studio_spring import cafe_materials
    cafe_materials.apply_cafe_materials(SimpleNamespace(objs=[o for o in objs if o.type == "MESH" and o not in bulbs]))
    for o in objs:
        if o.type == "MESH":
            o.hide_render = False

    assert len(bulbs) <= BULB_MAX
    metrics = {"objs": len(objs), "polys": sum(len(o.data.polygons) for o in objs if o.type == "MESH"),
               "bulbs": len(bulbs), "emissive_total": len(bulbs)}
    anchors = {
        "bulbs": bulb_pos,
        "sconces": sconce_pts,
        "shelf_top": shelf_top,
        "rack_wall_x": X0 + SHIFT.x,
        "rack_zone": ((X0 + SHIFT.x, -0.6), (X0 + SHIFT.x + 0.9, 1.8)),
        "window_center": cafe.anchors["window_center"],
    }
    return SimpleNamespace(coll=root, objs=objs, bulbs=bulbs, volume=vol, anchors=anchors, metrics=metrics)


def _volume_box(coll, x0, x1, y0, y1, z0, z1, density=0.045):
    me = bpy.data.meshes.new("decor_haze")
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    me.update()
    m = bpy.data.materials.new("DECOR_haze")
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
    o = bpy.data.objects.new("decor_haze", me)
    coll.objects.link(o)
    o.visible_shadow = False
    o.hide_render = True          # active par set_shot_lighting selon le plan
    return o


def self_check(ns) -> dict:
    """Mesures : aucun objet du decor dans le couloir de Mila ni sur le cadre de porte."""
    bad = []
    for o in ns.objs:
        if o.type != "MESH" or o is ns.volume:
            continue
        lo, hi = L._bbox([o])
        in_path = hi.x > -2.0 and lo.x < 1.5 and hi.y > 0.0 and lo.y < 3.0 and lo.z < 1.6
        in_door = hi.x > -2.32 and lo.x < -1.25 and hi.y > 2.1 and lo.z < 2.2
        if (in_path or in_door) and not o.name.startswith(("Beam", "garland")):
            bad.append((o.name, [round(v, 2) for v in lo], [round(v, 2) for v in hi]))
    return {"in_forbidden_zone": bad}
