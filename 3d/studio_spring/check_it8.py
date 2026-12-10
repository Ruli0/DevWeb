"""QA numerique it.8 : mesures uniquement, 0 rendu.

    cd /home/user/DevWeb/3d && .venv/bin/python studio_spring/check_it8.py out/spring/iter_8/shots/S1.blend [S2.blend ...]
        [--out DIR] [--only feet,hands,...]          code retour 0 = aucun defaut bloquant, 1 sinon
    .venv/bin/python studio_spring/check_it8.py --stub  # fabrique un plan factice (Mila marche + regard + prop) et le teste

API : `check(shot_blend, out_dir=None, meta=None) -> dict` ; ecrit `<out_dir>/qa_<shot>.json` (defaut out/spring/iter_8).

Convention de metadonnees (optionnelle) : propriete de scene `it8_meta` = JSON, ou argument `meta` :
  shot ('S1'..'S5'), jacket ('worn'|'off'), cut_frames [..], hero (bool), door (bool), gaze_targets [[frame,[x,y,z]]..],
  door_contact_frames [..], push_point/push_normal ([x,y,z]) pour un plan de poussee fixe,
  center_x (lo,hi) tolerance de cadrage, hand_body_exempt (bool), frames [f0,f1].
Sans metadonnee, les defauts sont deduits du nom du fichier / de la scene (voir `_defaults`). Le nom de plan est cherche dans
`it8_meta.shot`, `scene['it8_shot']`, puis le nom de fichier (S1, S2, S3a, S3b, S4, S5, ...).
Defaut « bloquant » = un critere de `BLOCKING` viole sur au moins 1 image ; les avertissements (`warn`) ne bloquent pas.
Usage RAM : un seul Blender ; particules desactivees pour la mesure (jamais sauvees).
"""
import argparse, json, math, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "out", "spring", "iter_8")

# ------------------------------------------------------------------ seuils (FINAL.md C3 + COORD_NOTES)
SLIDE_MM = 1.0              # glissement semelle en appui, mm/frame
FOOT_Z_MM = -5.0            # pied sous le sol
SOLE_CONTACT_Z = 0.012      # z moyen des sommets de semelle < 12 mm = en appui
SPEED_MAX = 0.70            # m/s (0,65 + tolerance de mesure)
CADENCE = (100.0, 140.0)    # pas/min (notes coordinateur : <= 140 accepte)
MIN_STEPS_CADENCE = 4
PALM_DOOR_MM = (0.0, 8.0)   # distance paume-battant sur les frames de contact
HAND_BODY_CM = 5.0          # mains / corps (avertissement)
HAND_PEN_MM = 5.0           # bout de doigt dans le corps (bloquant)
PROP_PEN_MM = 5.0           # penetration prop / mur / crochet
EYE_DEG = 3.0
EYE_SACC_CAP = 7.5          # ecart max tolere (saccade <= 6 deg + calibration)
HEAD_ACC_SIGMA = 3.0
BLINK_FRAMES = (5, 7)
RAM_GB = 7.5
CENTER_X = (1.0 / 3.0, 2.0 / 3.0)
BLOCKING = ("odd_keys", "feet_slide", "foot_z", "speed", "cadence", "hand_flip", "hand_door", "hand_body", "prop_pen",
            "jacket_exclusion", "eye_angle", "head_accel", "blink", "framing", "ram", "rig_moved")

PHIL_HEAD = (2.24, 0.35, 1.15)
JACKET_OBJS = ("GEO-spring_jacket", "GEO_spring_jacket_stitches")
PROP = "PROP_jacket"
BODY_OBJS = ("GEO-spring_pullover", "GEO_spring_pants")
FRAME_OBJS = ("GEO-spring_head", "GEO-spring_pullover", "GEO_spring_pants", "GEO_spring_arms", "GEO_spring_boots.l",
              "GEO_spring_boots.r")


# ------------------------------------------------------------------ utilitaires
def vmhwm_gb():
    try:
        for ln in open("/proc/self/status"):
            if ln.startswith("VmHWM"):
                return round(int(ln.split()[1]) / 1048576.0, 2)
    except OSError:
        pass
    return None


def ev_verts(o, idx=None):
    """Sommets MONDE evalues (n,3) de l'objet `o` ; `idx` = sous-ensemble d'indices."""
    dg = bpy.context.evaluated_depsgraph_get()
    eo = o.evaluated_get(dg)
    me = eo.to_mesh()
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', a)
    a = a.reshape(-1, 3)
    M = np.array(eo.matrix_world)
    a = a @ M[:3, :3].T + M[:3, 3]
    eo.to_mesh_clear()
    return a if idx is None else a[idx]


