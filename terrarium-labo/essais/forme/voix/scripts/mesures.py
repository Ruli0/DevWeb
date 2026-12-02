#!/usr/bin/env python3
"""Mesures objectives d'un fichier audio : durée, F0 (autocorrélation), variation, débit approx., pauses, loudness (ITU BS.1770 via ffmpeg)."""
import sys, subprocess, re, json, numpy as np, soundfile as sf
from scipy.signal import resample_poly
def f0(x, sr, fmin=70, fmax=300, hop=0.01, win=0.04):
    if sr != 16000: x = resample_poly(x, 16000, sr); sr = 16000
    n = int(win * sr); h = int(hop * sr); lo = int(sr / fmax); hi = int(sr / fmin); out = []
    for i in range(0, len(x) - n - hi, h):
        s = x[i:i + n + hi]; a = s[:n] - s[:n].mean()
        e = np.sqrt((a ** 2).mean())
        if e < 0.01: out.append(0); continue
        c = np.array([np.dot(a, s[l:l + n] - s[l:l + n].mean()) for l in range(lo, hi)])
        d = np.sqrt((a ** 2).sum() * np.array([((s[l:l + n] - s[l:l + n].mean()) ** 2).sum() for l in range(lo, hi)])) + 1e-9
        r = c / d; k = int(np.argmax(r)); out.append(sr / (lo + k) if r[k] > 0.55 else 0)
    return np.array(out)
def mesure(path):
    x, sr = sf.read(path); x = x.mean(1) if x.ndim > 1 else x; x = x.astype(np.float64)
    dur = len(x) / sr; fr = f0(x, sr); v = fr[fr > 0]
    st = 12 * np.log2(v / np.median(v)) if len(v) else np.array([0])
    # pauses : trames de 20 ms sous -40 dB du pic RMS
    w = int(0.02 * sr); rms = np.array([np.sqrt((x[i:i + w] ** 2).mean()) for i in range(0, len(x) - w, w)]); sil = rms < rms.max() * 10 ** (-40 / 20)
    pauses = []; run = 0
    for s in sil:
        if s: run += 1
        else:
            if run * 0.02 >= 0.15: pauses.append(run * 0.02)
            run = 0
    # lead/trail
    idx = np.where(~sil)[0]; parole = (idx[-1] - idx[0] + 1) * 0.02 if len(idx) else dur
    p = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', p); lra = re.findall(r'LRA:\s+([\d.]+) LU', p); tp = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', p)
    return dict(duree=round(dur, 2), f0_med=round(float(np.median(v)), 1) if len(v) else 0, f0_ecart_st=round(float(st.std()), 2), f0_plage_st=round(float(np.percentile(st, 95) - np.percentile(st, 5)), 1) if len(v) > 5 else 0,
                voise=round(len(v) / max(1, len(fr)), 2), pauses=len(pauses), pause_tot=round(sum(pauses), 2), parole_s=round(parole, 2), loudness=float(I[-1]) if I else None, lra=float(lra[-1]) if lra else None, crete=float(tp[-1]) if tp else None)
if __name__ == '__main__':
    for p in sys.argv[1:]: print(p.split('/')[-1], json.dumps(mesure(p)))
