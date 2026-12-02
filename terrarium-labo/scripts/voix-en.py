#!/usr/bin/env python3
"""
Voix anglaise posée et grave (Kokoro, hors ligne) : génère une phrase ou toutes les répliques d'un dialogue.
  python3 scripts/voix-en.py essais <dossier> [voix…]                  → échantillons de plusieurs voix masculines (même phrase) pour choisir
  python3 scripts/voix-en.py dialogue videos/dialogues/<id>.json [voix] → videos/dialogues/<id>/l1.wav … + ecoute.mp3 (une par réplique ; voix de chaque personnage = champ "voix" (+ "semitons" facultatif), sinon l'argument)
Modèles (hors dépôt) : /tmp/voix-modeles/kokoro-v1.0.onnx et voices-v1.0.bin (GitHub : thewh1teagle/kokoro-onnx, release model-files-v1.0).
Traitement « grave et posé » : vitesse 0,88, hauteur −3 demi-tons (conservant la vitesse), graves +4 dB, aigus adoucis, compression douce.
Profil « beau gosse » : PROFIL=charme (chaleureux, présence, léger écho de pièce) ; ex. PROFIL=charme SEMITONS=-1.5 VITESSE=0.92.
Une voix générée = vidéo à signaler « contenu généré par IA ».
"""
import sys, os, json, subprocess, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
M = os.environ.get('KOKORO_DIR', '/tmp/voix-modeles')
k = Kokoro(f'{M}/kokoro-v1.0.onnx', f'{M}/voices-v1.0.bin')
SEMI = float(os.environ.get('SEMITONS', '-3')); VIT = float(os.environ.get('VITESSE', '0.88'))
def grave(src, dst):
    f = 2 ** (SEMI / 12)
    if os.environ.get('PROFIL') == 'charme':   # « beau gosse » : chaleureux, proche du micro, un peu de présence, aigus doux, très légère pièce
        flt = f'asetrate=24000*{f:.5f},aresample=24000,atempo={1/f:.5f},equalizer=f=130:t=q:w=1.2:g=3,equalizer=f=3200:t=q:w=1.2:g=2.5,equalizer=f=7500:t=q:w=1:g=-4,acompressor=threshold=-20dB:ratio=3:attack=10:release=180:makeup=2,aecho=0.8:0.85:35|70:0.10|0.06,loudnorm=I=-16:TP=-1.5,apad=pad_dur=0.1'
    else:
        flt = f'asetrate=24000*{f:.5f},aresample=24000,atempo={1/f:.5f},equalizer=f=110:t=q:w=1.2:g=4,equalizer=f=6500:t=q:w=1:g=-4,acompressor=threshold=-18dB:ratio=2.5:attack=15:release=200,loudnorm=I=-16:TP=-1.5,apad=pad_dur=0.1'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', flt, '-ar', '44100', dst], check=True)
def brut(texte, voix, vitesse=None):
    a, sr = k.create(texte, voice=voix, speed=vitesse or VIT, lang='en-us' if voix.startswith('a') else 'en-gb'); return a.astype(np.float32), sr
def rogner(a, seuil=0.02):
    idx = np.where(np.abs(a) > seuil)[0]; return a[idx[0]:idx[-1] + 1] if len(idx) else a
def tonalite(a, r): # r > 1 : plus aigu (et plus court)
    n = int(len(a) / r); return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
def rire(voix, n=5, sr=24000):
    """Rire : « Ha » répété (hauteur qui descend, intervalles qui se resserrent, volume qui baisse), souffle entre les syllabes, « heh » final."""
    ha, _ = brut('Ha!', voix, 1.35); ha = rogner(ha); ha = ha[:int(sr * 0.22)] * np.linspace(1, 0.15, min(len(ha), int(sr * 0.22)))
    rng = np.random.default_rng(len(voix) + n); out = np.zeros(int(sr * (0.2 * n + 0.8)), np.float32); t = 0.0
    for i in range(n):
        r = 1.10 - 0.035 * i + rng.uniform(-0.02, 0.02); x = tonalite(ha, r) * (0.95 - 0.1 * i); p = int(t * sr)
        out[p:p + len(x)] += x[:len(out) - p]; souffle = rng.normal(0, 0.012, int(sr * 0.14)).astype(np.float32) * np.hanning(int(sr * 0.14)); q = p + len(x) // 2
        out[q:q + len(souffle)] += souffle[:max(0, len(out) - q)]; t += 0.19 - 0.012 * i + rng.uniform(-0.015, 0.015)
    return rogner(out, 0.005) * 0.9
def dire(texte, voix, dst, semi=None):
    global SEMI
    if semi is not None: SEMI = semi
    morceaux = []; sr = 24000
    for j, seg in enumerate(texte.split('[laugh]')):
        seg = seg.strip()
        if j: morceaux += [np.zeros(int(sr * 0.12), np.float32), rire(voix), np.zeros(int(sr * 0.1), np.float32)]
        if seg: a, sr = brut(seg, voix); morceaux += [a, np.zeros(int(sr * 0.08), np.float32)]
    tmp = dst + '.brut.wav'; sf.write(tmp, np.concatenate(morceaux), sr); grave(tmp, dst); os.remove(tmp)
if sys.argv[1] == 'essais':
    d = sys.argv[2]; os.makedirs(d, exist_ok=True)
    for v in (sys.argv[3:] or ['am_michael', 'am_onyx', 'am_adam', 'bm_george', 'bm_lewis']):
        if v in k.get_voices(): dire(os.environ.get('PHRASE', "Tell me about yourself. Take your time. I have all day."), v, f'{d}/{v}.wav'); print(v)
else:
    spec = json.load(open(sys.argv[2])); voix = sys.argv[3]; d = os.path.join(os.path.dirname(sys.argv[2]), spec['id']); os.makedirs(d, exist_ok=True)
    P = spec.get('personnages', {}); base = SEMI
    for i, l in enumerate(spec['lignes']):
        p = P.get(l.get('qui'), {}); v = p.get('voix', voix); SEMI = base   # voix par personnage (champ "voix"), sinon l'argument
        dire(l.get('dit', l.get('texte_en', l['texte'])), v, f'{d}/l{i+1}.wav', p.get('semitons')); print(i + 1, l['qui'], v, l.get('dit', l['texte']))
    # écoute d'ensemble : toutes les répliques à la suite (pause = champ "pause" de la réplique, sinon du dialogue, sinon 0,28 s)
    lst = os.path.join(d, 'liste.txt'); sils = []; lignes_txt = ''
    for i, l in enumerate(spec['lignes']):
        pz = l.get('pause', spec.get('pause', 0.28)); sf_ = os.path.join(d, f'silence{i+1}.wav'); sils.append(sf_)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-t', str(pz), sf_], check=True)
        lignes_txt += f"file 'l{i+1}.wav'\nfile 'silence{i+1}.wav'\n"
    open(lst, 'w').write(lignes_txt)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c:a', 'libmp3lame', '-q:a', '3', os.path.join(d, 'ecoute.mp3')], check=True); os.remove(lst); [os.remove(x) for x in sils]