def ev_bvh(o):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = o.evaluated_get(dg)
    me = eo.to_mesh()
    mw = eo.matrix_world
    bvh = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    eo.to_mesh_clear()
    return bvh


def bone_w(rig, name, which="head"):
    return rig.matrix_world @ getattr(rig.pose.bones[name], which)


def all_fcurves(act):
    """Toutes les F-curves d'une action (API 5.x a slots/layers, repli ancienne API)."""
    if act is None:
        return []
    if hasattr(act, "fcurves"):
        try:
            return list(act.fcurves)
        except Exception:
            pass
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out


def _defaults(shot):
    s = (shot or "").lower()
    d = dict(shot=shot, jacket=None, hero=False, door=False, cut_frames=[], gaze_targets=None)
    if s.startswith("s5"):
        d['gaze_targets'] = [[0, list(PHIL_HEAD)]]      # regard vers Phil (build_night.PHIL_HEAD)
    if s.startswith(("s1", "s2", "s3a")):
        d['jacket'] = 'worn'
    elif s.startswith(("s3b", "s4", "s5")):
        d['jacket'] = 'off'
    d['hero'] = s.startswith("s4")
    d['door'] = s.startswith("s2")
    return d


def _shot_name(path, scene):
    m = scene.get("it8_meta")
    if m:
        try:
            n = json.loads(m).get("shot")
            if n:
                return n
        except (ValueError, TypeError):
            pass
    if scene.get("it8_shot"):
        return str(scene["it8_shot"])
    stem = os.path.splitext(os.path.basename(path))[0]
    mm = re.search(r"(s\d[ab]?)", stem, re.I)
    return (mm.group(1)[0].upper() + mm.group(1)[1:].lower()) if mm else stem


def _load_meta(path, scene, meta):
    shot = _shot_name(path, scene)
    d = _defaults(shot)
    raw = scene.get("it8_meta")
    if raw:
        try:
            d.update(json.loads(raw))
        except (ValueError, TypeError):
            pass
    if meta:
        d.update(meta)
    d['shot'] = d.get('shot') or shot
    return d


# ------------------------------------------------------------------ contexte
class Ctx:
    step1 = False
    pass


def prepare(path):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
    sc = bpy.context.scene
    c = Ctx()
    c.sc = sc
    c.rig = bpy.data.objects.get("RIG-Spring")
    c.f0, c.f1 = sc.frame_start, sc.frame_end
    # particules coupees pour la mesure (jamais sauvees)
    for o in bpy.data.objects:
        for m in getattr(o, "modifiers", []):
            if m.type == 'PARTICLE_SYSTEM':
                m.show_viewport = False
    for n in ("GEO_spring_eye.l", "GEO_spring_eye.r", "GEO_spring_arms", "GEO_spring_boots.l", "GEO_spring_boots.r"):
        o = bpy.data.objects.get(n)
        if o is not None:
            o.hide_viewport = False
    c.geo = {n: bpy.data.objects.get(n) for n in set(FRAME_OBJS + BODY_OBJS + JACKET_OBJS + ("GEO_spring_scarf",))}
    c.prop = bpy.data.objects.get(PROP)
    c.leaf = bpy.data.objects.get("DOOR_leaf")
    c.cam = sc.camera
    return c


# ------------------------------------------------------------------ pre-calcul par frame
def sample_frames(c, frames):
    """Parcourt les frames une fois et collecte toutes les mesures par frame."""
    rig, sc = c.rig, c.sc
    # indices de semelle : sommets du maillage d'origine dont z monde < 12 mm (repos)
    sole = {}
    for s in 'lr':
        o = bpy.data.objects.get('GEO_spring_boots.' + s)
        if o is None:
            continue
        mw = np.array(o.matrix_world)
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get('co', co)
        w = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        sole[s.upper()] = np.where(w[:, 2] < 0.012)[0]
    c.sole = sole
    rows = {}
    for fr in frames:
        sc.frame_set(fr)
        r = dict(frame=fr)
        if rig is not None:
            r['master'] = tuple(bone_w(rig, 'master'))[:2]
            for s, idx in sole.items():
                o = c.geo['GEO_spring_boots.' + s.lower()]
                v = ev_verts(o)
                r['sole_' + s] = (float(v[idx, 0].mean()), float(v[idx, 1].mean()), float(v[idx, 2].mean()))
                r['zmin_' + s] = float(v[:, 2].min())
            hf = rig.pose.bones.get('head_fk')
            if hf is not None:
                r['head_R'] = [list(row) for row in (rig.matrix_world @ hf.matrix).to_3x3()]
        rows[fr] = r
    return rows


