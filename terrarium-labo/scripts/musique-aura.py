#!/usr/bin/env python3
"""
Musique « aura farming » (sombre, profonde, house / électro discrète avec battement de cœur), synthétisée hors ligne — aucune musique tierce.
  python3 scripts/musique-aura.py musique <sortie.wav> <durée_s> [bpm=118]      → lit de musique seul
  python3 scripts/musique-aura.py mixer <voix_ou_video> <sortie> [musique.wav]  → voix (ou piste audio de la vidéo) + musique, musique baissée automatiquement quand on parle ;
                                                                                  si l'entrée est une vidéo (.mp4), la vidéo est recopiée sans ré-encodage.
Construction : kick doux sur chaque temps + « dub » fantôme (lub-dub du cœur), charley et clap très bas, sub-basse en La mineur (La-Fa-Do-Sol) pompée par le kick,
nappe sombre filtrée, arpège de notes pincées avec écho. Niveau discret (≈ −26 LUFS avant compression par la voix).
"""
import sys, subprocess, numpy as np, soundfile as sf
SR = 44100
def env(n, a, d): # attaque / décroissance exponentielle
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def kick(g=1.0, f0=130, f1=42):
    n = int(SR * 0.42); t = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 28)) / SR
    return g * np.sin(ph) * env(n, 0.002, 0.13) * 0.95
def bruit(n, seed, fc):  # bruit filtré passe-haut grossier
    x = np.random.default_rng(seed).normal(0, 1, n); return x - np.convolve(x, np.ones(fc) / fc, 'same')
def synth(duree, bpm):
    N = int(SR * (duree + 2)); L = np.zeros(N); R = np.zeros(N); b = 60 / bpm; rng = np.random.default_rng(7)
    pompe = np.ones(N); kicks = []
    nb = int((duree + 2) / b)
    for i in range(nb):
        t0 = int(i * b * SR); k = kick(0.9 if i % 4 == 0 else 0.75); kicks.append(t0)
        L[t0:t0 + len(k)] += k[:N - t0]; R[t0:t0 + len(k)] += k[:N - t0]
        if i % 2 == 0:   # « dub » fantôme du battement de cœur (plus aigu, plus bas en volume)
            t1 = int((i + 0.72) * b * SR); d = kick(0.38, 105, 52)[:int(SR * 0.22)]; L[t1:t1 + len(d)] += d[:N - t1]; R[t1:t1 + len(d)] += d[:N - t1]
        h0 = int((i + 0.5) * b * SR); h = bruit(int(SR * 0.05), i, 6) * env(int(SR * 0.05), 0.001, 0.012) * 0.07; L[h0:h0 + len(h)] += h[:N - h0]; R[h0:h0 + len(h)] += h[:N - h0] * 0.8
        if i % 2 == 1:   # clap très bas, filtré
            c0 = int(i * b * SR); c = bruit(int(SR * 0.18), 100 + i, 12) * env(int(SR * 0.18), 0.002, 0.05) * 0.06; L[c0:c0 + len(c)] += c[:N - c0]; R[c0:c0 + len(c)] += c[:N - c0]
    for t0 in kicks:   # pompage de la basse et des nappes sur chaque kick
        n = min(int(b * SR), N - t0); pompe[t0:t0 + n] *= 1 - 0.8 * np.exp(-np.arange(n) / SR / 0.14)
    racines = [55.0, 43.65, 65.41, 49.0]; accords = [[220, 261.63, 329.63], [174.61, 220, 261.63], [261.63, 329.63, 392], [196, 246.94, 293.66]]
    t = np.arange(N) / SR; mesure = b * 4
    sub = np.zeros(N); pad = np.zeros(N); arp = np.zeros(N)
    for m in range(int((duree + 2) / mesure) + 1):
        a, z = int(m * mesure * SR), min(N, int((m + 1) * mesure * SR)); c = m % 4; n = z - a
        if n <= 0: break
        e = np.minimum(1, np.arange(n) / SR / 0.05) * np.minimum(1, (n - np.arange(n)) / SR / 0.08)
        sub[a:z] += np.sin(2 * np.pi * racines[c] * t[a:z]) * e * 0.55 + np.sin(4 * np.pi * racines[c] * t[a:z]) * e * 0.08
        ep = np.minimum(1, np.arange(n + int(SR * 0.6)) / SR / 0.9)[:n]
        for f in accords[c]:
            for det in (-0.4, 0.0, 0.5): pad[a:z] += (np.sin(2 * np.pi * (f + det) * t[a:z]) + 0.4 * np.sin(4 * np.pi * (f + det) * t[a:z]) * 0.5) * ep * 0.045
        notes = accords[c] + [x * 2 for x in accords[c]]
        for s in range(8):  # arpège (une note pincée par croche, motif fixe)
            f = notes[[0, 2, 4, 3, 1, 5, 2, 4][s]] * 2; t1 = a + int(s * b / 2 * SR); d = int(SR * 0.5); tt = np.arange(d) / SR
            if t1 + d < N: arp[t1:t1 + d] += (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(6 * np.pi * f * tt)) * env(d, 0.004, 0.18) * (0.05 if s % 2 else 0.035)
    L += sub * pompe + pad * (0.35 + 0.65 * pompe) + arp; R += sub * pompe + np.roll(pad, int(SR * 0.014)) * (0.35 + 0.65 * pompe) + np.roll(arp, int(SR * 0.37)) * 0.6
    fond = np.minimum(1, t / 2.0) * np.minimum(1, (duree + 1.5 - t).clip(0) / 1.5)  # entrée / sortie en fondu
    st = np.stack([L * fond, R * fond], 1); return st[:int(SR * duree)] / (np.abs(st).max() + 1e-6) * 0.9
def ff(*a): subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *a], check=True)
if sys.argv[1] == 'musique':
    out, dur = sys.argv[2], float(sys.argv[3]); bpm = float(sys.argv[4]) if len(sys.argv) > 4 else 118
    sf.write(out + '.brut.wav', synth(dur, bpm), SR)
    ff('-i', out + '.brut.wav', '-af', 'lowpass=f=5200,highpass=f=28,aecho=0.8:0.7:420|760:0.28|0.18,loudnorm=I=-24:TP=-3', '-ar', str(SR), out)
    import os; os.remove(out + '.brut.wav'); print('musique', out)
else:
    entree, sortie = sys.argv[2], sys.argv[3]; video = entree.lower().endswith(('.mp4', '.mov'))
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', entree]))
    mus = sys.argv[4] if len(sys.argv) > 4 else sortie + '.musique.wav'
    if len(sys.argv) <= 4: sf.write(mus + '.b.wav', synth(dur + 0.5, 118), SR); ff('-i', mus + '.b.wav', '-af', 'lowpass=f=5200,highpass=f=28,aecho=0.8:0.7:420|760:0.28|0.18,loudnorm=I=-24:TP=-3', '-ar', str(SR), mus)
    graph = '[1:a]aformat=channel_layouts=stereo[m];[0:a]aformat=channel_layouts=stereo,asplit=2[v][sc];[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=500[md];[v][md]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[a]'
    args = ['-i', entree, '-i', mus, '-filter_complex', graph, '-map', '[a]']
    if video: args = ['-i', entree, '-i', mus, '-filter_complex', graph, '-map', '0:v', '-map', '[a]', '-c:v', 'copy']
    ff(*args, '-c:a', 'aac' if video else 'libmp3lame', '-b:a', '192k', sortie); print('mixé', sortie)
