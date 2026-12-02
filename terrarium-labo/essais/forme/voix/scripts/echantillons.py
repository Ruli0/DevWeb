#!/usr/bin/env python3
"""Génère le jeu d'échantillons A/B : 3 répliques (l1, l7, l11) × 3 personnages × variantes (0 actuelle, 1 doux, 2 presence, 3 expressif, 4 pocket).
  /tmp/venv-voix/bin/python scripts/echantillons.py   → echantillons/<perso>/<perso>-l<N>-<variante>.mp3 + mesures.json"""
import os, sys, json, subprocess, importlib.util, numpy as np, soundfile as sf
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(ICI); sys.path.insert(0, ICI)
sp = importlib.util.spec_from_file_location('v2', f'{ICI}/voix-en2.py'); v = importlib.util.module_from_spec(sp); sp.loader.exec_module(v)
import mesures
DIAL = os.path.abspath(f'{RACINE}/../../../videos/dialogues/amis-legumes-hb.json'); spec = json.load(open(DIAL)); P = spec['personnages']
LIG = {1: 0, 7: 6, 11: 10}; OUT = f'{RACINE}/echantillons'; TMP = f'{RACINE}/ref/tmp'; os.makedirs(TMP, exist_ok=True)
def mp3(wav, dst): subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-c:a', 'libmp3lame', '-q:a', '2', dst], check=True)
def pocket_modele():
    import sherpa_onnx as s
    d = '/tmp/voix-moteurs/sherpa-onnx-pocket-tts-int8-2026-01-26/'
    p = s.OfflineTtsPocketModelConfig(lm_flow=d + 'lm_flow.int8.onnx', lm_main=d + 'lm_main.int8.onnx', encoder=d + 'encoder.onnx', decoder=d + 'decoder.int8.onnx', text_conditioner=d + 'text_conditioner.onnx', vocab_json=d + 'vocab.json', token_scores_json=d + 'token_scores.json')
    return s, s.OfflineTts(s.OfflineTtsConfig(model=s.OfflineTtsModelConfig(pocket=p, num_threads=1)))
res = {}; pk = None
for qui in 'MOL':
    nom = P[qui]['nom'].lower(); os.makedirs(f'{OUT}/{nom}', exist_ok=True)
    # 0 : actuelle (voix-en.py inchangé, profil naturel/confiance du personnage)
    j = dict(spec); j['id'] = f'tmp-{qui}'; j['lignes'] = [dict(spec['lignes'][i], qui=qui) for i in LIG.values()]
    jp = f'{RACINE}/ref/tmp-{qui}.json'; json.dump(j, open(jp, 'w'))
    if not os.path.exists(f'{RACINE}/ref/tmp-{qui}/ecoute.mp3'):
        subprocess.run([sys.executable, f'{RACINE}/../../../scripts/voix-en.py', 'dialogue', jp, P[qui]['voix']], check=True, stdout=subprocess.DEVNULL)
    for n, (num, idx) in enumerate(LIG.items()):
        L = spec['lignes'][idx]; r = f'{OUT}/{nom}/{nom}-l{num}'
        mp3(f'{RACINE}/ref/tmp-{qui}/l{n+1}.wav', f'{r}-0-actuel.mp3'); res[f'{nom}-l{num}-0-actuel'] = mesures.mesure(f'{RACINE}/ref/tmp-{qui}/l{n+1}.wav')
        for var, nm in ((1, 'doux'), (2, 'presence'), (3, 'expressif')):
            w = f'{TMP}/{nom}-l{num}-{var}.wav'; v.ligne(L['texte'], P[qui]['voix'], w, L.get('emotion', 'neutre'), qui, var, seed=idx); mp3(w, f'{r}-{var}-{nm}.mp3'); res[f'{nom}-l{num}-{var}-{nm}'] = mesures.mesure(w)
        # 4 : autre moteur (Pocket-TTS, clonage depuis la prise Kokoro « presence » de la réplique l7 du personnage, mêmes pauses de chaîne)
        if pk is None: pk = pocket_modele()
        s, t = pk; refw = f'{TMP}/{nom}-l7-2.wav'; x, sr = sf.read(refw); x = x[:int(sr * 9)].astype(np.float32)
        g = s.GenerationConfig(); g.reference_audio = x.tolist(); g.reference_sample_rate = sr; g.num_steps = 5
        a = np.array(t.generate(L['texte'], g).samples, np.float32); w = f'{TMP}/{nom}-l{num}-4.wav'; sf.write(w, np.concatenate([np.zeros(1200, np.float32), a]), 24000)
        w2 = f'{TMP}/{nom}-l{num}-4n.wav'; v.post(a, 1, w2); mp3(w2, f'{r}-4-pocket.mp3'); res[f'{nom}-l{num}-4-pocket'] = mesures.mesure(w2)
        print(nom, num, flush=True)
json.dump(res, open(f'{RACINE}/mesures.json', 'w'), indent=1)
