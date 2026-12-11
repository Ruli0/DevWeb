"""tasse_boxes (iter.12, agent B1) : version « BOITES » du film « La tasse » (guide video-vers-video ultra simplifie).

Ouvre le cache anime out/tasse/tasse_full_<hash>.blend (RIEN n'est reconstruit ni re-anime), masque tous les meshes detailles,
puis cree des boites plates :
  * personnages : 1 boite par segment (tete, torse, bassin, bras, avant-bras, main, cuisse, jambe, pied) = 15 boites par personnage ;
    boite = AABB (dans le repere de l'os de reference) des sommets habilles (peau + vetements, SANS cheveux) du segment au repos ;
    suit l'os par contrainte COPY_TRANSFORMS -> memes poses que l'animation existante, aucun decalage temporel possible ;
  * objets rigides (tasse, anse, pot, couvercle, eponge, torchon, tabouret, table, ...) : boite englobante ORIENTEE, COPY_TRANSFORMS sur l'objet ;
  * serpent : 8 boites (chaine suivant les 24 points de controle, cle par image lue sur les memes courbes) + tete ;
  * decor : sol/terrasse/balustrade/poteaux tels quels (deja des boites), collines = 4 blocs, palmiers = tronc + 1 bloc de feuillage, riviere = plan.
Couleurs = palette tasse_clay.CLAY (meme legende). Temps = tasse_times (aucun instant code en dur ici).

Usage (UN process Blender) :
  nice -n 10 .venv/bin/python studio_spring/tasse_boxes.py --build                 # cree out/tasse/tasse_boxes_<hash>.blend
  nice -n 10 .venv/bin/python studio_spring/tasse_boxes.py --render [--frames a:b] [--shot P3]   # PNG -> out/tasse/boxes/<Pn>/%04d.png (reprise)
  .venv/bin/python studio_spring/tasse_boxes.py --measure                           # ecarts d'instants (images) -> out/tasse/boxes_timing.json
"""
import argparse, json, math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from studio_spring import tasse_times as TT
from studio_spring import tasse_clay as CL

OUT = os.path.join(ROOT, "out", "tasse")
FULL = os.path.join(OUT, "tasse_full_%s.blend" % TT.times_hash())
BOXES = os.path.join(OUT, "tasse_boxes_%s.blend" % TT.times_hash())
REF_FRAME = 0

# ------------------------------------------------------------------ segments des personnages
# nom : (os de reference pour le repere, (os A, 'head'|'tail'), (os B, 'head'|'tail'), role de couleur)
def _seg_mila(s):
    H, T = "head", "tail"
    hips = ("thigh_def_L", H), ("thigh_def_R", H)
    d = {
        "head": ("head_def_3", ("neck_2_def", H), ("head_def_3", T), "mila_skin"),
        "torso": ("spine_2_def", ("spine_1_def", H), ("spine_3_def", T), "mila_jacket"),
        "pelvis": ("pelvis_def", ("MID", hips), ("spine_1_def", H), "mila_pants"),
    }
    for S in "LR":
        d["uarm_" + S] = ("arm_def_" + S, ("arm_def_%s" % S, H), ("forearm_def_%s" % S, H), "mila_jacket")
        d["farm_" + S] = ("forearm_def_" + S, ("forearm_def_%s" % S, H), ("hand_def_%s" % S, H), "mila_pullover")
        d["hand_" + S] = ("hand_def_" + S, ("hand_def_%s" % S, H), ("fing_mid_4_def_%s" % S, T), "mila_skin")
        d["thigh_" + S] = ("thigh_def_" + S, ("thigh_def_%s" % S, H), ("shin_def_%s" % S, H), "mila_pants")
        d["shin_" + S] = ("shin_def_" + S, ("shin_def_%s" % S, H), ("foot_def_%s" % S, H), "mila_pants")
        d["foot_" + S] = ("foot_def_" + S, ("foot_def_%s" % S, H), ("toe_2_def_%s" % S, T), "mila_boots")
    return d


