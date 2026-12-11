"""tasse_boxes2 (iter.12, agent B2) : boites v2 plus LISIBLES pour l'agent video-vers-video. Meme principe que tasse_boxes (v1) :
COPY_TRANSFORMS sur les os/objets animes du cache -> AUCUN changement de timing (456 images, 19,000 s).
Nouveautes : bras/avant-bras/mains minces (boites par axe d'os), tete + torse de Phil reduits, echarpe de Mila separee, nez-repere sur chaque tete,
tasse creuse (fond + 4 parois + anse), poudre en petites boites visibles, collines en blocs separes, palette DeltaE>=25 (tasse_boxes_palette),
passes color / mask / depth.
Usage (UN process Blender a la fois) :
  .venv/bin/python studio_spring/tasse_boxes2.py --build
  .venv/bin/python studio_spring/tasse_boxes2.py --render [--layer color|mask|depth] [--frames a:b] [--shot Pn]
  .venv/bin/python studio_spring/tasse_boxes2.py --measure
"""
import argparse, json, math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from studio_spring import tasse_times as TT
from studio_spring import tasse_clay as CL
from studio_spring import tasse_boxes as B
from studio_spring import tasse_boxes_palette as PAL

OUT = os.path.join(ROOT, "out", "tasse")
FULL = B.FULL
V2 = os.path.join(OUT, "tasse_boxes_v2_%s.blend" % TT.times_hash())
LAYERS = {"color": "boxes_v2", "mask": "boxes_v2_mask", "depth": "boxes_v2_depth"}
H, T = "head", "tail"


def _rgb_mat(name, rgb):
    return CL._flat_material(name, rgb)


def paint(o, role):
    """Materiau plat de la palette v2 (role = cle de PAL.BOX) ; le role est memorise pour les passes mask/depth."""
    rgb = PAL.BOX[role][0]
    o.data.materials.clear()
    o.data.materials.append(_rgb_mat("B2_" + role, rgb))
    o["role"] = role


B._paint = paint            # build_snake (v1) peint avec ce materiau : role 'snake'


# ---- segments : (os de reference, point A, point B, role, mode, params)
def seg_mila():
    hips = ("thigh_def_L", H), ("thigh_def_R", H)
    d = {
        "head": ("head_def_3", ("neck_2_def", H), ("head_def_3", T), "mila_head", "mesh", dict(shrink=0.88)),
        "scarf": ("spine_3_def", ("neck_1_def", H), ("spine_3_def", T), "mila_scarf", "mesh", {}),
        "torso": ("spine_2_def", ("spine_1_def", H), ("spine_3_def", T), "mila_torso", "mesh", dict(shrink=0.9)),
        "pelvis": ("pelvis_def", ("MID", hips), ("spine_1_def", H), "mila_pelvis", "mesh", {}),
    }
    for S in "LR":
        d["uarm_" + S] = ("arm_def_" + S, ("arm_def_%s" % S, H), ("forearm_def_%s" % S, H), "mila_uarm", "axis", dict(tx=0.085, tz=0.085))
        d["farm_" + S] = ("forearm_def_" + S, ("forearm_def_%s" % S, H), ("hand_def_%s" % S, H), "mila_farm", "axis", dict(tx=0.065, tz=0.065))
        d["hand_" + S] = ("hand_def_" + S, ("hand_def_%s" % S, H), ("fing_mid_4_def_%s" % S, T), "mila_hand", "axis", dict(tx=0.085, tz=0.04))
        d["thigh_" + S] = ("thigh_def_" + S, ("thigh_def_%s" % S, H), ("shin_def_%s" % S, H), "mila_leg", "axis", dict(tx=0.13, tz=0.13))
        d["shin_" + S] = ("shin_def_" + S, ("shin_def_%s" % S, H), ("foot_def_%s" % S, H), "mila_leg", "axis", dict(tx=0.10, tz=0.10))
        d["foot_" + S] = ("foot_def_" + S, ("foot_def_%s" % S, H), ("toe_2_def_%s" % S, T), "mila_foot", "mesh", {})
    return d


