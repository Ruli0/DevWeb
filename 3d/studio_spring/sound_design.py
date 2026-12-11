"""Synthese sonore procedurale (it.9) : numpy seul (pas de scipy), deterministe, 48 kHz.

render_all(out_dir) -> catalog dict ; ecrit les 12 stems du contrat + catalog.json.
Niveaux des stems : lits continus (rain, room_tone, murmur, pad) normalises a un RMS documente,
evenements (pas, loquet, clochette, tasse, cuiller) normalises a une crete de 0,8. Le mixeur applique
ses gains relatifs par-dessus. Filtrage = reponse Butterworth appliquee en rfft (phase nulle).
CLI : python -m studio_spring.sound_design --selftest | --render [dir]
"""
import hashlib, json, os, sys, zlib
import numpy as np

SR = 48000
SEED = 90001
DEFAULT_OUT = "out/spring/iter_9/sound/stems"
BED_DUR = 12.0

__all__ = ["SR", "render_all", "apply_reverb", "rain", "room_tone", "murmur", "pad", "step_wet", "step_wood",
           "door_latch", "bell", "cup_clink", "spoon"]


# ------------------------------------------------------------------ utilitaires
def rng_for(name, extra=0):
    return np.random.default_rng(zlib.crc32(name.encode()) + SEED + extra)


def n_of(dur):
    return int(round(dur * SR))


def _freqs(n):
    return np.fft.rfftfreq(n, 1.0 / SR)


def filt(x, lo=None, hi=None, order=4):
    """Passe-bande/haut/bas Butterworth (amplitude, phase nulle) via rfft. x 1-D ou (N,2)."""
    if x.ndim == 2:
        return np.stack([filt(x[:, c], lo, hi, order) for c in range(x.shape[1])], axis=1)
    n = len(x)
    X = np.fft.rfft(x)
    f = np.maximum(_freqs(n), 1e-3)
    H = np.ones_like(f)
    if lo:
        H *= 1.0 / np.sqrt(1.0 + (lo / f) ** (2 * order))
    if hi:
        H *= 1.0 / np.sqrt(1.0 + (f / hi) ** (2 * order))
    return np.fft.irfft(X * H, n)


def colored_noise(rng, n, slope=-3.0):
    """Bruit de pente `slope` dB/octave (0 blanc, -3 rose, -6 brun)."""
    w = rng.standard_normal(n)
    X = np.fft.rfft(w)
    f = np.maximum(_freqs(n), _freqs(n)[1])
    X *= f ** (slope / 6.0206)
    y = np.fft.irfft(X, n)
    return y / (np.std(y) + 1e-12)


def smooth_noise(rng, n, rate_hz, depth_db):
    """Modulation lente aleatoire (gain lineaire) ~ +-depth_db."""
    m = max(4, int(n / SR * rate_hz * 4) + 4)
    pts = rng.standard_normal(m)
    t = np.linspace(0, m - 1, n)
    y = np.interp(t, np.arange(m), pts)
    y = y / (np.std(y) + 1e-9) * depth_db / 2.0
    return 10 ** (y / 20.0)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0


def dbfs(v):
    return 20 * np.log10(max(v, 1e-9))


def fade_edges(x, ms_in=5.0, ms_out=5.0):
    x = x.copy()
    a, b = int(SR * ms_in / 1000), int(SR * ms_out / 1000)
    if a:
        x[:a] *= (0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a))[(slice(None),) + (None,) * (x.ndim - 1)]
    if b:
        x[-b:] *= (0.5 + 0.5 * np.cos(np.pi * np.arange(b) / b))[(slice(None),) + (None,) * (x.ndim - 1)]
    return x


def _set_peak(x, peak):
    return x * (peak / (np.max(np.abs(x)) + 1e-12))


def _set_rms(x, target_db, peak_max=0.9):
    y = x * (10 ** (target_db / 20.0) / (rms(x) + 1e-12))
    p = np.max(np.abs(y))
    return y if p <= peak_max else y * (peak_max / p)


