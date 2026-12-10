"""Import du rig Spring (Blender Studio, CC-BY 4.0) par append de la collection CH-spring."""
import os
from types import SimpleNamespace
import bpy
from mathutils import Vector

SRC = "/home/user/DevWeb/3d/assets/spring_dl/spring/spring/spring.blend"
COLLECTION = "CH-spring"
RIG_NAME = "RIG-Spring"
REST_ACTION = "RIG-SpringAction"
FORBIDDEN_PATTERNS = ("fabrics", "grunge", "rocky_ridge", "hdri")
_NEVER_RENDER_PREFIXES = ("spring.geo.hair_proxy", "spring.rig")


def _walk(col, path=()):
    yield col, path + (col.name,)
    for ch in col.children:
        yield from _walk(ch, path + (col.name,))


def _never_render(col):
    return col.name.startswith(_NEVER_RENDER_PREFIXES)


def _unresolved_drivers(objs):
    """Cibles de driver dont l'ID est absent ou dont le data_path ne se résout pas."""
    bad = []
    seen = set()
    ids = set()
    for o in objs:
        ids.add(o)
        if o.data is not None:
            ids.add(o.data)
            sk = getattr(o.data, "shape_keys", None)
            if sk:
                ids.add(sk)
        for m in getattr(o, "material_slots", []):
            if m.material:
                ids.add(m.material)
                if m.material.node_tree:
                    ids.add(m.material.node_tree)
    for idb in ids:
        ad = getattr(idb, "animation_data", None)
        if not ad:
            continue
        for fc in ad.drivers:
            for var in fc.driver.variables:
                for tg in var.targets:
                    if var.type == 'CONTEXT_PROP' or var.type in {'TRANSFORMS', 'ROTATION_DIFF', 'LOC_DIFF'} and tg.id is None and var.type != 'SINGLE_PROP':
                        ok = tg.id is not None
                    elif tg.id is None:
                        ok = False
                    elif var.type == 'SINGLE_PROP':
                        try:
                            tg.id.path_resolve(tg.data_path)
                            ok = True
                        except Exception:
                            ok = False
                    else:
                        ok = True
                    if not ok:
                        key = (idb.name, fc.data_path, fc.array_index, var.name)
                        if key not in seen:
                            seen.add(key)
                            bad.append("%s:%s[%d] var=%s id=%s path=%s" % (
                                idb.name, fc.data_path, fc.array_index, var.name,
                                tg.id.name if tg.id else None, tg.data_path))
    return bad


def _forbidden_assets(geo_objs):
    """Matériaux (des meshes visibles) dont un nœud image / environnement utilise fabrics/grunge/hdri."""
    out = []
    for o in geo_objs:
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.node_tree:
                continue
            stack = [m.node_tree]
            while stack:
                nt = stack.pop()
                for n in nt.nodes:
                    if n.type == 'GROUP' and n.node_tree:
                        stack.append(n.node_tree)
                    img = getattr(n, "image", None)
                    if img is not None:
                        p = (img.filepath or "").replace("\\", "/").lower()
                        if any(k in p for k in FORBIDDEN_PATTERNS):
                            out.append("%s | %s | %s" % (o.name, m.name, img.filepath))
    return sorted(set(out))


def _height(scene, rig, geo_objs):
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    zmin, zmax = 1e9, -1e9
    for o in geo_objs:
        if o.type != 'MESH':
            continue
        eo = o.evaluated_get(dg)
        mw = eo.matrix_world
        zs = [(mw @ Vector(c)).z for c in eo.bound_box]
        if max(zs) - min(zs) > 2.5:   # corneas : bbox aberrante au repos (+-5,9 m), ignorées
            continue
        zmin, zmax = min(zmin, min(zs)), max(zmax, max(zs))
    return zmax - zmin


