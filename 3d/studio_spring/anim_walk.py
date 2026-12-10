"""Marche de Mila (rig Spring/BlenRig) - it.7.  Keyframes 'on twos' (frames paires, 24 fps), interpolation CONSTANTE.

build_walk(ns, start, end, f0, f1, step=2, **kw) -> dict (plan : N pas, longueur de pas, intervalles d'appui...)

Regles : le rig reste a l'origine (objet jamais touche) ; seuls les controles sont animes, en coordonnees MONDE
(pb.matrix), sans jamais ecrire rotation_mode.  Controles animes : master (translation + lacet du corps),
master_torso (balancement/rebond), pelvis_ctrl + torso_fk_ctrl (rotations de hanches/epaules), sole_ctrl_L/R
(pas alternes ; pied VERROUILLE au sol pendant l'appui), hand_ik_ctrl_L/R (balancement des bras), look (regard).
Le pose de depart/arrivee = idle_stand (Mila debout a l'origine, rotation finale `face_yaw_deg` vers +X = vers Phil).
Hypothese : ground z=0 ; ctrl de pied a 0,085 m au-dessus de la semelle (mesure sur idle_stand).
"""
import math
import bpy
from mathutils import Matrix, Vector

try:
    from . import pose
except ImportError:  # execution via sys.path
    from studio_spring import pose

KEYED = ['master', 'master_torso', 'pelvis_ctrl', 'torso_fk_ctrl', 'sole_ctrl_L', 'sole_ctrl_R',
         'hand_ik_ctrl_L', 'hand_ik_ctrl_R', 'look']
ANKLE_H = 0.085          # hauteur ctrl pied / semelle
FOOT_FRONT = 0.16        # longueur cheville->orteil (marge)
FOOT_BACK = 0.10

# defauts monde (cafe_layout : phil_spot - mila_spot, camera_wide - mila_spot)
LOOK_COUNTER = (2.24, 0.35, 1.15)
LOOK_CAMERA = (0.9, -4.1, 1.25)


def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _rz(a):
    return Matrix.Rotation(a, 4, 'Z')


def _pchip(xs, ys):
    """Interpolant cubique monotone (Fritsch-Carlson) ; constant hors de [xs[0], xs[-1]]."""
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        m[i] = 0.0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = max(j for j in range(n - 1) if xs[j] <= x)
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        h00, h10, h01, h11 = 2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t, -2*t**3 + 3*t**2, t**3 - t**2
        return h00 * ys[i] + h10 * h * m[i] + h01 * ys[i + 1] + h11 * h * m[i + 1]
    return f


def _lerp_angle(a, b, u):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi
    return a + d * u


def _pick_N(L, f0, f1, settle, h_target, already_walking, cadence):
    """Choisit le nombre de pas N : pas h dans [0.26,0.30], cadence 100-125 pas/min, vitesse <= 0.65 m/s."""
    best, bscore = None, 1e9
    walk_extra = 0.5 if already_walking else 0.0
    for N in range(2, 60):
        S = _increments(N, already_walking)
        h = L / (sum(S) + walk_extra)
        T = (f1 - f0 - settle) / N
        cad = 24.0 * 60.0 / T
        spd = h * 24.0 / T
        pen = 0.0
        pen += max(0.0, 0.26 - h) * 100 + max(0.0, h - 0.30) * 100
        pen += max(0.0, 100 - cad) / 10 + max(0.0, cad - 125) / 10
        pen += max(0.0, spd - 0.65) * 60
        pen += abs(h - h_target) * 3 + abs(cad - cadence) / 400
        if pen < bscore:
            best, bscore = N, pen
    return best


def _increments(N, already_walking):
    """Increments de position entre appuis successifs (en pas h) : acceleration puis deceleration sur 2 pas."""
    inc = [0.0] + [1.0] * N                      # inc[k], k=1..N
    if not already_walking:
        inc[1] = 0.5
        if N >= 3:
            inc[2] = 0.85
    if N >= 4:
        inc[N - 2] = 0.85
    if N >= 3:
        inc[N - 1] = 0.6
    inc[N] = 0.0                                 # dernier pied rejoint l'autre
    return inc[1:]