def _tdelay(x, ms):
    d = int(SR * ms / 1000)
    return np.concatenate([np.zeros(d), x[:len(x) - d]]) if d else x


# ------------------------------------------------------------------ reverb
REVERB_PROFILES = {  # rt60 s, wet (rapport d'energie wet/dry), predelay ms
    "rue": (0.30, 0.10, 10.0),
    "cafe": (0.50, 0.15, 15.0),
    "voix_cafe": (0.45, 0.12, 15.0),
}


def _ir(profil, seed_name="ir"):
    rt60, _, pre = REVERB_PROFILES[profil]
    rng = rng_for("ir_" + profil + seed_name)
    n = n_of(rt60 * 1.1)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * 10 ** (-3.0 * t / rt60)  # -60 dB a rt60
    ir = filt(ir, hi=6000, order=2)
    ir = np.concatenate([np.zeros(int(SR * pre / 1000)), ir])
    return ir / (np.sqrt(np.sum(ir ** 2)) + 1e-12)


def apply_reverb(x, profil, extend=False):
    """Reverb par FFT, profil in {rue, cafe, voix_cafe}. extend=True ajoute la queue."""
    if x.ndim == 2:
        return np.stack([apply_reverb(x[:, c], profil, extend) if c == 0 else
                         apply_reverb(x[:, c], profil, extend) for c in range(x.shape[1])], axis=1)
    ir = _ir(profil)
    _, wet, _ = REVERB_PROFILES[profil]
    n = len(x) + len(ir)
    m = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:n]
    g = wet ** 0.5 * (rms(x) + 1e-12) / (rms(y[:len(x)]) + 1e-12)
    out = np.zeros(n if extend else len(x))
    out[:len(x)] += x
    out += (y * g)[:len(out)]
    return out


# ------------------------------------------------------------------ sons continus
def _drops(rng, n, rate_lo=30, rate_hi=80):
    """Gouttes : impacts 3-8 ms, hauteur 1,5-5 kHz, taux irregulier (gamma), amplitudes en loi de puissance."""
    y = np.zeros(n + 600)
    t = 0.0
    while True:
        rate = rng.uniform(rate_lo, rate_hi)
        t += rng.gamma(2.0, 1.0 / (2 * rate))
        i = int(t * SR)
        if i >= n:
            break
        f = rng.uniform(1500, 5000)
        tau = rng.uniform(0.0007, 0.0018)
        L = int(tau * 6 * SR)
        k = np.arange(L) / SR
        amp = rng.pareto(2.5) * 0.25 + 0.08
        y[i:i + L] += min(amp, 0.9) * np.exp(-k / tau) * np.sin(2 * np.pi * f * k + rng.uniform(0, 6.28))
    return y[:n]


def rain(dur=BED_DUR):
    n = n_of(dur)
    chans = []
    for c in range(2):
        rng = rng_for("rain", c)
        bed = filt(colored_noise(rng, n, -3.0), lo=600, hi=9000, order=3)
        bed *= smooth_noise(rng, n, 0.3, 4.0)
        d = filt(_drops(rng, n), lo=1200, hi=7000, order=2)
        ch = bed + 0.3 * d / (np.std(d) + 1e-9) * np.std(bed)
        chans.append(ch)
    chans[1] = _tdelay(chans[1], 11.0)
    x = np.stack(chans, axis=1)
    x = filt(x, lo=80)
    return _set_rms(x, -26.0)


def room_tone(dur=BED_DUR):
    n = n_of(dur)
    rng = rng_for("room_tone")
    x = filt(colored_noise(rng, n, -4.5), lo=110, hi=2500, order=4) * smooth_noise(rng, n, 0.15, 2.0)
    return _set_rms(x, -30.0)


