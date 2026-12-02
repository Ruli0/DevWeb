#!/usr/bin/env python3
"""
Musique « aura farming » (sombre, profonde, lente, énormément de réverbération) avec un DROP calme et profond sur la chute — synthétisée hors ligne, aucune musique tierce.
  python3 scripts/musique-aura.py musique <sortie.wav> <durée_s> [--bpm 84] [--drop T]       → lit de musique seul
  python3 scripts/musique-aura.py mixer <voix_ou_video> <sortie> [--bpm 84] [--drop T]        → voix (ou piste audio de la vidéo) + musique, musique baissée sous la voix ;
                                                                                               une vidéo (.mp4) est recopiée sans ré-encodage.
Structure : avant le drop = nappe sombre filtrée, battement de cœur (lub-dub) étouffé, rares notes pincées noyées de réverbération ; montée (≈ 3,5 s) avec souffle et basse qui gonfle ;
            silence quasi total (0,6 s, seule la queue de réverbération résonne) ; DROP = grosse note de sub qui plonge, nappe qui s'ouvre, kick doux sur chaque temps + dub fantôme,
            basse La-Fa-Do-Sol pompée par le kick, charley et clap très bas, arpège plus présent.
"""
import sys, os, subprocess, numpy as np, soundfile as sf
SR = 44100
def ff(*a): subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *a], check=True)
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def bruit(n, seed, fc): x = np.random.default_rng(seed).normal(0, 1, n); return x - np.convolve(x, np.ones(fc) / fc, 'same')
def passe_bas(x, fc):   # filtre par masque en fréquence (hors temps réel : fichiers entiers)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= 1 / (1 + (f / fc) ** 4); return np.fft.irfft(X, len(x))
def reverb(x, rt=5.0, seed=1, sombre=3800):
    n = int(SR * rt * 1.1); t = np.arange(n) / SR; ir = np.random.default_rng(seed).normal(0, 1, n) * np.exp(-t / (rt / 6.9)); ir[:int(SR * 0.03)] = 0
    ir = passe_bas(ir, sombre); ir /= np.sqrt(np.sum(ir ** 2)); L = len(x) + n; m = 1 << (L - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x)]
def kick(g, f0=120, f1=40, dec=0.15, dur=0.5):
    n = int(SR * dur); t = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 26)) / SR; return g * np.sin(ph) * env(n, 0.003, dec)
def ajoute(buf, x, t0):
    a = int(t0 * SR)
    if a < len(buf) and a >= 0: buf[a:a + len(x)] += x[:len(buf) - a]