def plan_walk(start, end, f0, f1, settle=10, h_target=0.28, first='R', face_yaw_deg=18.0,
              already_walking=False, cadence=112.0):
    """Planification pure (sans bpy) : renvoie un dict + fonctions de temps (frames, flottant)."""
    sx, sy = start
    ex, ey = end
    L = math.hypot(ex - sx, ey - sy)
    d = Vector(((ex - sx) / L, (ey - sy) / L, 0.0)) if L > 1e-6 else Vector((0, -1, 0))
    yaw_w = math.atan2(d.x, -d.y)                  # lacet qui amene -Y vers d
    yaw_f = math.radians(face_yaw_deg)
    N = _pick_N(L, f0, f1, settle, h_target, already_walking, cadence)
    inc = _increments(N, already_walking)
    h = L / (sum(inc) + (0.5 if already_walking else 0.0))
    T = (f1 - f0 - settle) / N                      # frames par pas
    t = [f0 + k * T for k in range(N + 1)]
    a = {}
    a[0] = 0.5 * h if already_walking else 0.0
    a[-1] = a[0] - h if already_walking else 0.0
    for k in range(1, N + 1):
        a[k] = a[k - 1] + inc[k - 1] * h
    a[N] = L if abs(a[N] - L) < 1e-6 else a[N]
    c_nodes = [(t[k], 0.5 * (a[k] + a[k - 1])) for k in range(0, N + 1)]
    c_nodes.append((t[N] + T, float(a[N])))          # arret doux : vitesse nulle au dernier node
    cf = _pchip([p[0] for p in c_nodes], [p[1] for p in c_nodes])
    tb0, tb1 = t[max(N - 4, 0)], t[N - 1]
    # lacet : cap de marche, puis rotation vers `face_yaw` en fin de parcours
    yaw_fn = lambda tt: _lerp_angle(yaw_w, yaw_f, _smooth((tt - tb0) / max(tb1 - tb0, 1e-6)))
    vmax = h / T

    def env(tt):
        sp = abs(cf(tt + 0.5) - cf(tt - 0.5)) / vmax
        return 1.0 if (already_walking and tt <= t[0] + 1e-6) else _smooth(sp)

    other = 'L' if first == 'R' else 'R'
    side_of = lambda k: first if k % 2 else other
    return dict(L=L, d=d, yaw_w=yaw_w, yaw_f=yaw_f, N=N, h=h, T=T, t=t, a=a, cf=cf, yaw=yaw_fn, env=env,
                side_of=side_of, start=Vector((sx, sy, 0.0)), f0=f0, f1=f1, settle=settle,
                already_walking=already_walking)


def _foot_state(P, side, tt, off, lift=0.065, roll_deg=8.0):
    """Retourne (x, y, z_extra, yaw, pitch, planted) du controle de pied `side` au temps tt (frames)."""
    N, T, t = P['N'], P['T'], P['t']
    ks = [k for k in range(-1, N + 1) if P['side_of'](k) == side]       # k=-1,0 = appuis initiaux
    pos = {}
    for k in ks:
        tl = t[k] if k >= 1 else P['f0']
        yw = P['yaw'](tl)
        base = P['start'] + P['d'] * P['a'][k]
        o = _rz(yw) @ Vector((off[side][0], off[side][1], 0))
        pos[k] = (base.x + o.x, base.y + o.y, yw)
    s0 = {}
    for k in ks:
        if k >= 1:
            s0[k] = P['f0'] if (k == 1 and not P.get('already_walking')) else t[k - 1] + 0.12 * T
    for k in ks:
        if k >= 1 and s0[k] <= tt < t[k]:
            kp = ks[ks.index(k) - 1]
            u = (tt - s0[k]) / (t[k] - s0[k])
            uh = _smooth(u)
            x = pos[kp][0] + (pos[k][0] - pos[kp][0]) * uh
            y = pos[kp][1] + (pos[k][1] - pos[kp][1]) * uh
            yw = _lerp_angle(pos[kp][2], pos[k][2], uh)
            z = lift * math.sin(math.pi * u) ** 0.8
            if u < 0.3:
                pitch = math.radians(roll_deg) * math.sin(math.pi * u / 0.3)     # + = pointe vers le bas (push-off)
            elif u > 0.5:
                pitch = -math.radians(roll_deg * 0.8) * math.sin(math.pi * (u - 0.5) / 0.5)   # pointe relevee (attaque talon)
            else:
                pitch = 0.0
            return x, y, z, yw, pitch, False
    kl = max([k for k in ks if (t[k] if k >= 1 else P['f0']) <= tt] or [ks[0]])
    return pos[kl][0], pos[kl][1], 0.0, pos[kl][2], 0.0, True