def seg_phil():
    hips = ("DEF-Thigh1.L", H), ("DEF-Thigh1.R", H)
    d = {
        "head": ("DEF-Head", ("DEF-Head", H), ("DEF-Head", T), "phil_head", "mesh", dict(shrink=0.78)),
        "torso": ("DEF-Spine", ("MID", hips), ("DEF-Chest", T), "phil_torso", "mesh", dict(shrink=0.52, axes="xz")),
        "pelvis": ("DEF-Spine", ("MID", hips), ("DEF-Spine", T), "phil_pelvis", "mesh", dict(shrink=0.62, axes="xz")),
    }
    for S in "LR":
        d["uarm_" + S] = ("DEF-UpperArm1." + S, ("DEF-UpperArm1.%s" % S, H), ("DEF-Forearm1.%s" % S, H), "phil_uarm", "axis", dict(tx=0.14, tz=0.14))
        d["farm_" + S] = ("DEF-Forearm1." + S, ("DEF-Forearm1.%s" % S, H), ("DEF-Wrist.%s" % S, H), "phil_farm", "axis", dict(tx=0.12, tz=0.12))
        d["hand_" + S] = ("DEF-Wrist." + S, ("DEF-Wrist.%s" % S, H), ("DEF-Finger_Middle3.%s" % S, T), "phil_hand", "axis", dict(tx=0.13, tz=0.07))
        d["thigh_" + S] = ("DEF-Thigh1." + S, ("DEF-Thigh1.%s" % S, H), ("DEF-Knee1.%s" % S, H), "phil_leg", "axis", dict(tx=0.20, tz=0.20))
        d["shin_" + S] = ("DEF-Knee1." + S, ("DEF-Knee1.%s" % S, H), ("DEF-Foot.%s" % S, H), "phil_leg", "axis", dict(tx=0.15, tz=0.15))
        d["foot_" + S] = ("DEF-Foot." + S, ("DEF-Foot.%s" % S, H), ("DEF-Toes.%s" % S, T), "phil_foot", "mesh", {})
    return d


ALLOW2 = dict(B.ALLOW)
ALLOW2["GEO_spring_scarf"] = ("scarf",)
ALLOW2["GEO-spring_head"] = ("head",)
CH = {"mila": ("RIG-Spring", seg_mila, B.MILA_MESHES, "BX_M_", ("GEO_spring_eye.l", "GEO_spring_eye.r"), 0.07, (0.05, 0.05, 0.07)),
      "phil": ("RIG-Phil", seg_phil, B.PHIL_MESHES, "BX_P_", ("GEO-phil_eye.L", "GEO-phil_eye.R"), 0.10, (0.09, 0.09, 0.14))}
RADIUS = {"mila": {}, "phil": {"torso": 0.04, "pelvis": 0.02, "uarm_L": -0.12, "uarm_R": -0.12, "farm_L": -0.12, "farm_R": -0.12}}


def _mesh_from_corners(name, corners):
    """corners : 8 points (ordre : signes (-,-,-) (+,-,-) (+,+,-) (-,+,-) (-,-,+) (+,-,+) (+,+,+) (-,+,+))."""
    import bpy
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(c) for c in corners], [], f)
    me.update()
    return me


def _corners(c, ax, ay, az, hx, hy, hz):
    sg = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
    return [c + ax * (sx * hx) + ay * (sy * hy) + az * (sz * hz) for sx, sy, sz in sg]