def synth(duree, bpm=84, drop=None):
    drop = drop if drop is not None else duree * 0.75; N = int(SR * (duree + 6)); b = 60 / bpm; t = np.arange(N) / SR; bar = 4 * b
    sec, hum = np.zeros(N), np.zeros(N); pad_s, pad_o, arp, ras = np.zeros(N), np.zeros(N), np.zeros(N), np.zeros(N)
    racines = [55.0, 43.65, 65.41, 49.0]; accords = [[220, 261.63, 329.63], [174.61, 220, 261.63], [261.63, 329.63, 392], [196, 246.94, 293.66]]
    # --- nappes (version sombre et version ouverte), un accord par mesure ---
    for m in range(int((duree + 6) / bar) + 1):
        a, z = int(m * bar * SR), min(N, int((m + 1) * bar * SR)); c = m % 4
        if z <= a: break
        e = np.minimum(1, np.arange(z - a) / SR / 1.4) * np.minimum(1, (z - a - np.arange(z - a)) / SR / 0.6 + 0.0) ** 0 
        tt = t[a:z]; s = np.zeros(z - a)
        for f in accords[c]:
            for det in (-0.5, 0.0, 0.6): s += np.sin(2 * np.pi * (f * 0.5 + det) * tt) * 0.5 + np.sin(2 * np.pi * (f + det) * tt) * 0.35 + 0.15 * np.sin(6 * np.pi * (f + det) * tt)
        pad_s[a:z] += s * e * 0.05
    pad_o[:] = pad_s
    pad_s = passe_bas(pad_s, 420); pad_o = passe_bas(pad_o, 2600)
    ouv = np.clip((t - drop) / 1.8, 0, 1)                       # la nappe s'ouvre après le drop
    pad = pad_s * (1 - ouv) * np.clip(1 + (t - (drop - 3.5)).clip(0, 3.5) / 3.5 * 0.9, 1, 1.9) + pad_o * ouv * 1.1
    # --- battement de cœur (lub-dub), étouffé avant le drop ---
    for i in range(0, int((duree + 4) / b) + 1, 2):
        t0 = i * b
        if drop - 0.6 < t0 < drop: continue
        g = 0.55 if t0 < drop else 0.75
        ajoute(hum, kick(g, 95, 45, 0.12, 0.35), t0); ajoute(hum, kick(g * 0.55, 85, 50, 0.1, 0.25), t0 + 0.45 * b)
    # --- arpège : rare avant le drop, plus présent après ---
    for m in range(int((duree + 6) / bar) + 1):
        c = m % 4; notes = accords[c] + [x * 2 for x in accords[c]]
        for s_ in range(8):
            t0 = m * bar + s_ * b / 2
            if (t0 < drop and (s_ not in (0, 5) or m % 2)) or (drop - 0.6 < t0 < drop): continue
            f = notes[[0, 2, 4, 3, 1, 5, 2, 4][s_]] * 2; d = int(SR * 0.9); tt = np.arange(d) / SR
            ajoute(arp, (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(6 * np.pi * f * tt)) * env(d, 0.005, 0.28) * (0.05 if t0 < drop else (0.06 if s_ % 2 == 0 else 0.04)), t0)
    # --- montée : souffle + glissando + basse qui gonfle ---
    a, z = int((drop - 3.5) * SR), int((drop - 0.6) * SR); u = np.linspace(0, 1, z - a)
    ras[a:z] += bruit(z - a, 5, 8) * u ** 2.2 * 0.16 + np.sin(2 * np.pi * np.cumsum(160 + 900 * u ** 2) / SR) * u ** 2.5 * 0.05
    # --- drop : grosse note de sub qui plonge, puis groove calme ---
    n = int(SR * 3.2); tt = np.arange(n) / SR; boom = np.sin(2 * np.pi * np.cumsum(38 + 52 * np.exp(-tt * 9)) / SR) * env(n, 0.004, 1.1) * 1.0
    ajoute(hum, boom, drop)
    pompe = np.ones(N); bass = np.zeros(N); hats, claps = np.zeros(N), np.zeros(N)
    i0 = int(np.ceil(drop / b))
    for i in range(i0, int((duree + 5) / b)):
        t0 = i * b if i * b >= drop else drop
        k = kick(0.8 if i % 4 == 0 else 0.62); ajoute(hum, k, t0)
        if i % 2 == 0: ajoute(hum, kick(0.3, 105, 52, 0.1, 0.25), t0 + 0.72 * b)
        n_ = min(int(b * SR), N - int(t0 * SR)); a_ = int(t0 * SR); pompe[a_:a_ + n_] *= 1 - 0.75 * np.exp(-np.arange(n_) / SR / 0.16)
        h = bruit(int(SR * 0.06), i, 6) * env(int(SR * 0.06), 0.001, 0.014) * 0.06; ajoute(hats, h, t0 + b / 2)
        if i % 2 == 1: ajoute(claps, bruit(int(SR * 0.2), 50 + i, 14) * env(int(SR * 0.2), 0.002, 0.06) * 0.07, t0)
    for m in range(int(drop / bar), int((duree + 6) / bar) + 1):
        a, z = int(max(m * bar, drop) * SR), min(N, int((m + 1) * bar * SR))
        if z <= a: continue
        c = m % 4; e = np.minimum(1, np.arange(z - a) / SR / 0.06) * np.minimum(1, (z - a - np.arange(z - a)) / SR / 0.1)
        bass[a:z] += (np.sin(2 * np.pi * racines[c] * t[a:z]) * 0.55 + 0.08 * np.sin(4 * np.pi * racines[c] * t[a:z])) * e
    bass += np.sin(2 * np.pi * np.cumsum(30 + 25 * np.clip((t - (drop - 3.5)) / 2.9, 0, 1) ** 2) / SR) * np.clip((t - (drop - 3.5)) / 2.9, 0, 1) ** 2 * (t < drop - 0.6) * 0.25
    bass *= pompe
    # --- silence juste avant le drop (sur la partie sèche ET envoyée à la réverbération, la queue des notes précédentes continue) ---
    trou = np.ones(N); g0, g1 = int((drop - 0.6) * SR), int(drop * SR); trou[g0:g1] = 0.0; trou[g0 - int(0.05 * SR):g0] = np.linspace(1, 0, int(0.05 * SR))
    hum *= trou; bass *= trou; ras_t = ras * np.clip(1 - (t - (drop - 0.7)).clip(0) / 0.1, 0, 1) * (t < drop)
    envoi = (pad * (1 - (t > drop - 0.6) * (t < drop) * 1.0) + arp + claps * 1.5 + hats * 0.7 + ras_t * 0.6) * np.minimum(1, t / 2.5)
    sec_ = (bass + hum) * np.minimum(1, t / 2.0)
    humide_l = reverb(envoi, 5.5, 1); humide_r = reverb(envoi, 5.5, 2)
    secpad = (pad * 0.35 * trou + arp * 0.4 + hats * 0.5 + claps * 0.3 + ras_t * 0.8) * np.minimum(1, t / 2.5)
    L = sec_ + secpad + humide_l * 1.6; R = sec_ + np.roll(secpad, int(SR * 0.011)) + humide_r * 1.6
    fin = np.minimum(1, np.clip(duree + 1.2 - t, 0, None) / 1.2)
    st = np.stack([L * fin, R * fin], 1)[:int(SR * (duree + 1.5))]; return st / (np.abs(st).max() + 1e-6) * 0.9