def _record(rig, names):
    out = {}
    for n in names:
        pb = rig.pose.bones[n]
        rot = pb.rotation_quaternion.copy() if pb.rotation_mode == 'QUATERNION' else pb.rotation_euler.copy()
        out[n] = (pb.location.copy(), rot)
    return out


def build_walk(ns, start, end, f0, f1, step=2, h_target=0.28, face_yaw_deg=18.0, settle=10, first='R',
               look_counter=LOOK_COUNTER, look_camera=LOOK_CAMERA, hip_sway=0.018, bob=0.012, arm_swing=0.07, crouch=0.05,
               scene=None, only_frames=None, already_walking=False, roll_deg=8.0, cadence=112.0, key_look=True):
    """v2 (it.8) : pas 0,26-0,30 m, cadence 100-125 pas/min (choix de N automatique), vitesse <= 0,65 m/s, depart/arret doux
    sur 2 pas ; already_walking=True : le plan commence en marche (pas de demarrage) ; roll_deg : roulis de semelle max pendant
    le balancement seulement (pied plat en appui) ; key_look=False : ne cle pas `look` (anim_gaze en est l'unique proprietaire)."""
    rig = ns.rig if hasattr(ns, 'rig') else ns
    sc = scene or bpy.context.scene
    pose.apply(rig, 'idle_stand')                   # retire l'action, pose de repos = Mila immobile a l'origine
    rest = {n: rig.matrix_world @ rig.pose.bones[n].matrix.copy() for n in KEYED + ['foot_ik_ctrl_L', 'foot_ik_ctrl_R']}
    rig_world = rig.matrix_world.copy()
    off = {s: (rest['foot_ik_ctrl_' + s].translation.x, rest['foot_ik_ctrl_' + s].translation.y) for s in 'LR'}
    foot_z = rest['foot_ik_ctrl_L'].translation.z
    P = plan_walk(start, end, f0, f1, settle, h_target, first, face_yaw_deg, already_walking, cadence)
    N, T, t = P['N'], P['T'], P['t']
    hidden = []
    for o in getattr(ns, 'geo_objs', []):           # evaluation du squelette + bottes pendant l'authoring (rapide)
        if not o.hide_viewport and True:
            o.hide_viewport = True
            hidden.append(o)
    frames = list(range(f0, f1 + 1, step))
    if frames[-1] != f1:
        frames.append(f1)
    if only_frames:
        frames = list(only_frames)
    t_look = t[N] - 8        # debut de la bascule du regard comptoir -> camera
    rec = {}
    try:
        for fr in frames:
            tt = float(fr)
            c = P['cf'](tt)
            yaw = P['yaw'](tt)
            pos = P['start'] + P['d'] * c
            env = P['env'](tt)
            phi = (tt - f0) / T
            B = Matrix.Translation((pos.x, pos.y, 0.0)) @ _rz(yaw)
            sway = hip_sway * env * math.sin(math.pi * phi)
            bobz = -bob * env * 0.5 * (1.0 + math.cos(2 * math.pi * phi))   # bas a l'attaque du pas, 0 a mi-appui
            pelv_yaw = -math.radians(6.0) * env * math.cos(math.pi * phi)
            pelv_roll = -math.radians(3.5) * env * math.sin(math.pi * phi)
            tors_yaw = -0.8 * pelv_yaw
            tors_roll = -0.6 * pelv_roll
            lean = math.radians(2.5) * env

            def place(name, rot=Matrix.Identity(4), loc=(0, 0, 0)):
                r = rest[name]
                piv = r.translation
                M = B @ Matrix.Translation(loc) @ Matrix.Translation(piv) @ rot @ Matrix.Translation(-piv) @ r
                pose.set_bone_world(rig, name, M)

            def rot3(rx=0.0, ry=0.0, rz=0.0):
                return Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')

            pose.set_bone_world(rig, 'master', B @ rest['master'])
            body_loc = (sway, 0.0, bobz - crouch * env)
            place('master_torso', loc=body_loc)
            place('pelvis_ctrl', rot3(0, pelv_roll, pelv_yaw), body_loc)
            place('torso_fk_ctrl', rot3(lean, tors_roll, tors_yaw), body_loc)
            # bras : opposes aux jambes ; avant = -Y (corps)
            fwdL = arm_swing * env * -math.cos(math.pi * phi)
            for s, fw in (('L', fwdL), ('R', -fwdL)):
                nm = 'hand_ik_ctrl_' + s
                place(nm, loc=(0.0, -fw, 0.02 * fw / max(arm_swing, 1e-6)))
            # pieds : mondiaux, verrouilles pendant l'appui
            for s in 'LR':
                x, y, zx, yw, pitch, planted = _foot_state(P, s, tt, off, roll_deg=roll_deg)
                zc = foot_z + zx
                if not planted:
                    zc = max(zc, ANKLE_H * math.cos(pitch) + max(FOOT_FRONT * math.sin(max(pitch, 0)),
                                                                  FOOT_BACK * math.sin(max(-pitch, 0))) + 0.008)
                R3 = _rz(yw) @ Matrix.Rotation(pitch, 4, 'X') @ rest['foot_ik_ctrl_' + s].to_3x3().to_4x4()
                # NB : orientation de repos exprimee a yaw 0
                M = Matrix.Translation((x, y, zc)) @ R3
                # on anime la racine de semelle (sole_ctrl) : tout le dispositif de roulis (pivot, ctrl) la suit rigidement
                pose.set_bone_world(rig, 'sole_ctrl_' + s, M @ rest['foot_ik_ctrl_' + s].inverted() @ rest['sole_ctrl_' + s])
            # regard : comptoir pendant la marche, camera a l'arrivee
            u = _smooth((tt - t_look) / 8.0)
            tgt = Vector(look_counter).lerp(Vector(look_camera), u)
            if key_look:
                lk = rest['look'].copy()
                lk.translation = tgt
                pose.set_bone_world(rig, 'look', lk)
            rec[fr] = _record(rig, [n for n in KEYED if key_look or n != 'look'])
    finally:
        pass
    _bake(rig, rec, frames)
    resid = None
    for o in hidden:
        o.hide_viewport = False
    sc.frame_start, sc.frame_end = f0, f1
    sc.frame_set(f0)
    P2 = dict(N=N, h=round(P['h'], 3), T_frames=round(T, 2), cadence_spm=round(1440.0 / T, 1),
              ok=bool(0.26 - 1e-3 <= P['h'] <= 0.30 + 1e-3 and 100 <= 1440.0 / T <= 125 and P['h'] / (T / 24.0) <= 0.65 + 1e-3), L=round(P['L'], 3), frames=frames,
              yaw_walk_deg=round(math.degrees(P['yaw_w']), 1), speed_mps=round(P['h'] / (T / 24.0), 2),
              t_land=[round(x, 1) for x in t], foot_resid_mm=resid, first=first, plan=P)
    return P2