def build_chars(coll, notes):
    import bpy
    from mathutils import Vector
    dg = bpy.context.evaluated_depsgraph_get()
    for key, (rigname, segf, meshes, prefix, eyes, nose_fwd, nose_dim) in CH.items():
        rig = bpy.data.objects[rigname]
        evr = rig.evaluated_get(dg)
        segs = segf()
        pts = {n: (B._pt(rig, s[1]), B._pt(rig, s[2])) for n, s in segs.items()}
        buckets = {n: [] for n in segs}
        for mn in meshes:
            o = bpy.data.objects.get(mn)
            if o is None:
                continue
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            mw = ev.matrix_world
            allow = ALLOW2.get(mn)
            for v in me.vertices:
                p = mw @ v.co
                best, bd = None, 1e9
                for n, (a, b) in pts.items():
                    base = n.split("_")[0]
                    if allow is not None and base not in allow:
                        continue
                    if segs[n][4] == "axis":
                        continue            # les segments « axe » ne dependent pas du maillage
                    d = B._dist_seg(p, a, b) - RADIUS[key].get(n, 0.0)
                    if d < bd:
                        best, bd = n, d
                if best is not None:
                    buckets[best].append(p)
            ev.to_mesh_clear()
        head_c = None
        for n, (ref, A, Bp, role, mode, prm) in segs.items():
            pb = evr.pose.bones[ref]
            M = evr.matrix_world @ pb.matrix
            Minv = M.inverted()
            scl = M.to_scale()[0] or 1.0
            a, b = pts[n]
            if mode == "axis":
                d = b - a
                L = d.length
                dn = d.normalized()
                hint = M.to_3x3() @ Vector((1, 0, 0))
                u = (hint - dn * hint.dot(dn))
                if u.length < 1e-4:
                    u = dn.cross(Vector((0, 0, 1)))
                u.normalize()
                v = dn.cross(u)
                ext = 0.01
                c = (a + b) * 0.5
                cor = _corners(c, u, dn, v, prm["tx"] / 2, L / 2 + ext, prm["tz"] / 2)
                if n.startswith("hand"):          # le centre de la paume est plus pres du poignet
                    pass
                loc = [Minv @ q for q in cor]
                box = bpy.data.objects.new(prefix + n, _mesh_from_corners(prefix + n, loc))
                coll.objects.link(box)
                notes.append("%s %-8s axe L=%.0f cm  %.0fx%.0f cm" % (key, n, L * 100, prm["tx"] * 100, prm["tz"] * 100))
            else:
                P = buckets[n]
                if len(P) < 8:
                    P = [a + Vector((r, r, r)) for r in (-.05, .05)] + [b + Vector((r, r, r)) for r in (-.05, .05)]
                    notes.append("%s %s : %d sommets -> secours" % (key, n, len(buckets[n])))
                L = [Minv @ p for p in P]
                xs = sorted(q.x for q in L); ys = sorted(q.y for q in L); zs = sorted(q.z for q in L)
                k = int(len(L) * 0.003)
                mn_ = [xs[k], ys[k], zs[k]]; mx_ = [xs[-1 - k], ys[-1 - k], zs[-1 - k]]
                sh = prm.get("shrink", 1.0)
                axes = prm.get("axes", "xyz")
                for i, ch in enumerate("xyz"):
                    if sh != 1.0 and ch in axes:
                        cm_ = (mn_[i] + mx_[i]) / 2; hh = (mx_[i] - mn_[i]) / 2 * sh
                        mn_[i], mx_[i] = cm_ - hh, cm_ + hh
                box = B._new_box(prefix + n, tuple(mn_), tuple(mx_), coll)
                notes.append("%s %-8s mesh n=%5d %.0fx%.0fx%.0f cm" % (key, n, len(P), *(abs(mx_[i] - mn_[i]) * scl * 100 for i in range(3))))
                if n == "head":
                    head_c = sum(P, Vector()) / len(P)
            if box.name not in coll.objects:
                coll.objects.link(box)
            B._copy_tf(box, rig, ref)
            paint(box, role)
        # nez-repere : oriente vers le regard (milieu des yeux - centre de la tete), colle a la tete (meme os)
        ep = []
        for en in eyes:
            eo = bpy.data.objects.get(en)
            if eo is not None:
                ee = eo.evaluated_get(dg)
                ep.append(ee.matrix_world @ (sum((Vector(q) for q in ee.bound_box), Vector()) / 8.0))
        if ep and head_c is not None:
            em = sum(ep, Vector()) / len(ep)
            f = em - head_c
            f.z = 0.0
            if f.length < 1e-4:
                f = Vector((0, 1, 0))
            f.normalize()
            up = Vector((0, 0, 1))
            right = f.cross(up).normalized()
            c = em + f * nose_fwd - up * nose_dim[1] * 0.9
            ref = segs["head"][0]
            pb = evr.pose.bones[ref]
            Minv = (evr.matrix_world @ pb.matrix).inverted()
            cor = [Minv @ q for q in _corners(c, right, up, f, nose_dim[0] / 2, nose_dim[1] / 2, nose_dim[2] / 2)]
            nb = bpy.data.objects.new(prefix + "nose", _mesh_from_corners(prefix + "nose", cor))
            coll.objects.link(nb)
            B._copy_tf(nb, rig, ref)
            paint(nb, key + "_nose")
            notes.append("%s nez : devant = (%.2f, %.2f), centre %s" % (key, f.x, f.y, tuple(round(x, 2) for x in c)))
        else:
            notes.append("%s : pas de nez (yeux %d, tete %s)" % (key, len(ep), head_c is not None))