_VOWELS = [(730, 1090), (530, 1840), (270, 2290), (570, 840), (300, 870), (660, 1720), (400, 1900), (450, 1100)]


def _glottal(rng, n, f_lo, f_hi):
    """Train d'impulsions (dent de scie) de hauteur variable : vibrato + jitter + glissandi lents."""
    t = np.arange(n) / SR
    base = rng.uniform(f_lo, f_hi)
    gl = np.cumsum(rng.standard_normal(max(4, int(t[-1] * 3) + 4)) * 0.35)
    gl = np.interp(t * 3.0, np.arange(len(gl)), gl - gl.mean())
    f0 = base * (1 + 0.04 * gl / (np.std(gl) + 1e-9)) * (1 + 0.012 * np.sin(2 * np.pi * rng.uniform(4.5, 6) * t))
    f0 *= 1 + 0.006 * rng.standard_normal(n).cumsum() / np.sqrt(np.arange(1, n + 1))[::-1] * 0  # (jitter neutralise)
    ph = np.cumsum(f0) / SR
    saw = 2 * (ph - np.floor(ph)) - 1
    return saw - np.mean(saw)


def _formant_response(f, f1, f2, bw1=90.0, bw2=130.0):
    r = 1.0 / (1 + ((f - f1) / bw1) ** 2) + 0.6 / (1 + ((f - f2) / bw2) ** 2) + 0.03
    return r


def _voice(rng, n, f_lo, f_hi):
    """Une voix : source glottale, formants changeant par segments de 120-250 ms (OLA), phrases + silences."""
    src = _glottal(rng, n, f_lo, f_hi)
    out = np.zeros(n)
    pos = 0
    seg = 0
    prev = rng.integers(len(_VOWELS))
    while pos < n:
        L = int(rng.uniform(0.12, 0.25) * SR)
        ext = int(0.06 * SR)
        a, b = max(0, pos - ext), min(n, pos + L + ext)
        chunk = src[a:b] * np.hanning(b - a)
        v = _VOWELS[(prev + rng.integers(1, len(_VOWELS))) % len(_VOWELS)]
        prev = _VOWELS.index(v)
        f = _freqs(b - a)
        sh = rng.uniform(0.9, 1.15)
        H = _formant_response(f, v[0] * sh, v[1] * sh)
        out[a:b] += np.fft.irfft(np.fft.rfft(chunk) * H, b - a)
        pos += L
        seg += 1
    out /= (np.std(out) + 1e-9)
    # phrases 0,8-2 s separees de silences 0,4-1,5 s, enveloppe lisse
    env = np.zeros(n)
    t = rng.uniform(0, 0.8)
    while t < n / SR:
        d = rng.uniform(0.8, 2.0)
        i0, i1 = int(t * SR), min(n, int((t + d) * SR))
        env[i0:i1] = 1.0
        t += d + rng.uniform(0.4, 1.5)
    k = int(0.12 * SR)
    env = np.convolve(env, np.hanning(k) / np.hanning(k).sum(), mode="same")
    return out * env


def murmur(dur=BED_DUR):
    n = n_of(dur)
    L = np.zeros(n)
    R = np.zeros(n)
    nv = 7
    for v in range(nv):
        rng = rng_for("murmur", v)
        male = v % 2 == 0
        x = _voice(rng, n, *(((90, 135) if male else (170, 250))))
        x = filt(x, lo=120, hi=3500, order=3)
        g = 10 ** (rng.uniform(-6, 0) / 20)
        p = (v / (nv - 1)) * 1.6 - 0.8 + rng.uniform(-0.1, 0.1)  # pan distinct
        ang = (p + 1) * np.pi / 4
        L += g * np.cos(ang) * x
        R += g * np.sin(ang) * x
    x = np.stack([L, R], axis=1)
    # tintements de vaisselle rares (5, fort bas)
    rng = rng_for("murmur_clinks")
    for i in range(5):
        c = cup_clink(var=int(rng.integers(0, 1000)))
        c = 0.05 * c / (np.max(np.abs(c)) + 1e-9) * np.max(np.abs(x))
        t0 = int(rng.uniform(0.5, dur - 1.0) * SR)
        p = rng.uniform(-0.7, 0.7)
        ang = (p + 1) * np.pi / 4
        k = min(len(c), n - t0)
        x[t0:t0 + k, 0] += np.cos(ang) * c[:k]
        x[t0:t0 + k, 1] += np.sin(ang) * c[:k]
    x = apply_reverb(x, "cafe")
    x = filt(x, lo=100, hi=3500, order=2)
    return _set_rms(x, -26.0)


