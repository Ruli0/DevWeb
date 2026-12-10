"""Import du rig Phil (Sprite Fright, Blender Studio, CC-BY 4.0) par append de la collection CH-phil.

Rig CloudRig (1383 os). Ne touche jamais Spring. Phil peut etre deplace/tourne (contrairement a Spring) :
`place(ns, loc, yaw_deg)` agit sur l'objet RIG-Phil (les meshes lui sont parentes). Echelle 1,0 imposee.
"""
import math
from types import SimpleNamespace
import bpy
from mathutils import Vector

SRC = "/home/user/DevWeb/3d/assets/phil_dl/phil.blend"
COLLECTION = "CH-phil"
RIG_NAME = "RIG-Phil"
SETTINGS_BONE = "Properties_Character_Phil"
FORBIDDEN_PATTERNS = ("fabrics", "grunge", "rocky_ridge", "hdri")
_NEVER_RENDER_COLS = ("phil.rig.widgets", "phil.rig.helpers", "phil.hair.mesh")
_NEVER_RENDER_OBJS = ("GEO-phil_hair.groom_base", "GEO-phil_hair_distressed.scalp")
_NEVER_RENDER_SUBSTR = ("scalp-base", "scalp-thin", "scalp-loose")   # proxys de guides
_HAIR_SYSTEMS = ("base", "thin", "loose")
_CREDIT = "Phil - Sprite Fright, Blender Studio | studio.blender.org | CC-BY 4.0, modifie"


def credit_line():
    return _CREDIT


def _walk(col):
    yield col
    for ch in col.children:
        yield from _walk(ch)


def _col_hidden(o):
    """Vrai si une collection contenant l'objet est cachee au rendu."""
    return any(c.hide_render for c in o.users_collection)


def _rendered(o):
    return (not o.hide_render) and not _col_hidden(o)


def _unresolved_drivers(objs):
    bad, seen, ids = [], set(), set()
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
                    if var.type == 'SINGLE_PROP':
                        ok = tg.id is not None
                        if ok:
                            try:
                                tg.id.path_resolve(tg.data_path)
                            except Exception:
                                ok = False
                    elif var.type == 'CONTEXT_PROP':
                        ok = True
                    else:
                        ok = tg.id is not None
                    if not ok:
                        key = (idb.name, fc.data_path, fc.array_index, var.name)
                        if key not in seen:
                            seen.add(key)
                            bad.append("%s:%s[%d] var=%s id=%s path=%s" % (
                                idb.name, fc.data_path, fc.array_index, var.name,
                                tg.id.name if tg.id else None, tg.data_path))
    return bad


def _material_nodes(m):
    stack = [m.node_tree] if m and m.node_tree else []
    seen = set()
    while stack:
        nt = stack.pop()
        if nt in seen:
            continue
        seen.add(nt)
        for n in nt.nodes:
            if n.type == 'GROUP' and n.node_tree:
                stack.append(n.node_tree)
            yield n


def used_materials(ns):
    """{'materials': [noms], 'images': [(nom, packed, filepath)]} des objets rendus de Phil."""
    mats, imgs = set(), {}
    for o in list(ns.geo_objs) + list(ns.hair_objs):
        for slot in o.material_slots:
            m = slot.material
            if not m:
                continue
            mats.add(m.name)
            for n in _material_nodes(m):
                img = getattr(n, "image", None)
                if img is not None:
                    imgs[img.name] = (img.name, img.packed_file is not None, img.filepath)
    return {"materials": sorted(mats), "images": sorted(imgs.values())}


def _forbidden_assets(objs):
    out = []
    for o in objs:
        for slot in o.material_slots:
            m = slot.material
            for n in _material_nodes(m) if m else ():
                img = getattr(n, "image", None)
                if img is None:
                    continue
                p = ((img.filepath or "") + "|" + img.name).replace("\\", "/").lower()
                if any(k in p for k in FORBIDDEN_PATTERNS):
                    out.append("%s | %s | %s" % (o.name, m.name, img.filepath))
    return sorted(set(out))