def _role_of(o):
    n = o.name
    if n.startswith("terrace_deck"):
        return "deck"
    if n.startswith(("terrace_post_snake", "terrace_pilotis")):
        return "post"
    if n.startswith("terrace_"):
        return "rail"
    if n.startswith("TABLE"):
        return "table"
    return "floor" if n == "FLOOR" else "table"


def build_props(coll, hidden, notes):
    import bpy
    from mathutils import Vector
    O = bpy.data.objects
    roles = {"CUP_HANDLE": "cup", "POT": "pot", "LID": "lid", "SPONGE": "sponge", "TOWEL": "towel", "STOOL": "stool",
             "PILE": "powder", "PASTE": "paste", "STAIN": "stain", "MOTE": "powder"}
    # tasse creuse : fond + 4 parois (epaisseur 6 mm) en repere local de CUP ; anse = boite
    cup = O["CUP"]
    mn, mx = B._bbox_local(cup)
    t = 0.006 / max(cup.matrix_world.to_scale()[0], 1e-3)
    parts = {"floor": ((mn[0], mn[1], mn[2]), (mx[0], mx[1], mn[2] + t)),
             "wxm": ((mn[0], mn[1], mn[2]), (mn[0] + t, mx[1], mx[2])), "wxp": ((mx[0] - t, mn[1], mn[2]), (mx[0], mx[1], mx[2])),
             "wym": ((mn[0], mn[1], mn[2]), (mx[0], mn[1] + t, mx[2])), "wyp": ((mn[0], mx[1] - t, mn[2]), (mx[0], mx[1], mx[2]))}
    for k, (a, b) in parts.items():
        bx = B._new_box("BX_CUP_" + k, a, b, coll)
        B._copy_tf(bx, cup)
        paint(bx, "cup")
    hidden.append(cup)
    notes.append("tasse creuse : interieur %.1f x %.1f cm, hauteur %.1f cm" % ((mx[0] - mn[0] - 2 * t) * 100, (mx[1] - mn[1] - 2 * t) * 100, (mx[2] - mn[2]) * 100))
    minedge = 0.014
    for o in [o for o in O if o.name in roles or o.name.startswith(("BEAD_", "BEADH_", "PUFF_"))]:
        mn, mx = B._bbox_local(o)
        mn, mx = list(mn), list(mx)
        if not o.name.startswith("PUFF_"):
            for i in range(3):                      # poudre/grains : boites d'au moins 1,4 cm (visibles a 720x1280)
                if mx[i] - mn[i] < minedge:
                    cm_ = (mx[i] + mn[i]) / 2
                    mn[i], mx[i] = cm_ - minedge / 2, cm_ + minedge / 2
        bx = B._new_box("BX_" + o.name, tuple(mn), tuple(mx), coll)
        B._copy_tf(bx, o)
        paint(bx, roles.get(o.name, "puff" if o.name.startswith("PUFF") else "powder"))
        hidden.append(o)
    # table/sol/terrasse : deja des boites (8 sommets) gardees ; sinon boite englobante
    for o in [o for o in O if o.type == 'MESH' and (o.name in ("TABLE", "FLOOR") or o.name.startswith(("TABLE_LEG", "terrace_deck", "terrace_beam", "terrace_post", "terrace_rail", "terrace_pilotis")))]:
        if len(o.data.vertices) > 8:
            mn, mx = B._bbox_local(o)
            bx = B._new_box("BX_" + o.name, mn, mx, coll)
            bx.matrix_world = o.matrix_world.copy()
            paint(bx, _role_of(o))
            hidden.append(o)
        else:
            paint(o, _role_of(o))
    for o in O:
        if o.name.startswith(("terrace_plank", "sky_cloud")):
            hidden.append(o)
    # collines : blocs SEPARES (emprise reduite a 55 %, hauteur conservee) ; vallee/riviere = plans
    for o in sorted([o for o in O if o.name.startswith(("hill_far_", "hill_mid_"))], key=lambda x: x.name):
        mn, mx = B._world_aabb([o])
        cx, cy = (mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2
        hx, hy = (mx[0] - mn[0]) * 0.275, (mx[1] - mn[1]) * 0.275
        B._new_box  # (rappel : boite en coordonnees monde)
        bx = B._new_box("BX_" + o.name, (cx - hx, cy - hy, mn[2]), (cx + hx, cy + hy, mx[2]), coll)
        paint(bx, "hill_far" if "far" in o.name else "hill_mid")
        hidden.append(o)
    for n in ("river_main",):
        mn, mx = B._world_aabb([O[n]])
        bx = B._new_box("BX_" + n, (mn[0], mn[1], mn[2]), (mx[0], mx[1], mn[2] + 0.04), coll)
        paint(bx, "river")
        hidden.append(O[n])
    hidden.append(O["hill_valley"])
    for tag in ("snake", "r", "l", "far"):
        tr = O.get("palm_trunk_" + tag)
        lv = [o for o in O if o.name.startswith("leaf_palm_%s_" % tag)]
        if tr:
            mn, mx = B._world_aabb([tr]); bx = B._new_box("BX_palm_trunk_" + tag, tuple(mn), tuple(mx), coll); paint(bx, "trunk")
        if lv:
            mn, mx = B._world_aabb(lv); mn[2] = max(mn[2], mx[2] - 0.35); bx = B._new_box("BX_palm_crown_" + tag, tuple(mn), tuple(mx), coll); paint(bx, "crown")
    for tag in "abc":
        st = O.get("leaf_banana_%s_stem" % tag)
        lv = [o for o in O if o.name.startswith("leaf_banana_%s_" % tag) and not o.name.endswith("stem")]
        if st:
            mn, mx = B._world_aabb([st]); bx = B._new_box("BX_banana_stem_" + tag, tuple(mn), tuple(mx), coll); paint(bx, "trunk")
        if lv:
            mn, mx = B._world_aabb(lv); mn[2] = max(mn[2], mx[2] - 0.3); bx = B._new_box("BX_banana_crown_" + tag, tuple(mn), tuple(mx), coll); paint(bx, "crown")
    for o in O:
        if o.name.startswith(("palm_trunk", "leaf_")):
            hidden.append(o)


def build():
    import bpy
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=FULL)
    sc = bpy.context.scene
    notes, hidden = [], []
    sc.frame_set(0)
    bpy.context.view_layer.update()
    coll = bpy.data.collections.new("BOXES")
    sc.collection.children.link(coll)
    build_chars(coll, notes)
    build_props(coll, hidden, notes)
    B.build_snake(sc, coll, hidden, notes)
    boxes = set(o.name for o in coll.objects)
    keepvis = {o.name for o in bpy.data.objects if o.type == 'MESH' and o.get("role")}
    srcc = bpy.data.collections.new("SRC_HIDDEN")
    sc.collection.children.link(srcc)
    for o in list(bpy.data.objects):
        if o.name in boxes or o.name in keepvis or o.type not in ('MESH', 'CURVE', 'SURFACE', 'FONT', 'META', 'CURVES'):
            continue
        for c in list(o.users_collection):
            c.objects.unlink(o)
        srcc.objects.link(o)
    CL.apply_clay(sc, "clay", light="FLAT")
    for o in bpy.data.objects:
        if o.get("role"):
            paint(o, o["role"])
    srcc.hide_render = True
    srcc.hide_viewport = True
    for o in srcc.objects:
        if not (o.animation_data and any(fc.data_path in ("hide_render", "hide_viewport") for fc in B._all_fc(o))):
            o.hide_render = True
    sc.display.shading.show_cavity = False       # aplats purs : la cavite ternit les couleurs de la legende
    CL._world(sc, PAL.SKY)
    sc.frame_start, sc.frame_end = 0, TT.N - 1
    sc["times_hash"] = TT.times_hash()
    bpy.ops.wm.save_as_mainfile(filepath=V2 + ".part.blend", copy=True, compress=False)
    os.replace(V2 + ".part.blend", V2)
    json.dump(notes, open(os.path.join(OUT, "boxes_v2_build_notes.json"), "w"), indent=1)
    print("[BOXES2] construit en %.0f s -> %s" % (time.time() - t0, V2))
    for n in notes:
        print("  -", n)