def lit(args, nom, defaut=None):
    if nom in args: i = args.index(nom); v = args[i + 1]; del args[i:i + 2]; return float(v)
    return defaut
def musique(sortie, dur, bpm, drop):
    sf.write(sortie + '.brut.wav', synth(dur, bpm, drop), SR)
    ff('-i', sortie + '.brut.wav', '-af', 'highpass=f=28,loudnorm=I=-23:TP=-3', '-ar', str(SR), sortie); os.remove(sortie + '.brut.wav')
if __name__ == '__main__':
    a = sys.argv[1:]; mode = a.pop(0); bpm = lit(a, '--bpm', 84); drop = lit(a, '--drop')
    if mode == 'musique': musique(a[0], float(a[1]), bpm, drop); print('musique', a[0])
    else:
        entree, sortie = a[0], a[1]; video = entree.lower().endswith(('.mp4', '.mov'))
        dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', entree]))
        mus = a[2] if len(a) > 2 else sortie + '.musique.wav'
        if len(a) <= 2: musique(mus, dur, bpm, drop)
        graph = '[1:a]aformat=channel_layouts=stereo[m];[0:a]aformat=channel_layouts=stereo,asplit=2[v][sc];[m][sc]sidechaincompress=threshold=0.04:ratio=5:attack=40:release=700[md];[v][md]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[a]'
        args = ['-i', entree, '-i', mus, '-filter_complex', graph, '-map', '[a]']
        if video: args = ['-i', entree, '-i', mus, '-filter_complex', graph, '-map', '0:v', '-map', '[a]', '-c:v', 'copy']
        ff(*args, '-c:a', 'aac' if video else 'libmp3lame', '-b:a', '192k', sortie); print('mixé', sortie)
