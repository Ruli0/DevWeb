#!/usr/bin/env python3
"""
voix-en2.py : voix anglaise Kokoro plus naturelle (aucun décalage de hauteur par rééchantillonnage).
  python3 voix-en2.py dialogue <dialogue.json> [--variante 1|2|3] [--sortie <dossier>]   → l1.wav … lN.wav + ecoute.mp3
  python3 voix-en2.py ligne "<texte>" <voix> <sortie.wav> [--emotion doute] [--variante 2]
Variantes (la 0 « actuelle » = scripts/voix-en.py, profil naturel) :
  1 « doux »       phrases découpées aux virgules/points de suspension, débit et pauses par émotion, EQ + compression + déssibilisation, sec (plage = air libre)
  2 « presence »   1 + proximité micro, doublage léger (chorus 16 ms), respiration discrète, densité (saturation douce)      ← RECOMMANDÉE
  3 « expressif »  2 + contour de hauteur par vocodeur WORLD (formants conservés : fin d'affirmation qui descend, question qui monte)
Jetons dans le texte : [laugh] [chuckle] [sigh] [hm] [breath] [snort] (réactions synthétisées, scripts/effets.py).
Variables : KOKORO_DIR (défaut /tmp/voix-modeles), BREATH=0 pour couper les respirations, CACHE=<dossier> pour réutiliser les prises brutes.
"""
import sys, os, re, json, hashlib, subprocess, argparse, warnings
warnings.filterwarnings('ignore')
import numpy as np, soundfile as sf
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import effets
SR = 24000
M = os.environ.get('KOKORO_DIR', '/tmp/voix-modeles')
CACHE = os.environ.get('CACHE', '/tmp/voix-cache-en2'); os.makedirs(CACHE, exist_ok=True)
_k = None
def kokoro():
    global _k
    if _k is None:
        from kokoro_onnx import Kokoro; _k = Kokoro(f'{M}/kokoro-v1.0.onnx', f'{M}/voices-v1.0.bin')
    return _k
def style(voix):
    if '+' not in voix and '*' not in voix: return voix
    tot = None; wt = 0
    for part in voix.split('+'):
        nom, _, w = part.partition('*'); w = float(w or 1); v = kokoro().get_voice_style(nom) * w; tot = v if tot is None else tot + v; wt += w
    return tot / wt
def prise(texte, voix, vitesse):
    """Une prise Kokoro brute, mise en cache (même texte/voix/vitesse = même audio)."""
    h = hashlib.md5(f'{texte}|{voix}|{vitesse:.3f}'.encode()).hexdigest(); p = f'{CACHE}/{h}.npy'
    if os.path.exists(p): return np.load(p)
    a, sr = kokoro().create(texte, voice=style(voix), speed=vitesse, lang='en-us' if voix.startswith('a') else 'en-gb'); a = a.astype(np.float32); np.save(p, a); return a

# --- réglages par personnage (clé du dialogue : M/O/L ; sinon défaut) et par émotion -------------------------------------------------
PERSO = {'M': dict(vit=0.98, grave=2.5), 'O': dict(vit=0.95, grave=3.5), 'L': dict(vit=0.97, grave=2.5)}
EMO = {  # vitesse ×, pauses ×, demi-tons fin d'affirmation, demi-tons fin de question
    'neutre': (1.00, 1.00, -1.2, 1.5), 'doute': (0.95, 1.15, -0.4, 2.2), 'surpris': (1.05, 0.9, -0.6, 2.8), 'sourire': (1.02, 0.95, -0.8, 1.8)}

def decouper(texte):
    """→ liste de (morceau, pause_après_s, type) ; le type est '.', '?', '!', '…' ou ','. On garde les phrases courtes entières (la prosodie de Kokoro est meilleure sur une phrase complète) ;
    on coupe aux points de suspension, et aux virgules seulement si la phrase est longue (> 9 mots)."""
    out = []
    phrases = [x.strip() for x in re.findall(r'[^.?!…]+(?:\.\.\.|[.?!…])+(?=\s|$)|[^.?!…]+$', texte) if x.strip()]
    for p in phrases:
        fin = '…' if p.endswith('...') or p.endswith('…') else p[-1] if p[-1] in '.?!' else '.'
        morceaux = [m for m in re.split(r'(?<=\.\.\.)\s+', p) if m]
        sub = []
        for m in morceaux:
            if len(m.split()) > 9 and ',' in m:
                parts = re.split(r'(?<=,)\s+', m); cur = ''
                for q in parts:
                    cur = (cur + ' ' + q).strip()
                    if len(cur.split()) >= 4 and q is not parts[-1]: sub.append(cur); cur = ''
                if cur: sub.append(cur)
            else: sub.append(m)
        for j, m in enumerate(sub):
            derniere = j == len(sub) - 1
            t = fin if derniere else ('…' if m.endswith('...') else ',')
            out.append((m, {'.': 0.34, '?': 0.40, '!': 0.34, '…': 0.55, ',': 0.17}[t], t))
    return out

