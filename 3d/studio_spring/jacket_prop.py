"""jacket_prop : veste-prop figee (mesh evalue de GEO-spring_jacket + stitches), patere murale, bascule worn/off.

API
  make_prop(ns_mila, frame=None, squash=0.94, name="PROP_jacket") -> obj
  build_coat_rack(scene, loc=(wall_x, 0.7, 1.55), wall_x=cafe_layout.X0) -> ns (hook_world, hook_axis_world, ...)
  hang(prop, rack)              : place la prop (boucle de suspension autour du crochet), dos au mur
  set_jacket_state(ns_mila, prop, state)   : 'worn' | 'off'  (echarpe INCHANGEE)
  jacket_off_frame_required(f_switch, cut_frames) -> bool   : True si le basculement tombe sur une coupe
  hang_report(prop, rack) -> dict (distances mm prop/mur, prop/crochet)
La prop n'embarque AUCUNE particule (pas de fuzz) : matiere copiee `MAT_spring.jacket` (+ stitches).
"""
import math
import bmesh
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

JACKET_OBJ = "GEO-spring_jacket"
STITCH_OBJ = "GEO_spring_jacket_stitches"
LOOP_R = 0.020          # rayon median de la boucle de suspension (m)
LOOP_T = 0.0045         # rayon du fil de la boucle
ROD_R = 0.007           # rayon de la tige du crochet
ARM_LEN = 0.14          # saillie du crochet depuis le mur
PANEL_Z, PANEL_DEPTH = 1.05, 0.065     # lambris du mur gauche (cafe_decor) : jusqu'a z=1,045, saillie 6,5 cm
DRAPE_TWIST, DRAPE_NARROW, DRAPE_SHIFT, DRAPE_SAG = 7.0, 0.07, 0.03, 0.05   # drape : torsion (deg) / resserrement / decalage lateral (m) / affaissement
WALL_GAP = 0.01         # ecart mini vise prop <-> mur
# it.11 (3B) : la veste (portee en S1/S2/S3a ET accrochee en S3b) est un MANTEAU MOUTARDE, distinct du pull rouge de dessous.
COAT_HEX, COAT_FAC = "#B8841E", 0.92
PULL_HEX = "#C4412F"                   # le pull de dessous (visible quand le manteau est retire, S3b..S5) reste ROUGE
FOLD_N, FOLD_AMP = 7.0, 0.020          # plis verticaux de la prop : nombre d'ondes sur le tour / amplitude (m) au bas


def _srgb_lin(h):
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out) + (1.0,)


def restyle_coat(prefixes=("MAT_spring.jacket", "MAT_prop.jacket"), hexcol=COAT_HEX, fac=COAT_FAC):
    """Recolore les materiaux de la veste (porte + prop) : le noeud `_tint_*` (cafe_materials) vise la couleur du manteau moutarde.
    Idempotent. Les coutures (stitches) ne sont pas touchees."""
    col = _srgb_lin(hexcol)
    pull = _srgb_lin(PULL_HEX)
    n = 0
    for m in bpy.data.materials:
        is_pull = m.name.startswith("MAT_spring.pullover")
        if not (m.name.startswith(prefixes) or is_pull) or not m.use_nodes:
            continue
        stack, seen = [m.node_tree], set()
        while stack:
            nt = stack.pop()
            if nt is None or nt.name in seen:
                continue
            seen.add(nt.name)
            for nd in nt.nodes:
                if nd.type == 'GROUP' and nd.node_tree:
                    stack.append(nd.node_tree)
                if nd.type == 'MIX' and nd.name.startswith("_tint"):
                    nd.inputs[0].default_value = 0.88 if is_pull else fac
                    nd.inputs[7].default_value = pull if is_pull else col
                    n += 1
    return n


def _eval_mesh(obj, dg):
    eo = obj.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(eo, preserve_all_data_layers=False, depsgraph=dg)
    me.transform(obj.matrix_world)
    return me


def _copy_mat(name_src, name_dst):
    src = bpy.data.materials.get(name_src)
    if src is None:
        return None
    m = bpy.data.materials.get(name_dst)
    if m is None:
        m = src.copy()
        m.name = name_dst
    return m