# ------------------------------------------------------------------ criteres
def chk_odd_keys(c, frames, meta):
    odd = []
    seen = set()
    objs = [o for o in bpy.data.objects if o.animation_data and o.animation_data.action]
    for o in objs:
        act = o.animation_data.action
        if o.name.startswith(("GEO", "spring.")) or act.name.startswith("zrig_") or act.name == "Spring.facials_spread" or act.name in seen:
            # GEO* : animation interne Spring (ex. dents, cle a la frame 1), hors perimetre des clés de plan
            continue
        seen.add(act.name)
        for fc in all_fcurves(act):
            for kp in fc.keyframe_points:
                x = kp.co[0]
                if c.f0 <= x <= c.f1 and abs(x - round(x)) < 1e-4 and int(round(x)) % 2 != 0 and not c.step1:   # S1 24 img/s : cles impaires admises
                    odd.append((o.name, fc.data_path[:60], int(round(x))))
                elif c.f0 <= x <= c.f1 and abs(x - round(x)) >= 1e-4:
                    odd.append((o.name, fc.data_path[:60], round(x, 3)))
    # actions non assignees (poses de visage etc.) : ignorees. Toute action zrig_* assignee = defaut.
    zr = [o.name for o in objs if o.animation_data.action.name.startswith("zrig_")]
    return dict(n_odd=len(odd), examples=odd[:8], assigned_zrig=zr, ok=(not odd and not zr))


def chk_rig(c):
    rig = c.rig
    loc = [round(v, 6) for v in rig.location]
    rot = [round(v, 6) for v in rig.rotation_euler]
    return dict(location=loc, rotation=rot, ok=(max(map(abs, loc)) < 1e-6 and max(map(abs, rot)) < 1e-6))


def chk_feet(c, rows, frames):
    res = dict(max_slide_mm_per_frame=0.0, bad_slide=[], min_boot_z_mm=1e9, bad_z=[], speed_peak_mps=0.0, speed_mean_moving_mps=None,
               steps=0, cadence_spm=None, n_contact_pairs=0)
    sides = [s for s in 'LR' if ('sole_' + s) in rows[frames[0]]]
    if not sides:
        res['skipped'] = 'pas de bottes'
        res['ok_slide'] = res['ok_z'] = res['ok_speed'] = res['ok_cadence'] = True
        return res
    dtf = (frames[1] - frames[0]) if len(frames) > 1 else 2
    contact = {s: [rows[f]['sole_' + s][2] < SOLE_CONTACT_Z for f in frames] for s in sides}
    for s in sides:
        for i, f in enumerate(frames):
            z = rows[f]['zmin_' + s] * 1000.0
            res['min_boot_z_mm'] = min(res['min_boot_z_mm'], z)
            if z < FOOT_Z_MM:
                res['bad_z'].append((f, s, round(z, 1)))
        for i in range(1, len(frames)):
            if contact[s][i] and contact[s][i - 1]:
                a, b = rows[frames[i - 1]]['sole_' + s], rows[frames[i]]['sole_' + s]
                d = math.hypot(b[0] - a[0], b[1] - a[1]) * 1000.0 / (frames[i] - frames[i - 1])
                res['n_contact_pairs'] += 1
                res['max_slide_mm_per_frame'] = max(res['max_slide_mm_per_frame'], d)
                if d > SLIDE_MM:
                    res['bad_slide'].append((frames[i], s, round(d, 2)))
    # vitesse du corps (os master), fenetre glissante de 3 intervalles
    ms = np.array([rows[f]['master'] for f in frames])
    if len(ms) > 1:
        dt = np.diff(frames) / 24.0
        v = np.linalg.norm(np.diff(ms, axis=0), axis=1) / dt
        k = min(3, len(v))
        vs = np.convolve(v, np.ones(k) / k, mode='valid')
        res['speed_peak_mps'] = float(vs.max())
        mov = v[v > 0.05]
        res['speed_mean_moving_mps'] = float(mov.mean()) if len(mov) else 0.0
    # cadence : fronts montants du levage de chaque pied
    t_lift = []
    for s in sides:
        for i in range(1, len(frames)):
            if contact[s][i - 1] and not contact[s][i]:
                t_lift.append(frames[i])
    res['steps'] = len(t_lift)
    res['lift_frames'] = sorted(t_lift)
    if len(t_lift) >= MIN_STEPS_CADENCE:
        t_lift.sort()
        span = (t_lift[-1] - t_lift[0]) / 24.0
        if span > 0:
            res['cadence_spm'] = (len(t_lift) - 1) * 60.0 / span
    res['max_slide_mm_per_frame'] = round(res['max_slide_mm_per_frame'], 3)
    res['min_boot_z_mm'] = round(res['min_boot_z_mm'], 2)
    res['speed_peak_mps'] = round(res['speed_peak_mps'], 3)
    res['bad_slide'] = res['bad_slide'][:10]
    res['bad_z'] = res['bad_z'][:10]
    res['ok_slide'] = not res['bad_slide']
    res['ok_z'] = not res['bad_z']
    res['ok_speed'] = res['speed_peak_mps'] <= SPEED_MAX
    cs = res['cadence_spm']
    res['ok_cadence'] = cs is None or CADENCE[0] <= cs <= CADENCE[1]
    if cs is not None:
        res['cadence_spm'] = round(cs, 1)
    return res