def _bake(rig, rec, frames):
    ad = rig.animation_data_create()
    ad.action = None
    prefs = bpy.context.preferences.edit
    old = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = 'CONSTANT'
    try:
        for fr in frames:
            for n, (loc, rot) in rec[fr].items():
                pb = rig.pose.bones[n]
                pb.location = loc
                pb.keyframe_insert('location', frame=fr, group=n)
                if pb.rotation_mode == 'QUATERNION':
                    pb.rotation_quaternion = rot
                    pb.keyframe_insert('rotation_quaternion', frame=fr, group=n)
                else:
                    pb.rotation_euler = rot
                    pb.keyframe_insert('rotation_euler', frame=fr, group=n)
    finally:
        prefs.keyframe_new_interpolation_type = old
    act = ad.action
    for layer in act.layers:                   # 'on twos' : poses tenues (le reglage de prefs ne suffit pas en 5.x)
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'CONSTANT'
                    fc.update()


def max_distance(f0, f1, settle=10, already_walking=False):
    """Distance max (m) parcourable dans f0..f1 en respectant vitesse <= 0,65 m/s, pas <= 0,30 et cadence >= 100 pas/min (indicatif)."""
    t = (f1 - f0 - settle)
    best = 0.0
    for N in range(3, 60):
        T = t / N
        if not (1440.0 / 125 <= T <= 1440.0 / 100):
            continue
        S = sum(_increments(N, already_walking)) + (0.5 if already_walking else 0.0)
        best = max(best, min(0.30, 0.65 * T / 24.0) * S)
    return round(best, 2)


def bake_to_file(path):
    """Sauve le .blend anime du plan (copie ; objets de geo remis visibles) pour render_queue : ne jamais rejouer build_walk."""
    import os
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    for o in bpy.data.objects:
        if o.get('_walk_tmp_hidden'):
            o.hide_viewport = False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), copy=True, compress=False)
    return path