_NOTES = {"E2": 82.41, "F2": 87.31, "A2": 110.0, "C3": 130.81, "E3": 164.81, "G3": 196.0, "A3": 220.0, "B3": 246.94,
          "C4": 261.63}


def _tone(freq_t, rng, kind):
    ph = np.cumsum(freq_t) / SR + rng.uniform(0, 1)
    if kind == "tri":
        return 2 * np.abs(2 * (ph - np.floor(ph + 0.5))) - 1
    return np.sin(2 * np.pi * ph)


def pad(dur=BED_DUR):
    """Am9 -> Fmaj7 : 2 accords, voix triangle+sinus detune +-5 cents, attaque 0,8 s, wow 0,3 Hz (3 cents)."""
    n = n_of(dur)
    t = np.arange(n) / SR
    chords = [["A2", "E3", "G3", "B3", "C4"], ["F2", "C3", "E3", "A3", "C4"]]
    t_sw = dur * 0.5
    wow = 1 + (3.0 / 1200) * np.log(2) * np.sin(2 * np.pi * 0.3 * t)
    out = np.zeros((n, 2))
    for ci, ch in enumerate(chords):
        env = np.minimum(1.0, t / 0.8) if ci == 0 else None
        if ci == 0:
            gate = 0.5 + 0.5 * np.cos(np.pi * np.clip((t - t_sw + 0.7) / 1.4, 0, 1))
            env = np.minimum(1.0, t / 0.8) ** 2 * gate
        else:
            env = 0.5 - 0.5 * np.cos(np.pi * np.clip((t - t_sw + 0.7) / 1.4, 0, 1))
        for ni, nm in enumerate(ch):
            rng = rng_for("pad_%d_%d" % (ci, ni))
            for c in range(2):
                cents = rng.uniform(-5, 5)
                f = _NOTES[nm] * 2 ** (cents / 1200) * wow
                kind = "tri" if (ni + c) % 2 == 0 else "sin"
                w = 1.0 / (1 + 0.15 * ni)
                if nm in ("E2", "F2", "A2"):
                    kind, w = "sin", 0.4
                out[:, c] += w * env * _tone(f, rng, kind)
    out = filt(out, lo=70, hi=1600, order=2)
    out = apply_reverb(out, "cafe")
    return _set_rms(out, -26.0)


# ------------------------------------------------------------------ evenements
def _damped(freq, tau, dur, phase=0.0):
    k = np.arange(n_of(dur)) / SR
    return np.exp(-k / tau) * np.sin(2 * np.pi * freq * k + phase)


def _place(buf, x, t):
    i = int(t * SR)
    k = min(len(x), len(buf) - i)
    if k > 0:
        buf[i:i + k] += x[:k]