def rogner(a, db=-48, marge=0.012):
    e = np.abs(a); seuil = e.max() * 10 ** (db / 20); idx = np.where(e > seuil)[0]
    if not len(idx): return a
    m = int(SR * marge); return a[max(0, idx[0] - m): idx[-1] + m]
def fondu(a, ms_in=6, ms_out=14):
    a = a.copy(); i = int(SR * ms_in / 1000); o = int(SR * ms_out / 1000); a[:i] *= np.linspace(0, 1, i); a[-o:] *= np.linspace(1, 0, o); return a

def contour_world(a, fin, st_fin):
    """Modifie seulement F0 (WORLD : enveloppe spectrale et apériodicité conservées → pas de décalage de formants)."""
    import pyworld as pw
    x = a.astype(np.float64); f0, t = pw.dio(x, SR, frame_period=5.0); f0 = pw.stonemask(x, f0, t, SR); sp = pw.cheaptrick(x, f0, t, SR); ap = pw.d4c(x, f0, t, SR)
    v = np.where(f0 > 0)[0]
    if len(v) < 20: return a
    u = np.zeros(len(f0)); n0, n1 = v[0], v[-1]; k = np.clip((np.arange(len(f0)) - n0) / max(1, n1 - n0), 0, 1)
    d0 = 0.55 if fin == '?' else 0.6
    rampe = np.clip((k - d0) / (1 - d0), 0, 1) ** (2.0 if fin == '?' else 1.5)
    st = st_fin * rampe; f0n = np.where(f0 > 0, f0 * 2 ** (st / 12), 0)
    return pw.synthesize(f0n, sp, ap, SR, 5.0).astype(np.float32)

def respiration_avant(niveau=0.07, seed=0): return effets.respiration(0.30, niveau, seed)
JETONS = {'[laugh]': lambda f0, s: effets.rire('moyen', f0 * 1.3, s), '[chuckle]': lambda f0, s: effets.rire('ricane', f0 * 1.25, s), '[sigh]': lambda f0, s: effets.soupir(f0 * 0.9, s),
          '[hm]': lambda f0, s: effets.hm(f0, s), '[breath]': lambda f0, s: effets.respiration(0.3, 0.08, s), '[snort]': lambda f0, s: effets.souffle_nez(s)}

def dire_brut(texte, voix, emotion='neutre', perso='M', variante=2, f0_voix=120.0, seed=0):
    """Audio 24 kHz (float32) de la réplique, avant post-traitement."""
    P = PERSO.get(perso, PERSO['M']); ev, ep, st_a, st_q = EMO.get(emotion, EMO['neutre']); rng = np.random.default_rng(seed + len(texte))
    morc = []; segs = re.split(r'(\[(?:laugh|chuckle|sigh|hm|breath|snort)\])', texte)
    if variante >= 2 and os.environ.get('BREATH', '1') != '0' and len(texte) >= 28: morc += [respiration_avant(0.07, seed), np.zeros(int(SR * 0.05), np.float32)]
    for s in segs:
        s = s.strip()
        if not s: continue
        if s in JETONS: morc += [np.zeros(int(SR * 0.08), np.float32), JETONS[s](f0_voix, seed + len(morc)) * 0.8, np.zeros(int(SR * 0.08), np.float32)]; continue
        ch = decouper(s)
        for i, (m, pz, t) in enumerate(ch):
            vit = P['vit'] * ev * rng.uniform(0.97, 1.03) * (0.94 if i == len(ch) - 1 and t in '.…' else 1.0) * (0.92 if t == '…' else 1.0)
            a = rogner(prise(m, voix, round(vit, 2)))
            if variante >= 3 and len(a) > 4000 and t in '.?…': a = contour_world(a, '?' if t == '?' else '.', st_q if t == '?' else st_a)
            a = fondu(a); morc.append(a)
            if i < len(ch) - 1 or s is not segs[-1]: morc.append(np.zeros(int(SR * pz * ep * rng.uniform(0.9, 1.15)), np.float32))
    # raccord : fondu enchaîné très court déjà inclus (fondus), pause de queue
    return np.concatenate(morc + [np.zeros(int(SR * 0.08), np.float32)])