def append_spring(scene):
    with bpy.data.libraries.load(SRC, link=False) as (src, dst):
        if COLLECTION not in src.collections:
            raise RuntimeError("collection %s absente de %s" % (COLLECTION, SRC))
        dst.collections = [COLLECTION]
    root = dst.collections[0]
    scene.collection.children.link(root)

    scene.render.fps = 24
    scene.render.fps_base = 1.0

    cols = list(_walk(root))
    all_objs = list(root.all_objects)
    rig = bpy.data.objects.get(RIG_NAME)
    if rig is None or rig not in all_objs:
        rig = next(o for o in all_objs if o.type == 'ARMATURE' and o.name == RIG_NAME)

    # action de repos retirée
    if rig.animation_data:
        rig.animation_data.action = None
    act = bpy.data.actions.get(REST_ACTION)
    if act is not None and act.users == 0:
        bpy.data.actions.remove(act)

    # hide_render garanti
    for col, _ in cols:
        if _never_render(col):
            col.hide_render = True
            for o in col.objects:
                o.hide_render = True
    geo_root = next(c for c, _ in cols if c.name == "spring.geometry")
    geo_objs, hair_objs = [], []
    never = {x.name for c, _ in cols if _never_render(c) for x in c.all_objects}
    hair_col = next((c for c, _ in cols if c.name == "spring.geo.hair_particles"), None)
    for o in geo_root.all_objects:
        if o.type == 'MESH' and o.name not in never:
            geo_objs.append(o)
    hair_objs = [o for o in (hair_col.objects if hair_col else []) if o.particle_systems]
    # rig.* ne doit jamais être rendu, même via un objet partagé
    for c, _ in cols:
        if _never_render(c):
            for o in c.all_objects:
                o.hide_render = True

    ns = SimpleNamespace(rig=rig, geo_objs=geo_objs, hair_objs=hair_objs, height=0.0,
                         unresolved_drivers=[], forbidden_assets=[], root=root, _psys_state={})
    for o in hair_objs + geo_objs:
        for ps in o.particle_systems:
            ns._psys_state[(o.name, ps.name)] = (ps.settings.display_percentage,
                                                 ps.settings.child_percent if hasattr(ps.settings, "child_percent") else None,
                                                 ps.settings.rendered_child_count)
    # tous les objets pertinents pour les drivers
    ns.unresolved_drivers = _unresolved_drivers(all_objs)
    ns.forbidden_assets = _forbidden_assets(geo_objs)
    ns.height = _height(scene, rig, geo_objs)
    try:
        tune_look()
    except Exception as e:                                   # le look perso ne doit jamais casser un build
        print("[import_spring] tune_look ignore :", e)
    return ns