def _step(kind, side, var=0):
    s = 0 if side == "L" else 1
    rng = rng_for("step_%s_%s" % (kind, side), var)
    n = n_of(0.5)
    y = np.zeros(n)
    if kind == "wet":
        f_body = (190.0 if s == 0 else 215.0) * rng.uniform(0.96, 1.04)
        y += 1.0 * _damped(f_body, 0.022, 0.5, rng.uniform(0, 0.5))
        y += 0.5 * _damped(f_body * 1.9, 0.015, 0.5)
        click = filt(rng.standard_normal(n), lo=1000 + 200 * s, hi=3000 + 300 * s, order=2)
        k = np.arange(n) / SR
        y += 1.3 * click * np.exp(-k / 0.0035)
        sp = filt(rng.standard_normal(n), lo=2000, hi=6500, order=2)
        senv = np.where(k < 0.004, k / 0.004, np.exp(-(k - 0.004) / 0.045)) * (1 + 0.5 * np.sin(2 * np.pi * 38 * k))
        y += 0.65 * sp * senv * 0.9
        y = filt(y, lo=110, order=4)
    else:
        f_body = rng.uniform(120, 250)
        y += 1.0 * _damped(f_body, 0.035, 0.5, 0.3)
        mode = rng.uniform(250, 600)
        y += 0.45 * _damped(mode, 0.03, 0.5)
        k = np.arange(n) / SR
        click = filt(rng.standard_normal(n), lo=1100, hi=2200, order=2)
        y += 0.7 * click * np.exp(-k / 0.004)
        y = filt(y, lo=100, order=4)
    y = y * np.minimum(1.0, np.arange(n) / (0.0008 * SR))
    y = fade_edges(y, 0.5, 20.0)
    return _set_peak(y, 0.8)


def step_wet(side="L", var=0):
    return _step("wet", side, var)


def step_wood(side="L", var=0):
    return _step("wood", side, var)


def door_latch():
    rng = rng_for("door_latch")
    n = n_of(0.4)
    y = np.zeros(n)
    for t, fc, bw in ((0.02, 1200, 500), (0.045, 2800, 900)):
        c = filt(rng.standard_normal(n_of(0.02)), lo=fc - bw, hi=fc + bw, order=2)
        k = np.arange(len(c)) / SR
        c = c * np.exp(-k / 0.0025) + 0.5 * _damped(fc, 0.004, 0.02)
        _place(y, c, t)
    k = np.arange(n) / SR
    air = filt(rng.standard_normal(n), lo=90, hi=480, order=3)
    aenv = np.where(k < 0.06, 0, np.minimum(1, (k - 0.06) / 0.03)) * np.exp(-np.maximum(0, k - 0.09) / 0.06)
    y = y / (np.max(np.abs(y)) + 1e-9) + 0.55 * air / (np.max(np.abs(air)) + 1e-9) * aenv
    y = filt(y, lo=110, order=4)
    y = fade_edges(y, 0.5, 30.0)
    return _set_peak(y, 0.8)


BELL_F0 = 1100.0
BELL_PARTIALS = [(1.0, 1.0, 0.55), (2.76, 0.6, 0.30), (5.40, 0.35, 0.16), (8.93, 0.18, 0.08)]  # ratio, amp, tau


def bell():
    rng = rng_for("bell")
    n = n_of(1.2)
    y = np.zeros(n)
    for strike, (t, det, g) in enumerate(((0.0, 0.0, 1.0), (0.17, 2.0, 0.8))):
        s = np.zeros(n)
        for r, a, tau in BELL_PARTIALS:
            f = BELL_F0 * r + (det * r if strike else 0.0)
            ph = rng.uniform(0, 6.28)
            s += a * _damped(f, tau, 1.2, ph)
        tick = filt(rng.standard_normal(n_of(0.01)), lo=2500, hi=9000, order=2)
        tick = tick * np.exp(-np.arange(len(tick)) / SR / 0.0008)
        s[:len(tick)] += 0.4 * tick
        _place(y, g * s, t) if False else None
        i = int(t * SR)
        y[i:] += g * s[:n - i]
    y = fade_edges(y, 0.3, 40.0)
    return _set_peak(y, 0.8)