def _seg_phil(s):
    H, T = "head", "tail"
    hips = ("DEF-Thigh1.L", H), ("DEF-Thigh1.R", H)
    d = {
        "head": ("DEF-Head", ("DEF-Head", H), ("DEF-Head", T), "phil_skin"),
        "torso": ("DEF-Spine", ("MID", hips), ("DEF-Chest", T), "phil_shirt"),
        "pelvis": ("DEF-Spine", ("MID", hips), ("DEF-Spine", T), "phil_shorts"),
    }
    for S in "LR":
        d["uarm_" + S] = ("DEF-UpperArm1." + S, ("DEF-UpperArm1.%s" % S, H), ("DEF-Forearm1.%s" % S, H), "phil_white")
        d["farm_" + S] = ("DEF-Forearm1." + S, ("DEF-Forearm1.%s" % S, H), ("DEF-Wrist.%s" % S, H), "phil_skin")
        d["hand_" + S] = ("DEF-Wrist." + S, ("DEF-Wrist.%s" % S, H), ("DEF-Finger_Middle3.%s" % S, T), "phil_skin")
        d["thigh_" + S] = ("DEF-Thigh1." + S, ("DEF-Thigh1.%s" % S, H), ("DEF-Knee1.%s" % S, H), "phil_shorts")
        d["shin_" + S] = ("DEF-Knee1." + S, ("DEF-Knee1.%s" % S, H), ("DEF-Foot.%s" % S, H), "phil_skin")
        d["foot_" + S] = ("DEF-Foot." + S, ("DEF-Foot.%s" % S, H), ("DEF-Toes.%s" % S, T), "phil_flippers")
    return d


MILA_MESHES = ["GEO-spring_head", "GEO_spring_arms", "GEO-spring_jacket", "GEO-spring_pullover", "GEO_spring_pants",
               "GEO_spring_boots.l", "GEO_spring_boots.r", "GEO_spring_scarf"]
PHIL_MESHES = ["GEO-phil_head", "GEO-phil_body", "GEO-phil_shirt", "GEO-phil_arms", "GEO-phil_pants", "GEO-phil_flippers"]
# biais de rayon (m) : un segment « gros » (ventre de Phil) attire les sommets proches de son volume, pas seulement de son axe
RADIUS = {"mila": {}, "phil": {"torso": 0.04, "pelvis": 0.02, "uarm_L": -0.12, "uarm_R": -0.12, "farm_L": -0.12, "farm_R": -0.12}}
# segments autorises par mesh (prefixe de nom de segment) : evite qu'un ventre/une manche soit pris par le mauvais segment
ALLOW = {
    "GEO-spring_head": ("head",), "GEO_spring_arms": ("uarm", "farm", "hand", "torso"), "GEO-spring_jacket": ("torso", "uarm", "farm", "pelvis"),
    "GEO-spring_pullover": ("torso", "uarm", "farm", "pelvis"), "GEO_spring_pants": ("pelvis", "thigh", "shin"),
    "GEO_spring_boots.l": ("shin", "foot"), "GEO_spring_boots.r": ("shin", "foot"), "GEO_spring_scarf": ("head", "torso"),
    "GEO-phil_head": ("head",), "GEO-phil_body": ("torso", "pelvis", "thigh", "head"), "GEO-phil_shirt": ("torso", "pelvis", "uarm", "farm"),
    "GEO-phil_arms": ("uarm", "farm", "hand"), "GEO-phil_pants": ("pelvis", "thigh", "shin"), "GEO-phil_flippers": ("foot", "shin"),
}
CHARS = {"mila": ("RIG-Spring", _seg_mila, MILA_MESHES, "BX_M_"), "phil": ("RIG-Phil", _seg_phil, PHIL_MESHES, "BX_P_")}


def _pt(rig, spec):
    from mathutils import Vector
    name, which = spec
    if name == "MID":
        a, b = which
        return (_pt(rig, a) + _pt(rig, b)) * 0.5
    import bpy
    rig = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pb = rig.pose.bones[name]
    return rig.matrix_world @ (pb.head if which == "head" else pb.tail)


def _dist_seg(p, a, b):
    ab = b - a
    L2 = ab.length_squared
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, (p - a).dot(ab) / L2))
    return (p - (a + ab * t)).length


def _box_mesh(name, mn, mx):
    import bpy
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.update()
    return me


def _new_box(name, mn, mx, coll):
    import bpy
    o = bpy.data.objects.new(name, _box_mesh(name, mn, mx))
    coll.objects.link(o)
    return o


def _copy_tf(box, target, bone=None):
    c = box.constraints.new('COPY_TRANSFORMS')
    c.target = target
    if bone:
        c.subtarget = bone
    c.target_space = c.owner_space = 'WORLD'
    return c


