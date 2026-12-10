"""anim_speak : animation labiale de Mila pour « Un café, s'il vous plaît. » (~2,2 s), keyframes sur frames PAIRES (24 fps, on twos).

Les 27 poses de `Spring.facials_spread` sont des EXPRESSIONS (sourire, colere...) : aucune n'ouvre la machoire / ne forme un
visème. Les visèmes sont donc construits directement sur les contrôles de bouche (valeurs MESUREES, voir rapport) :
  mouth_ctrl.location.z  : 0 -> -0.04 m  = machoire ouverte (levre basse + coins descendent, ~44 mm de course)
  mouth_ctrl.location.x  : -0.02 = bouche étirée (spread) ; +0.015 = lèvres en avant/arrondies (pucker)
  lip_up_ctrl.z / lip_low_ctrl.z : +5 mm = lèvre qui monte (fermeture m/b/p, contact f/v)
Les sourcils reprennent les os `brow_*` de la pose « Surprised 1 » (poids faible), le clignement vient de la pose « Blink »
(face_speak). Regard/tête : os `look` déplacé en MONDE (la tête suit), jamais de rotation_mode écrit.

API
  build_speech(ns, f0, envelope=None, phrases=None, phrase='un_cafe', duration_s=2.2, blinks=True, brows=True, head=True,
               animate_look=False, env_follow=0.0) -> dict   (animate_look=False : ne touche PAS `look`, propriete d'anim_gaze ; True = ancien hochement it.7)
      envelope : None (syllabique synthétique) | liste/ndarray 0..1 à 24 fps indexé depuis f0 | f(t_s)->0..1 | chemin .wav
  envelope_from_wav(path, fps=24) -> ndarray 0..1 (une valeur par frame, stdlib `wave` + numpy)
  synthetic_envelope(timeline, fps=24, n=None) ; PHRASES ; VISEMES ; PHONES
Brancher l'audio plus tard : build_speech(ns, f0, envelope=envelope_from_wav('voix.wav')) (la durée devient len(env)/24 ; les phonèmes sont
répartis proportionnellement, l'enveloppe pilote l'ouverture de machoire).
"""
from __future__ import annotations

import math
import wave

import bpy
import numpy as np
from mathutils import Vector

FPS = 24
ACTION = "Mila_anim"

# viseme : (jaw 0..1, w -1..1 [+ = etire, - = arrondi], lip_up_z_mm, lip_low_z_mm, jaw_envelope 0/1)
VISEMES = {
    "sil": (0.00, 0.0, 0.0, 0.0, 0),
    "m":   (0.00, -0.1, -2.0, 3.0, 0),    # m b p : levres closes (jaw force a 0)
    "a":   (0.80, 0.35, 0.0, 0.0, 1),
    "e":   (0.40, 0.85, 0.0, 0.0, 1),     # e / è
    "i":   (0.18, 1.00, 0.0, 0.0, 1),
    "o":   (0.50, -0.75, 0.0, 0.0, 1),
    "ou":  (0.22, -1.00, 0.0, 0.0, 1),
    "un":  (0.38, -0.45, 0.0, 0.0, 1),    # nasale « un »
    "f":   (0.14, 0.30, 3.5, 4.5, 0),     # f v : levre basse relevee sous la levre haute
    "s":   (0.10, 0.65, 0.0, 0.0, 0),
    "n":   (0.20, 0.10, 0.0, 0.0, 0),     # consonnes neutres (k t l d n)
}
PHONES = {"œ̃": "un", "a": "a", "é": "e", "è": "e", "i": "i", "ou": "ou", "o": "o", "f": "f", "v": "f",
          "m": "m", "b": "m", "p": "m", "s": "s", "z": "s", "ch": "s", "k": "n", "l": "n", "t": "n", "d": "n",
          "n": "n", "_": "sil"}