def _mat(name, color, rough=0.5, metal=0.0):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*color, 1.0)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    return m


def make_prop(ns_mila, frame=None, squash=0.94, name="PROP_jacket", drape=True):
    """Mesh evalue fige (veste + coutures) fusionne ; origine = point de suspension (dos du col), boucle de tissu ajoutee.
    Repere local : +Y = dos de la veste, avant = -Y, +Z haut. `frame` : frame source (defaut = frame courante)."""
    sc = bpy.context.scene
    if frame is not None:
        sc.frame_set(int(frame))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    jo, so = bpy.data.objects[JACKET_OBJ], bpy.data.objects.get(STITCH_OBJ)
    me_j = _eval_mesh(jo, dg)
    me_s = _eval_mesh(so, dg) if so is not None else None

    # materiaux : 0..2 = slots veste (copies), 3 = coutures
    restyle_coat()
    mats = []
    for i, s in enumerate(jo.material_slots):
        mats.append(_copy_mat(s.material.name, "MAT_prop." + s.material.name.split(".", 1)[-1]) if s.material else None)
    while len(mats) < 3:
        mats.append(mats[0])
    st_src = so.material_slots[0].material.name if so is not None and so.material_slots and so.material_slots[0].material else None
    mats.append(_copy_mat(st_src, "MAT_prop.stitches") if st_src else mats[0])
    restyle_coat()
    if me_s is not None:
        for p in me_s.polygons:
            p.material_index = 3

    bm = bmesh.new()
    bm.from_mesh(me_j)
    if me_s is not None:
        bm.from_mesh(me_s)
    # nettoyage : sommets doubles (couture/veste ne fusionnent pas : seuil minuscule)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)

    zs = sorted(v.co.z for v in bm.verts)
    ztop = zs[int(len(zs) * 0.995)]
    ys = [v.co.y for v in bm.verts if abs(v.co.x) < 0.12 and v.co.z > ztop - 0.12]
    ymid = sorted(ys)[len(ys) // 2] if ys else 0.0
    # jacket local frame : Spring regarde -Y, donc dos = +Y. Col arriere = sommets hauts, |x|<0.1, y > ymid
    cand = [v.co.copy() for v in bm.verts if abs(v.co.x) < 0.10 and v.co.y > ymid and v.co.z > ztop - 0.03]
    if not cand:
        cand = [v.co.copy() for v in bm.verts if v.co.z > ztop - 0.03]
    piv = sum(cand, Vector()) / len(cand)

    # squash Z autour du pivot (veste pendante un peu tassee), et recentrage : pivot -> origine
    tw = math.radians(DRAPE_TWIST)
    for v in bm.verts:
        x, y, z = v.co.x - piv.x, v.co.y - piv.y, (v.co.z - piv.z) * squash
        if drape:     # tombe du tissu : plus on descend, plus la veste se tord, se resserre, s'affaisse et glisse de cote
            t = max(0.0, min(1.0, -z / 0.62))
            a = tw * t * t
            x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
            x = x * (1.0 - DRAPE_NARROW * t) + DRAPE_SHIFT * t * t
            z = z * (1.0 - DRAPE_SAG * t)
            if FOLD_AMP > 0.0:     # plis verticaux de tissu lourd : ondes sur le tour (angle autour du pivot), croissantes vers l'ourlet, + evasement
                th = math.atan2(x, y + 0.12)
                f = math.sin(FOLD_N * th + 1.7 * t) + 0.45 * math.sin(2.3 * FOLD_N * th + 3.1)
                k = FOLD_AMP * (0.15 + t) * f
                r0 = math.hypot(x, y + 0.12)
                if r0 > 1e-6:
                    sc_ = 1.0 + k / r0 + 0.10 * t * t
                    x, y = x * sc_, (y + 0.12) * sc_ - 0.12
        v.co = Vector((x, y, z))
    # boucle de suspension : tore dans le plan XZ (axe = Y), bas de la boucle plonge de 5 mm dans le col
    cy, cz = 0.0, LOOP_R - 0.005
    loop_me = _torus_mesh(LOOP_R, LOOP_T, Vector((0.0, cy, cz)))
    for p in loop_me.polygons:
        p.material_index = 3
    bm.from_mesh(loop_me)
    bpy.data.meshes.remove(loop_me)

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    bpy.data.meshes.remove(me_j)
    if me_s is not None:
        bpy.data.meshes.remove(me_s)
    for m in mats:
        me.materials.append(m)
    me.shade_smooth() if hasattr(me, "shade_smooth") else None
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob["loop_center_local"] = (0.0, cy, cz)
    ob["loop_r"] = LOOP_R
    ob["squash"] = squash
    ob.hide_render = True          # etat 'worn' par defaut
    ob.hide_viewport = True
    return ob


def _torus_mesh(R, r, center, segs=24, ring=8):
    me = bpy.data.meshes.new("loop_tmp")
    vs, fs = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        # tore dans le plan XZ : axe Y
        ca, sa = math.cos(a), math.sin(a)
        for j in range(ring):
            b = 2 * math.pi * j / ring
            rr = R + r * math.cos(b)
            vs.append((center.x + rr * ca, center.y + r * math.sin(b), center.z + rr * sa))
    for i in range(segs):
        for j in range(ring):
            a0, a1 = i, (i + 1) % segs
            b0, b1 = j, (j + 1) % ring
            fs.append((a0 * ring + b0, a1 * ring + b0, a1 * ring + b1, a0 * ring + b1))
    me.from_pydata(vs, [], fs)
    me.update()
    return me


# ---------------------------------------------------------------- patere
def build_coat_rack(scene, loc=None, wall_x=None, normal=(1.0, 0.0, 0.0)):
    """Patere murale : planche de chene (72 cm) + 5 crochets laiton (tige horizontale + bout releve).
    loc = (x ignore/clamp au mur, y, z) du crochet central ; `normal` = normale du mur vers la salle (defaut +X : mur gauche).
    ns : objs, hook_world (haut de la tige, point d'appui de la boucle), hook_axis_world (sortie du mur), wall_x, root."""
    from studio_spring import cafe_layout
    if wall_x is None:
        wall_x = cafe_layout.X0
    loc = Vector(loc) if loc is not None else Vector((wall_x, 0.7, 1.55))
    loc.z = min(max(loc.z, 1.55), 1.65)            # crochets a 1,55-1,65 m
    n = Vector(normal).normalized()
    t = Vector((-n.y, n.x, 0.0))       # tangent horizontal (le long du mur)
    base = Vector((wall_x, loc.y, loc.z))
    wood = _mat("MAT_rack_wood", (0.20, 0.11, 0.055), 0.55)
    brass = _mat("MAT_rack_brass", (0.62, 0.45, 0.18), 0.3, 1.0)
    objs = []

    def box(nm, ctr, sx, sy, sz, mat):
        me = bpy.data.meshes.new(nm)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(nm, me)
        ob.location = ctr
        ob.rotation_euler = (0, 0, math.atan2(n.y, n.x))     # axe local X = normale du mur
        ob.data.materials.append(mat)
        scene.collection.objects.link(ob)
        objs.append(ob)
        return ob

    # planche : epaisseur 0.02 (X local = normale), largeur 0.42 (le long du mur), hauteur 0.08
    box("RACK_plank", base + n * 0.011 + Vector((0, 0, 0.0)) , 0.022, 0.72, 0.08, wood)      # 72 cm (crochets sur 70 cm)
    hooks = []
    for k, off in enumerate((-0.28, -0.14, 0.0, 0.14, 0.28)):
        p0 = base + t * off
        arm = ARM_LEN
        cyl = _cyl(scene, "RACK_hook_arm_%d" % k, p0 + n * (0.022 + (arm - 0.022) / 2), (arm - 0.022), ROD_R, n, brass)
        tip = _cyl(scene, "RACK_hook_tip_%d" % k, p0 + n * (arm) + Vector((0, 0, 0.012)), 0.034, ROD_R * 1.15, Vector((0, 0, 1)), brass)
        knob = _sphere(scene, "RACK_hook_knob_%d" % k, p0 + n * arm + Vector((0, 0, 0.03)), ROD_R * 1.7, brass)
        objs += [cyl, tip, knob]
        hooks.append(p0)
    # point d'appui = haut de la tige du crochet central, a mi-saillie (la boucle repose la, loin du bout releve)
    hook_world = base + n * (0.07) + Vector((0, 0, ROD_R))
    import types
    ns = types.SimpleNamespace(objs=objs, hook_world=hook_world, hook_axis_world=n, wall_x=wall_x, base=base,
                               normal=n, tangent=t, hooks=hooks, panel_z=PANEL_Z, panel_depth=PANEL_DEPTH,
                               slide_max=ARM_LEN - 0.04)
    return ns


def _cyl(scene, nm, ctr, length, r, axis, mat, segs=12):
    me = bpy.data.meshes.new(nm)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=length)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nm, me)
    ob.location = ctr
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized())
    ob.data.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    scene.collection.objects.link(ob)
    return ob


