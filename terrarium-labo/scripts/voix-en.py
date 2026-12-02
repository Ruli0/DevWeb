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
    if os.environ.get('PROFIL') == 'naturel':   # voix la plus réaliste : hauteur native (aucun décalage), chaleur, présence, déssibilisation, compression douce, pièce courte
        g = f'asetrate=24000*{f:.5f},aresample=24000,atempo={1/f:.5f},' if abs(SEMI) > 0.01 else ''
        flt = g + 'highpass=f=70,equalizer=f=110:t=q:w=1.2:g=2.5,equalizer=f=2800:t=q:w=1.4:g=1.8,equalizer=f=7200:t=q:w=1:g=-3,deesser=i=0.45,lowpass=f=10500,acompressor=threshold=-24dB:ratio=2:attack=15:release=300:makeup=2,aecho=0.85:0.9:26|52:0.06|0.04,loudnorm=I=-17:TP=-2,apad=pad_dur=0.1'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', flt + ',aresample=resampler=soxr', '-ar', '44100', dst], check=True); return
    if os.environ.get('PROFIL') == 'charme':   # « beau gosse » : chaleureux, proche du micro, un peu de présence, aigus doux, très légère pièce
        flt = f'asetrate=24000*{f:.5f},aresample=24000,atempo={1/f:.5f},equalizer=f=130:t=q:w=1.2:g=3,equalizer=f=3200:t=q:w=1.2:g=2.5,equalizer=f=7500:t=q:w=1:g=-4,deesser=i=0.5,lowpass=f=9500,acompressor=threshold=-22dB:ratio=3.5:attack=12:release=260:makeup=3,volume=1.5,asoftclip=type=tanh,volume=0.75,aecho=0.8:0.88:45|90:0.12|0.07,loudnorm=I=-16:TP=-1.5,apad=pad_dur=0.1'
    else:
        flt = f'asetrate=24000*{f:.5f},aresample=24000,atempo={1/f:.5f},equalizer=f=110:t=q:w=1.2:g=4,equalizer=f=6500:t=q:w=1:g=-4,acompressor=threshold=-18dB:ratio=2.5:attack=15:release=200,loudnorm=I=-16:TP=-1.5,apad=pad_dur=0.1'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', flt, '-ar', '44100', dst], check=True)
def style(voix):
    """« am_michael » ou mélange « am_michael*0.6+bm_george*0.4 » (moyenne pondérée des empreintes de voix)."""
    if '+' not in voix and '*' not in voix: return voix
    tot = None; w_tot = 0
    for part in voix.split('+'):
        nom, _, w = part.partition('*'); w = float(w or 1); v = k.get_voice_style(nom) * w; tot = v if tot is None else tot + v; w_tot += w
    return tot / w_tot
def brut(texte, voix, vitesse=None):
    a, sr = k.create(texte, voice=style(voix), speed=vitesse or VIT, lang='en-us' if voix.startswith('a') else 'en-gb'); return a.astype(np.float32), sr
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
def contour(a, semis):
    """Variation de hauteur au fil de la phrase : semis = demi-tons en fonction de la progression (0 → 1)."""
    n = len(a); m = int(n / 2 ** (np.mean([semis(u) for u in np.linspace(0, 1, 20)]) / 12)); u = np.arange(m) / m
    rate = 2 ** (np.array([semis(x) for x in u]) / 12); pos = np.cumsum(rate) - rate[0]; pos = pos[pos < n - 1]
    return np.interp(pos, np.arange(n), a).astype(np.float32)
def souffle(sr, dur=0.26, niveau=0.03):
    rng = np.random.default_rng(3); x = rng.normal(0, 1, int(sr * dur)).astype(np.float32); y = np.zeros_like(x)
    for i in range(1, len(x)): y[i] = 0.93 * y[i - 1] + 0.07 * x[i]
    return y / (np.abs(y).max() + 1e-6) * niveau * np.hanning(len(y))
