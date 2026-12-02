#!/usr/bin/env python3
"""
Sound design d'un dialogue vidéo : voix posées sur la timeline avec une petite pièce, ambiance (pièce ou foule + flashs), bruits de tissu et de chaise,
« whoosh » sur les cuts, coup sourd sur l'impact de la chute, battement tendu avant la chute ; ambiance abaissée sous les voix ; loudnorm −14 LUFS.
  python3 scripts/sound-design.py videos/dialogues/<id>.json <video> <sortie.mp4> [--decor bureau|tapis|plage] [--coupes essais/2d5/coupes.json] [--sans-video]
La piste audio de <video> est remplacée ; l'image est recopiée sans ré-encodage. Tout est synthétisé hors ligne (aucun son tiers), déterministe (graine fixe).
coupes.json : [{t0, t1, type: 'plan'|'reaction'|'punch'|'pause'|'impact', qui, cut: bool}] ; à défaut, un cut à chaque début de réplique et l'impact sur l'avant-dernière réplique.
"""
import sys, os, json, subprocess, numpy as np, soundfile as sf
SR = 44100; rng = np.random.default_rng(42)
a = sys.argv[1:]; decor = 'bureau'; coupes_f = None; sans_video = False
if '--decor' in a: i = a.index('--decor'); decor = a[i + 1]; del a[i:i + 2]
if '--coupes' in a: i = a.index('--coupes'); coupes_f = a[i + 1]; del a[i:i + 2]
if '--sans-video' in a: a.remove('--sans-video'); sans_video = True
spec = json.load(open(a[0])); video, sortie = a[1], a[2]; D = os.path.join(os.path.dirname(a[0]), spec['id'])
def lire(f):
    x, sr = sf.read(f, dtype='float32'); x = x.mean(axis=1) if x.ndim > 1 else x
    if sr != SR: x = np.interp(np.arange(int(len(x) * SR / sr)) / SR * sr, np.arange(len(x)), x).astype(np.float32)
    return x
# timeline
t0s = []; durs = []; cur = 0.25
for i, l in enumerate(spec['lignes']):
    x = lire(f'{D}/l{i+1}.wav'); durs.append(len(x) / SR); t0s.append(cur); cur += durs[-1] + l.get('pause', spec.get('pause', 0.28))
dur_tot = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video]))
N = int(SR * dur_tot) + SR; z = lambda: np.zeros(N, np.float32)
def pose(buf, x, t, g=1.0):
    p = int(t * SR)
    if 0 <= p < N: buf[p:p + len(x)] += (x * g)[:N - p]
def passe_bas(x, fc):  # filtre FFT (fichiers entiers)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / (1 + (f / fc) ** 4), len(x)).astype(np.float32)
def passe_haut(x, fc): return (x - passe_bas(x, fc)).astype(np.float32)
def bande(x, f1, f2): return passe_bas(passe_haut(x, f1), f2)
def conv(x, ir):
    m = 1 << (len(x) + len(ir) - 1).bit_length(); return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x)].astype(np.float32)
def ir_piece(rt, seed, sombre=5000):
    n = int(SR * rt * 1.2); t = np.arange(n) / SR; r = np.random.default_rng(seed).normal(0, 1, n) * np.exp(-t / (rt / 6.9)); r[:int(SR * 0.012)] = 0
    r = passe_bas(r.astype(np.float32), sombre); return r / np.sqrt((r ** 2).sum())
env = lambda n, att, dec: (np.minimum(1, np.arange(n) / SR / max(att, 1e-4)) * np.exp(-np.arange(n) / SR / dec)).astype(np.float32)
# --- voix + petite pièce (RT60 0,35 s pour le bureau, plus ouvert pour le tapis rouge) ---
voix = z()
for i in range(len(spec['lignes'])): pose(voix, lire(f'{D}/l{i+1}.wav'), t0s[i])
humide = conv(voix, ir_piece(0.35 if decor == 'bureau' else 0.7, 3)); voix = voix + humide * (0.10 if decor == 'bureau' else 0.14)
# --- ambiance ---
amb = z(); bruit = rng.normal(0, 1, N).astype(np.float32)
if decor == 'bureau':
    amb += passe_bas(bruit, 220) * 0.020 + bande(rng.normal(0, 1, N).astype(np.float32), 900, 4500) * 0.0035          # ventilation + souffle d'air
    ville = bande(rng.normal(0, 1, N).astype(np.float32), 120, 900); amb += ville * 0.012 * (0.7 + 0.3 * np.sin(np.arange(N) / SR * 0.17))  # ville lointaine derrière la baie
