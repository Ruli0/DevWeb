"""Regard de Mila (it.8) : unique proprietaire de l'os `look` (et de look_L / look_R, cibles des deux yeux).

build_gaze(ns, f0, f1, targets=[(frame, world_pt), ...], blink=True, saccades=True, head_follow=0.5, seed=0) -> dict

Principe (1 seul controle `look` pilote la tete ET les yeux dans le rig) :
  * `look`   = point de visee de la TETE : direction du corps tournee de `head_follow` x l'angle vers la cible (lacet <= 45 deg),
               filtree (2 filtres du 1er ordre en cascade => pas de pic d'acceleration).
  * `look_L`/`look_R` (enfants de `look`, repris en monde) = point de visee des YEUX : la cible exacte (+ micro-saccade),
               les deux yeux convergent sur le meme point ; sauts instantanes = saccades.
Toutes les cles sont sur frames PAIRES, interpolation CONSTANTE.  Les clignements utilisent la pose « Blink » de face_speak
(5-7 frames : 3 images uniques) ; si on utilise ce module avec blink=True, appeler anim_speak.build_speech(blinks=False).
Ordre d'application dans build_night : walk(key_look=False) -> speak -> smile -> hands/scene -> gaze EN DERNIER.

GAZE_BIAS (recalibre it.8) : le rig a un regard divergent (~ +-3,7 deg, contrainte Transformation_NOREP) et sur-tourne les yeux
(~ +30 % du lacet relatif), mesure sur le maillage de la pupille (materiau 2 de GEO_spring_eye.*).  Au lieu d'un biais constant,
build_gaze corrige en boucle fermee (calibrate=True : 2 iterations par oeil et par frame) ; l'ecart pupille->cible residuel est
dans info['eye_err'] (cible < 3 deg) ; `eye_error_deg` le re-mesure sur la frame courante.
"""
import math
import random
import numpy as np
import bpy
from mathutils import Vector, Matrix

try:
    from . import pose, face_speak
except ImportError:
    from studio_spring import pose, face_speak

HEAD_YAW_MAX = 45.0
HEAD_PITCH_MAX = 20.0
EYE_SACC_MAX = 12.0           # amplitude max des saccades (deg)
EYE_YAW_MAX = 26.0            # it.9 : yeux relatifs a la TETE (bug yeux blancs : pupille derriere le globe)
EYE_PITCH_MAX = 16.0
EYE_TOTAL_MAX = 26.0          # angle total oeil/tete (yaw+pitch combines) : mesure < 30 deg partout
FIX_DIST_MIN = 2.5           # it.11 : distance mini du point de fixation commun (m)
IGNORE_TARGET_DEG = 70.0      # cible a > 70 deg du corps : regard devant
LOOK_BONES = ('look', 'look_L', 'look_R')
EYE_OBJS = ('GEO_spring_eye.', 'GEO_spring_eye_cornea')


# ---------------------------------------------------------------- geometrie
def _rigw(rig):
    return rig.matrix_world


def _eye_mid(rig):
    pts = [(_rigw(rig) @ rig.pose.bones['eye_def_' + s].matrix).translation for s in 'LR']
    return (pts[0] + pts[1]) * 0.5


def _body_forward(rig):
    """Direction avant du corps (monde, horizontale) d'apres l'os `master` (repos : -Y)."""
    b = rig.pose.bones['master']
    rest = rig.data.bones['master'].matrix_local
    M = _rigw(rig) @ b.matrix @ rest.inverted()
    v = M.to_3x3() @ Vector((0.0, -1.0, 0.0))
    v.z = 0.0
    return v.normalized() if v.length > 1e-6 else Vector((0.0, -1.0, 0.0))


def _yaw(v):
    return math.degrees(math.atan2(v.x, -v.y))


def _pitch(v):
    return math.degrees(math.asin(max(-1.0, min(1.0, v.normalized().z))))


def _dir(yaw_deg, pitch_deg):
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    return Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))


def _head_frame(rig):
    """(forward, up, right) monde de la TETE (os head_def_1), orthonormes ; repos : avant = -Y rig, haut = +Z rig."""
    rest = rig.data.bones['head_def_1'].matrix_local.to_3x3().inverted()
    H = (_rigw(rig) @ rig.pose.bones['head_def_1'].matrix).to_3x3()
    f = (H @ (rest @ Vector((0.0, -1.0, 0.0)))).normalized()
    u0 = (H @ (rest @ Vector((0.0, 0.0, 1.0)))).normalized()
    r = f.cross(u0).normalized()
    u = r.cross(f).normalized()
    return f, u, r