def tune_look():
    """it.9 (look perso) : iris moins sature, joues/oreille variees, micro-bump de peau.  Sans effet sur les formes ;
    idempotent (noeuds nommes 'IT9_*')."""
    # --- iris : saturation -30 %, valeur -8 % (vert acide -> vert naturel)
    mi = bpy.data.materials.get('MAT_spring.eyes_iris')
    if mi and mi.use_nodes:
        grp = next((n.node_tree for n in mi.node_tree.nodes if n.type == 'GROUP' and n.node_tree), None)
        if grp and 'IT9_iris_hsv' not in grp.nodes:
            tex = next((n for n in grp.nodes if n.type == 'TEX_IMAGE'), None)
            mix1 = grp.nodes.get('Mix.001')
            if tex and mix1:
                hsv = grp.nodes.new('ShaderNodeHueSaturation')
                hsv.name = hsv.label = 'IT9_iris_hsv'
                hsv.inputs['Saturation'].default_value = 0.68
                hsv.inputs['Value'].default_value = 0.92
                grp.links.new(tex.outputs['Color'], hsv.inputs['Color'])
                for l in list(grp.links):
                    if l.from_node == tex and l.to_node == mix1:
                        grp.links.new(hsv.outputs['Color'], l.to_socket)
    # --- peau : variation de rougeur (joues), oreille alignee sur la joue, pores
    mh = bpy.data.materials.get('MAT_spring.head')
    if not (mh and mh.use_nodes) or 'IT9_skin_mul' in mh.node_tree.nodes:
        return
    nt = mh.node_tree
    pr = nt.nodes.get('Principled BSDF')
    if pr is None:
        return
    lk = next((l for l in nt.links if l.to_socket == pr.inputs['Base Color']), None)
    if lk is None:
        return
    N = nt.nodes
    tc = N.new('ShaderNodeTexCoord'); tc.name = 'IT9_tc'
    nz = N.new('ShaderNodeTexNoise'); nz.name = 'IT9_nz'
    nz.inputs['Scale'].default_value = 7.0; nz.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Generated'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); ramp.name = 'IT9_ramp'
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (0.96, 0.90, 0.90, 1.0)
    ramp.color_ramp.elements[1].position = 0.65; ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    mul = N.new('ShaderNodeMix'); mul.name = 'IT9_skin_mul'
    mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 0.7
    src = lk.from_socket
    nt.links.new(src, mul.inputs[6])
    nt.links.new(ramp.outputs['Color'], mul.inputs[7])
    # oreille : |x_generated - 0.5| grand -> moins sature, un peu plus clair
    sep = N.new('ShaderNodeSeparateXYZ'); sep.name = 'IT9_sep'
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    ab = N.new('ShaderNodeMath'); ab.operation = 'SUBTRACT'; ab.inputs[1].default_value = 0.5; ab.name = 'IT9_ab'
    nt.links.new(sep.outputs['X'], ab.inputs[0])
    ab2 = N.new('ShaderNodeMath'); ab2.operation = 'ABSOLUTE'; ab2.name = 'IT9_abs'
    nt.links.new(ab.outputs['Value'], ab2.inputs[0])
    mp = N.new('ShaderNodeMapRange'); mp.name = 'IT9_earmask'
    mp.inputs['From Min'].default_value = 0.31; mp.inputs['From Max'].default_value = 0.37
    nt.links.new(ab2.outputs['Value'], mp.inputs['Value'])
    ear = N.new('ShaderNodeHueSaturation'); ear.name = 'IT9_ear'
    ear.inputs['Saturation'].default_value = 1.2; ear.inputs['Value'].default_value = 0.98   # it.11 : oreille +15 % rouge
    nt.links.new(mul.outputs[2], ear.inputs['Color'])
    em = N.new('ShaderNodeMix'); em.name = 'IT9_earmix'; em.data_type = 'RGBA'
    nt.links.new(mp.outputs['Result'], em.inputs[0])
    nt.links.new(mul.outputs[2], em.inputs[6])
    nt.links.new(ear.outputs['Color'], em.inputs[7])
    nt.links.new(em.outputs[2], pr.inputs['Base Color'])
    # pores : bump fin chaine apres le bump existant
    nl = next((l for l in nt.links if l.to_socket == pr.inputs['Normal']), None)
    pn = N.new('ShaderNodeTexNoise'); pn.name = 'IT9_pores'
    pn.inputs['Scale'].default_value = 600.0; pn.inputs['Detail'].default_value = 2.0; pn.inputs['Roughness'].default_value = 0.6
    nt.links.new(tc.outputs['Generated'], pn.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.name = 'IT9_porebump'
    bp.inputs['Strength'].default_value = 0.25; bp.inputs['Distance'].default_value = 0.0015
    nt.links.new(pn.outputs['Fac'], bp.inputs['Height'])
    if nl is not None:
        nt.links.new(nl.from_socket, bp.inputs['Normal'])
    nt.links.new(bp.outputs['Normal'], pr.inputs['Normal'])


def set_particle_lod(ns, level):
    """'full' : états d'origine ; 'half' : 50 % des enfants/parents rendus ; 'off' : particules coupées au rendu."""
    if level not in ("full", "half", "off"):
        raise ValueError(level)
    for o in list(ns.hair_objs) + list(ns.geo_objs):
        for ps in o.particle_systems:
            st = ns._psys_state.get((o.name, ps.name))
            if st is None:
                continue
            _, _, rcc = st
            s = ps.settings
            if level == "full":
                s.rendered_child_count = rcc
            elif level == "half":
                s.rendered_child_count = max(1, int(rcc * 0.5))
            for m in o.modifiers:
                if m.type == 'PARTICLE_SYSTEM' and m.particle_system == ps:
                    # it.11 : la veste retiree (S3b..S5, set_jacket_state 'off') ne doit PAS ressortir via ses particules (fuzz) : elle restait portee !
                    hidden_coat = o.name in ("GEO-spring_jacket", "GEO_spring_jacket_stitches") and o.hide_render
                    m.show_render = (level != "off") and not hidden_coat