def _sphere(scene, nm, ctr, r, mat):
    me = bpy.data.meshes.new(nm)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=r)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nm, me)
    ob.location = ctr
    ob.data.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- accrochage
def hang(prop, rack, gap=WALL_GAP, max_tilt_deg=12.0):
    """Place la prop : dos au mur (local +Y -> -normale), boucle autour de la tige centrale, hem eventuellement ecarte
    (inclinaison <= max_tilt_deg autour de la boucle) et boucle glissee vers le bout, pour garder `gap` m avec mur/lambris."""
    n = rack.normal
    yaw = math.atan2(-n.y, -n.x) - math.pi / 2          # local +Y -> -n
    prop.rotation_mode = 'XYZ'
    prop.hide_viewport = False
    lc = Vector(prop["loop_center_local"])
    inner = prop["loop_r"] - LOOP_T
    center0 = rack.hook_world + Vector((0, 0, -inner))     # le haut interieur de la boucle repose sur le haut de la tige
    best = None
    for slide in (0.0, 0.015, 0.03):
        slide = min(slide, rack.slide_max - 0.07)
        for tilt in [i * 1.0 for i in range(0, int(max_tilt_deg) + 1)]:
            prop.rotation_euler = (-math.radians(tilt), 0.0, yaw)
            bpy.context.view_layer.update()
            R = prop.rotation_euler.to_matrix().to_4x4()
            prop.location = center0 + n * slide - R @ lc
            bpy.context.view_layer.update()
            d = _wall_clear(prop, rack)
            if best is None or d > best[0]:
                best = (d, slide, tilt)
            if d >= gap:
                prop["hang_tilt_deg"], prop["hang_slide_m"] = tilt, slide
                return prop
    d, slide, tilt = best
    prop.rotation_euler = (-math.radians(tilt), 0.0, yaw)
    bpy.context.view_layer.update()
    R = prop.rotation_euler.to_matrix().to_4x4()
    prop.location = center0 + n * slide - R @ lc
    bpy.context.view_layer.update()
    prop["hang_tilt_deg"], prop["hang_slide_m"] = tilt, slide
    return prop