elif decor == 'plage':   # vagues (houle lente), brise, mouettes lointaines, léger bruit de guirlande
    houle = 0.55 + 0.45 * np.sin(np.arange(N) / SR * 2 * np.pi / 7.5) ** 2; vag = bande(rng.normal(0, 1, N).astype(np.float32), 180, 3500)
    amb += vag * houle * 0.030 + passe_bas(bruit, 120) * 0.012 + bande(rng.normal(0, 1, N).astype(np.float32), 1500, 6000) * 0.0025
    for _ in range(max(2, int(dur_tot / 9))):
        t = rng.uniform(1, dur_tot - 2); n = int(SR * 0.45); u = np.linspace(0, 1, n)
        cri = (np.sin(2 * np.pi * np.cumsum(2000 + 700 * np.sin(np.pi * u) ** 2 - 400 * u) / SR) * np.sin(np.pi * u) ** 1.5 * (1 + 0.4 * np.sin(2 * np.pi * 14 * u))).astype(np.float32)
        pose(amb, cri, t, 0.012)
else:
    foule = bande(rng.normal(0, 1, N).astype(np.float32), 250, 1800); mod = 0.55 + 0.45 * np.abs(np.sin(np.arange(N) / SR * 0.9 + np.cumsum(rng.normal(0, 0.0008, N))))
    amb += foule * mod * 0.030 + passe_bas(bruit, 150) * 0.010
    for _ in range(int(dur_tot * 2.2)):   # flashs d'appareils photo : petits clics secs + recharge aiguë
        t = rng.uniform(0.3, dur_tot - 0.3); clic = (rng.normal(0, 1, int(SR * 0.004)) * np.hanning(int(SR * 0.004))).astype(np.float32)
        pose(amb, passe_haut(clic, 2500), t, 0.35); ch = (np.sin(2 * np.pi * np.cumsum(3000 + 2500 * np.linspace(0, 1, int(SR * 0.25))) / SR) * env(int(SR * 0.25), 0.002, 0.07)).astype(np.float32); pose(amb, ch, t + 0.12, 0.006)
# --- coupes ---
if coupes_f and os.path.exists(coupes_f): C = json.load(open(coupes_f))
else:
    C = [{'t0': t0s[i], 't1': t0s[i] + durs[i], 'type': 'plan', 'qui': spec['lignes'][i].get('qui'), 'cut': True} for i in range(len(spec['lignes']))]
    C.append({'t0': t0s[-3] - 0.7 if len(t0s) > 3 else 1, 't1': t0s[-3], 'type': 'pause', 'cut': False}); C.append({'t0': t0s[-3], 't1': t0s[-3] + 0.2, 'type': 'impact', 'cut': False})
fx = z()
def whoosh(dur=0.32):
    n = int(SR * dur); x = rng.normal(0, 1, n).astype(np.float32); y = np.zeros(n, np.float32); u = np.linspace(0, 1, n)
    k = 0.02 + 0.5 * np.sin(np.pi * u) ** 2; s = 0.0
    for i in range(n): s += k[i] * (x[i] - s); y[i] = s
    return (y * np.sin(np.pi * u) ** 1.5).astype(np.float32)
def impact():
    n = int(SR * 1.8); t = np.arange(n) / SR; sub = np.sin(2 * np.pi * np.cumsum(38 + 60 * np.exp(-t * 11)) / SR) * env(n, 0.003, 0.55)
    bruit_i = passe_bas(rng.normal(0, 1, n).astype(np.float32), 600) * env(n, 0.001, 0.09) * 0.5
    return (sub + bruit_i).astype(np.float32)
def pop(f=720):
    n = int(SR * 0.16); t = np.arange(n) / SR; return (np.sin(2 * np.pi * np.cumsum(f * (1 + 1.2 * np.exp(-t * 40))) / SR) * env(n, 0.002, 0.05)).astype(np.float32)
def ding():
    n = int(SR * 2.4); t = np.arange(n) / SR; x = sum(np.sin(2 * np.pi * f * t) * g for f, g in [(2093, 1), (3136, 0.6), (4186, 0.35), (6272, 0.15)]) * env(n, 0.002, 0.9); return x.astype(np.float32)