def cup_clink(var=0):
    rng = rng_for("cup_clink", var)
    n = n_of(0.5)
    y = np.zeros(n)
    for f, a, tau in ((2400, 1.0, 0.14), (4100, 0.6, 0.10), (6300, 0.35, 0.07)):
        y += a * _damped(f * rng.uniform(0.98, 1.02), tau * rng.uniform(0.8, 1.2), 0.5, rng.uniform(0, 6.28))
    tick = filt(rng.standard_normal(n), lo=2000, hi=8000, order=2) * np.exp(-np.arange(n) / SR / 0.0015)
    y += 0.5 * tick
    y = fade_edges(y, 0.3, 40.0)
    return _set_peak(y, 0.8)


def spoon():
    rng = rng_for("spoon")
    n = n_of(0.8)
    y = np.zeros(n)
    t = 0.04
    for i in range(int(rng.integers(3, 6))):
        c = cup_clink(var=100 + i)[:n_of(0.25)] * rng.uniform(0.3, 1.0)
        _place(y, c, t)
        t += rng.uniform(0.09, 0.2)
        if t > 0.6:
            break
    y = fade_edges(y, 0.3, 60.0)
    return _set_peak(y, 0.8)


# ------------------------------------------------------------------ catalogue / rendu
def build_stems():
    s = {}
    s["rain"] = rain()
    s["room_tone"] = room_tone()
    s["murmur"] = murmur()
    s["pad"] = pad()
    for side in ("L", "R"):
        s["step_wet_" + side] = step_wet(side)
        s["step_wood_" + side] = step_wood(side)
    s["door_latch"] = door_latch()
    s["bell"] = bell()
    s["cup_clink"] = cup_clink()
    s["spoon"] = spoon()
    return {k: np.nan_to_num(v).astype(np.float32) for k, v in s.items()}


def _write_wav(path, x):
    import wave
    x = np.clip(x, -1.0, 1.0)
    d = np.round(x * 32767).astype("<i2") if False else None
    # float32 WAV (format 3) ecrit a la main (module wave ne gere que le PCM)
    ch = 1 if x.ndim == 1 else x.shape[1]
    data = np.ascontiguousarray(x.astype("<f4")).tobytes()
    hdr = b"RIFF" + (36 + len(data)).to_bytes(4, "little") + b"WAVE"
    hdr += b"fmt " + (16).to_bytes(4, "little") + (3).to_bytes(2, "little") + ch.to_bytes(2, "little")
    hdr += SR.to_bytes(4, "little") + (SR * ch * 4).to_bytes(4, "little") + (ch * 4).to_bytes(2, "little") + (32).to_bytes(2, "little")
    hdr += b"data" + len(data).to_bytes(4, "little")
    with open(path, "wb") as f:
        f.write(hdr + data)


def spectral_centroid(x):
    m = x if x.ndim == 1 else x.mean(axis=1)
    X = np.abs(np.fft.rfft(m)) ** 2
    f = _freqs(len(m))
    return float((f * X).sum() / (X.sum() + 1e-12))


def render_all(out_dir=DEFAULT_OUT):
    os.makedirs(out_dir, exist_ok=True)
    stems = build_stems()
    cat = {}
    for name, x in stems.items():
        _write_wav(os.path.join(out_dir, name + ".wav"), x)
        cat[name] = {"dur_s": round(len(x) / SR, 4), "rms_dbfs": round(dbfs(rms(x)), 2),
                     "peak": round(float(np.max(np.abs(x))), 4), "centroid_hz": round(spectral_centroid(x))}
    with open(os.path.join(os.path.dirname(os.path.abspath(out_dir)), "catalog.json"), "w") as f:
        json.dump(cat, f, indent=1)
    return cat


# ------------------------------------------------------------------ mesures / selftest
def _hash(x):
    return hashlib.md5(np.ascontiguousarray(x.astype("<f4")).tobytes()).hexdigest()