def _world_verts(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = ob.evaluated_get(dg)
    me = eo.to_mesh()
    mw = eo.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    eo.to_mesh_clear()
    return vs, polys


def _wall_clear(prop, rack):
    vs, _ = _world_verts(prop)
    n = rack.normal
    return min((v - rack.base).dot(n) - (rack.panel_depth if v.z < rack.panel_z else 0.0) for v in vs)


def hang_report(prop, rack):
    """Mesures : ecart prop/mur (mm), ecart mini prop/crochets hors boucle (mm), nb de sommets prop sous le mur."""
    n = rack.normal
    vs, _ = _world_verts(prop)
    wall_mm = _wall_clear(prop, rack) * 1000
    bvs, bps = [], []
    for ob in rack.objs:
        v, p = _world_verts(ob)
        off = len(bvs)
        bvs += v
        bps += [tuple(i + off for i in q) for q in p]
    tri = []
    for q in bps:
        for k in range(1, len(q) - 1):
            tri.append((q[0], q[k], q[k + 1]))
    bvh = BVHTree.FromPolygons(bvs, tri)
    dmin, below = 1e9, 0
    for v in vs:
        loc, nor, idx, dist = bvh.find_nearest(v)
        if dist is not None and dist < dmin:
            dmin = dist
    return dict(prop_wall_mm=round(wall_mm, 1), prop_rack_min_mm=round(dmin * 1000, 1), prop_verts=len(vs))


# ---------------------------------------------------------------- etat
def _jacket_particle_mods(ns):
    out = []
    for o in ns.geo_objs:
        if o.name in (JACKET_OBJ, STITCH_OBJ):
            for m in o.modifiers:
                if m.type == 'PARTICLE_SYSTEM':
                    out.append(m)
    return out


def set_jacket_state(ns_mila, prop, state):
    """'worn' : veste + coutures + leurs particules visibles au rendu, prop cachee.
    'off'  : veste + coutures + particules de veste masquees au rendu, prop visible. L'ecarpe (GEO_spring_scarf) n'est JAMAIS touchee."""
    if state not in ("worn", "off"):
        raise ValueError(state)
    off = state == "off"
    restyle_coat()                       # it.11 : manteau moutarde dans TOUS les plans (porte ou accroche)
    for o in ns_mila.geo_objs:
        if o.name in (JACKET_OBJ, STITCH_OBJ):
            # it.11 (cause racine du « deux Mila rouges ») : un DRIVER (propriete RENDER_JACKET de `master`) pilote hide_render et l'ecrasait
            # a chaque evaluation => la veste restait portee dans tous les plans. On le retire, puis on fixe l'etat.
            if o.animation_data:
                try:
                    o.driver_remove("hide_render")
                except (TypeError, RuntimeError, KeyError):
                    pass
            o.hide_render = off
            o.hide_viewport = off
            for m in o.modifiers:
                if m.type == 'PARTICLE_SYSTEM':
                    m.show_render = not off
                    m.show_viewport = not off
    for o in ns_mila.geo_objs:       # it.11 : le pull porte un modificateur Mask (cache le torse sous la veste) -> le lever quand la veste est retiree
        if o.name == "GEO-spring_pullover":
            for m in o.modifiers:
                if m.type == 'MASK':
                    if o.animation_data:      # drivers de Spring (RENDER_JACKET) : les retirer, sinon ils ecrasent l'etat
                        for pr_ in ("show_render", "show_viewport"):
                            try:
                                o.driver_remove('modifiers["%s"].%s' % (m.name, pr_))
                            except (TypeError, RuntimeError, KeyError):
                                pass
                    # it.11 (4A) : veste PORTEE = masque actif (le pull ne depasse plus sous le manteau : « jupon blanc » S1) ; sans veste = pull complet
                    m.show_render = not off
                    m.show_viewport = not off
    if prop is not None:
        prop.hide_render = not off
        prop.hide_viewport = not off
    return state


def pullover_full(ns_mila):
    """Pull complet (Mask retire + driver Spring retire) : meme etat pendant la chorégraphie (mesures) et au rendu."""
    for o in ns_mila.geo_objs:
        if o.name == "GEO-spring_pullover":
            for m in o.modifiers:
                if m.type == 'MASK':
                    if o.animation_data:
                        for pr_ in ("show_render", "show_viewport"):
                            try:
                                o.driver_remove('modifiers["%s"].%s' % (m.name, pr_))
                            except (TypeError, RuntimeError, KeyError):
                                pass
                    m.show_render = False
                    m.show_viewport = False
    bpy.context.view_layer.update()


def jacket_off_frame_required(f_switch, cut_frames):
    """True si le basculement worn->off a lieu exactement sur une coupe (jamais visible a l'ecran).
    `cut_frames` : iterable des frames de coupe (premiere image du plan suivant). Faux = basculement visible : interdit."""
    return int(f_switch) in {int(c) for c in cut_frames}