def chorus(a, delai=0.016, niveau=0.16, prof=0.003, fr=0.7):
    """Doublage léger : copie retardée de 16 ms dont le retard ondule (±3 ms) = épaississement de « voix de film » sans artefact de hauteur audible (< ±6 cents)."""
    n = len(a); t = np.arange(n); d = (delai + prof * np.sin(2 * np.pi * fr * t / SR)) * SR
    b, aa = signal.butter(2, [180 / (SR / 2), 7000 / (SR / 2)], 'bandpass'); c = np.interp(t - d, t, a, left=0); return a + niveau * signal.lfilter(b, aa, c).astype(np.float32)

CHAINES = {
    1: 'highpass=f=75,equalizer=f=130:t=q:w=1.2:g=2.5,equalizer=f=300:t=q:w=1.4:g=-1.5,equalizer=f=3200:t=q:w=1.3:g=2,equalizer=f=7800:t=q:w=1:g=-2.5,deesser=i=0.4:m=0.5:f=0.5,acompressor=threshold=-26dB:ratio=2:attack=20:release=250:makeup=2',
    2: 'highpass=f=75,equalizer=f={g1}:t=q:w=1.0:g={gg},equalizer=f=300:t=q:w=1.4:g=-1.8,equalizer=f=2600:t=q:w=1.2:g=2.5,equalizer=f=4800:t=q:w=1.4:g=1.2,equalizer=f=8000:t=q:w=1:g=-2,deesser=i=0.5:m=0.5:f=0.5,acompressor=threshold=-24dB:ratio=2.5:attack=15:release=220:makeup=3,acompressor=threshold=-14dB:ratio=1.8:attack=5:release=80'}
CHAINES[3] = CHAINES[2]

def post(a, variante, dst, grave=2.5):
    if variante >= 2: a = chorus(a)
    tmp = dst + '.tmp.wav'; sf.write(tmp, a, SR)
    ch = CHAINES[variante].replace('{g1}', '150').replace('{gg}', str(grave + 0.5))
    if variante >= 2: ch += ',asoftclip=type=tanh:threshold=0.9'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', ch + ',aresample=resampler=soxr', '-ar', '44100', '-ac', '1', tmp + '.2.wav'], check=True); os.remove(tmp)
    x, sr = sf.read(tmp + '.2.wav'); os.remove(tmp + '.2.wav')
    import pyloudnorm as pln
    m = pln.Meter(sr); l = m.integrated_loudness(x); x = x * 10 ** ((-16 - l) / 20)
    pic = np.abs(x).max()
    if pic > 0.89: x = np.tanh(x / pic * 1.1) / np.tanh(1.1) * 0.89   # limiteur doux
    sf.write(dst, np.concatenate([x, np.zeros(int(sr * 0.1))]).astype(np.float32), sr)

def ligne(texte, voix, dst, emotion='neutre', perso='M', variante=2, seed=0):
    P = PERSO.get(perso, PERSO['M']); a = dire_brut(texte, voix, emotion, perso, variante, seed=seed); post(a, variante, dst, P['grave'])

def dialogue(spec_path, variante, sortie):
    spec = json.load(open(spec_path)); d = sortie or os.path.join(os.path.dirname(spec_path), spec['id']); os.makedirs(d, exist_ok=True); P = spec.get('personnages', {})
    for i, l in enumerate(spec['lignes']):
        p = P.get(l['qui'], {}); ligne(l.get('dit', l.get('texte_en', l['texte'])), p['voix'], f'{d}/l{i+1}.wav', l.get('emotion', 'neutre'), l['qui'], variante, seed=i); print(i + 1, l['qui'], l['texte'])
    lst = f'{d}/liste.txt'; txt = ''; tmp = []
    for i, l in enumerate(spec['lignes']):
        pz = l.get('pause', spec.get('pause', 0.28)); s = f'{d}/silence{i+1}.wav'; tmp.append(s)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-t', str(pz), s], check=True); txt += f"file 'l{i+1}.wav'\nfile 'silence{i+1}.wav'\n"
    open(lst, 'w').write(txt)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c:a', 'libmp3lame', '-q:a', '2', f'{d}/ecoute.mp3'], check=True); os.remove(lst); [os.remove(x) for x in tmp]

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('args', nargs='+'); ap.add_argument('--variante', type=int, default=2); ap.add_argument('--sortie'); ap.add_argument('--emotion', default='neutre')
    o = ap.parse_args()
    if o.cmd == 'dialogue': dialogue(o.args[0], o.variante, o.sortie)
    else: ligne(o.args[0], o.args[1], o.args[2], o.emotion, 'M', o.variante)