# phrase : liste (phoneme, poids de duree). Syllabes : un | ca | fé | sil | vous | plaît
PHRASES = {
    "un_cafe": [("_", 0.5), ("œ̃", 1.0), ("k", 0.35), ("a", 1.1), ("f", 0.6), ("é", 1.3), ("_", 0.55),
                ("s", 0.5), ("i", 0.95), ("l", 0.4), ("v", 0.45), ("ou", 1.1), ("p", 0.45), ("l", 0.35), ("è", 1.5), ("_", 0.55)],
}
STRESS = ("é", "è")             # syllabes accentuees -> sourcils / hochement
JAW_BONE, JAW_Z = "mouth_ctrl", -0.04
JAW_MAX = 0.55                  # it.11 (defaut 26) : ouverture max 55 % (pas de grimace dents + langue)
BROW_SRC = "Surprised 1"


def _rig(ns):
    return getattr(ns, "rig", ns)


def _upd():
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- enveloppe
def envelope_from_wav(path, fps=FPS):
    """Enveloppe d'amplitude (RMS par frame, lissee, normalisee au percentile 95) -> ndarray float 0..1, 1 valeur/frame."""
    with wave.open(str(path), "rb") as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(n)
    if sw == 1:
        x = (np.frombuffer(raw, np.uint8).astype(np.float32) - 128.0) / 128.0
    elif sw == 2:
        x = np.frombuffer(raw, "<i2").astype(np.float32) / 32768.0
    elif sw == 4:
        x = np.frombuffer(raw, "<i4").astype(np.float32) / 2147483648.0
    elif sw == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3)
        v = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        v = np.where(v >= 1 << 23, v - (1 << 24), v)
        x = v.astype(np.float32) / (1 << 23)
    else:
        raise ValueError("largeur d'echantillon %d non geree" % sw)
    if ch > 1:
        x = x[: len(x) // ch * ch].reshape(-1, ch).mean(axis=1)
    hop = sr / float(fps)
    nf = max(1, int(math.ceil(len(x) / hop)))
    env = np.zeros(nf, np.float32)
    for i in range(nf):
        seg = x[int(i * hop): int((i + 1) * hop)]
        env[i] = math.sqrt(float(np.mean(seg * seg))) if len(seg) else 0.0
    env = np.convolve(env, np.array([0.25, 0.5, 0.25], np.float32), mode="same")
    ref = float(np.percentile(env, 95)) if env.max() > 0 else 1.0
    return np.clip(env / max(ref, 1e-6), 0.0, 1.0)


def _timeline(phones, duration_s):
    """[(phone, viseme, t0, t1)] : durees proportionnelles aux poids, somme = duration_s."""
    tot = sum(w for _, w in phones)
    t, out = 0.0, []
    for ph, wt in phones:
        d = duration_s * wt / tot
        out.append((ph, PHONES.get(ph, "n"), t, t + d))
        t += d
    return out


def synthetic_envelope(timeline, fps=FPS, n=None):
    """Enveloppe synthetique : une impulsion en cosinus surélevé par noyau vocalique (un-ca-fé-sil-vous-plaît)."""
    dur = timeline[-1][3]
    n = n or int(math.ceil(dur * fps)) + 1
    env = np.zeros(n, np.float32)
    voiced = [(t0, t1) for ph, vis, t0, t1 in timeline if vis != "sil"]
    for i in range(n):          # plancher 0.4 pendant la parole (les syllabes ne ferment pas la bouche entre elles)
        if voiced and any(a <= i / fps <= b for a, b in voiced):
            env[i] = 0.4
    for ph, vis, t0, t1 in timeline:
        if VISEMES[vis][4] != 1:
            continue
        c, hw = 0.5 * (t0 + t1), 0.5 * (t1 - t0) * 2.4
        for i in range(n):
            u = (i / fps - c) / hw
            if abs(u) < 1.0:
                env[i] = max(env[i], 0.5 * (1.0 + math.cos(math.pi * u)))
    return env


def _env_fn(envelope, fps):
    if envelope is None:
        return None
    if callable(envelope):
        return envelope
    if isinstance(envelope, (str, bytes)) or hasattr(envelope, "__fspath__"):
        envelope = envelope_from_wav(envelope, fps)
    arr = np.asarray(envelope, np.float32)

    def f(t):
        x = t * fps
        i = int(math.floor(x))
        if i < 0:
            return float(arr[0])
        if i >= len(arr) - 1:
            return float(arr[-1]) if len(arr) else 0.0
        a = x - i
        return float(arr[i] * (1 - a) + arr[i + 1] * a)
    f.n = len(arr)
    return f


# ---------------------------------------------------------------- keyframes
def _action(rig):
    ad = rig.animation_data or rig.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.get(ACTION) or bpy.data.actions.new(ACTION)
    return ad.action


def key(rig, bone, prop, frame, index=-1):
    """Keyframe d'un canal d'os (location / scale / rotation_euler / rotation_quaternion)."""
    rig.keyframe_insert(data_path='pose.bones["%s"].%s' % (bone, prop), index=index, frame=frame, group=bone)


def _fcurves(act):
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                yield from cb.fcurves


_SYM = {}


def _sym_pose(pose_name):
    """it.11 (defauts 19/26, sourire narquois) : version SYMETRIQUE d'une pose. Pour chaque paire d'os `x_L` / `x_R`, delta = moyenne des deltas
    (meme signe) ou demi-difference miroir (signes opposes, axe lateral) ; un os present d'un seul cote est amorti de moitie des deux cotes."""
    from studio_spring import face_speak
    face_speak._load()
    if pose_name in _SYM:
        return _SYM[pose_name]
    rest = face_speak._REST
    d = {}
    for dp, i, v in face_speak._CACHE[pose_name]:
        d[(dp, i)] = v - rest[(dp, i)]
    out = {}
    for (dp, i), dv in d.items():
        b = dp.split('"')[1]
        if b.endswith("_L") or b.endswith("_R"):
            o = b[:-2] + ("_R" if b.endswith("_L") else "_L")
            dp2 = dp.replace('"%s"' % b, '"%s"' % o)
            dv2 = d.get((dp2, i), 0.0)
            if dv * dv2 >= 0:
                m = 0.5 * (dv + dv2)
            else:
                m = 0.5 * (dv - dv2)             # axes en miroir : meme amplitude, signe oppose
            out[(dp, i)] = m
        else:
            out[(dp, i)] = dv
    _SYM[pose_name] = out
    return out


def _blend_pose_bones(rig, pose_name, weight, prefixes=None):
    """Applique `pose_name` a `weight` ; si `prefixes`, seulement les os dont le nom commence ainsi. Retourne [(bone, prop)] touches.
    La pose est symetrisee (it.11) : coins de bouche, paupieres et joues L/R identiques."""
    from studio_spring import face_speak
    face_speak._load()
    touched = set()
    rest = face_speak._REST
    sym = _sym_pose(pose_name)
    for dp, i, v0 in face_speak._CACHE[pose_name]:
        v = rest[(dp, i)] + sym[(dp, i)]
        b = dp.split('"')[1]
        if prefixes and not b.startswith(prefixes):
            continue
        if abs(v - rest[(dp, i)]) < 1e-6:
            continue
        face_speak._set(rig, dp, i, rest[(dp, i)] + (v - rest[(dp, i)]) * weight)
        touched.add((b, dp.rsplit(".", 1)[1]))
    return touched


def _diff_channels(rig, pose_name, prefixes=None):
    from studio_spring import face_speak
    face_speak._load()
    out = set()
    sym = _sym_pose(pose_name)
    for dp, i, v in face_speak._CACHE[pose_name]:
        b = dp.split('"')[1]
        if prefixes and not b.startswith(prefixes):
            continue
        if abs(sym[(dp, i)]) > 1e-6 and b in rig.pose.bones:
            out.add((b, dp.rsplit(".", 1)[1]))
    return sorted(out)


def _smooth(a):
    return a * a * (3 - 2 * a)


def build_speech(ns, f0, envelope=None, phrases=None, phrase="un_cafe", duration_s=2.2, blinks=True, brows=True, head=True,
                 jaw_scale=1.0, fps=FPS, animate_look=False, env_follow=0.0):
    """Anime la phrase sur le rig de Mila a partir de la frame f0 (arrondie au pair). Retourne un dict de metadonnees."""
    from studio_spring import face_speak
    rig = _rig(ns)
    f0 = int(f0) + (int(f0) & 1)
    phones = (phrases or PHRASES)[phrase]
    envf = _env_fn(envelope, fps)
    if envf is not None and hasattr(envf, "n"):
        duration_s = envf.n / float(fps)
    tl = _timeline(phones, duration_s)
    if envf is None:
        arr = synthetic_envelope(tl, fps)
        envf = _env_fn(arr, fps)
    _action(rig)
    face_speak.rest(rig)
    for o_ in getattr(ns, "geo_objs", []):            # it.11 : pas de dents du bas (la langue est dans le maillage de la tete : on borne l'ouverture)
        if o_.name.startswith("GEO_spring_teeth_bottom"):
            o_.hide_render = True
    sc = bpy.context.scene
    sc.render.fps = fps
    P = rig.pose.bones
    for b_ in ("tongue_mstr", "tongue_1_def", "tongue_2_def", "tongue_3_def", "tongue_1_fk", "tongue_2_fk", "tongue_3_ik"):   # it.11 : langue scale 0
        if b_ in P:
            P[b_].scale = (0.0, 0.0, 0.0)
    base = {b: Vector(P[b].location) for b in (JAW_BONE, "lip_up_ctrl", "lip_low_ctrl")}
    n_end = int(math.ceil(duration_s * fps)) + 6
    n_end += n_end & 1
    frames = list(range(0, n_end + 1, 2))

    # visemes interpoles entre centres de phonemes (coarticulation) ; consonnes de fermeture gardent jaw = 0
    cen = [(0.5 * (t0 + t1), vis) for _, vis, t0, t1 in tl]

    def vis_at(t):
        if t <= cen[0][0]:
            return VISEMES[cen[0][1]], 1.0
        if t >= cen[-1][0]:
            return VISEMES[cen[-1][1]], 1.0
        for (ta, va), (tb, vb) in zip(cen, cen[1:]):
            if ta <= t <= tb:
                a = _smooth((t - ta) / max(tb - ta, 1e-6))
                A, B = VISEMES[va], VISEMES[vb]
                return tuple(A[k] * (1 - a) + B[k] * a for k in range(5)), 1.0
        return VISEMES["sil"], 1.0

    jaw_series = []
    for fr in frames:
        t = fr / float(fps)
        v, _ = vis_at(t)
        jaw, w, lu, ll, use_env = v
        env = max(0.0, min(1.0, envf(t)))
        ue = max(0.0, min(1.0, use_env))
        jaw *= (1 - ue) + ue * (0.45 + 0.55 * env) * _smooth(min(1.0, env / 0.12))
        if env_follow > 0 and ue > 0:     # machoire pilotee davantage par l'amplitude reelle (voix) : melange avec env*forme
            jaw = (1 - env_follow * ue) * jaw + env_follow * ue * min(1.0, (0.1 + 0.8 * env) * (0.55 + 0.45 * v[0] / 0.8))
        jaw *= jaw_scale
        jaw = min(jaw, JAW_MAX)
        P[JAW_BONE].location = (base[JAW_BONE].x + (-0.02 * w if w >= 0 else 0.015 * -w), base[JAW_BONE].y,
                                base[JAW_BONE].z + JAW_Z * jaw)
        P["lip_up_ctrl"].location.z = base["lip_up_ctrl"].z + lu * 1e-3
        P["lip_low_ctrl"].location.z = base["lip_low_ctrl"].z + ll * 1e-3
        jaw_series.append(round(jaw, 3))
        fnum = f0 + fr
        key(rig, JAW_BONE, "location", fnum)
        key(rig, "lip_up_ctrl", "location", fnum, 2)
        key(rig, "lip_low_ctrl", "location", fnum, 2)
    # remise au repos des controles (l'action pilote ensuite)
    for b, v in base.items():
        P[b].location = v

    stress_t = [0.5 * (t0 + t1) for ph, _, t0, t1 in tl if ph in STRESS]
    # --- sourcils : pic sur les syllabes accentuees
    brow_ch = _diff_channels(rig, BROW_SRC, ("brow_",)) if brows else []
    if brow_ch:
        sched = [(0, 0.0)]
        for st in stress_t:
            sched += [(int(round((st - 0.18) * fps / 2)) * 2, 0.0), (int(round(st * fps / 2)) * 2, 0.40),
                      (int(round((st + 0.20) * fps / 2)) * 2, 0.0)]
        sched.append((n_end, 0.0))
        for fr, wgt in sorted(set(sched)):
            _blend_pose_bones(rig, BROW_SRC, wgt, ("brow_",))
            for b, prop in brow_ch:
                key(rig, b, prop, f0 + fr)
        _blend_pose_bones(rig, BROW_SRC, 0.0, ("brow_",))

    # --- clignements : ~ toutes les 3 s (4 frames : fermeture 2 + ouverture 2), 1er a 0,8 s
    blink_frames = []
    if blinks:
        t = 0.8
        while t < duration_s + 0.25:
            blink_frames.append(int(round(t * fps / 2)) * 2)
            t += 3.0
        blink_ch = _diff_channels(rig, "Blink")
        sched = {0: 0.0, n_end: 0.0}
        for bf in blink_frames:
            sched.update({bf: 0.0, bf + 2: 1.0, bf + 4: 0.0})
        for fr, wgt in sorted(sched.items()):
            _blend_pose_bones(rig, "Blink", wgt)
            for b, prop in blink_ch:
                key(rig, b, prop, f0 + fr)
        _blend_pose_bones(rig, "Blink", 0.0)

    # --- micro-mouvements de tete via la cible de regard `look` (monde) : hochement sur les accents + derive lente
    if animate_look and head and "look" in P:
        from studio_spring import pose as _pose
        lk0 = (rig.matrix_world @ P["look"].matrix)
        hd = (rig.matrix_world @ P["head_fk"].matrix).translation if "head_fk" in P else lk0.translation
        dist = max((lk0.translation - hd).length, 0.3)
        dz_amp, dx_amp = dist * math.tan(math.radians(1.6)), dist * math.tan(math.radians(1.1))
        for fr in frames:
            t = fr / float(fps)
            nod = sum(math.exp(-((t - st - 0.05) / 0.16) ** 2) for st in stress_t)
            dz = -dz_amp * nod + 0.35 * dz_amp * math.sin(2 * math.pi * t / 1.9)
            dx = dx_amp * math.sin(2 * math.pi * t / 2.7 + 0.8)
            m = lk0.copy()
            m.translation = lk0.translation + Vector((0, 0, dz)) + (rig.matrix_world.to_3x3() @ Vector((dx, 0, 0)))
            _pose.set_bone_world(rig, "look", m)
            key(rig, "look", "location", f0 + fr)
        _pose.set_bone_world(rig, "look", lk0)

    sc.frame_end = max(sc.frame_end, f0 + n_end)
    return {"f0": f0, "f1": f0 + n_end, "frames": [f0 + f for f in frames], "jaw": jaw_series, "blinks": [f0 + b for b in blink_frames],
            "stress_frames": [f0 + int(round(s * fps)) for s in stress_t], "timeline": tl, "duration_s": duration_s,
            "action": rig.animation_data.action.name}