def dire_expressif(texte, voix, sr=24000):
    """Phrase par propositions : débit et hauteur propres à chacune (descente en fin d'affirmation, montée sur la question, suspension sur « ... »), pauses, souffle avant les longues phrases."""
    import re
    morc = []; rng = np.random.default_rng(len(texte))
    if len(texte) > 28: morc += [souffle(sr), np.zeros(int(sr * 0.08), np.float32)]
    props = re.findall(r'[^.?!,;…]+(?:\.\.\.|[.?!,;…])?', texte)
    for i, pr in enumerate(props):
        pr = pr.strip()
        if not pr: continue
        fin = pr[-1]; derniere = i == len(props) - 1
        vit = VIT * (0.93 if derniere else 1.0) * (0.9 if pr.endswith('...') else 1.0)
        a, sr = brut(pr, voix, vit); a = rogner(a, 0.01); fo = min(len(a) // 6, int(sr * 0.05)); a[:fo] *= np.linspace(0.3, 1, fo); a[-fo:] *= np.linspace(1, 0.3, fo)
        jit = rng.uniform(-0.15, 0.15)
        if fin == '?': f = lambda u, j=jit: j - 0.4 + 1.7 * u ** 2.0
        elif fin in '.…' : f = lambda u, j=jit: j + 0.2 - 1.0 * u ** 1.5
        elif fin in ',;': f = lambda u, j=jit: j + 0.3 * u
        else: f = lambda u, j=jit: j
        a = contour(a, f) * np.linspace(1.0, 0.88 if fin in '.…' else 1.0, 1)[0] if len(a) > 400 else a
        morc += [a, np.zeros(int(sr * (0.22 if fin in '.?!…' and not derniere else 0.09 if fin in ',;' else 0.03)), np.float32)]
    return np.concatenate(morc), sr
def dire_naturel(texte, voix, sr=24000):
    """Phrases entières (la prosodie du modèle reste intacte : virgules et questions gérées par lui), peu de découpage, fondus de 25 ms, pauses courtes."""
    import re
    ph = [x.strip() for x in re.findall(r'[^.?!…]+(?:\.\.\.|[.?!…])?', texte) if x.strip()]; morc = []
    for i, p_ in enumerate(ph):
        a, sr = brut(p_, voix); a = rogner(a, 0.008)
        if os.environ.get('CONFIANCE') == '1' and len(a) > 3000:   # assuré, un brin moqueur : fin d'affirmation qui descend, question qui monte légèrement
            fin = p_[-1]; a = contour(a, (lambda u: -1.1 * max(0, (u - 0.6) / 0.4) ** 1.5) if fin in '.…' else (lambda u: 1.3 * max(0, (u - 0.55) / 0.45) ** 2) if fin == '?' else (lambda u: 0.0))
        fo = min(len(a) // 8, int(sr * 0.025)); a[:fo] *= np.linspace(0, 1, fo); a[-fo:] *= np.linspace(1, 0, fo); morc.append(a)
        if i < len(ph) - 1: morc.append(np.zeros(int(sr * (0.30 if p_[-1] != '?' else 0.38)), np.float32))
    return np.concatenate(morc), sr
def dire(texte, voix, dst, semi=None):
    global SEMI
    if semi is not None: SEMI = semi
    if os.environ.get('PROFIL') == 'naturel' and '[laugh]' not in texte:
        a, sr = dire_naturel(texte, voix); tmp = dst + '.brut.wav'; sf.write(tmp, a, sr); grave(tmp, dst); os.remove(tmp); return
    if os.environ.get('PROFIL') == 'charme' and '[laugh]' not in texte:
        a, sr = dire_expressif(texte, voix); tmp = dst + '.brut.wav'; sf.write(tmp, a, sr); grave(tmp, dst); os.remove(tmp); return
    morceaux = []; sr = 24000
    for j, seg in enumerate(texte.split('[laugh]')):
        seg = seg.strip()
        if j: morceaux += [np.zeros(int(sr * 0.12), np.float32), rire(voix), np.zeros(int(sr * 0.1), np.float32)]
        if seg: a, sr = brut(seg, voix); morceaux += [a, np.zeros(int(sr * 0.08), np.float32)]
    tmp = dst + '.brut.wav'; sf.write(tmp, np.concatenate(morceaux), sr); grave(tmp, dst); os.remove(tmp)
if sys.argv[1] == 'essais':
    d = sys.argv[2]; os.makedirs(d, exist_ok=True)
    for v in (sys.argv[3:] or ['am_michael', 'am_onyx', 'am_adam', 'bm_george', 'bm_lewis']):
        if True: dire(os.environ.get('PHRASE', "Tell me about yourself. Take your time. I have all day."), v, f"{d}/{v.replace('*', '').replace('+', '_')}.wav"); print(v)
else:
    spec = json.load(open(sys.argv[2])); voix = sys.argv[3]; d = os.path.join(os.path.dirname(sys.argv[2]), spec['id']); os.makedirs(d, exist_ok=True)
    P = spec.get('personnages', {}); base = SEMI; base_profil = os.environ.get('PROFIL', ''); base_vit = VIT
    for i, l in enumerate(spec['lignes']):
        p = P.get(l.get('qui'), {}); v = p.get('voix', voix); SEMI = base   # voix par personnage (champ "voix"), sinon l'argument
        os.environ['PROFIL'] = p.get('profil', base_profil); os.environ['CONFIANCE'] = '1' if p.get('confiance') else '0'; VIT = float(p.get('vitesse', base_vit))   # "profil" ("charme"), "vitesse", "semitons" propres au personnage
        dire(l.get('dit', l.get('texte_en', l['texte'])), v, f'{d}/l{i+1}.wav', p.get('semitons')); print(i + 1, l['qui'], v, l.get('dit', l['texte']))
    # écoute d'ensemble : toutes les répliques à la suite (pause = champ "pause" de la réplique, sinon du dialogue, sinon 0,28 s)
    lst = os.path.join(d, 'liste.txt'); sils = []; lignes_txt = ''
    for i, l in enumerate(spec['lignes']):
        pz = l.get('pause', spec.get('pause', 0.28)); sf_ = os.path.join(d, f'silence{i+1}.wav'); sils.append(sf_)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-t', str(pz), sf_], check=True)
        lignes_txt += f"file 'l{i+1}.wav'\nfile 'silence{i+1}.wav'\n"
    open(lst, 'w').write(lignes_txt)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c:a', 'libmp3lame', '-q:a', '3', os.path.join(d, 'ecoute.mp3')], check=True); os.remove(lst); [os.remove(x) for x in sils]
