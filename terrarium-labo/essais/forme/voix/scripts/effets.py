#!/usr/bin/env python3
"""
Réactions vocales synthétisées (modèle source-filtre, sans enregistrement) : rire, ricanement, soupir, « hm », souffle du nez, respiration.
Source glottale (impulsions de Rosenberg avec jitter/souffle) filtrée par des formants de voyelle ; attaque aspirée « h », rafales qui
s'espacent, hauteur qui descend, intensité qui monte puis retombe — le « Ha ha ha » classique (v1) répétait un échantillon Kokoro rééchantillonné
(formants déplacés, rafales identiques) : c'était la cause du rendu artificiel.
Utilisation : from effets import rire, soupir, hm, souffle_nez, respiration   (toutes renvoient un tableau float32 à 24 kHz)
   python3 effets.py <dossier>   → écrit des échantillons .wav
"""
import sys, os, numpy as np
from scipy import signal
SR = 24000

def _rng(seed): return np.random.default_rng(seed)

def _lisse(n, rng, fc=8.0):
    """Bruit lent (modulation naturelle), écart-type ~1."""
    b, a = signal.butter(2, fc / (SR / 2)); x = signal.lfilter(b, a, rng.normal(0, 1, n)); return x / (x.std() + 1e-9)

def _glotte(f0, rng, souffle=0.15, jitter=0.012):
    """Train d'impulsions de Rosenberg (dérivée) à fréquence variable f0[n] (Hz) + bruit d'aspiration."""
    n = len(f0); f = f0 * (1 + jitter * _lisse(n, rng, 40)); ph = np.cumsum(f / SR) % 1.0
    tp, tn = 0.42, 0.14
    u = np.where(ph < tp, 0.5 * (1 - np.cos(np.pi * ph / tp)), np.where(ph < tp + tn, np.cos(np.pi * (ph - tp) / (2 * tn)), 0.0))
    d = np.diff(u, prepend=0.0) * 30
    asp = rng.normal(0, 1, n) * (0.25 + 0.75 * u)
    return d + souffle * asp * 2.0

def _formants(x, fmts, bws=None):
    """Cascade de résonateurs du 2ᵈ ordre (gain unité en continu)."""
    bws = bws or [60 + 0.06 * f for f in fmts]
    for f, bw in zip(fmts, bws):
        r = np.exp(-np.pi * bw / SR); th = 2 * np.pi * f / SR
        b = [1 - r]; a = [1, -2 * r * np.cos(th), r * r]; x = signal.lfilter(b, a, x)
    return x

VOY = {'a': (730, 1100, 2500), 'e': (560, 1750, 2550), 'ae': (660, 1700, 2400), 'i': (350, 2100, 2800), 'o': (500, 900, 2500), 'u': (330, 900, 2300), 'schwa': (500, 1400, 2400)}

def _enveloppe(n, att=0.012, dec=0.09, tail=1.0):
    t = np.arange(n) / SR; e = np.minimum(1, t / att) * np.exp(-t / dec * tail); return e

def _bruit_filtre(dur, f1, f2, rng, ordre=3):
    n = int(SR * dur); x = rng.normal(0, 1, n); sos = signal.butter(ordre, [f1 / (SR / 2), min(f2, 11500) / (SR / 2)], 'bandpass', output='sos'); return signal.sosfilt(sos, x).astype(np.float32)

def _norm(x, pic=0.5): return (x / (np.abs(x).max() + 1e-9) * pic).astype(np.float32)

def _salve(f_debut, f_fin, dur, voy, rng, souffle=0.2, aspiration=0.05, niveau=1.0):
    """Une rafale « ha » : attaque aspirée (h) puis voisement qui descend de f_debut à f_fin."""
    n = int(SR * dur); u = np.linspace(0, 1, n)
    f0 = f_debut * (f_fin / f_debut) ** (u ** 0.8)
    v = _formants(_glotte(f0, rng, souffle), VOY[voy])
    v *= _enveloppe(n, 0.02, dur * 0.55, 1.0) * np.minimum(1, np.arange(n) / (SR * 0.02))
    # h aspiré au début : bruit à travers les mêmes formants, ~ 40 ms
    na = int(SR * aspiration); h = _formants(rng.normal(0, 1, na), VOY[voy], [150, 200, 300]) * np.hanning(na) * 0.6 if na else np.zeros(0)
    out = np.concatenate([h, v]).astype(np.float32); fo = int(SR * 0.03); out[-fo:] *= np.linspace(1, 0, fo) ** 2; return _norm(out, niveau * 0.5)