def _head_rel(rig, v):
    """Angles (yaw, pitch) deg de la direction monde v dans le repere de la tete."""
    f, u, r = _head_frame(rig)
    v = v.normalized()
    return math.degrees(math.atan2(v.dot(r), v.dot(f))), math.degrees(math.asin(max(-1.0, min(1.0, v.dot(u)))))


def _head_dir(rig, yaw, pit):
    f, u, r = _head_frame(rig)
    y, p = math.radians(yaw), math.radians(pit)
    return (f * math.cos(y) * math.cos(p) + r * math.sin(y) * math.cos(p) + u * math.sin(p)).normalized()


def _wrap(a):
    return (a + 180.0) % 360.0 - 180.0


def _set_world_loc(rig, bone, p):
    m = (_rigw(rig) @ rig.pose.bones[bone].matrix).copy()
    m.translation = p
    pose.set_bone_world(rig, bone, m)


def _key_loc(rig, bone, frame):
    rig.keyframe_insert(data_path='pose.bones["%s"].location' % bone, frame=frame, group=bone)


def _constant(rig, bones):
    ad = rig.animation_data
    if not ad or not ad.action:
        return
    for layer in ad.action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    if any(('"%s"' % b) in fc.data_path for b in bones):
                        for kp in fc.keyframe_points:
                            kp.interpolation = 'CONSTANT'
                        fc.update()


def _eye_mesh(side):
    ob = bpy.data.objects['GEO_spring_eye.' + side.lower()]
    dg = bpy.context.evaluated_depsgraph_get()
    eo = ob.evaluated_get(dg)
    me = eo.to_mesh()
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', a)
    a = a.reshape(-1, 3)
    M = np.array(eo.matrix_world)
    a = a @ M[:3, :3].T + M[:3, 3]
    pm = np.array([p.material_index for p in me.polygons])
    idx = np.unique(np.concatenate([list(me.polygons[i].vertices) for i in np.where(pm == 2)[0]]))   # materiau 2 = pupille
    out = (Vector(a.mean(0)), Vector(a[idx].mean(0)))
    eo.to_mesh_clear()
    return out


def _eye_center(side):
    return _eye_mesh(side)[0]


def _pupil_angles(side):
    c, p = _eye_mesh(side)
    v = p - c
    return _yaw(v), _pitch(v)


# ---------------------------------------------------------------- clignements
def _blink_channels(rig):
    face_speak._load()
    out = []
    for dp, i, v in face_speak._CACHE['Blink']:
        r = face_speak._REST[(dp, i)]
        b = dp.split('"')[1]
        if abs(v - r) > 1e-6 and b in rig.pose.bones:
            out.append((dp, i, r, v, b, dp.rsplit('.', 1)[1]))
    return out