def _peak_over_floor(x, f0, bw=0.03):
    m = x if x.ndim == 1 else x.mean(axis=1)
    w = np.hanning(len(m))
    X = np.abs(np.fft.rfft(m * w))
    f = _freqs(len(m))
    sel = (f > f0 * (1 - bw)) & (f < f0 * (1 + bw))
    ref = (f > f0 * 0.7) & (f < f0 * 1.4) & ~sel
    return 20 * np.log10(X[sel].max() / (np.median(X[ref]) + 1e-12))


def selftest():
    ok = True

    def check(c, msg):
        nonlocal ok
        print(("OK   " if c else "FAIL ") + msg)
        ok &= bool(c)

    a = build_stems()
    b = build_stems()
    check(all(_hash(a[k]) == _hash(b[k]) for k in a), "determinisme (2 appels = meme hash) sur %d stems" % len(a))
    check(all(np.isfinite(v).all() for v in a.values()), "pas de NaN/inf")
    check(all(np.max(np.abs(v)) < 0.95 for v in a.values()), "crete < 0.95 : max %.3f" % max(np.max(np.abs(v)) for v in a.values()))
    low = {}
    for k, v in a.items():
        m = v if v.ndim == 1 else v.mean(axis=1)
        X = np.abs(np.fft.rfft(m)) ** 2
        f = _freqs(len(m))
        low[k] = 10 * np.log10(X[f < 80].sum() / (X.sum() + 1e-20) + 1e-12)
    check(all(v < -20 for v in low.values()), "energie < 80 Hz < -20 dB du total (max %.1f dB: %s)" % (max(low.values()), max(low, key=low.get)))
    cw, cd = spectral_centroid(a["step_wet_L"]), spectral_centroid(a["step_wood_L"])
    check(cw > 1.15 * cd, "centroide pas wet %.0f Hz > pas bois %.0f Hz" % (cw, cd))
    pk = [_peak_over_floor(a["bell"], BELL_F0 * r) for r, _, _ in BELL_PARTIALS[:3]]
    check(all(p > 15 for p in pk), "cloche 3 partiels dB/plancher : " + ", ".join("%.1f" % p for p in pk))
    # pluie : pas de raie tonale (> 15 dB au-dessus du plancher local, spectre lisse)
    m = a["rain"].mean(axis=1)
    X = np.abs(np.fft.rfft(m * np.hanning(len(m))))
    f = _freqs(len(m))
    band = (f > 700) & (f < 8000)
    Xl = 20 * np.log10(X[band] + 1e-12)
    k = 200
    med = np.array([np.median(Xl[max(0, i - k):i + k]) for i in range(0, len(Xl), 50)])
    pk_rain = float(max(Xl[i:i + 50].max() - med[i // 50] for i in range(0, len(Xl) - 49, 50)))
    check(pk_rain < 15, "pluie : raie max %.1f dB au-dessus du plancher local (<15)" % pk_rain)
    # murmure : modulation 3-5 Hz
    mm = a["murmur"].sum(axis=1)
    hop = int(0.01 * SR)
    env = np.sqrt(np.convolve(mm ** 2, np.ones(hop) / hop, mode="valid")[::hop])
    E = np.abs(np.fft.rfft(env - env.mean()))
    fe = np.fft.rfftfreq(len(env), 0.01)
    ref = ((fe >= 1.5) & (fe < 3)) | ((fe > 5) & (fe <= 8))
    pk35 = 10 * np.log10(np.mean(E[(fe >= 3) & (fe <= 5)] ** 2) / np.mean(E[ref] ** 2))
    check(pk35 < 6, "murmure : pic modulation 3-5 Hz = %.1f dB au-dessus du fond 1,5-3 + 5-8 Hz (cible <6)" % pk35)
    print("RESULT", "PASS" if ok else "FAIL")
    return ok, dict(centroid_wet=cw, centroid_wood=cd, bell=pk, rain_line=pk_rain, mod35=pk35)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--render", nargs="?", const=DEFAULT_OUT)
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest()[0] else 1)
    if a.render:
        print(json.dumps(render_all(a.render), indent=1))