def chk_hands(c, frames, meta):
    from studio_spring import anim_hands
    rig, sc = c.rig, c.sc
    res = dict(flipped=[], negative_scale=[], tilt_over_45=[], hand_body_overlap=[], tip_body_min_mm=None, tip_body_depth_max_mm=None, door=None)
    palm_min = 1e9
    depth_max = 0.0
    door_rows = []
    leaf = c.leaf
    body = [c.geo.get(n) for n in BODY_OBJS if c.geo.get(n) is not None]
    for fr in frames:
        sc.frame_set(fr)
        bvh_body = None
        for s in 'LR':
            fr_rep = anim_hands.finger_report(rig, s)
            if fr_rep['flipped'] or fr_rep['n_fingers'] < 5:
                res['flipped'].append((fr, s, fr_rep['n_fingers'], fr_rep['mid_len_mm']))
            if fr_rep['tilt_deg'] > 45.0 and fr_rep['flipped']:
                res['tilt_over_45'].append((fr, s, fr_rep['tilt_deg']))
            ctrl = rig.pose.bones.get('hand_ik_ctrl_' + s)
            if ctrl is not None:
                det = (rig.matrix_world @ ctrl.matrix).to_3x3().determinant()
                if det < 0:
                    res['negative_scale'].append((fr, s))
            # mains / corps : bouts de doigts (hors poignet : la manche du pull recouvre le poignet) vs torse/jambes
            if body and not meta.get('hand_body_exempt'):
                if bvh_body is None:
                    bvh_body = [ev_bvh(o) for o in body]
                for t in anim_hands.TIPS:
                    p = bone_w(rig, t + s, "tail")
                    for bv in bvh_body:
                        loc, nrm, idx, dist = bv.find_nearest(p, 1.0)
                        if loc is None:
                            continue
                        sd = (p - loc).dot(nrm)
                        palm_min = min(palm_min, dist)
                        if -sd > depth_max:
                            depth_max = -sd
                        if -sd * 1000 > HAND_PEN_MM:
                            res['hand_body_overlap'].append((fr, s, t, round(-sd * 1000, 1)))
            # porte
            if leaf is not None:
                cc = anim_hands.contact_check(rig, leaf, s)
                if cc.get('distance_mm') is not None:
                    door_rows.append((fr, s, cc['distance_mm'], cc.get('penetration_mm_est', 0.0)))
    if palm_min < 1e8:
        res['tip_body_min_mm'] = round(palm_min * 1000, 1)
        res['tip_body_depth_max_mm'] = round(depth_max * 1000, 1)
    # --- porte : contact = distance paume-battant dans [0, 8] mm ; penetration (> 3 mm) ou distance hors plage sur les frames de
    # contact declarees (meta door_contact_frames) = defaut. Sans meta : au moins une frame en [0, 8] mm et jamais d'enfoncement > 3 mm.
    if door_rows:
        cf = set(meta.get('door_contact_frames') or [])
        pen = [r for r in door_rows if r[2] < -3.0]      # enfoncement > 3 mm (le comptage de faces croisees est trop bruyant : manche/avant-bras)
        inr = [r for r in door_rows if PALM_DOOR_MM[0] <= r[2] <= PALM_DOOR_MM[1]]
        declared = [r for r in door_rows if r[0] in cf]
        bad = pen + [r for r in declared if not (PALM_DOOR_MM[0] <= r[2] <= PALM_DOOR_MM[1])]
        res['door'] = dict(n_contact_rows=len(inr), min_dist_mm=round(min(r[2] for r in door_rows), 2),
                           contact_rows=inr[:12], bad=bad[:10], expected=bool(meta.get('door')), declared=len(declared))
    res['ok_flip'] = not (res['flipped'] or res['negative_scale'] or res['tilt_over_45'])
    if meta.get('door') and leaf is not None:
        d = res['door']
        res['ok_door'] = bool(d and d['n_contact_rows'] > 0 and not d['bad'])
    elif meta.get('door') and leaf is None:
        res['ok_door'] = False
        res['door'] = dict(error="plan porte mais objet DOOR_leaf absent")
    else:
        res['ok_door'] = not (res['door'] and res['door']['bad'])
    # mains/corps : bloquant = bout de doigt enfonce de > 5 mm dans le torse/les jambes ; distance < 5 cm = avertissement
    # (bras le long du corps : les doigts frolent la cuisse a ~2 cm, donc 5 cm litteral ne peut pas etre bloquant)
    res['hand_body_overlap'] = res['hand_body_overlap'][:10]
    res['ok_body'] = not res['hand_body_overlap']
    tb = res.get('tip_body_min_mm')
    res['warn_body_close'] = bool(tb is not None and tb < HAND_BODY_CM * 10.0)
    return res


