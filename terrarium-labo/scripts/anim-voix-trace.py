#!/usr/bin/env python3
"""Contrôle de scripts/anim-voix.py : chiffres (fermetures p/b/m, silences) + courbes PNG de 2 répliques.
  /tmp/venv-anim/bin/python scripts/anim-voix-trace.py videos/dialogues/<id> [réplique1 réplique2]  → <dossier>/trace-lN.png
(venv : python3 -m venv --system-site-packages /tmp/venv-anim && /tmp/venv-anim/bin/pip install matplotlib)"""
import sys, json, os, numpy as np, soundfile as sf
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D = sys.argv[1]; sel = [int(x) for x in sys.argv[2:]] or [7, 3]
A = json.load(open(f'{D}/anim.json')); AL = json.load(open(f'{D}/anim-align.json')); F = A['fps']
def img(t): return int(round(t * F))
# --- chiffres globaux
ok = tot = 0; sil_ok = sil_tot = 0; lag = []
for r in AL['replique']:
    c = A['personnages'][r['qui']]['canaux']; mc = np.array(c['mouthClose']); jw = np.array(c['jawOpen'])
    for p in r['phonemes']:
        a, b = r['t0'] + p['t0'], r['t0'] + p['t1']
        if p['role'] == 'ph' and p['sym'].rstrip('ː') in ('p', 'b', 'm'):
            i0, i1 = img(a - 0.06), img(b + 0.02) + 1; seg = mc[i0:i1]; tot += 1
            ok += int(seg.max() > 0.85 and jw[i0:i1][np.argmax(seg)] < 0.15)
            lag.append((np.argmax(seg) + i0) / F - (a + b) / 2)
        if p['role'] in ('debut', 'fin', 'pause') and b - a > 0.2:
            i0, i1 = img(a + 0.12), img(b - 0.02)
            if i1 > i0: sil_tot += i1 - i0; sil_ok += int((jw[i0:i1] < 0.12).sum())
print(f'fermetures p/b/m atteintes (mouthClose>0.85 & jawOpen<0.15 dans [-60ms,+20ms]) : {ok}/{tot}')
print(f'écart moyen sommet de fermeture / centre du phonème : {1000 * np.mean(lag):.0f} ms')
print(f'silences >200 ms : images avec jawOpen<0.12 : {sil_ok}/{sil_tot} ({100 * sil_ok / max(1, sil_tot):.1f} %)')
# --- courbes
for i in sel:
    r = AL['replique'][i - 1]; c = A['personnages'][r['qui']]
    x, sr = sf.read(f'{D}/l{i}.wav'); x = x if x.ndim == 1 else x.mean(1)
    t0 = r['t0']; d = r['d']; ia, ib = img(t0), img(t0 + d) + 1
    fig, ax = plt.subplots(4, 1, figsize=(14, 9), sharex=True, gridspec_kw={'height_ratios': [1.3, 1.6, 1.2, 1]})
    ts = np.arange(len(x)) / sr; ax[0].plot(ts, x, lw=.4, c='#555'); ax[0].set_ylabel('wav')
    for p in r['phonemes']:
        if p['role'] != 'ph': 
            if p['t1'] - p['t0'] > 0.05: ax[0].axvspan(p['t0'], p['t1'], color='#fc0', alpha=.25)
            continue
        pp = p['sym'].rstrip('ː') in ('p', 'b', 'm')
        for a in ax[:2]: a.axvline(p['t0'], c='#ccc', lw=.5)
        ax[0].text((p['t0'] + p['t1']) / 2, 0.85 * max(abs(x)), p['sym'], ha='center', fontsize=8, color='#d00' if pp else '#036')
        if pp: ax[1].axvspan(p['t0'], p['t1'], color='#f66', alpha=.25)
    tt = np.arange(ia, ib) / F - t0
    for k in ('jawOpen', 'mouthClose', 'mouthFunnel', 'mouthPucker', 'mouthSmile', 'lowerLipDown'): ax[1].plot(tt, c['canaux'][k][ia:ib], label=k, lw=1.3)
    ax[1].legend(ncol=6, fontsize=7, loc='upper right'); ax[1].set_ylim(-.02, 1.05)
    for k in ('browInnerUp', 'browOuterUp', 'eyeBlink', 'respiration', 'mouthSmile'): ax[2].plot(tt, c['canaux'][k][ia:ib], label=k, lw=1.1)
    ax[2].legend(ncol=5, fontsize=7); ax[3].plot(tt, c['tete']['rx'][ia:ib], label='rx'); ax[3].plot(tt, c['tete']['rz'][ia:ib], label='rz')
    ax[3].plot(tt, np.array(c['regard']['x'][ia:ib]) * 5, label='regard x×5', lw=.8); ax[3].plot(tt, np.array(c['regard']['y'][ia:ib]) * 5, label='regard y×5', lw=.8); ax[3].legend(ncol=4, fontsize=7)
    fig.suptitle(f"l{i} ({r['qui']}) : {r['texte']}   [rouge = p/b/m, jaune = pauses]"); ax[3].set_xlabel('s (depuis le début de la réplique)'); fig.tight_layout()
    fig.savefig(f'{D}/trace-l{i}.png', dpi=90); print(f'{D}/trace-l{i}.png')