def _height(geo_objs):
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    zmin, zmax = 1e9, -1e9
    for o in geo_objs:
        if o.type != 'MESH':
            continue
        eo = o.evaluated_get(dg)
        mw = eo.matrix_world
        zs = [(mw @ Vector(c)).z for c in eo.bound_box]
        if max(zs) - min(zs) > 2.5:   # bbox aberrante (yeux au repos) ignoree
            continue
        zmin, zmax = min(zmin, min(zs)), max(zmax, max(zs))
    return zmax - zmin


def _hair_shape_objs(all_objs):
    """Maillage de cheveux (cache au rendu) : donne le sommet de la coiffure, les particules n'ayant pas de bbox."""
    return [o for o in all_objs if o.name == "GEO-phil_hair.mesh"]


def measure_height(ns):
    """Hauteur monde de Phil (corps + coiffure), apres place()."""
    return _height(list(ns.geo_objs) + _hair_shape_objs(ns.root.all_objects))


def append_phil(scene):
    existing = set(bpy.data.objects.keys())
    with bpy.data.libraries.load(SRC, link=False) as (src, dst):
        if COLLECTION not in src.collections:
            raise RuntimeError("collection %s absente de %s" % (COLLECTION, SRC))
        dst.collections = [COLLECTION]
    root = dst.collections[0]
    scene.collection.children.link(root)

    cols = list(_walk(root))
    all_objs = list(root.all_objects)
    rig = next(o for o in all_objs if o.type == 'ARMATURE' and o.name.startswith(RIG_NAME))

    # pas d'action sur le rig (aucune n'est posee au chargement) ; NLA vide
    if rig.animation_data:
        rig.animation_data.action = None
        for t in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(t)
    rig.scale = (1.0, 1.0, 1.0)

    # masquage garanti (widgets, helpers, cheveux mesh, proxys de guides, variante distressed)
    for c in cols:
        if c.name in _NEVER_RENDER_COLS:
            c.hide_render = True
            for o in c.objects:
                o.hide_render = True
    for o in all_objs:
        if o.name in _NEVER_RENDER_OBJS or any(s in o.name for s in _NEVER_RENDER_SUBSTR) \
                or o.type == 'LATTICE' or o.name.startswith("WGT-"):
            if not (o.animation_data and any(f.data_path == "hide_render" for f in o.animation_data.drivers)):
                o.hide_render = True
    # le defaut du fichier (Hairstyle 1 = Default) laisse visible seulement GEO-phil_hair.scalp (driver) ;
    # la variante distressed reste cachee par driver ET par collection si besoin
    bpy.context.view_layer.update()

    hair_objs = [o for o in all_objs if o.type == 'MESH' and o.particle_systems
                 and o.name == "GEO-phil_hair.scalp"]
    geo_objs = [o for o in all_objs if o.type == 'MESH' and _rendered(o)
                and not o.particle_systems and o.name not in _NEVER_RENDER_OBJS
                and not any(s in o.name for s in _NEVER_RENDER_SUBSTR)
                and not o.name.startswith(("WGT-", "GEO-phil_hair"))]

    ns = SimpleNamespace(rig=rig, geo_objs=geo_objs, hair_objs=hair_objs, height=0.0,
                         unresolved_drivers=[], forbidden_assets=[], root=root,
                         _psys_state={}, _visible=True)
    for o in hair_objs:
        for ps in o.particle_systems:
            ns._psys_state[(o.name, ps.name)] = ps.settings.rendered_child_count
    ns.unresolved_drivers = _unresolved_drivers(all_objs)
    ns.forbidden_assets = _forbidden_assets(geo_objs + hair_objs)
    ns.height = _height(geo_objs + _hair_shape_objs(all_objs))
    ns.new_objects = sorted(set(bpy.data.objects.keys()) - existing)
    return ns


