"""sound_mix (it.9, SON-B) : mixage du film a partir de la timeline sonore (sound_timeline) et des stems (sound_design).

  build_film_audio(shots, out_m4a, voice_path, mode="full"|"voice_only") -> dict metriques
    ecrit out_m4a (AAC 48 kHz stereo) + le WAV exact a cote (meme nom, .wav) + mix_report.json.
  Tout echec -> l'appelant se replie sur voice_mix.build_audio (voir build_film.py).
Pas de scipy : filtres/reverb par FFT, limiteur look-ahead numpy, mesures via ffmpeg ebur128.
CLI : python -m studio_spring.sound_mix OUT.m4a [--shots S1,S2,..] [--dir out/spring/iter_8/final] [--voice-only]
"""
import json, os, re, subprocess, sys, wave
import numpy as np
from . import sound_design as sd, sound_timeline as stl
from . import assemble_video as av

SR = 48000
FFMPEG = "/usr/bin/ffmpeg"
STEMS_DIR = "out/spring/iter_9/sound/stems"
REPORT_PATH = "out/spring/iter_9/sound/mix_report.json"
TARGET_LUFS = -14.0
CEIL_DB = -1.6          # plafond du limiteur (crete echantillon) ; la crete vraie est verifiee ensuite
VOICE_RMS_DB = -19.0    # RMS de la partie parlee avant master
FINAL_FADE_S = 0.25
CORR = dict(wood_treble_db=3.0, pad_harm_db=-5.0, bell_tau=0.16, bell_hold=0.10)  # corrections defauts SON-A


# ------------------------------------------------------------------ E/S
def read_wav(path):
    """-> (float32 array (N,) ou (N,C), sr). Gere PCM 16/24/32 et float32."""
    with open(path, "rb") as f:
        raw = f.read()
    fmt = int.from_bytes(raw[20:22], "little")
    if fmt == 3:
        ch = int.from_bytes(raw[22:24], "little")
        sr = int.from_bytes(raw[24:28], "little")
        i = raw.find(b"data")
        n = int.from_bytes(raw[i + 4:i + 8], "little")
        x = np.frombuffer(raw[i + 8:i + 8 + n], dtype="<f4").astype(np.float32)
        return (x.reshape(-1, ch) if ch > 1 else x), sr
    w = wave.open(path)
    ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    d = w.readframes(n)
    w.close()
    if sw == 2:
        x = np.frombuffer(d, "<i2").astype(np.float32) / 32768.0
    elif sw == 4:
        x = np.frombuffer(d, "<i4").astype(np.float32) / 2147483648.0
    elif sw == 3:
        b = np.frombuffer(d, np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        v = np.where(v >= 1 << 23, v - (1 << 24), v)
        x = v.astype(np.float32) / 8388608.0
    else:
        raise ValueError("wav %d octets non gere" % sw)
    return (x.reshape(-1, ch) if ch > 1 else x), sr


def resample_fft(x, sr_in, sr_out=SR):
    if sr_in == sr_out:
        return x
    n_out = int(round(len(x) * sr_out / sr_in))
    X = np.fft.rfft(x)
    m = n_out // 2 + 1
    Y = np.zeros(m, dtype=complex)
    k = min(m, len(X))
    Y[:k] = X[:k]
    return np.fft.irfft(Y, n_out) * (n_out / len(x))


def write_wav_f32(path, x):
    sd._write_wav(path, x)


# ------------------------------------------------------------------ outils signal
def db(v):
    return 20 * np.log10(max(float(v), 1e-12))


def lin(d):
    return 10 ** (d / 20.0)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)) + 1e-20))


def fade_io(x, t_in=0.0, t_out=0.0):
    """Fondu cosinus (secondes) en place sur axe 0."""
    x = x.copy()
    n = len(x)
    ni, no = int(t_in * SR), int(t_out * SR)
    if ni > 1:
        r = 0.5 - 0.5 * np.cos(np.pi * np.arange(ni) / ni)
        x[:ni] *= r if x.ndim == 1 else r[:, None]
    if no > 1:
        r = 0.5 + 0.5 * np.cos(np.pi * np.arange(no) / no)
        x[n - no:] *= r if x.ndim == 1 else r[:, None]
    return x