_MATS = {}
def _paint(o, role):
    import bpy
    pal = CL.CLAY
    rgb = pal.get(role) or pal.get(role.split("_")[0]) or pal["other"]
    m = _MATS.get(role)
    if m is None:
        m = _MATS[role] = CL._flat_material("BOXC_" + role, rgb)
    o.data.materials.clear()
    o.data.materials.append(m)
    o["role"] = role


# ------------------------------------------------------------------ construction
def build_characters(sc, coll, notes):
    import bpy
    from mathutils import Vector, Matrix
    dg = bpy.context.evaluated_depsgraph_get()
    for key, (rigname, segf, meshes, prefix) in CHARS.items():
        rig = bpy.data.objects[rigname]
        segs = segf(rig)
        pts = {}
        for n, (ref, A, B, role) in segs.items():
            pts[n] = (_pt(rig, A), _pt(rig, B))
        buckets = {n: [] for n in segs}
        for mn in meshes:
            o = bpy.data.objects.get(mn)
            if o is None:
                notes.append("mesh absent %s" % mn)
                continue
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            mw = ev.matrix_world
            for v in me.vertices:
                p = mw @ v.co
                best, bd = None, 1e9
                for n, (a, b) in pts.items():
                    if not n.split("_")[0] in ALLOW.get(mn, (n.split("_")[0],)):
                        continue
                    d = _dist_seg(p, a, b) - RADIUS[key].get(n, 0.0)
                    if d < bd:
                        best, bd = n, d
                buckets[best].append(p)
            ev.to_mesh_clear()
        for n, (ref, A, B, role) in segs.items():
            P = buckets[n]
            evr = rig.evaluated_get(dg)
            pb = evr.pose.bones[ref]
            M = evr.matrix_world @ pb.matrix
            Minv = M.inverted()
            a, b = pts[n]
            if len(P) < 8:
                # secours : capsule autour de l'axe du segment (rayon 4 cm)
                P = [a + Vector((r, r, r)) for r in (-.04, .04)] + [b + Vector((r, r, r)) for r in (-.04, .04)]
                notes.append("%s %s : %d sommets seulement -> secours" % (key, n, len(buckets[n])))
            L = [Minv @ p for p in P]
            xs = sorted(v.x for v in L); ys = sorted(v.y for v in L); zs = sorted(v.z for v in L)
            k = int(len(L) * 0.002)
            mn_ = (xs[k], ys[k], zs[k]); mx_ = (xs[-1 - k], ys[-1 - k], zs[-1 - k])
            box = _new_box(prefix + n, mn_, mx_, coll)
            _copy_tf(box, rig, ref)
            _paint(box, role)
            notes.append("%s %-8s n=%5d dim(cm)=%s" % (key, n, len(P), tuple(round((mx_[i] - mn_[i]) * 100 * M.to_scale()[i], 1) for i in range(3))))
    return


def _bbox_local(o):
    return tuple(min(c[i] for c in o.bound_box) for i in range(3)), tuple(max(c[i] for c in o.bound_box) for i in range(3))


def _world_aabb(objs):
    import bpy
    from mathutils import Vector
    dg = bpy.context.evaluated_depsgraph_get()
    mn = [1e9] * 3; mx = [-1e9] * 3
    for o in objs:
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            w = ev.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    return mn, mx


def _world_box(name, mn, mx, coll, role):
    b = _new_box(name, mn, mx, coll)
    _paint(b, role)
    return b