def place(ns, loc, yaw_deg):
    """Phil au sol : RIG-Phil a `loc` (x, y, z), rotation Z `yaw_deg` (degres). Echelle 1,0."""
    rig = ns.rig
    rig.location = Vector(loc)
    rig.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    rig.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


def set_hair_lod(ns, level):
    """'full' : etats d'origine ; 'half' : 50 % des enfants rendus (base, thin) ; 'off' : particules coupees au rendu."""
    if level not in ("full", "half", "off"):
        raise ValueError(level)
    for o in ns.hair_objs:
        for ps in o.particle_systems:
            if ps.name not in _HAIR_SYSTEMS:
                continue
            s = ps.settings
            rcc = ns._psys_state.get((o.name, ps.name))
            if rcc is None:
                continue
            if level == "full":
                s.rendered_child_count = rcc
            elif level == "half" and s.child_type != 'NONE':
                s.rendered_child_count = max(1, int(rcc * 0.5))
            for m in o.modifiers:
                if m.type == 'PARTICLE_SYSTEM' and m.particle_system == ps:
                    m.show_render = (level != "off")


set_phil_particle_lod = set_hair_lod   # alias demande par la consigne


def set_visible(ns, visible):
    """Rend Phil entierement visible/invisible au rendu (collections + objets non pilotes par driver)."""
    visible = bool(visible)
    always_hidden = set(_NEVER_RENDER_COLS)
    for c in _walk(ns.root):
        if c.name in always_hidden:
            continue
        c.hide_render = not visible
    ns.root.hide_render = not visible
    ns._visible = visible
    bpy.context.view_layer.update()


def rendered_objects(ns):
    """Noms des objets de Phil effectivement rendus (hide_render objet + collections)."""
    return sorted(o.name for o in ns.root.all_objects if _rendered(o) and o.type in {'MESH', 'ARMATURE'}
                  and not (o.type == 'ARMATURE'))


def set_quality(ns, q):
    """Propriete `Quality` (0 Performance / 1 Animation / 2 Render) de l'os Properties_Character_Phil."""
    if q not in (0, 1, 2):
        raise ValueError(q)
    ns.rig.pose.bones[SETTINGS_BONE]["Quality"] = int(q)
    bpy.context.view_layer.update()


HAIR_BONE = "DEF-Head"


def attach_hair_to_head(ns, bone=HAIR_BONE):
    """Les cheveux (emetteur GEO-phil_hair.scalp) n'ont pas de modificateur Armature : le script du .blend source
    (rigged_particle_hair.py) est desactive, donc ils restent fixes quand la tete bouge/s'incline/change d'echelle
    (cheveux « flottants » vus en it.11). On parente l'emetteur a l'os DEF-Head (parent_type BONE) en gardant sa
    position de repos : appeler APRES le reglage de l'echelle du rig et sur la pose de repos. Idempotent."""
    rig = ns.rig
    pb = rig.pose.bones[bone]
    saved = {p.name: p.matrix_basis.copy() for p in rig.pose.bones}
    for p in rig.pose.bones:                      # pose de repos le temps de calculer l'inverse de parentage
        p.matrix_basis.identity()
    bpy.context.view_layer.update()
    n = 0
    for o in ns.hair_objs:
        if o.parent_type == 'BONE' and o.parent_bone == bone:
            continue
        # l'emetteur est cache en vue (driver hide_viewport) : matrix_world n'est pas evalue -> on le recompose
        mw = rig.matrix_world @ o.matrix_parent_inverse @ o.matrix_basis
        o.parent = rig
        o.parent_type = 'BONE'
        o.parent_bone = bone
        o.matrix_parent_inverse = (rig.matrix_world @ pb.matrix).inverted() @ mw
        n += 1
    for p in rig.pose.bones:
        p.matrix_basis = saved[p.name]
    bpy.context.view_layer.update()
    return n