def set_layer(sc, layer):
    import bpy
    if layer == "color":
        return
    if layer == "mask":
        mc = PAL.mask_colors()
        for o in bpy.data.objects:
            r = o.get("role")
            if r:
                o.data.materials.clear()
                o.data.materials.append(_rgb_mat("B2M_" + r, mc[r]))
        sh = sc.display.shading
        sh.show_object_outline = False
        sh.show_shadows = False
        sh.show_cavity = False
        sc.display.render_aa = 'OFF'
        CL._world(sc, (0, 0, 0))
    elif layer == "depth":
        CL.setup_depth(sc, 0.5, 4.5)
        sc.eevee.taa_render_samples = 2            # 8 -> 2 : 5,4 s -> ~1,5 s par image (le materiau est emissif : ni ombres ni raytracing)
        for attr in ("use_shadows", "use_raytracing"):
            try:
                setattr(sc.eevee, attr, False)
            except Exception:
                pass


def render(a):
    import bpy
    from studio_spring import tasse_cam
    bpy.ops.wm.open_mainfile(filepath=V2)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    assert sc.render.resolution_x * 16 == sc.render.resolution_y * 9
    sc.render.fps = TT.FPS
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
    set_layer(sc, a.layer)
    outroot = a.out or os.path.join(OUT, LAYERS[a.layer])
    t0 = time.time(); n = 0
    for name, (f0, f1, _l) in TT.shot_bounds().items():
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
        for f in range(lo, hi + 1):
            p = os.path.join(d, "%04d.png" % f)
            if os.path.exists(p):
                continue
            sc.frame_set(f)
            part = p[:-4] + ".part.png"
            sc.render.filepath = part
            bpy.ops.render.render(write_still=True)
            os.replace(part, p)
            n += 1
            if n % 20 == 0:
                print("[BOXES2] %s %s %d (%d img, %.0f s)" % (a.layer, name, f, n, time.time() - t0), flush=True)
    print("[BOXES2] fini %s : %d images en %.0f s" % (a.layer, n, time.time() - t0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--measure", action="store_true")
    ap.add_argument("--layer", default="color", choices=list(LAYERS))
    ap.add_argument("--shot"); ap.add_argument("--frames"); ap.add_argument("--out")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    if a.build:
        build()
    if a.render:
        render(a)
    if a.measure:
        measure()



def measure():
    """Ecarts d'evenements (images) mesures sur les BOITES v2 ; derive boite/source ; ecrit out/tasse/boxes_v2_timing.json."""
    import bpy
    from mathutils import Vector
    bpy.ops.wm.open_mainfile(filepath=V2)
    sc = bpy.context.scene
    names = ["BX_CUP_floor", "BX_POT", "BX_LID", "BX_SPONGE", "BX_TOWEL", "BX_snake_head", "BX_snake_3"]
    pos = {n: [] for n in names}
    vis, drift = [], {k: 0.0 for k in ("CUP", "POT", "LID", "SPONGE", "TOWEL")}
    src = {k: bpy.data.objects[k] for k in drift}
    fcs = {k: [B._fc(src[k], "location", i) for i in range(3)] for k in drift}
    cupbox = bpy.data.objects["BX_CUP_floor"]
    for f in range(TT.N):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for n in names:
            o = bpy.data.objects[n].evaluated_get(dg)
            c = sum((Vector(v) for v in o.bound_box), Vector()) / 8.0
            pos[n].append(tuple(o.matrix_world @ c))
        vis.append(not bpy.data.objects["BX_snake_3"].evaluated_get(dg).hide_render)
        for k in drift:
            o = bpy.data.objects["BX_" + ("CUP_floor" if k == "CUP" else k)].evaluated_get(dg)
            want = Vector([fcs[k][i].evaluate(f) for i in range(3)])
            drift[k] = max(drift[k], (o.matrix_world.translation - want).length)
    EV = TT.EV
    P = lambda n, f: Vector(pos[n][f])
    spd = lambda n, f: (P(n, f) - P(n, f - 1)).length
    def first(cond, lo, hi):
        for f in range(max(lo, 1), min(hi, TT.N - 1)):
            if cond(f):
                return f
        return None
    z = lambda n, f: pos[n][f][2]
    rows = []
    def add(ev, n, crit, f):
        rows.append(dict(event=ev, ev_frame=EV[ev], object=n, criterion=crit, measured=f, delta=None if f is None else f - EV[ev]))
    thr = 0.0003
    # convention : l'instant d'un debut de mouvement = DERNIERE image au repos (le deplacement a lieu entre f et f+1) ; l'arret = derniere image en mouvement
    def onset(n, ev, thr_=thr, win=14):
        f = first(lambda f: spd(n, f) > thr_ and spd(n, f - 1) <= thr_ * 2, ev - win, ev + win)
        return None if f is None else f - 1
    for ev, n, t_ in (("SPONGE_GRAB", "BX_SPONGE", thr), ("TOWEL_GRAB", "BX_TOWEL", thr), ("CUP_LIFT0", "BX_CUP_floor", thr), ("LID_POP", "BX_LID", 0.02)):
        add(ev, n, "debut de mouvement (derniere image au repos ; seuil %.1f mm/img)" % (t_ * 1000), onset(n, EV[ev], t_))
    add("WIPE_D0", "BX_SPONGE", "vitesse minimale de l'eponge (contact) 82-94", min(range(82, 95), key=lambda f: spd("BX_SPONGE", f)))
    f0 = first(lambda f: z("BX_POT", f) - z("BX_POT", f - 1) > 0.02, EV["POT_RELEASE"] - 10, EV["POT_RELEASE"] + 10)
    add("POT_RELEASE", "BX_POT", "montee > 2 cm/img (derniere image avant)", None if f0 is None else f0 - 1)
    add("F1", "BX_CUP_floor", "pic de vitesse de la glissade", max(range(EV["F1"] - 16, EV["F1"] + 16), key=lambda f: spd("BX_CUP_floor", f)))
    pk = max(range(EV["F2"] - 20, EV["F2"] + 4), key=lambda f: spd("BX_SPONGE", f))
    fs = first(lambda f: f > pk and spd("BX_SPONGE", f) < 0.001, pk, pk + 30)
    add("F2", "BX_SPONGE", "coup d'eponge : derniere image en mouvement avant l'arret", None if fs is None else fs - 1)
    add("CUP_AT_C", "BX_CUP_floor", "vitesse minimale de la tasse (passage au centre) 76-92", min(range(76, 92), key=lambda f: spd("BX_CUP_floor", f)))
    add("CUP_SET1", "BX_CUP_floor", "immobile (< 0,3 mm/img)", first(lambda f: spd("BX_CUP_floor", f) < thr and spd("BX_CUP_floor", f - 3) > 0.002, EV["CUP_SET1"] - 12, EV["CUP_SET1"] + 12))
    rest = P("BX_POT", EV["POT_REST"]).z
    add("POT_LAND", "BX_POT", "z <= table + 3 mm", first(lambda f: P("BX_POT", f).z <= rest + 0.003 and P("BX_POT", f - 3).z > rest + 0.05, EV["POT_LAND"] - 10, EV["POT_LAND"] + 10))
    fl = first(lambda f: spd("BX_snake_head", f) > 0.05, EV["LAUNCH"] - 14, EV["LAUNCH"] + 14)
    add("LAUNCH", "BX_snake_head", "tete > 5 cm/img (derniere image au repos)", None if fl is None else fl - 1)
    xs = lambda f: P("BX_snake_head", f).x
    fp = None
    for f in range(EV["LAUNCH"], EV["CUP_IN"] + 4):
        a, b = xs(f - 1), xs(f)
        if (a - 0.32) * (b - 0.32) <= 0 and a != b:
            fp = f - 1 + (a - 0.32) / (a - b)
    add("PASS", "BX_snake_head", "tete traverse x = 32 cm (image fractionnaire %.2f)" % fp if fp else "tete traverse x = 32 cm", None if fp is None else int(round(fp)))
    cc = lambda f: P("BX_CUP_floor", f)
    inn = lambda f: math.hypot(*(P("BX_snake_head", f) - cc(f))[:2]) < 0.045 and P("BX_snake_head", f).z < cc(f).z + 0.09
    add("CUP_IN", "BX_snake_head", "tete dans l'emprise de la tasse (< 4,5 cm, sous le bord)", first(inn, EV["LAUNCH"], EV["SNAKE_OUT"]))
    add("SNAKE_GONE", "BX_snake_3", "boites serpent masquees", first(lambda f: not vis[f], EV["SNAKE_GONE"] - 14, EV["SNAKE_GONE"] + 14))
    out = dict(n_frames=TT.N, fps=TT.FPS, duration_s=TT.N / TT.FPS, max_box_vs_source_m=drift, events=rows)
    json.dump(out, open(os.path.join(OUT, "boxes_v2_timing.json"), "w"), indent=1)
    print("[MEASURE] derive boite/source (m):", {k: round(v, 6) for k, v in drift.items()})
    for r in rows:
        print("[MEASURE] %-12s EV=%3d mesure=%s delta=%s (%s ; %s)" % (r["event"], r["ev_frame"], r["measured"], r["delta"], r["object"], r["criterion"]))


if __name__ == "__main__":
    main()