def rire(kind='moyen', f0=165.0, seed=1, force=1.0):
    """kind : 'ricane' (heh-heh, nasal, discret), 'court' (3 « ha »), 'moyen' (5), 'long' (8 + reprise d'air). f0 = hauteur du rire (≈ voix parlée +4 demi-tons)."""
    rng = _rng(seed); N = {'ricane': 3, 'court': 3, 'moyen': 5, 'long': 8}[kind]
    voy = 'e' if kind == 'ricane' else 'a'; out = np.zeros(int(SR * (0.35 + 0.26 * N + 1.0)), np.float32); t = 0.02
    if kind == 'long':   # reprise d'air bruyante avant
        ins = _bruit_filtre(0.22, 400, 5000, rng) * np.hanning(int(SR * 0.22)) * 0.10; out[:len(ins)] += ins; t = 0.26
    base = f0 * (0.92 if kind == 'ricane' else 1.0)
    for i in range(N):
        vie = i / max(1, N - 1)
        # intensité : monte sur les 2 premières rafales, puis décroît
        niv = (0.75 + 0.25 * min(i, 1)) * (1 - 0.55 * vie) * force * (0.5 if kind == 'ricane' else 1) * rng.uniform(0.92, 1.05)
        fd = base * (1 - 0.14 * vie) * rng.uniform(0.97, 1.04); ff = fd * rng.uniform(0.80, 0.88)
        dur = (0.075 if kind == 'ricane' else 0.115) * (1 + 0.25 * vie) * rng.uniform(0.9, 1.1)
        s = _salve(fd, ff, dur, voy, rng, souffle=0.18 + 0.25 * vie, aspiration=0.045 if kind != 'ricane' else 0.03, niveau=niv)
        p = int(t * SR); out[p:p + len(s)] += s[:len(out) - p]
        # bruit de souffle entre deux rafales
        br = _bruit_filtre(0.1, 600, 4500, rng) * np.hanning(int(SR * 0.1)) * 0.035 * niv; q = p + int(0.5 * dur * SR); out[q:q + len(br)] += br[:max(0, len(out) - q)]
        t += (0.105 if kind == 'ricane' else 0.17) * (1 + 0.38 * vie) * rng.uniform(0.9, 1.12) + dur * 0.55
    if kind in ('moyen', 'long'):   # exhalation finale « hh... »
        ex = _bruit_filtre(0.35, 300, 4500, rng) * np.hanning(int(SR * 0.35)) ** 2 * 0.07 * force; p = int(t * SR); out[p:p + len(ex)] += ex[:max(0, len(out) - p)]
    idx = np.where(np.abs(out) > 0.004)[0]; out = out[:idx[-1] + int(SR * 0.05)] if len(idx) else out
    return _norm(out, 0.55 * min(1.0, force * 1.0 + 0.0))

def soupir(f0=105.0, seed=2, dur=0.8):
    """Soupir expiré : souffle formanté « haah » dont la hauteur et le volume baissent."""
    rng = _rng(seed); n = int(SR * dur); u = np.linspace(0, 1, n)
    env = (np.minimum(1, u / 0.12) * (1 - u) ** 1.4)
    air = _formants(rng.normal(0, 1, n), VOY['a'], [220, 260, 380]) * env
    f = f0 * (1 - 0.18 * u); v = _formants(_glotte(f, rng, 0.9, 0.02), VOY['a'], [120, 150, 250]) * env * np.clip((u - 0.15) / 0.2, 0, 1) * 0.35
    return _norm(air / (np.abs(air).max() + 1e-9) * 0.8 + v / (np.abs(v).max() + 1e-9) * 0.25, 0.4)

def hm(f0=112.0, seed=3, dur=0.42, montant=True):
    """« Hm » nasal fermé (réflexion/acquiescement) : voisement à travers des formants nasals + antirésonance, hauteur en cloche."""
    rng = _rng(seed); n = int(SR * dur); u = np.linspace(0, 1, n)
    f = f0 * 2 ** ((2.2 * np.sin(np.pi * u ** 0.9) * (1 if montant else -0.5)) / 12) * (1 - 0.04 * u)
    x = _glotte(f, rng, 0.05, 0.015); x = _formants(x, (250, 1050, 2350), (80, 220, 300))
    b, a = signal.iirnotch(850 / (SR / 2), 4); x = signal.lfilter(b, a, x)
    x *= np.minimum(1, u / 0.1) * np.minimum(1, (1 - u) / 0.22) ** 1.2
    return _norm(x, 0.35)

def souffle_nez(seed=4, dur=0.16):
    """Petit expiré nasal (« pff ») : amusement retenu."""
    rng = _rng(seed); x = _bruit_filtre(dur, 700, 3800, rng) * (np.hanning(int(SR * dur)) ** 1.5); x = _formants(x, (900, 2200), (500, 700)); return _norm(x, 0.2)

def respiration(dur=0.32, niveau=0.1, seed=5):
    """Inspiration discrète avant de parler : bruit rose filtré, montée lente, coupure plus franche."""
    rng = _rng(seed); n = int(SR * dur); x = _bruit_filtre(dur, 250, 4200, rng, 2); u = np.linspace(0, 1, n)
    env = np.minimum(1, u / 0.7) ** 1.5 * np.minimum(1, (1 - u) / 0.12); x = _formants(x * env, (700, 1800), (700, 900)) * 0.6 + x * env * 0.4
    return _norm(x, niveau)

if __name__ == '__main__':
    import soundfile as sf
    d = sys.argv[1]; os.makedirs(d, exist_ok=True)
    for k in ('ricane', 'court', 'moyen', 'long'):
        for who, f in (('grave', 150), ('medium', 175)): sf.write(f'{d}/rire-{k}-{who}.wav', rire(k, f), SR)
    sf.write(f'{d}/soupir.wav', soupir(), SR); sf.write(f'{d}/hm.wav', hm(), SR); sf.write(f'{d}/hm-descendant.wav', hm(montant=False), SR)
    sf.write(f'{d}/souffle-nez.wav', souffle_nez(), SR); sf.write(f'{d}/respiration.wav', respiration(), SR)