def build_props(sc, coll, hidden, notes):
    """Boites des objets rigides + decor. Renvoie rien ; remplit `hidden` (objets sources a masquer)."""
    import bpy
    from mathutils import Vector
    O = bpy.data.objects
    exact = ("CUP", "CUP_HANDLE", "POT", "LID", "SPONGE", "TOWEL", "STOOL", "PILE", "PASTE", "STAIN", "MOTE",
             "PUFF_POP", "PUFF_WIPE", "PUFF_NOSE", "PUFF_SNEEZE")
    roles = {"CUP": "cup", "CUP_HANDLE": "cup", "POT": "pot", "LID": "lid", "SPONGE": "sponge", "TOWEL": "towel", "STOOL": "stool",
             "PILE": "powder", "PASTE": "paste", "STAIN": "stain", "MOTE": "mote"}
    srcs = [o for o in O if o.name in exact or o.name.startswith(("BEAD_", "BEADH_"))]
    for o in srcs:
        mn, mx = _bbox_local(o)
        b = _new_box("BX_" + o.name, mn, mx, coll)
        _copy_tf(b, o)
        _paint(b, roles.get(o.name, "puff" if o.name.startswith("PUFF") else "powder"))
        hidden.append(o)
    # table, sol, terrasse : deja des boites (8 sommets) -> gardees, simplement peintes
    keep = [o for o in O if o.type == 'MESH' and (o.name in ("TABLE", "FLOOR") or o.name.startswith(("TABLE_LEG", "terrace_deck", "terrace_beam", "terrace_post", "terrace_rail", "terrace_pilotis")))]
    for o in keep:
        if len(o.data.vertices) > 8:               # pilotis/poteau serpent 20-32 sommets : boite englobante
            mn, mx = _bbox_local(o)
            b = _new_box("BX_" + o.name, mn, mx, coll)
            b.matrix_world = o.matrix_world.copy()
            _paint(b, CL.classify(o) or "other")
            hidden.append(o)
        else:
            _paint(o, CL.classify(o) or "other")
            o.hide_render = False
            o.hide_viewport = False
    # planches (detail) : masquees ; la dalle `terrace_deck` fait le sol
    for o in O:
        if o.name.startswith(("terrace_plank", "sky_cloud")):
            hidden.append(o)
    # collines : 4 blocs + vallee + riviere
    groups = {"far_a": ["hill_far_0", "hill_far_1", "hill_far_2"], "far_b": ["hill_far_3", "hill_far_4"],
              "mid_a": ["hill_mid_0", "hill_mid_1"], "mid_b": ["hill_mid_2", "hill_mid_3"]}
    for g, names in groups.items():
        objs = [O[n] for n in names if n in O]
        if objs:
            mn, mx = _world_aabb(objs)
            _world_box("BX_hill_" + g, mn, mx, coll, "hill")
    for n in ("hill_valley", "river_main"):
        if n in O:
            mn, mx = _world_aabb([O[n]])
            _world_box("BX_" + n, mn, mx, coll, "hill" if n == "hill_valley" else "river")
    for o in O:
        if o.name.startswith(("hill_", "river_")):
            hidden.append(o)
    # palmiers / bananiers : tronc (boite englobante) + 1 bloc de feuillage
    for tag in ("snake", "r", "l", "far"):
        t = O.get("palm_trunk_" + tag)
        leaves = [o for o in O if o.name.startswith("leaf_palm_%s_" % tag)]
        if t:
            mn, mx = _world_aabb([t])
            _world_box("BX_palm_trunk_" + tag, mn, mx, coll, "palm")
        if leaves:
            mn, mx = _world_aabb(leaves)
            mn[2] = max(mn[2], mx[2] - 0.35)
            _world_box("BX_palm_crown_" + tag, mn, mx, coll, "leaf")
    for tag in "abc":
        st = O.get("leaf_banana_%s_stem" % tag)
        leaves = [o for o in O if o.name.startswith("leaf_banana_%s_" % tag) and not o.name.endswith("stem")]
        if st:
            mn, mx = _world_aabb([st])
            _world_box("BX_banana_stem_" + tag, mn, mx, coll, "palm")
        if leaves:
            mn, mx = _world_aabb(leaves)
            mn[2] = max(mn[2], mx[2] - 0.3)
            _world_box("BX_banana_crown_" + tag, mn, mx, coll, "leaf")
    for o in O:
        if o.name.startswith(("palm_trunk", "leaf_")):
            hidden.append(o)


def _fc(o, path, idx):
    ad = o.animation_data
    if not ad or not ad.action:
        return None
    try:
        for cb in ad.action.layers[0].strips[0].channelbags:
            for fc in cb.fcurves:
                if fc.data_path == path and fc.array_index == idx:
                    return fc
    except Exception:
        pass
    return None


def _key_visibility(box, src, N):
    """Copie le drapeau hide_render anime de `src` sur `box` (cles constantes seulement aux changements)."""
    fc = _fc(src, "hide_render", 0)
    last = None
    for f in range(N):
        v = bool(round(fc.evaluate(f))) if fc else bool(src.hide_render)
        if v != last:
            box.hide_render = v
            box.keyframe_insert("hide_render", frame=f)
            last = v
    for fc2 in _all_fc(box):
        for k in fc2.keyframe_points:
            k.interpolation = 'CONSTANT'