def blink_schedule(f0, f1, rng, mean_gap_s=3.2, first_s=None, force_first=True):
    """Frames paires de debut de clignement (1 par ~3 s ; >= 1 si le plan dure >= 1,2 s)."""
    n = f1 - f0
    out = []
    t = first_s if first_s is not None else rng.uniform(0.5, 1.0)
    while f0 + int(round(t * 12)) * 2 + 6 <= f1 - 2:
        out.append(f0 + int(round(t * 12)) * 2)
        t += rng.uniform(0.8, 1.3) * mean_gap_s
    if not out and force_first and n >= 10:
        out.append(f0 + max(2, ((n // 2 - 3) // 2) * 2))
    return out


BLINK_W = (0.7, 1.0, 0.4)      # 3 images uniques (6 frames) : fermeture, ferme, reouverture


def _key_blinks(rig, starts, f0, f1):
    ch = _blink_channels(rig)
    face_speak._load()
    sched = {f0: 0.0}
    for s in starts:
        for k, w in enumerate(BLINK_W):
            sched[s + 2 * k] = w
        sched[s + 6] = 0.0
    for fr in sorted(sched):
        w = sched[fr]
        for dp, i, r, v, b, prop in ch:
            face_speak._set(rig, dp, i, r + (v - r) * w)
        for b, prop in sorted({(c[4], c[5]) for c in ch}):
            rig.keyframe_insert(data_path='pose.bones["%s"].%s' % (b, prop), frame=fr, group=b)
    for dp, i, r, v, b, prop in ch:                    # remet au repos
        face_speak._set(rig, dp, i, r)
    return sorted({c[4] for c in ch})


# ---------------------------------------------------------------- principal
def _box(vals, r):
    n = len(vals)
    return [sum(vals[min(max(i + k, 0), n - 1)] for k in range(-r, r + 1)) / (2 * r + 1) for i in range(n)]


def _lowpass2(vals, alpha):
    out, a, b = [], vals[0], vals[0]
    for v in vals:
        a += (v - a) * alpha
        b += (a - b) * alpha
        out.append(b)
    return out


def build_gaze(ns, f0, f1, targets, blink=True, saccades=True, head_follow=0.5, seed=0, scene=None,
               head_tau_s=0.22, sacc_amp_deg=6.0, calibrate=True, calibrate_iter=2):
    rig = ns.rig if hasattr(ns, 'rig') else ns
    sc = scene or bpy.context.scene
    rng = random.Random(seed)
    f0 += f0 & 1
    f1 -= f1 & 1
    frames = list(range(f0, f1 + 1, 2))
    # it.11 (2e passe) : gros plans (camera < 3 m) => clamp yeux 20 deg ; point de fixation commun >= 2,5 m (pas de strabisme convergent)
    eye_yaw_max, eye_pit_max, eye_tot_max = EYE_YAW_MAX, EYE_PITCH_MAX, EYE_TOTAL_MAX
    try:
        cam = sc.camera
        if cam is not None and (cam.matrix_world.translation - _eye_mid(rig)).length < 3.0:
            eye_yaw_max, eye_pit_max, eye_tot_max = 20.0, 14.0, 20.0
    except Exception:
        pass
    targets = sorted(((int(f), Vector(p)) for f, p in targets), key=lambda x: x[0])
    hidden = []
    for o in getattr(ns, 'geo_objs', []):
        if o.name.startswith(EYE_OBJS):
            o.hide_viewport = False
        elif not o.hide_viewport:
            o.hide_viewport = True
            hidden.append(o)
    ad = rig.animation_data_create()
    if ad.action is None:                               # creer une action par une cle neutre sur look
        pass
    for b_ in ('pupil_ctrl_L', 'pupil_ctrl_R', 'iris_ctrl_L', 'iris_ctrl_R'):   # it.11 : pupilles/iris de meme taille (repos 1.0 impose)
        if b_ in rig.pose.bones:
            rig.pose.bones[b_].scale = (1.0, 1.0, 1.0)
    # ---- 1) etat du corps a chaque frame (frame_set : poses de marche deja cles)
    mid, fwd = {}, {}
    for fr in frames:
        sc.frame_set(fr)
        mid[fr] = _eye_mid(rig)
        fwd[fr] = _body_forward(rig)

    def tgt_at(fr):
        cur = targets[0][1]
        for f, p in targets:
            if f <= fr:
                cur = p
        v = cur - mid[fr]                                   # it.9 : cible trop loin derriere/cote => regard devant
        if abs(_wrap(_yaw(v) - _yaw(fwd[fr]))) > IGNORE_TARGET_DEG:
            return mid[fr] + fwd[fr] * max(v.length, 0.5)
        return cur

    # ---- 2) saccades des yeux (offsets angulaires tenus), sauts instantanes aux changements de cible
    sacc = {}
    if saccades:
        t = rng.uniform(0.4, 1.0)
        yaw_o, pit_o = 0.0, 0.0
        nxt = f0 + int(round(t * 12)) * 2
        for fr in frames:
            if fr >= nxt:
                a = min(sacc_amp_deg, EYE_SACC_MAX)
                yaw_o = rng.uniform(-a, a)
                pit_o = rng.uniform(-0.5 * a, 0.5 * a)
                nxt = fr + int(round(rng.uniform(0.6, 2.0) * 12)) * 2
            sacc[fr] = (yaw_o, pit_o)
    else:
        sacc = {fr: (0.0, 0.0) for fr in frames}
    # ---- 3) cible tete (angles relatifs au corps), filtree
    h_yaw, h_pit, dists = [], [], []
    for fr in frames:
        T = tgt_at(fr)
        v = T - mid[fr]
        dists.append(max(v.length, 0.25))
        dyaw = _wrap(_yaw(v) - _yaw(fwd[fr]))
        dpit = _pitch(v) - 0.0
        h_yaw.append(max(-HEAD_YAW_MAX, min(HEAD_YAW_MAX, head_follow * dyaw)))
        h_pit.append(max(-HEAD_PITCH_MAX, min(HEAD_PITCH_MAX, head_follow * dpit)))
    alpha = 1.0 - math.exp(-(1.0 / 12.0) / head_tau_s)
    h_yaw = _lowpass2(_box(_box(h_yaw, 3), 3), alpha)
    h_pit = _lowpass2(_box(_box(h_pit, 3), 3), alpha)
    # ---- 4) cles (avec correction en boucle fermee : direction reelle de la pupille mesuree sur le maillage de l'oeil)
    eye_err = []
    eye_rel = []
    for i, fr in enumerate(frames):
        sc.frame_set(fr)
        T = tgt_at(fr)
        yb = _yaw(fwd[fr])
        Hp = mid[fr] + _dir(yb + h_yaw[i], h_pit[i]) * dists[i]
        v = T - mid[fr]
        so = sacc[fr]
        _set_world_loc(rig, 'look', Hp)
        bpy.context.view_layer.update()
        # it.11 (defaut 20, strabisme) : UN SEUL point de fixation P pour les deux yeux. Direction cyclope clampee (tete, saccade incluse),
        # puis P = milieu des yeux + direction x distance ; chaque oeil vise P (convergence naturelle, jamais un oeil clampe et pas l'autre).
        cL, cR = _eye_center('L'), _eye_center('R')
        cm = (cL + cR) * 0.5
        my, mp = _head_rel(rig, T - cm)
        my = max(-eye_yaw_max, min(eye_yaw_max, my + so[0]))
        mp = max(-eye_pit_max, min(eye_pit_max, mp + so[1]))
        mt = math.hypot(my, mp)
        if mt > eye_tot_max:
            my, mp = my * eye_tot_max / mt, mp * eye_tot_max / mt
        Pfix = cm + _head_dir(rig, my, mp) * max((T - cm).length, FIX_DIST_MIN)
        for s_ in 'LR':
            c = _eye_center(s_)
            want = (Pfix - c)                                # direction voulue = point de fixation commun
            # it.9 : clamp relatif a la tete (saccade incluse) ; w_yaw/w_pit = direction monde clampee
            hy, hp = _head_rel(rig, want)
            hy = max(-eye_yaw_max - 2.0, min(eye_yaw_max + 2.0, hy))
            hp = max(-eye_pit_max - 2.0, min(eye_pit_max + 2.0, hp))
            tot = math.hypot(hy, hp)
            if tot > eye_tot_max:
                hy, hp = hy * eye_tot_max / tot, hp * eye_tot_max / tot
            wd = _head_dir(rig, hy, hp)
            w_yaw, w_pit = _yaw(wd), _pitch(wd)
            a_yaw, a_pit = w_yaw, w_pit                       # direction de visee de l'os
            for it in range(calibrate_iter + 1):
                _set_world_loc(rig, 'look_' + s_, c + _dir(a_yaw, a_pit) * dists[i])
                bpy.context.view_layer.update()
                if it == calibrate_iter or not calibrate:
                    break
                py, pp = _pupil_angles(s_)
                a_yaw -= _wrap(py - w_yaw)
                a_pit -= (pp - w_pit)
                ry, rp = _head_rel(rig, _dir(a_yaw, a_pit))      # la correction reste dans le clamp tete
                tt = math.hypot(ry, rp)
                if tt > eye_tot_max + 1.0:
                    k = (eye_tot_max + 1.0) / tt
                    wd2 = _head_dir(rig, ry * k, rp * k)
                    a_yaw, a_pit = _yaw(wd2), _pitch(wd2)
            if calibrate:
                py, pp = _pupil_angles(s_)
                # (frame, oeil, ecart pupille->visee voulue (saccade incluse), ecart pupille->cible nominale) en deg
                eye_err.append((fr, s_, round(math.hypot(_wrap(py - w_yaw), pp - w_pit), 2),
                                round(math.hypot(_wrap(py - _yaw(want)), pp - _pitch(want)), 2)))
                pc, pv = _eye_mesh(s_)
                eye_rel.append((fr, s_, round(math.degrees(math.acos(max(-1, min(1, _head_frame(rig)[0].dot((pv - pc).normalized()))))), 1)))
        for b in LOOK_BONES:
            _key_loc(rig, b, fr)
    _constant(rig, LOOK_BONES)
    blinks = []
    if blink:
        blinks = blink_schedule(f0, f1, rng)
        touched = _key_blinks(rig, blinks, f0, f1)
        _constant(rig, touched)
    for o in hidden:
        o.hide_viewport = False
    sc.frame_set(f0)
    return dict(f0=f0, f1=f1, frames=frames, blinks=blinks, head_yaw=h_yaw, head_pitch=h_pit,
                saccades=sorted({fr for fr in frames[1:] if sacc[fr] != sacc[frames[frames.index(fr) - 1]]}),
                sacc=sacc, eye_err=eye_err, eye_rel=eye_rel)


# ---------------------------------------------------------------- mesures
def eye_error_deg(ns, target_world):
    """Ecart angulaire (deg) pupille -> cible, pour chaque oeil, mesure sur le maillage evalue de l'oeil (frame courante)."""
    out = {}
    for s_ in 'LR':
        c, p = _eye_mesh(s_)
        out[s_] = round(math.degrees((p - c).angle(Vector(target_world) - c)), 2)
    return out