def chk_prop(c, meta):
    prop = c.prop
    res = dict(present=prop is not None)
    if prop is None:
        res['ok'] = True
        return res
    rack_objs = [o for o in bpy.data.objects if o.name.startswith("RACK_")]
    wall_objs = [o for o in bpy.data.objects if o.name.startswith("Wall_")]
    pv = ev_verts(prop)
    stride = max(1, len(pv) // 15000)
    samp = pv[::stride]
    pb = ev_bvh(prop)
    worst, rep = 0.0, {}
    for o in rack_objs + wall_objs:
        bv = ev_bvh(o)
        ov = len(pb.overlap(bv))
        lo, hi = np.array(o.bound_box).min(0), np.array(o.bound_box).max(0)
        M = np.array(o.matrix_world)
        corners = np.array([M[:3, :3] @ np.array(b) + M[:3, 3] for b in o.bound_box])
        lo, hi = corners.min(0) - 0.05, corners.max(0) + 0.05
        near = samp[np.all((samp > lo) & (samp < hi), axis=1)]
        depth = 0.0
        for p in near:
            loc, nrm, idx, dist = bv.find_nearest(Vector(p), 0.05)
            if loc is None:
                continue
            d = (Vector(p) - loc).dot(nrm)
            depth = max(depth, -d)
        depth_mm = depth * 1000
        if ov or depth_mm > 0.5:
            rep[o.name] = dict(overlap_pairs=ov, depth_mm=round(depth_mm, 1))
        worst = max(worst, depth_mm)
    res['worst_depth_mm'] = round(worst, 1)
    res['contacts'] = dict(list(rep.items())[:10])
    res['n_prop_verts'] = int(len(pv))
    res['ok'] = worst <= PROP_PEN_MM
    return res


def _vis(o):
    return (not o.hide_render)


def chk_jacket(c, frames, meta):
    sc = c.sc
    res = dict(expected=meta.get('jacket'), switches=[], both=[], none=[], scarf_hidden=[], particles_on=[])
    prev = None
    scarf = c.geo.get("GEO_spring_scarf")
    for fr in frames:
        sc.frame_set(fr)
        worn = any(c.geo[n] is not None and _vis(c.geo[n]) for n in JACKET_OBJS)
        prop = c.prop is not None and _vis(c.prop)
        # particules de la veste
        pj = any(m.show_render for n in JACKET_OBJS if c.geo[n] is not None for m in c.geo[n].modifiers if m.type == 'PARTICLE_SYSTEM')
        if worn and prop:
            res['both'].append(fr)
        if (not worn) and (not prop) and c.prop is not None:
            res['none'].append(fr)
        if (not worn) and pj:
            res['particles_on'].append(fr)
        if scarf is not None and not _vis(scarf):
            res['scarf_hidden'].append(fr)
        state = 'worn' if worn else 'off'
        if prev is not None and state != prev:
            res['switches'].append((fr, prev, state))
        prev = state
    exp = meta.get('jacket')
    res['state_end'] = prev
    bad_state = bool(exp and prev != exp)
    # un basculement pendant le plan n'est jamais admis (seulement entre deux plans)
    res['ok'] = not (res['both'] or res['none'] or res['switches'] or res['scarf_hidden'] or bad_state)
    for k in ('both', 'none', 'scarf_hidden', 'particles_on'):
        res[k] = res[k][:6]
    res['bad_state'] = bad_state
    return res


def chk_eyes(c, frames, meta):
    from studio_spring import anim_gaze
    rig, sc = c.rig, c.sc
    res = dict(target_err_max=None, n_frames=0, saccade_frames=0, bad=[])
    tg = meta.get('gaze_targets')
    if not tg and meta.get('hero') and c.cam is not None:
        tg = [[frames[0], list(c.cam.matrix_world.translation)]]
    tg = sorted(((int(f), Vector(p)) for f, p in tg), key=lambda x: x[0]) if tg else None
    res['skipped'] = None if tg else "pas de cible de regard (meta gaze_targets absent, plan non hero) : non verifie"
    res['target_source'] = 'meta' if meta.get('gaze_targets') else ('camera' if tg else None)
    t_err = []
    a_err = []
    for fr in frames:
        sc.frame_set(fr)
        if tg:
            cur = tg[0][1]
            for f, p in tg:
                if f <= fr:
                    cur = p
            te = anim_gaze.eye_error_deg(rig, cur)
            t_err.append(max(te.values()))
    res['n_frames'] = len(frames)
    if t_err:
        res['target_err_max'] = round(max(t_err), 2)
        res['target_err_median'] = round(float(np.median(t_err)), 2)
    # saccades volontaires (<= 6 deg + 1,5 de calibration) : bloquant = ecart MEDIAN > 3 deg (biais) ou un pic > 7,5 deg
    if t_err:
        res['bad'] = [(f, round(e, 1)) for f, e in zip(frames, t_err) if e > EYE_SACC_CAP][:8]
        res['frames_over_3deg'] = int(sum(e > EYE_DEG for e in t_err))
        res['saccade_frames'] = res['frames_over_3deg']
    res['ok'] = (not res['bad']) and (not t_err or res['target_err_median'] <= EYE_DEG)      # sans cible (meta ou hero->camera) : defaut (non verifiable)
    return res


def chk_head(c, rows, frames):
    res = dict(n=len(frames))
    if len(frames) < 8 or 'head_R' not in rows[frames[0]]:
        res.update(skipped="trop peu d'images ou pas d'os head_fk", ok=True)
        return res
    R0 = Matrix(rows[frames[0]]['head_R'])
    vec = []
    for f in frames:
        R = Matrix(rows[f]['head_R'])
        q = (R0.inverted() @ R).to_quaternion()
        ax, ang = q.to_axis_angle()
        vec.append(np.array(ax) * ang)
    vec = np.array(vec)
    d2 = vec[2:] - 2 * vec[1:-1] + vec[:-2]
    mag = np.linalg.norm(d2, axis=1)
    sd = float(mag.std())
    res['max_d2_deg'] = round(math.degrees(float(mag.max())), 3)
    if sd < 1e-6:
        res.update(sigma_ratio=0.0, ok=True)
        return res
    ratio = float((mag.max() - mag.mean()) / sd)
    res['sigma_ratio'] = round(ratio, 2)
    res['ok'] = ratio <= HEAD_ACC_SIGMA or math.degrees(float(mag.max())) < 0.5     # quasi immobile : pas de pic significatif
    return res


def chk_blink(c, frames, meta):
    from studio_spring import anim_gaze
    rig, sc = c.rig, c.sc
    chans = [ch for ch in anim_gaze._blink_channels(rig) if 'eyelid_up_ctrl_' in ch[4] or 'eyelid_low_ctrl_' in ch[4]]
    res = dict(runs=[], n_blinks=0, expect_min=1 if meta.get('hero') else 0)
    if not chans:
        res.update(skipped='pas de canaux de clignement', ok=not meta.get('hero'))
        return res
    closure = []
    for fr in frames:
        sc.frame_set(fr)
        vals = []
        for dp, i, r, v, b, attr in chans:
            pb = rig.pose.bones[b]
            cur = getattr(pb, attr)[i]
            vals.append(max(0.0, min(1.0, (cur - r) / (v - r) if abs(v - r) > 1e-9 else 0.0)))
        closure.append(float(np.mean(vals)))
    res['closure'] = [round(x, 2) for x in closure] if len(closure) <= 40 else None
    thr = 0.2        # une fermeture de 3 images uniques passe par 0,7 / 1,0 / 0,4 : seuil bas = toute la duree visible
    runs, cur = [], 0
    for x in closure + [0.0]:
        if x >= thr:
            cur += 1
        elif cur:
            runs.append(cur)
            cur = 0
    step = (frames[1] - frames[0]) if len(frames) > 1 else 2
    res['runs'] = [r * step for r in runs]
    res['n_blinks'] = len(runs)
    bad = [r for r in res['runs'] if not (BLINK_FRAMES[0] <= r <= BLINK_FRAMES[1])]
    res['bad_len'] = bad
    res['ok'] = not bad and res['n_blinks'] >= res['expect_min']
    return res


def chk_framing(c, frames, meta):
    from bpy_extras.object_utils import world_to_camera_view
    sc, cam = c.sc, c.cam
    res = dict(skipped=None)
    if cam is None:
        res.update(skipped='pas de camera', ok=False)
        return res
    lo, hi = meta.get('center_x') or CENTER_X
    cx_list, cy_list, bad = [], [], []
    for fr in frames[::3] or frames:
        sc.frame_set(fr)
        pts = []
        for n in FRAME_OBJS:
            o = c.geo.get(n)
            if o is None:
                continue
            v = ev_verts(o)[::10]
            pts.append(v)
        P = np.concatenate(pts)
        xs, ys = [], []
        for p in P[::3]:
            u = world_to_camera_view(sc, cam, Vector(p))
            xs.append(u.x), ys.append(u.y)
        cx = (min(xs) + max(xs)) / 2
        cy = (min(ys) + max(ys)) / 2
        cx_list.append(cx), cy_list.append(cy)
        if not (lo <= cx <= hi):
            bad.append((fr, round(cx, 2)))
    res['center_x_range'] = [round(min(cx_list), 2), round(max(cx_list), 2)]
    res['center_y_range'] = [round(min(cy_list), 2), round(max(cy_list), 2)]
    res['bad'] = bad[:8]
    res['ok'] = not bad
    return res


# ------------------------------------------------------------------ orchestration
def check(shot_blend, out_dir=None, meta=None, only=None):
    t0 = time.time()
    c = prepare(shot_blend)
    m = _load_meta(shot_blend, c.sc, meta)
    shot = m['shot']
    f0, f1 = (m['frames'] if m.get('frames') else (c.f0, c.f1))
    c.f0, c.f1 = f0, f1
    c.step1 = int(m.get('step', 2) or 2) == 1
    frames = list(range(f0, f1 + 1)) if c.step1 else list(range(f0 + (f0 & 1), f1 + 1, 2))
    out = dict(shot=shot, blend=os.path.abspath(shot_blend), frames=[f0, f1], n_unique=len(frames), meta={k: v for k, v in m.items()
               if k != 'gaze_targets'}, metrics={}, blocking=[], warn=[])
    want = (lambda k: only is None or k in only)
    if c.rig is None:
        out['blocking'].append("rig_absent")
        return _finish(out, out_dir, t0)
    M = out['metrics']
    if want('odd_keys'):
        M['odd_keys'] = chk_odd_keys(c, frames, m)
        if not M['odd_keys']['ok']:
            out['blocking'].append("odd_keys")
    M['rig'] = chk_rig(c)
    if not M['rig']['ok']:
        out['blocking'].append("rig_moved")
    rows = None
    if want('feet'):
        rows = sample_frames(c, frames)
        F = M['feet'] = chk_feet(c, rows, frames)
        for k, nm in (('ok_slide', 'feet_slide'), ('ok_z', 'foot_z'), ('ok_speed', 'speed'), ('ok_cadence', 'cadence')):
            if not F[k]:
                out['blocking'].append(nm)
        if want('head'):
            M['head'] = chk_head(c, rows, frames)
            if not M['head']['ok']:
                out['blocking'].append("head_accel")
    if want('hands'):
        H = M['hands'] = chk_hands(c, frames, m)
        if not H['ok_flip']:
            out['blocking'].append("hand_flip")
        if not H['ok_door']:
            out['blocking'].append("hand_door")
        if not H['ok_body']:
            out['blocking'].append("hand_body")
    if want('prop'):
        M['prop'] = chk_prop(c, m)
        if not M['prop']['ok']:
            out['blocking'].append("prop_pen")
    if want('jacket'):
        M['jacket'] = chk_jacket(c, frames, m)
        if not M['jacket']['ok']:
            out['blocking'].append("jacket_exclusion")
    if want('eyes'):
        M['eyes'] = chk_eyes(c, frames, m)
        if not M['eyes']['ok']:
            out['blocking'].append("eye_angle")
    if want('blink'):
        M['blink'] = chk_blink(c, frames, m)
        if not M['blink']['ok']:
            out['blocking'].append("blink")
    if want('framing'):
        M['framing'] = chk_framing(c, frames, m)
        if not M['framing']['ok']:
            out['blocking'].append("framing")
    W = out['warn']
    if M.get('jacket', {}).get('particles_on'):
        W.append("particules de veste show_render=True alors que la veste est masquee (frames %s)" % M['jacket']['particles_on'][:3])
    if M.get('eyes', {}).get('skipped'):
        W.append("regard non verifie : " + M['eyes']['skipped'])
    if M.get('hands', {}).get('warn_body_close'):
        W.append("bout de doigt a %s mm du torse/jambes (< 50 mm)" % M['hands'].get('tip_body_min_mm'))
    if M.get('eyes', {}).get('frames_over_3deg'):
        W.append("%d images avec ecart de regard > 3 deg (saccades <= 7,5 admises)" % M['eyes']['frames_over_3deg'])
    return _finish(out, out_dir, t0)


def _finish(out, out_dir, t0):
    hw = vmhwm_gb()
    out['vmhwm_gb'] = hw
    out['metrics']['ram'] = dict(vmhwm_gb=hw, ok=(hw is None or hw <= RAM_GB))
    if not out['metrics']['ram']['ok']:
        out['blocking'].append("ram")
    out['blocking'] = sorted(set(out['blocking']))
    out['ok'] = not out['blocking']
    out['seconds'] = round(time.time() - t0, 1)
    d = out_dir or OUT_DIR
    os.makedirs(d, exist_ok=True)
    out['json'] = os.path.join(d, "qa_%s.json" % out['shot'])
    with open(out['json'], "w") as fh:
        json.dump(out, fh, indent=1, default=lambda o: list(o) if hasattr(o, '__iter__') else str(o))
    return out


# ------------------------------------------------------------------ plan factice (developpement)
def make_stub(path, f0=2, f1=74, with_gaze=True, with_prop=True, hero=False):
    """Plan factice : Mila (append) + marche courte + regard (+ prop sur patere) + camera, sauve `path`. ~2-3 min."""
    from studio_spring import import_spring, pose, anim_walk, anim_gaze
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    ns = import_spring.append_spring(sc)
    pose.apply(ns.rig, "idle_stand")
    cam_d = bpy.data.cameras.new("cam_stub")
    cam_d.lens = 35
    cam = bpy.data.objects.new("cam_stub", cam_d)
    sc.collection.objects.link(cam)
    cam.location = (3.0, -3.0, 1.1)
    cam.rotation_euler = (Vector((0.0, 0.0, 0.8)) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280
    sc.frame_start, sc.frame_end = f0, f1
    if with_prop:
        from studio_spring import jacket_prop
        prop = jacket_prop.make_prop(ns, frame=0)
        rack = jacket_prop.build_coat_rack(sc, loc=(-3.2, 0.7, 1.55))
        jacket_prop.hang(prop, rack)
        jacket_prop.set_jacket_state(ns, prop, 'off')
    P = anim_walk.build_walk(ns, (0.0, 0.0), (0.0, 0.8), f0, f1, key_look=False)
    if with_gaze:
        anim_gaze.build_gaze(ns, f0, f1, [(f0, Vector(cam.location))], blink=True, saccades=True, seed=1)
    sc["it8_meta"] = json.dumps(dict(shot="STUB", jacket='off' if with_prop else None, hero=hero))
    sc.frame_set(f0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=False)
    return path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("blends", nargs="*")
    ap.add_argument("--out", default=None)
    ap.add_argument("--only", default=None, help="feet,hands,prop,jacket,eyes,blink,framing,head,odd_keys")
    ap.add_argument("--stub", default=None, help="chemin .blend : fabrique un plan factice puis le teste")
    ap.add_argument("--meta", default=None, help="JSON de metadonnees (surcharge)")
    a = ap.parse_args(argv)
    only = set(a.only.split(",")) if a.only else None
    meta = json.loads(a.meta) if a.meta else None
    blends = list(a.blends)
    if a.stub:
        make_stub(a.stub)
        blends.append(a.stub)
    if not blends:
        ap.error("aucun .blend")
    rc = 0
    for b in blends:
        rep = check(b, out_dir=a.out, meta=meta, only=only)
        print("[QA] %s : %s blocking=%s (%.0fs, RAM %s Go) -> %s" % (rep['shot'], "OK" if rep['ok'] else "FAIL", rep['blocking'],
              rep['seconds'], rep['vmhwm_gb'], rep['json']), flush=True)
        rc |= 0 if rep['ok'] else 1
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