def _all_fc(o):
    try:
        return [fc for cb in o.animation_data.action.layers[0].strips[0].channelbags for fc in cb.fcurves]
    except Exception:
        return []


def build_snake(sc, coll, hidden, notes):
    import bpy
    from mathutils import Vector
    O = bpy.data.objects
    ctl = sorted([o for o in O if o.name.startswith("snake_ctl_")], key=lambda o: o.name)
    if not ctl:
        notes.append("serpent absent")
        return
    n = len(ctl)
    bounds = list(range(0, n - 1, 3)) + [n - 1]
    segs = list(zip(bounds[:-1], bounds[1:]))
    R = 0.045
    fcs = [[_fc(o, "location", i) for i in range(3)] for o in ctl]
    body = O["snake_body"]
    boxes = []
    for k, _ in enumerate(segs):
        b = _new_box("BX_snake_%d" % k, (-.5, -.5, -.5), (.5, .5, .5), coll)
        _paint(b, "snake")
        b.rotation_mode = 'QUATERNION'
        boxes.append(b)
    for f in range(TT.N):
        P = [Vector([fcs[i][j].evaluate(f) if fcs[i][j] else ctl[i].location[j] for j in range(3)]) for i in range(n)]
        for k, (ia, ib) in enumerate(segs):
            a, bb = P[ia], P[ib]
            d = bb - a
            L = max(d.length, 1e-4)
            b = boxes[k]
            b.location = (a + bb) * 0.5
            b.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
            b.scale = (2 * R, 2 * R, L + 1.0 * R)           # recouvrement aux joints : chaine continue
            b.keyframe_insert("location", frame=f)
            b.keyframe_insert("rotation_quaternion", frame=f)
            b.keyframe_insert("scale", frame=f)
    for b in boxes:
        for fc in _all_fc(b):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
        _key_visibility(b, body, TT.N)
    hd = O.get("snake_head")
    if hd:
        mn, mx = _bbox_local(hd)
        b = _new_box("BX_snake_head", mn, mx, coll)
        _copy_tf(b, hd)
        _paint(b, "snake")
        _key_visibility(b, hd, TT.N)
    for o in O:
        if o.name.startswith("snake_") and o.type in ('MESH', 'CURVE'):
            hidden.append(o)
    notes.append("serpent : %d boites + tete, controles %d" % (len(segs), n))


def build():
    import bpy
    t0 = time.time()
    if not os.path.exists(FULL):
        sys.exit("cache absent : %s (lancer tasse_build)" % FULL)
    bpy.ops.wm.open_mainfile(filepath=FULL)
    sc = bpy.context.scene
    notes, hidden = [], []
    sc.frame_set(REF_FRAME)
    bpy.context.view_layer.update()
    coll = bpy.data.collections.new("BOXES")
    sc.collection.children.link(coll)
    build_characters(sc, coll, notes)
    build_props(sc, coll, hidden, notes)
    build_snake(sc, coll, hidden, notes)
    boxes = set(o.name for o in coll.objects)
    keepvis = {o.name for o in bpy.data.objects if o.type == 'MESH' and (o.name in ("TABLE", "FLOOR") or o.name.startswith(("TABLE_LEG", "terrace_deck", "terrace_beam", "terrace_post", "terrace_rail", "terrace_pilotis"))) and len(o.data.vertices) <= 8}
    # masque tous les meshes detailles : rendu ET viewport (evite d'evaluer lattices/mesh-deform) ; les animes (serpent) via une collection masquee
    srcc = bpy.data.collections.new("SRC_HIDDEN")
    sc.collection.children.link(srcc)
    for o in list(bpy.data.objects):
        if o.name in boxes or o.name in keepvis or o.type not in ('MESH', 'CURVE', 'SURFACE', 'FONT', 'META', 'CURVES'):
            continue
        for c in list(o.users_collection):
            c.objects.unlink(o)
        srcc.objects.link(o)
    # reglages Workbench / couleurs plates (memes que le clay) : apply_clay ne touche qu'aux materiaux, on repeint ensuite
    CL.apply_clay(sc, "clay", light="FLAT")
    for o in coll.objects:
        pass
    for o in bpy.data.objects:
        if o.name in keepvis:
            _paint(o, CL.classify(o) or "other")
    # materiaux des boites : apply_clay a ecrase ceux des objets hors "hide"; on repeint
    for o in coll.objects:
        pass
    _repaint(coll)
    srcc.hide_render = True          # APRES apply_clay (qui rend visibles les collections des volumes de cheveux)
    srcc.hide_viewport = True
    for o in srcc.objects:
        if not (o.animation_data and any(fc.data_path in ("hide_render", "hide_viewport") for fc in _all_fc(o))):
            o.hide_render = True
    sc.frame_start, sc.frame_end = 0, TT.N - 1
    sc["times_hash"] = TT.times_hash()
    sc["boxes"] = 1
    bpy.ops.wm.save_as_mainfile(filepath=BOXES + ".part.blend", copy=True, compress=False)
    os.replace(BOXES + ".part.blend", BOXES)
    print("[BOXES] construit en %.0f s -> %s" % (time.time() - t0, BOXES))
    for n in notes:
        print("  -", n)
    json.dump(notes, open(os.path.join(OUT, "boxes_build_notes.json"), "w"), indent=1)