last_wh = -9.0
for c in sorted(C, key=lambda x: x['t0']):
    t = c['t0']; ty = c.get('type')
    if ty == 'impact': x = impact(); g = c.get('force', 1.0); pose(fx, x, t, 0.55 * g); pose(fx, conv(x, ir_piece(1.6, 9, 2500)), t, 0.35 * g)
    elif ty == 'pause':   # battement de cœur tendu pendant l'attente avant la chute
        for k in np.arange(c['t0'], c['t1'] - 0.1, 0.62):
            b = (np.sin(2 * np.pi * np.cumsum(70 + 40 * np.exp(-np.arange(int(SR * 0.25)) / SR * 30)) / SR) * env(int(SR * 0.25), 0.003, 0.07)).astype(np.float32); pose(fx, b, k, 0.22); pose(fx, b, k + 0.23, 0.12)
    elif ty == 'entree' and t > 0.1:   # apparition d'un personnage : « pop » brillant + petit souffle qui monte
        pose(fx, pop(720), t + 0.05, 0.16); pose(fx, whoosh(0.3), max(0, t - 0.05), 0.09)
    elif ty == 'aura':   # sourire final : souffle qui monte, « ding » brillant, nappe douce, coup grave à l'image figée
        d = c['t1'] - c['t0']; n = int(SR * d); u = np.linspace(0, 1, n)
        nappe = sum(np.sin(2 * np.pi * f * np.arange(n) / SR) for f in (110, 164.81, 220, 329.63)) * np.minimum(1, np.arange(n) / SR / 0.8) * np.minimum(1, (n - np.arange(n)) / SR / 0.6)
        pose(fx, passe_bas(nappe.astype(np.float32), 900), c['t0'], 0.05); pose(fx, conv(passe_bas(nappe.astype(np.float32), 900), ir_piece(1.8, 5, 3000)), c['t0'], 0.04)
        x = ding(); pose(fx, x, c['t0'] + 0.35, 0.13); pose(fx, conv(x, ir_piece(1.5, 11, 6000)), c['t0'] + 0.35, 0.08)
        if c.get('freeze_t0'): x = impact(); pose(fx, x, c['freeze_t0'], 0.40)
        pose(fx, whoosh(0.5), max(0, c['t0'] - 0.2), 0.10)
    elif c.get('cut') and t - last_wh > 0.9: pose(fx, whoosh(0.22 + 0.1 * rng.random()), max(0, t - 0.1), 0.07); last_wh = t
# --- bruits de tissu / chaise (au début de chaque réplique pour le locuteur, et sur les réactions) ---
for i, l in enumerate(spec['lignes']):
    for dt in (-0.12, durs[i] * 0.55):
        if rng.random() < 0.8:
            n = int(SR * (0.09 + 0.1 * rng.random())); tis = bande(rng.normal(0, 1, n).astype(np.float32), 700, 3800) * np.hanning(n).astype(np.float32); pose(fx, tis, max(0, t0s[i] + dt), 0.05 + 0.02 * rng.random())
imp = [c for c in C if c.get('type') == 'impact']
if imp:   # grincement de chaise au moment de l'impact
    n = int(SR * 0.5); gr = (np.sin(2 * np.pi * np.cumsum(260 + 90 * np.sin(np.linspace(0, 9, n)) + 140 * np.linspace(0, 1, n)) / SR) * np.hanning(n)).astype(np.float32) * 0.5
    pose(fx, passe_bas(gr * rng.uniform(0.7, 1, n).astype(np.float32), 1800), imp[0]['t0'] + 0.3, 0.04)
# --- ducking de l'ambiance sous les voix, mixage ---
e = np.abs(voix); e = passe_bas(e, 8); e = np.clip(e / (e.max() + 1e-9) * 3, 0, 1); amb = amb * (1 - 0.55 * e)
mix = voix + amb + fx; mix = np.tanh(mix * 0.9)
est = np.stack([mix, np.roll(mix, int(SR * 0.0007))], 1)[:int(SR * dur_tot)]; est = np.vstack([est, np.zeros((int(SR * 0.3), 2), np.float32)])[:int(SR * dur_tot)]
wav = sortie + '.son.wav'; sf.write(wav, est, SR)
if sans_video:
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-c:a', 'libmp3lame', '-q:a', '2', sortie], check=True)
else:
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', video, '-i', wav, '-map', '0:v', '-map', '1:a', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-movflags', '+faststart', '-shortest', sortie], check=True)
os.remove(wav); print('Son refait :', sortie)
