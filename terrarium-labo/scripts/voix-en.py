#!/usr/bin/env python3
"""
Voix anglaise posée et grave (Kokoro, hors ligne) : génère une phrase ou toutes les répliques d'un dialogue.
  python3 scripts/voix-en.py essais <dossier>                    → échantillons de plusieurs voix masculines (même phrase) pour choisir
  python3 scripts/voix-en.py dialogue videos/dialogues/<id>.json <voix> → videos/dialogues/<id>/l1.wav … (une par réplique, champ "texte_en" sinon "texte")
Modèles (hors dépôt) : /tmp/voix-modeles/kokoro-v1.0.onnx et voices-v1.0.bin (GitHub : thewh1teagle/kokoro-onnx, release model-files-v1.0).
Traitement « grave et posé » : vitesse 0,88, hauteur −3 demi-tons (conservant la vitesse), graves +4 dB, aigus adoucis, compression douce.
Une voix générée = vidéo à signaler « contenu généré par IA ».
"""
import sys, os, json, subprocess, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
M = os.environ.get('KOKORO_DIR', '/tmp/voix-modeles')
k = Kokoro(f'{M}/kokoro-v1.0.onnx', f'{M}/voices-v1.0.bin')
SEMI = float(os.environ.get('SEMITONS', '-3')); VIT = float(os.environ.get('VITESSE', '0.88'))
def grave(src, dst):
    f = 2 ** (SEMI / 12)
    flt = f'asetrate=24000*{f:.5f},aresample=24000,atempo={1/f:.5f},equalizer=f=110:t=q:w=1.2:g=4,equalizer=f=6500:t=q:w=1:g=-4,acompressor=threshold=-18dB:ratio=2.5:attack=15:release=200,loudnorm=I=-16:TP=-1.5,apad=pad_dur=0.1'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', flt, '-ar', '44100', dst], check=True)
def dire(texte, voix, dst):
    a, sr = k.create(texte, voice=voix, speed=VIT, lang='en-us' if voix.startswith('a') else 'en-gb')
    tmp = dst + '.brut.wav'; sf.write(tmp, a, sr); grave(tmp, dst); os.remove(tmp)
if sys.argv[1] == 'essais':
    d = sys.argv[2]; os.makedirs(d, exist_ok=True)
    for v in ['am_michael', 'am_onyx', 'am_adam', 'bm_george', 'bm_lewis']:
        if v in k.get_voices(): dire("Tell me about yourself. Take your time. I have all day.", v, f'{d}/{v}.wav'); print(v)
else:
    spec = json.load(open(sys.argv[2])); voix = sys.argv[3]; d = os.path.join(os.path.dirname(sys.argv[2]), spec['id']); os.makedirs(d, exist_ok=True)
    for i, l in enumerate(spec['lignes']): dire(l.get('texte_en', l['texte']), voix, f'{d}/l{i+1}.wav'); print(i + 1, l.get('texte_en', l['texte']))