def _repaint(coll):
    import bpy
    for o in bpy.data.objects:
        if o.get("role"):
            _paint(o, o["role"])


def render(a):
    import bpy
    from studio_spring import tasse_cam
    path = BOXES
    if not os.path.exists(path):
        sys.exit("base boites absente : lancer --build")
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    assert sc.render.resolution_x * 16 == sc.render.resolution_y * 9
    sc.render.fps = TT.FPS
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
    outroot = a.out or os.path.join(OUT, "boxes")
    bounds = TT.shot_bounds()
    t0 = time.time(); n = 0
    for name, (f0, f1, _l) in bounds.items():
        if a.shot and name != a.shot:
            continue
        f1 -= 1
        lo, hi = f0, f1
        if a.frames:
            x, y = a.frames.split(":"); lo, hi = max(f0, int(x)), min(f1, int(y))
        if lo > hi:
            continue
        tasse_cam.use_shot(name, sc)
        d = os.path.join(outroot, name)
        os.makedirs(d, exist_ok=True)
        for f in range(lo, hi + 1, a.step):
            p = os.path.join(d, "%04d.png" % f)
            if os.path.exists(p):
                continue
            sc.frame_set(f)
            part = p[:-4] + ".part.png"
            sc.render.filepath = part
            bpy.ops.render.render(write_still=True)
            os.replace(part, p)
            n += 1
            if n % 10 == 0:
                print("[BOXES] %s %d  (%d images, %.0f s)" % (name, f, n, time.time() - t0), flush=True)
    print("[BOXES] fini : %d images en %.0f s" % (n, time.time() - t0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--measure", action="store_true")
    ap.add_argument("--shot")
    ap.add_argument("--frames")
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--out")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    if a.build:
        build()
    if a.render:
        render(a)
    if a.measure:
        measure()



# ------------------------------------------------------------------ mesure du timing (boites)
def measure():
    """Positions des BOITES image par image (frame_set sur la base boites) ; ecart des instants d'evenement (images) ; ecrit out/tasse/boxes_timing.json."""
    import bpy
    from mathutils import Vector
    bpy.ops.wm.open_mainfile(filepath=BOXES)
    sc = bpy.context.scene
    names = ["BX_CUP", "BX_POT", "BX_LID", "BX_SPONGE", "BX_TOWEL", "BX_snake_head", "BX_snake_3", "BX_M_hand_L", "BX_M_hand_R", "BX_P_head"]
    pos = {n: [] for n in names}
    vis = []
    drift = {"CUP": 0.0, "POT": 0.0, "LID": 0.0, "SPONGE": 0.0, "TOWEL": 0.0}
    src = {k: bpy.data.objects[k] for k in drift}
    fcs = {k: [_fc(src[k], "location", i) for i in range(3)] for k in drift}
    for f in range(TT.N):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for n in names:
            o = bpy.data.objects[n].evaluated_get(dg)
            c = sum((Vector(v) for v in o.bound_box), Vector()) / 8.0
            pos[n].append(tuple(o.matrix_world @ c))
        vis.append(not bpy.data.objects["BX_snake_3"].evaluated_get(dg).hide_render)
        for k in drift:
            o = bpy.data.objects["BX_" + k].evaluated_get(dg)
            want = Vector([fcs[k][i].evaluate(f) for i in range(3)])
            drift[k] = max(drift[k], (o.matrix_world.translation - want).length)
    def spd(n, f):
        a, b = Vector(pos[n][max(f - 1, 0)]), Vector(pos[n][f])
        return (b - a).length
    EV = TT.EV
    res = {}
    def first(cond, lo, hi):
        for f in range(max(lo, 1), min(hi, TT.N - 1)):
            if cond(f):
                return f
        return None
    def onset(n, ev, win=14, thr=0.002):
        return first(lambda f: spd(n, f) > thr, ev - win, ev + win)
    def stop(n, ev, win=14, thr=0.002):
        return first(lambda f: spd(n, f) < thr and spd(n, f - 1) > thr, ev - win, ev + win)
    z = lambda n, f: pos[n][f][2]
    rows = []
    def add(ev, n, kind, f):
        rows.append(dict(event=ev, ev_frame=EV[ev], object=n, kind=kind, measured=f, delta=None if f is None else f - EV[ev]))
    for ev, n in (("WIPE_D0", "BX_SPONGE"), ("SPONGE_GRAB", "BX_SPONGE"), ("TOWEL_GRAB", "BX_TOWEL"), ("CUP_LIFT0", "BX_CUP")):
        add(ev, n, "debut de mouvement (>2 mm/img)", onset(n, EV[ev]))
    add("F1", "BX_CUP", "pic de vitesse de la glissade", max(range(EV["F1"] - 16, EV["F1"] + 16), key=lambda f: spd("BX_CUP", f)))
    for ev, n in (("CUP_AT_C", "BX_CUP"), ("CUP_SET1", "BX_CUP")):
        add(ev, n, "immobile (<0,5 mm/img)", first(lambda f: spd(n, f) < 0.0005 and spd(n, f - 3) > 0.002, EV[ev] - 12, EV[ev] + 12))
    rest = z("BX_POT", EV["POT_REST"])
    add("POT_LAND", "BX_POT", "z <= table+3mm", first(lambda f: z("BX_POT", f) <= rest + 0.003 and z("BX_POT", f - 3) > rest + 0.05, EV["POT_LAND"] - 10, EV["POT_LAND"] + 10))
    add("LID_POP", "BX_LID", "z>+5mm", first(lambda f: z("BX_LID", f) > z("BX_LID", EV["LID_POP"] - 12) + 0.005, EV["LID_POP"] - 12, EV["LID_POP"] + 14))
    add("POT_RELEASE", "BX_POT", "montee > 2 cm/img", first(lambda f: z("BX_POT", f) - z("BX_POT", f - 1) > 0.02, EV["POT_RELEASE"] - 10, EV["POT_RELEASE"] + 10))
    add("LAUNCH", "BX_snake_head", "vitesse tete > 5 cm/img", first(lambda f: spd("BX_snake_head", f) > 0.05, EV["LAUNCH"] - 14, EV["LAUNCH"] + 14))
    cupd = lambda f: (Vector(pos["BX_snake_head"][f]) - Vector(pos["BX_CUP"][f])).length
    lo, hi = EV["LAUNCH"], EV["SNAKE_OUT"]
    fm = min(range(lo, hi), key=cupd)
    add("CUP_IN", "BX_snake_head", "distance tete-tasse minimale", fm)
    gone = first(lambda f: not vis[f], EV["SNAKE_GONE"] - 14, EV["SNAKE_GONE"] + 14)
    add("SNAKE_GONE", "BX_snake_3", "boites serpent masquees", gone)
    out = dict(n_frames=TT.N, fps=TT.FPS, duration_s=TT.N / TT.FPS, max_box_vs_source_m=drift, events=rows,
               cup_dist_at_CUP_IN_m=round(cupd(fm), 3), head_min_dist_frame=fm, snake_visible_frames=sum(vis))
    json.dump(out, open(os.path.join(OUT, "boxes_timing.json"), "w"), indent=1)
    print("[MEASURE] derive boite/source (m):", {k: round(v, 6) for k, v in drift.items()})
    for r in rows:
        print("[MEASURE] %-12s EV=%3d mesure=%s delta=%s  (%s, %s)" % (r["event"], r["ev_frame"], r["measured"], r["delta"], r["object"], r["kind"]))


if __name__ == "__main__":
    main()