def shelf_high(x, f0, gain_db, order=2):
    return x + (lin(gain_db) - 1.0) * sd.filt(x, lo=f0, order=order)


def peaking(x, f_lo, f_hi, gain_db):
    return x + (lin(gain_db) - 1.0) * sd.filt(x, lo=f_lo, hi=f_hi, order=2)


def true_peak_db(x):
    """Crete vraie (sur-echantillonnage x4 par FFT), dBTP, max des canaux."""
    x = x.reshape(len(x), -1)
    pk = 0.0
    for c in range(x.shape[1]):
        n = len(x[:, c])
        X = np.fft.rfft(x[:, c])
        Y = np.zeros(4 * n // 2 + 1, dtype=complex)
        Y[:len(X)] = X
        y = np.fft.irfft(Y, 4 * n) * 4
        pk = max(pk, float(np.max(np.abs(y))), float(np.max(np.abs(x[:, c]))))
    return db(pk)


def limiter(x, ceil_db=CEIL_DB, look_ms=5.0):
    """Limiteur look-ahead : g(t) <= ceil/|x(t)| garanti (min glissant futur puis moyenne glissante passee)."""
    ceil = lin(ceil_db)
    w = max(2, int(SR * look_ms / 1000))
    pk = np.max(np.abs(x.reshape(len(x), -1)), axis=1)
    g = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
    gp = np.concatenate([g, np.ones(w)])
    win = np.lib.stride_tricks.sliding_window_view(gp, w)[:len(g)]
    gmin = win.min(axis=1)
    cs = np.concatenate([[0.0], np.cumsum(np.concatenate([np.ones(w - 1), gmin]))])
    gs = (cs[w:w + len(g)] - cs[:len(g)]) / w
    gs = np.minimum(gs, 1.0)
    return x * (gs[:, None] if x.ndim == 2 else gs), float(np.min(gs))


def ebur128(path):
    """-> dict lufs, lra, tp, m_max, s_max (ffmpeg ebur128)."""
    r = subprocess.run([FFMPEG, "-nostats", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    t = r.stderr
    out = {}
    summ = t[t.rfind("Summary:"):] if "Summary:" in t else ""
    for key, pat in (("lufs", r"I:\s+(-?[\d.]+|-inf) LUFS"), ("lra", r"LRA:\s+(-?[\d.]+) LU"), ("tp", r"Peak:\s+(-?[\d.]+|-inf) dBFS")):
        m = re.search(pat, summ)
        out[key] = float(m.group(1)) if m else None
    ms = [float(v) for v in re.findall(r"\sM:\s*(-?[\d.]+)\s", t)]
    ss = [float(v) for v in re.findall(r"\sS:\s*(-?[\d.]+)\s", t)]
    out["m_max"] = max(ms) if ms else None
    out["s_max"] = max(ss) if ss else None
    return out


# ------------------------------------------------------------------ stems
def load_stems(stems_dir=STEMS_DIR):
    """Charge les stems et applique les corrections de mixage (defauts connus de SON-A)."""
    S = {}
    for f in sorted(os.listdir(stems_dir)):
        if f.endswith(".wav"):
            x, sr = read_wav(os.path.join(stems_dir, f))
            S[f[:-4]] = resample_fft(x, sr).astype(np.float64) if sr != SR else x.astype(np.float64)
    # pas bois : +3 dB d'aigu (>1,2 kHz) pour le haut-parleur telephone
    for k in [k for k in S if k.startswith("step_wood")]:
        S[k] = shelf_high(S[k], 1200.0, CORR["wood_treble_db"])
    # nappe : harmoniques (saturation douce -> 500-3500 Hz) pour rester audible au telephone
    if "pad" in S:
        p = S["pad"]
        r0 = rms(p)
        pk = np.max(np.abs(p)) + 1e-9
        h = sd.filt(np.tanh(4.0 * p / pk), lo=450.0, hi=3500.0, order=2)
        h *= r0 * lin(CORR["pad_harm_db"]) / (rms(h) + 1e-12)
        q = p + h
        S["pad"] = q * (r0 / rms(q))
    # cloche : queue raccourcie (tenue puis decroissance exp. rapide) et fin propre
    if "bell" in S:
        b = S["bell"]
        t = np.arange(len(b)) / SR
        env = np.where(t < CORR["bell_hold"], 1.0, np.exp(-(t - CORR["bell_hold"]) / CORR["bell_tau"]))
        S["bell"] = fade_io(b * env, 0.0, 0.05)
    return S


# ------------------------------------------------------------------ voix
def prepare_voice(path):
    x, sr = read_wav(path)
    if x.ndim == 2:
        x = x.mean(axis=1)
    x = resample_fft(x.astype(np.float64), sr)
    nsp = min(len(x), int(1.24 * SR))
    x = x * lin(VOICE_RMS_DB) / (rms(x[:nsp]) + 1e-12)
    x = peaking(x, 2500.0, 3500.0, 2.0)
    x = sd.apply_reverb(x, "voix_cafe", extend=True)
    return x


def voice_envelope(v, tl_len):
    """Activite de la voix a 1 kHz (RMS 20 ms) -> duck(t) en gain lineaire pour [0,1] (1 = voix pleine)."""
    hop = SR // 1000
    n = tl_len // hop + 1
    pad = np.zeros(n * hop)
    pad[:min(len(v), len(pad))] = v[:len(pad)]
    e = np.sqrt(np.convolve(np.square(pad), np.ones(20 * hop) / (20 * hop), mode="same"))[::hop][:n]
    thr = max(e.max() * lin(-30), 1e-6)
    act = np.clip((e - thr * 0.5) / (thr * 0.5), 0, 1)
    look = 80
    act = np.concatenate([act[look:], np.zeros(look)])   # look-ahead 80 ms
    y = np.zeros(n)
    a_att, a_rel = np.exp(-1.0 / 15.0), np.exp(-1.0 / 250.0)
    s = 0.0
    for i in range(n):
        a = a_att if act[i] > s else a_rel
        s = a * s + (1 - a) * act[i]
        y[i] = s
    return np.interp(np.arange(tl_len) / hop, np.arange(n), y)


# ------------------------------------------------------------------ mix
def _place(buf, x, t):
    i = int(round(t * SR))
    if i >= len(buf):
        return
    j = min(len(x), len(buf) - i)
    if j > 0 and i >= 0:
        buf[i:i + j] += x[:j]


def _pan(x, pan):
    th = (pan + 1.0) * np.pi / 4.0
    return np.stack([x * np.cos(th), x * np.sin(th)], axis=1)


def _ext_envelope(tl, n):
    """Poids EXT(t) in [0,1] : scene des plans, bascule S2 de 0,35 s centree sur scene_switch_t, autres coupes 0,125 s."""
    t = np.arange(n) / SR
    shots = tl["shots"]
    w = np.full(n, 1.0 if shots and shots[0]["scene"] == "EXT" else 0.0)
    for a, b in zip(shots[:-1], shots[1:]):
        if a["scene"] == b["scene"]:
            continue
        tgt = 1.0 if b["scene"] == "EXT" else 0.0
        sw = tl.get("scene_switch_t")
        if sw is not None and a["t0"] - 1e-6 <= sw <= b["t1"] and a["scene"] == "EXT":
            c, wd = sw, 0.35
        else:
            c, wd = b["t0"], 0.125
        r = np.clip((t - (c - wd / 2)) / wd, 0, 1)
        r = np.sin(r * np.pi / 2) ** 2
        w = w * (1 - r) + tgt * r
    return np.clip(w, 0, 1)


def mix_stereo(tl, stems, voice, voice_t):
    n = int(round(tl["total_s"] * SR))
    t_end = tl["total_s"]
    ext_w = _ext_envelope(tl, n)
    ref_rms = VOICE_RMS_DB                          # niveau de reference (voix = 0 dB)
    ref_peak = VOICE_RMS_DB + 13.0                  # crete typique de la voix
    beds = np.zeros((n, 2)); pad_bus = np.zeros((n, 2)); foley = np.zeros((n, 2)); room = np.zeros((n, 2))
    for e in tl["events"]:
        st = stems.get(e["stem"])
        if st is None:
            continue
        g = e["gain_db"]
        if e["id"].startswith("bed_"):
            x = st if st.ndim == 2 else np.stack([st, st], axis=1)
            tb = int(round(e["t"] * SR))
            seg = x[:max(0, n - tb)]
            seg = seg * (lin(ref_rms + g) / (rms(seg) + 1e-12))
            full = np.zeros((n, 2))
            full[tb:tb + len(seg)] = seg[:n - tb]
            if e["bus"] == "amb_ext":                       # pluie : EXT pleine, INT filtree 2 kHz a -30
                low = sd.filt(full, hi=float(e.get("lowpass_int_hz", 2000)), order=4)
                low *= lin(e.get("gain_int_db", -30.0) - g)
                beds += full * ext_w[:, None] + low * (1 - ext_w)[:, None]
            elif e["bus"] == "amb_int":
                beds += full * (1 - ext_w)[:, None]
            elif e["bus"] == "music":
                pad_bus += _fin(full, tb, 0.4)
            else:
                room += full
        else:
            x = st.copy()
            x = fade_io(x, 0.005, 0.02)
            if e.get("reverb"):
                x = sd.apply_reverb(x, e["reverb"], extend=True)
            pk = np.max(np.abs(x)) + 1e-12
            x = x * (lin(ref_peak + g) / pk)
            _place(foley, _pan(x, float(e.get("pan", 0.0))), e["t"])
    # ducking sous la voix
    vb = np.zeros((n, 2))
    if voice is not None:
        vv = np.stack([voice, voice], axis=1)
        _place(vb, vv, voice_t)
        act = voice_envelope(vb[:, 0], n)
        duck_a = 1 - act * (1 - lin(-9.0))
        duck_p = 1 - act * (1 - lin(-12.0))
    else:
        duck_a = duck_p = np.ones(n)
    beds = beds * duck_a[:, None]
    room = room * duck_a[:, None]
    pad_bus = pad_bus * duck_p[:, None]
    # fondu final : ambiance/nappe 0,25 s ; voix/foley 20 ms
    beds = fade_io(beds, 0.0, FINAL_FADE_S)
    room = fade_io(room, 0.0, FINAL_FADE_S)
    pad_bus = fade_io(pad_bus, 0.0, FINAL_FADE_S)
    foley = fade_io(foley, 0.0, 0.02)
    vb = fade_io(vb, 0.0, 0.02)
    parts = dict(beds=beds, room=room, pad=pad_bus, foley=foley, voice=vb)
    return fade_io(sum(parts.values()), 0.01, 0.0), parts, n


def _fin(full, tb, t_in):
    out = full.copy()
    ni = int(t_in * SR)
    r = 0.5 - 0.5 * np.cos(np.pi * np.arange(ni) / ni)
    seg = out[tb:tb + ni]
    seg *= r[:len(seg), None]
    return out


def master(mix):
    """highpass 60 Hz, gain vers -14 LUFS, limiteur, controle crete vraie. -> (out, info)"""
    import tempfile
    x = sd.filt(mix, lo=60.0, order=2)
    tmp = tempfile.mkdtemp(prefix="mix_")
    p = os.path.join(tmp, "m.wav")
    gain_db, info = 0.0, {}
    y = x
    ceil = CEIL_DB
    for it in range(5):
        write_wav_f32(p, x * lin(gain_db) if it == 0 else y)
        m = ebur128(p)
        if m["lufs"] is None:
            break
        err = TARGET_LUFS - m["lufs"]
        info = dict(iter=it, lufs=m["lufs"], tp=m["tp"], gain_db=gain_db)
        if abs(err) <= 0.3 and (m["tp"] is None or m["tp"] <= -1.0):
            break
        if it == 0:
            gain_db = err
            y = x * lin(gain_db)
            y, _ = limiter(y, ceil)
            write_wav_f32(p, y)
            m = ebur128(p)
            err = TARGET_LUFS - m["lufs"]
            if abs(err) <= 0.3:
                break
        gain_db += err
        y, _ = limiter(x * lin(gain_db), ceil)
    tp = true_peak_db(y)
    while tp > -1.0 and ceil > -6:
        ceil -= 0.3
        y, _ = limiter(x * lin(gain_db), ceil)
        tp = true_peak_db(y)
    try:
        os.remove(p); os.rmdir(tmp)
    except OSError:
        pass
    return y, dict(gain_db=gain_db, ceil_db=ceil, true_peak_db=tp)


def build_film_audio(shots, out_m4a, voice_path, mode="full", stems_dir=STEMS_DIR, report_path=REPORT_PATH,
                     events_path=stl.EVENTS_PATH, wav_only=False):
    tl = stl.build_timeline(shots, 24, events_path, voice_path=voice_path)
    if tl["total_s"] <= 0:
        raise RuntimeError("timeline vide")
    os.makedirs(os.path.dirname(os.path.abspath(out_m4a)), exist_ok=True)
    if mode == "voice_only":
        from . import voice_mix
        t5 = tl["voice"]["t"] - stl.VOICE_OFFSET_S if tl["voice"] else 0.0
        voice_mix.build_audio(t5, voice_path, tl["total_s"], out_m4a)
        return dict(mode="voice_only", total_s=tl["total_s"])
    stems = load_stems(stems_dir)
    voice = prepare_voice(voice_path) if tl["voice"] else None
    mix, parts, n = mix_stereo(tl, stems, voice, tl["voice"]["t"] if tl["voice"] else 0.0)
    y, minfo = master(mix)
    y = y[:n]
    wav = os.path.splitext(out_m4a)[0] + ".wav"
    write_wav_f32(wav, y)
    rep = dict(mode="full", total_s=tl["total_s"], n_samples=n, fallback_timeline=tl["fallback"], **minfo)
    m = ebur128(wav)
    rep.update(lufs=m["lufs"], lra=m["lra"], true_peak_ffmpeg=m["tp"], m_max=m["m_max"], s_max=m["s_max"])
    # voix - fond pendant la parole (RMS non pondere, apres master)
    if voice is not None and tl["voice"]:
        gm = 10 ** (minfo["gain_db"] / 20)
        t0 = int(tl["voice"]["t"] * SR); t1 = min(n, t0 + int(1.24 * SR))
        v = parts["voice"][t0:t1]
        bg = parts["beds"][t0:t1] + parts["room"][t0:t1] + parts["pad"][t0:t1]
        rep["voice_minus_bg_db"] = db(rms(v)) - db(rms(bg))
        rep["voice_rms_dbfs"] = db(rms(v) * gm)
    # plus long blanc (< -60 dBFS)
    mono = np.abs(y).max(axis=1)
    quiet = (mono < lin(-60)).astype(np.int8)
    d = np.diff(np.concatenate([[0], quiet, [0]]))
    st_, en_ = np.where(d == 1)[0], np.where(d == -1)[0]
    rep["longest_gap_s"] = float(((en_ - st_).max() / SR) if len(st_) else 0.0)
    ml = y[:, 0] + y[:, 1]
    rep["mono_vs_stereo_db"] = db(rms(ml / 2.0 * np.sqrt(2))) - db(rms(y))
    if not wav_only:
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", wav, "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
                        "-t", "%.6f" % tl["total_s"], out_m4a], check=True)
        pr = subprocess.run(["/usr/bin/ffprobe", "-v", "error", "-show_entries", "stream=duration,sample_rate,channels",
                             "-of", "json", out_m4a], capture_output=True, text=True)
        rep["probe"] = json.loads(pr.stdout)["streams"][0]
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w") as f:
        json.dump(rep, f, indent=1)
    stl.write_timeline(tl, os.path.join(os.path.dirname(report_path), "timeline.json"))
    return rep


if __name__ == "__main__":
    a = sys.argv[1:]
    d = a[a.index("--dir") + 1] if "--dir" in a else "out/spring/iter_8/final"
    names = (a[a.index("--shots") + 1] if "--shots" in a else "S1,S2,S3a,S3b,S4,S5").split(",")
    sh = [dict(name=n, dir=os.path.join(d, n)) for n in names if os.path.isdir(os.path.join(d, n))]
    print(json.dumps(build_film_audio(sh, a[0], "assets/audio/voice_mila.wav",
                                      "voice_only" if "--voice-only" in a else "full"), indent=1))
