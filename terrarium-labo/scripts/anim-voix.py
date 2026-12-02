#!/usr/bin/env python3
"""
Animation faciale / corporelle procédurale à partir du TEXTE et de l'AUDIO de chaque réplique (hors ligne, déterministe).

  python3 scripts/anim-voix.py videos/dialogues/<id>.json            → videos/dialogues/<id>/anim.json (+ anim-align.json : phonèmes alignés, métriques)
  python3 scripts/anim-voix.py videos/dialogues/<id>.json --graines 7   (graine de base ; défaut 1234)

Dépendances : numpy, soundfile, phonemizer + espeakng_loader (déjà là avec kokoro-onnx). Matplotlib seulement pour
scripts/anim-voix-trace.py (venv : python3 -m venv --system-site-packages /tmp/venv-anim).

MÉTHODE
1. Phonèmes : espeak-ng (phonemizer, mêmes voix « en-us » / « en-gb » que Kokoro selon le préfixe de la voix), IPA avec accents
   (ˈ primaire, ˌ secondaire) et ponctuation conservée. Chaque mot -> liste de phonèmes ; chaque ponctuation (, . ? ! ; : …) -> état « pause ».
2. Alignement forcé léger (sans modèle) : l'audio donne, toutes les 10 ms, une énergie normalisée E (RMS en dB) et un rapport hautes
   fréquences H (> 3,5 kHz : fricatives/souffle). Chaque phonème a un profil attendu (voyelle = fort, fricative sourde = HF, occlusive = creux…)
   et une durée a priori (voyelle accentuée plus longue…). Viterbi sur la séquence [silence, phonèmes + pauses, silence] qui minimise
   l'écart au profil + une pénalité log-normale sur la durée (débit global estimé puis réestimé). Les pauses de ponctuation ont une durée
   libre (0 si l'audio n'a pas de silence). Métriques d'alignement dans anim-align.json.
3. Visèmes (jeu Oculus/ARKit : sil PP FF TH DD kk CH SS nn RR aa E I O U + schwa) -> poids continus : jawOpen, mouthClose, mouthFunnel,
   mouthPucker, mouthSmile, mouthStretch, lowerLipDown, upperLipUp, mouthRollLower, tongueOut. Coarticulation : consonnes « neutres »
   (t d k n l s h…) empruntent la forme des lèvres de la voyelle voisine ; anticipation par canal (mâchoire 45 ms, lèvres arrondies 80 ms,
   fermeture 30 ms) ; amplitude modulée par l'intensité sonore réelle ; ressort critique amorti (constantes par canal) + limite de vitesse ;
   p/b/m : fermeture complète tenue >= 70 ms (mouthClose = 1, jawOpen -> 0) ; silences : bouche fermée.
4. Secondaires (graine fixe par personnage) : clignements (2-6 s, 120 ms, + un clignement fréquent en début de réplique), micro-saccades
   du regard, hochements de tête sur voyelles à accent primaire, roulis/lacet lents, respiration (inspiration avant chaque prise de
   parole), sourcils sur questions « ? » et mots accentués/derniers mots de proposition, « émotion » par réplique (neutre, sourire, doute,
   gêne, surpris, moqueur) -> sourcils/sourire/paupières/inclinaison, et réactions d'écoute pour qui ne parle pas (hochements en fin de
   proposition, regard vers l'interlocuteur, micro-sourire, écho atténué de l'émotion).

FORMAT (fps 30, timeline globale = celle de scripts/dialogue-bandes.js : t0 = 0,25 + Σ(durée wav + pause), pause = ligne sinon dialogue sinon 0,28)
  {fps, duree, nbImages, lignes:[{i,qui,t0,d,texte,emotion}],
   personnages:{ M:{ canaux:{jawOpen:[...], mouthClose:[...], ...},      poids 0..1, une valeur par image
                     tete:{rx:[...], ry:[...], rz:[...]},                 DEGRÉS ; rx>0 = tête vers le bas, ry>0 = tourne vers la droite de l'écran, rz>0 = roulis horaire
                     regard:{x:[...], y:[...]} } }}                       -1..1 (x>0 = droite de l'écran, y>0 = haut)
Canaux : jawOpen mouthClose mouthFunnel mouthPucker mouthSmile mouthStretch lowerLipDown upperLipUp mouthRollLower tongueOut mouthFrown
         browInnerUp browOuterUp browDown eyeBlink eyeSquint eyeWide respiration
Image i = instant i/30 s.
"""
import sys, os, re, json, math, zlib
import numpy as np, soundfile as sf

FPS = 30
DT = 0.01          # pas de l'alignement (10 ms)
SR_A = 240         # fréquence interne de la synthèse (Hz)

# ------------------------------------------------------------------ phonèmes
def _init_espeak():
    import espeakng_loader
    from phonemizer.backend.espeak.wrapper import EspeakWrapper
    EspeakWrapper.set_library(espeakng_loader.get_library_path())
    EspeakWrapper.set_data_path(espeakng_loader.get_data_path())

_BACKENDS = {}
def phonemiser(texte, lang):
    from phonemizer.backend import EspeakBackend
    from phonemizer.separator import Separator
    if lang not in _BACKENDS:
        _init_espeak()
        _BACKENDS[lang] = EspeakBackend(lang, preserve_punctuation=True, with_stress=True, language_switch='remove-flags')
    return _BACKENDS[lang].phonemize([texte], separator=Separator(word='|', phone=' '), strip=True)[0]

DIPH = ['tʃ', 'dʒ', 'aɪ', 'aʊ', 'eɪ', 'oʊ', 'ɔɪ', 'əʊ', 'eə', 'ɪə', 'ʊə', 'ɛə', 'ɑɪ']
VOY = set('aeiouɐɑɒɔəɛɜɝɚɪʊʌæøɨʉɯ') | {'ᵻ'}
PONCT = set(',.?!;:…—-')

def parser_ipa(s):
    """'w ˌɛɹ |d ˈuː|…' -> [(mot_ipa:[(sym, accent)], ponct_après:str), …]"""
    mots = []; cur = []; ponct = ''
    for tok in re.split(r'\|', s):
        tok = tok.strip()
        if not tok: continue
        # ponctuation seule ou collée
        m = re.match(r'^(.*?)([,.?!;:…\-—\s]*)$', tok)
        corps, p = m.group(1).strip(), m.group(2).strip()
        syms = []; acc = 0; i = 0; flat = corps.replace(' ', '')
        while i < len(flat):
            c = flat[i]
            if c == 'ˈ': acc = 2; i += 1; continue
            if c == 'ˌ': acc = 1; i += 1; continue
            if c in '̩̃͡‿ʲʰ': i += 1; continue
            if c == 'ː':
                if syms: syms[-1] = (syms[-1][0] + 'ː', syms[-1][1])
                i += 1; continue
            u = flat[i:i + 2] if flat[i:i + 2] in DIPH else c
            i += len(u)
            if u[0] in VOY or u in DIPH and u not in ('tʃ', 'dʒ'): syms.append((u, acc)); acc = 0
            else: syms.append((u, 0))
        if syms: mots.append([syms, ''])
        if p:
            if mots: mots[-1][1] += p
            else: mots.append([[], p])
    return mots

# classes : V voyelle, N nasale/approximante, F fricative voisée, S fricative sourde, P occlusive sourde, B occlusive voisée, A affriquée
def classe(sym):
    b = sym.rstrip('ː')
    if b in ('tʃ', 'dʒ'): return 'A'
    if b[0] in VOY or b in DIPH: return 'V'
    if b in ('m', 'n', 'ŋ', 'l', 'ɹ', 'r', 'ɾ', 'w', 'j', 'ɫ', 'ɹ̩'): return 'N'
    if b in ('v', 'ð', 'z', 'ʒ'): return 'F'
    if b in ('f', 'θ', 's', 'ʃ', 'h', 'x', 'ç'): return 'S'
    if b in ('p', 't', 'k', 'ʔ'): return 'P'
    if b in ('b', 'd', 'g', 'ɡ'): return 'B'
    return 'N'

# profil attendu (énergie, hautes fréquences)
PROFIL = {'V': (0.85, 0.12), 'N': (0.62, 0.12), 'F': (0.45, 0.45), 'S': (0.35, 0.65), 'P': (0.16, 0.30), 'B': (0.34, 0.15), 'A': (0.30, 0.60), 'SIL': (0.0, 0.0)}

def duree_a_priori(sym, acc, fin_mot):
    c = classe(sym); b = sym.rstrip('ː')
    if b == 'm' and acc == 3: return 0.30
    if c == 'V':
        d = 0.060 if b in ('ə', 'ɐ', 'ɚ', 'ᵻ', 'ɪ', 'ʊ') else 0.085
        if sym.endswith('ː') or b in DIPH: d = 0.13
        if acc == 2: d *= 1.35
        elif acc == 1: d *= 1.1
        elif b in ('ə', 'ɐ'): d *= 0.8
        if fin_mot: d *= 1.15
        return d
    return {'N': 0.060, 'F': 0.075, 'S': 0.095, 'P': 0.075, 'B': 0.060, 'A': 0.110}[c]

# ------------------------------------------------------------------ visèmes
def viseme(sym):
    b = sym.rstrip('ː'); long = sym.endswith('ː')
    if b in ('p', 'b', 'm'): return 'PP'
    if b in ('f', 'v'): return 'FF'
    if b in ('θ', 'ð'): return 'TH'
    if b in ('t', 'd', 'l', 'ɫ', 'ʔ', 'ɾ'): return 'DD'
    if b == 'n': return 'nn'
    if b in ('k', 'g', 'ɡ', 'ŋ', 'x'): return 'kk'
    if b in ('tʃ', 'dʒ', 'ʃ', 'ʒ'): return 'CH'
    if b in ('s', 'z'): return 'SS'
    if b in ('ɹ', 'r'): return 'RR'
    if b == 'h': return 'hh'
    if b == 'w': return 'U'
    if b == 'j': return 'I'
    if b in ('ə', 'ɐ', 'ᵻ'): return '@'
    if b in ('ɚ', 'ɝ', 'ɜ'): return 'RRv'
    if b in ('ɑ', 'a', 'aɪ', 'aʊ', 'ɒ', 'ʌ', 'ɑɪ'): return 'aa'
    if b in ('ɔ', 'oʊ', 'əʊ', 'ɔɪ', 'o'): return 'O'
    if b in ('u', 'ʊ', 'ʉ', 'ɯ'): return 'U'
    if b in ('i', 'ɪ', 'ɨ', 'iː'): return 'I'
    if b in ('e', 'eɪ', 'ɛ', 'æ', 'eə', 'ɛə', 'ɪə', 'ʊə'): return 'E'
    return '@'

CANAUX_BOUCHE = ['jawOpen', 'mouthClose', 'mouthFunnel', 'mouthPucker', 'mouthSmile', 'mouthStretch', 'lowerLipDown', 'upperLipUp', 'mouthRollLower', 'tongueOut']
VIS = {   # jaw, close, funnel, pucker, smile, stretch, lowerLipDown, upperLipUp, rollLower, tongue
    'sil': dict(),
    'aa': dict(jawOpen=.78, lowerLipDown=.38, mouthStretch=.08, upperLipUp=.15),
    'E':  dict(jawOpen=.46, mouthSmile=.30, mouthStretch=.28, lowerLipDown=.20, upperLipUp=.08),
    'I':  dict(jawOpen=.20, mouthSmile=.55, mouthStretch=.38, upperLipUp=.05),
    'O':  dict(jawOpen=.52, mouthFunnel=.70, mouthPucker=.22, lowerLipDown=.12),
    'U':  dict(jawOpen=.18, mouthPucker=.78, mouthFunnel=.50),
    '@':  dict(jawOpen=.30, lowerLipDown=.10, mouthStretch=.05),
    'RRv': dict(jawOpen=.30, mouthFunnel=.35, mouthPucker=.18),
    'PP': dict(jawOpen=0.0, mouthClose=1.0, mouthPucker=.08),
    'FF': dict(jawOpen=.10, upperLipUp=.45, mouthRollLower=.85, lowerLipDown=.15),
    'TH': dict(jawOpen=.20, tongueOut=.65, mouthStretch=.12),
    'DD': dict(jawOpen=.20),
    'nn': dict(jawOpen=.16),
    'kk': dict(jawOpen=.24),
    'hh': dict(jawOpen=.28),
    'CH': dict(jawOpen=.18, mouthFunnel=.55, mouthPucker=.25),
    'SS': dict(jawOpen=.10, mouthSmile=.25, mouthStretch=.30),
    'RR': dict(jawOpen=.22, mouthFunnel=.38, mouthPucker=.20),
}
LIEURS = {'DD', 'nn', 'kk', 'hh', 'SS', 'TH', 'CH', 'RR'}   # consonnes qui empruntent les lèvres des voyelles voisines
LEVRES = ['mouthFunnel', 'mouthPucker', 'mouthSmile', 'mouthStretch']
ANTICIP = {'jawOpen': .045, 'mouthClose': .030, 'mouthFunnel': .080, 'mouthPucker': .080, 'mouthSmile': .060, 'mouthStretch': .055,
           'lowerLipDown': .045, 'upperLipUp': .050, 'mouthRollLower': .035, 'tongueOut': .030}
TAU = {'jawOpen': .038, 'mouthClose': .010, 'mouthFunnel': .045, 'mouthPucker': .045, 'mouthSmile': .045, 'mouthStretch': .040,
       'lowerLipDown': .035, 'upperLipUp': .035, 'mouthRollLower': .025, 'tongueOut': .030}
VMAX = {'jawOpen': 16., 'mouthClose': 40., 'mouthFunnel': 10., 'mouthPucker': 10., 'mouthSmile': 9., 'mouthStretch': 10.,
        'lowerLipDown': 14., 'upperLipUp': 14., 'mouthRollLower': 20., 'tongueOut': 20.}   # unités / s

# ------------------------------------------------------------------ audio
def caracteristiques(x, sr):
    """E (0..1, dB normalisé) et H (0..1, part > 3,5 kHz) toutes les 10 ms, fenêtre 25 ms."""
    if x.ndim > 1: x = x.mean(1)
    n = int(sr * 0.025); hop = int(sr * DT); w = np.hanning(n)
    nf = max(1, (len(x) - n) // hop + 1)
    idx = np.arange(n)[None, :] + hop * np.arange(nf)[:, None]
    fr = x[idx] * w
    spec = np.abs(np.fft.rfft(fr, axis=1)) ** 2
    fq = np.fft.rfftfreq(n, 1 / sr)
    tot = spec.sum(1) + 1e-12; hf = spec[:, fq > 3500].sum(1)
    db = 10 * np.log10(tot / n + 1e-12)
    pic = np.percentile(db, 97)
    E = np.clip((db - (pic - 42)) / 42, 0, 1)
    Hr = hf / tot
    H = np.clip(Hr / (np.percentile(Hr[E > 0.3], 95) + 1e-9), 0, 1) if (E > 0.3).any() else Hr * 0
    # centrer : l'image k du wav couvre [k*DT, k*DT + 25 ms] -> centre décalé de 12,5 ms
    return E, H, 0.0125

def lisser(a, k=3):
    return np.convolve(np.pad(a, (k // 2, k // 2), mode='edge'), np.ones(k) / k, mode='valid')

# ------------------------------------------------------------------ alignement (Viterbi)
def aligner(etats, E, H, T, debit):
    """etats : liste de dict(sym,cls,prior,pause,sil,acc). Retourne les bornes en images (len = n+1)."""
    n = len(etats); INF = 1e18
    cumul = []
    for e in etats:
        eE, eH = PROFIL['SIL' if e['sil'] else e['cls']]
        wE = 2.2 if e['sil'] else 1.0
        c = wE * (E - eE) ** 2 + 0.4 * (H - eH) ** 2
        if e['pause']: c = c + 0.015
        cumul.append(np.concatenate([[0], np.cumsum(c)]))
    best = np.full(T + 1, INF); best[0] = 0; arrière = []
    for s, e in enumerate(etats):
        nb = np.full(T + 1, INF); bp = np.zeros(T + 1, int)
        libre = e['sil']
        if libre: dmin, dmax = 0, T; mu = None
        else:
            mu = max(1.0, e['prior'] * debit / DT)
            dmin = max(2 if e['cls'] != 'V' else 3, int(0.45 * mu)); dmax = min(T, max(dmin + 2, int(2.6 * mu)))
        C = cumul[s]
        for d in range(dmin, dmax + 1):
            prev = best[:T + 1 - d]
            cost = C[d:] - C[:T + 1 - d]
            if mu is not None: cost = cost + 2.5 * (math.log(max(d, 1) / mu)) ** 2 * 1.0
            tot = prev + cost
            tgt = nb[d:]; m = tot < tgt
            tgt[m] = tot[m]; bp[d:][m] = d
        best = nb; arrière.append(bp)
    t = T; bornes = [T]
    if best[T] >= INF / 2: raise RuntimeError('alignement impossible')
    for s in range(n - 1, -1, -1):
        t -= arrière[s][t]; bornes.append(t)
    return bornes[::-1], best[T]

# ------------------------------------------------------------------ analyse d'une réplique
def analyser_replique(texte, wav, lang):
    x, sr = sf.read(wav, dtype='float32')
    dur = len(x) / sr
    E, H, dec = caracteristiques(x, sr); E = lisser(E, 3); H = lisser(H, 3); T = len(E)
    propre = re.sub(r"[^\w\s,.?!;:'’\-…]", '', texte).replace('...', '…').strip()
    ipa = phonemiser(propre, lang)
    mots_ph = parser_ipa(ipa)
    mots_txt = re.findall(r"[\w'’]+", propre)
    # interjections « Hm », « Mm » : espeak les épelle (« aitch-em ») ; on force un murmure nasal « m » (bouche fermée)
    if len(mots_txt) == len(mots_ph):
        for mi, w_ in enumerate(mots_txt):
            if w_.lower() in ('hm', 'hmm', 'mm', 'mmm', 'hmmm'): mots_ph[mi][0] = [('m', 3)]
    # états
    etats = [dict(sym='', cls='SIL', prior=0, pause=False, sil=True, acc=0, mot=-1, role='debut')]
    for mi, (syms, p) in enumerate(mots_ph):
        for si, (s, a) in enumerate(syms):
            etats.append(dict(sym=s, cls=classe(s), prior=duree_a_priori(s, a, si == len(syms) - 1 and bool(p)), pause=False, sil=False, acc=a, mot=mi, role='ph'))
        if p:
            etats.append(dict(sym='', cls='SIL', prior=0, pause=True, sil=True, acc=0, mot=mi, role='pause', ponct=p))
    etats.append(dict(sym='', cls='SIL', prior=0, pause=False, sil=True, acc=0, mot=-1, role='fin'))
    # débit initial : durée de la zone parlée / somme des a priori
    parle = np.where(E > 0.2)[0]
    span = ((parle[-1] - parle[0]) * DT) if len(parle) else dur
    somme = sum(e['prior'] for e in etats)
    debit = span / max(somme, 1e-3)
    for _ in range(2):
        b, cout = aligner(etats, E, H, T, debit)
        ph = [(b[i + 1] - b[i]) * DT for i, e in enumerate(etats) if not e['sil']]
        pr = [e['prior'] for e in etats if not e['sil']]
        debit = float(np.clip(sum(ph) / max(sum(pr), 1e-3), 0.5, 2.0))
    # résultat en secondes (temps du wav ; le centre de la fenêtre = début + 12,5 ms)
    out = []
    for i, e in enumerate(etats):
        out.append(dict(sym=e['sym'], cls=e['cls'], acc=e['acc'], mot=e['mot'], role=e['role'], ponct=e.get('ponct', ''),
                        t0=round(b[i] * DT + dec, 4), t1=round(b[i + 1] * DT + dec, 4)))
    # métriques
    met = dict(duree=round(dur, 3), debit=round(debit, 3), nPhonemes=len([e for e in etats if not e['sil']]), nMots=len(mots_ph))
    sil_audio = E < 0.06
    inside = []
    for i, e in enumerate(etats):
        if e['sil'] or e['role'] != 'ph': continue
        inside.append(sil_audio[b[i]:max(b[i + 1], b[i] + 1)].mean())
    met['phonemesSurSilence%'] = round(100 * float(np.mean(np.array(inside) > 0.6)), 1)
    # silences internes détectés (>= 100 ms, hors bords) couverts par des états silence
    couvert = np.zeros(T, bool)
    for i, e in enumerate(etats):
        if e['sil']: couvert[b[i]:b[i + 1]] = True
    lab = parle[0] if len(parle) else 0; fin = parle[-1] if len(parle) else T
    runs = []; k = lab
    while k < fin:
        if sil_audio[k]:
            j = k
            while j < fin and sil_audio[j]: j += 1
            if j - k >= 10: runs.append((k, j))
            k = j
        else: k += 1
    cov = [couvert[a:z].mean() for a, z in runs]
    met['silencesInternes'] = len(runs)
    met['silencesInternesCouverts%'] = round(100 * float(np.mean(cov)), 1) if cov else None
    # pauses de ponctuation placées sur de vrais silences
    pa = [(b[i], b[i + 1]) for i, e in enumerate(etats) if e['role'] == 'pause' and b[i + 1] - b[i] >= 3]
    met['pausesPonctuation>=30ms'] = len(pa)
    met['pausesSurSilence%'] = round(100 * float(np.mean([sil_audio[a:z].mean() > 0.5 for a, z in pa])) * 1, 1) if pa else None
    # contraste énergie voyelles / occlusives sourdes / silences
    def moy(sel):
        v = [E[b[i]:b[i + 1]].mean() for i, e in enumerate(etats) if sel(e) and b[i + 1] > b[i]]
        return round(float(np.mean(v)), 3) if v else None
    met['E_voyelles'] = moy(lambda e: not e['sil'] and e['cls'] == 'V')
    met['E_occlusives_sourdes'] = moy(lambda e: not e['sil'] and e['cls'] == 'P')
    met['E_fermeturesPP'] = moy(lambda e: not e['sil'] and viseme(e['sym']) == 'PP')
    met['E_silences'] = moy(lambda e: e['sil'])
    return dict(phon=out, mots_ph=mots_ph, mots_txt=mots_txt, E=E, H=H, metriques=met, ipa=ipa, texte=propre)

# ------------------------------------------------------------------ outils signal
def ressort(cible, tau, vmax, fs=SR_A):
    """Ressort critique amorti (temps de réponse ~ tau) + limite de vitesse."""
    y = np.zeros_like(cible); v = 0.0; x = float(cible[0]); dt = 1.0 / fs; w = 1.0 / max(tau, 1e-3)
    for i in range(len(cible)):
        a = w * w * (cible[i] - x) - 2 * w * v
        v += a * dt; v = max(-vmax, min(vmax, v)); x += v * dt; y[i] = x
    return y

def gauss(t, c, s): return np.exp(-0.5 * ((t - c) / s) ** 2)
def smoothstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def fenetre(t, a, b, ra, rb):
    """enveloppe 0..1 : montée sur ra secondes avant a, descente sur rb après b."""
    return smoothstep((t - (a - ra)) / max(ra, 1e-3)) * (1 - smoothstep((t - b) / max(rb, 1e-3)))

# ------------------------------------------------------------------ émotions
EMOT = {  # canaux de visage (poids) + tête (degrés) + regard
    'neutre':  dict(),
    'sourire': dict(mouthSmile=.45, eyeSquint=.18, browOuterUp=.12, browInnerUp=.05, rz=-1.0),
    'doute':   dict(browDown=.28, browInnerUp=.18, mouthFrown=.14, eyeSquint=.12, mouthStretch=.05, rz=3.0, ry=2.0, gy=.12),
    'gêne':    dict(browInnerUp=.35, mouthSmile=.18, mouthStretch=.12, eyeBlinkBase=.12, rx=2.2, ry=-3.0, gx=-.25, gy=-.2),
    'gene':    dict(browInnerUp=.35, mouthSmile=.18, mouthStretch=.12, eyeBlinkBase=.12, rx=2.2, ry=-3.0, gx=-.25, gy=-.2),
    'surpris': dict(browInnerUp=.55, browOuterUp=.55, eyeWide=.7, jawOpen=.10, rx=-2.5),
    'moqueur': dict(mouthSmile=.38, browOuterUp=.30, browDown=.08, eyeSquint=.28, rz=-2.5, ry=1.5, rx=-0.8),
}
ECOUTE = {  # ce que l'auditeur laisse paraître selon l'émotion de celui qui parle
    'neutre':  dict(mouthSmile=.04),
    'sourire': dict(mouthSmile=.18, eyeSquint=.08),
    'doute':   dict(browInnerUp=.08, browDown=.05),
    'gêne':    dict(browInnerUp=.12, mouthSmile=.08),
    'gene':    dict(browInnerUp=.12, mouthSmile=.08),
    'surpris': dict(browOuterUp=.22, browInnerUp=.15, eyeWide=.25),
    'moqueur': dict(mouthSmile=.14, browOuterUp=.06),
}
CANAUX_AUTRES = ['mouthFrown', 'browInnerUp', 'browOuterUp', 'browDown', 'eyeBlink', 'eyeSquint', 'eyeWide', 'respiration']
TOUS = CANAUX_BOUCHE + CANAUX_AUTRES

# ------------------------------------------------------------------ principal
def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args: print(__doc__); sys.exit(1)
    spec = json.load(open(args[0], encoding='utf8')); ID = spec['id']
    graine0 = int(sys.argv[sys.argv.index('--graines') + 1]) if '--graines' in sys.argv else 1234
    DIR = os.path.join(os.path.dirname(args[0]), ID)
    lignes = spec['lignes']; t = 0.25; res = []
    for i, l in enumerate(lignes):
        w = os.path.join(DIR, f'l{i + 1}.wav')
        if not os.path.exists(w): raise SystemExit('wav manquant : ' + w)
        d = sf.info(w).duration
        pers = spec['personnages'][l['qui']]
        lang = 'en-us' if str(pers.get('voix', 'a')).startswith('a') else 'en-gb'
        a = analyser_replique(l['texte'], w, lang)
        pause = l['pause'] if l.get('pause') is not None else spec.get('pause', 0.28)
        res.append(dict(i=i + 1, qui=l['qui'], t0=round(t, 3), d=d, pause=pause, texte=l['texte'], emotion=l.get('emotion', 'neutre'), a=a))
        t += d + pause
    TOTAL = round(t + 0.6, 2); NF = int(math.ceil(TOTAL * FPS)); NS = int(math.ceil(TOTAL * SR_A)) + 1
    ts_i = np.arange(NS) / SR_A
    ordre = list(spec['personnages'].keys())
    sortie = {}
    for ci, k in enumerate(ordre):
        rng = np.random.default_rng(graine0 + 1000 * (ci + 1) + zlib.crc32(k.encode()) % 997)
        mes = [r for r in res if r['qui'] == k]
        ecoutes = [r for r in res if r['qui'] != k]
        # ---------- bouche
        cibles = {c: [] for c in CANAUX_BOUCHE}
        cible = {c: np.zeros(NS) for c in CANAUX_BOUCHE}
        stress_t = []   # (instant, force) voyelles accentuées (pour hochements/sourcils)
        ev_sourcils = []  # (instant, amplitude)
        fin_prop = []     # fins de proposition (instants) pour hochements d'écoute
        questions = []    # (début, fin) montée de sourcils
        for r in mes:
            a = r['a']; t0 = r['t0']; ph = a['phon']; E = a['E']
            n = len(ph)
            # durée minimale des fermetures PP (70 ms) : étend vers la droite sans changer l'ordre
            seq = []
            for j, p in enumerate(ph):
                seq.append([p['t0'] + t0, p['t1'] + t0, p])
            # visème par phonème
            vs = []
            for j, (s0, s1, p) in enumerate(seq):
                if p['role'] != 'ph': vs.append('sil'); continue
                vs.append(viseme(p['sym']))
            # voyelles voisines (pour coarticulation)
            def voy_voisine(j, sens):
                m = j + sens
                while 0 <= m < n:
                    if seq[m][2]['role'] == 'pause' and seq[m][1] - seq[m][0] > 0.12: return None
                    if seq[m][2]['role'] == 'ph' and seq[m][2]['cls'] == 'V': return vs[m]
                    if seq[m][2]['role'] in ('debut', 'fin'): return None
                    m += 1 * sens
                return None
            for j, (s0, s1, p) in enumerate(seq):
                v = vs[j]; base = dict(VIS.get(v, {}))
                if p['role'] != 'ph':
                    # silence : bouche fermée (légère pression des lèvres si pause longue)
                    dsil = s1 - s0
                    if dsil > 0.05:
                        for c in CANAUX_BOUCHE:
                            pass
                        fin = 0.12 if dsil > 0.15 else 0.06
                        seg = slice(int(s0 * SR_A), int(s1 * SR_A))
                        for c in CANAUX_BOUCHE: cible[c][seg] = 0.0
                        cible['mouthClose'][seg] = fin
                    continue
                # intensité
                ia = int(np.clip(((s0 + s1) / 2 - t0) / DT, 0, len(E) - 1)); amp = 0.55 + 0.65 * float(E[max(0, ia - 1):ia + 2].mean())
                if p['cls'] == 'V':
                    amp *= 1.15 if p['acc'] == 2 else (1.0 if p['acc'] == 1 else 0.85)
                    base = {c: (val * amp if c in ('jawOpen', 'lowerLipDown', 'mouthStretch', 'mouthFunnel', 'mouthPucker', 'mouthSmile') else val) for c, val in base.items()}
                elif v in LIEURS or v == 'RR':
                    vp = voy_voisine(j, +1); vm = voy_voisine(j, -1)
                    for c in LEVRES:
                        o = [VIS[x].get(c, 0) for x in (vp, vm) if x]
                        w = 0.8 if vp else 0.5
                        if o: base[c] = base.get(c, 0) * (1 - w) + w * (o[0] if vp else o[-1]) * (0.7)
                    if v in ('DD', 'nn', 'kk', 'hh') and vp: base['jawOpen'] = max(base.get('jawOpen', 0), 0.45 * VIS[vp].get('jawOpen', 0) * amp)
                    elif v in ('SS', 'CH', 'TH') and vp: base['jawOpen'] = base.get('jawOpen', 0) * 0.7 + 0.15 * VIS[vp].get('jawOpen', 0)
                if v == 'PP':
                    s1 = max(s1, s0 + 0.075)   # fermeture tenue >= 75 ms
                for c in CANAUX_BOUCHE:
                    val = base.get(c, 0.0)
                    sh = ANTICIP[c]
                    # arrondi des lèvres : anticipe aussi à travers les consonnes (déjà géré par emprunt)
                    a0 = int(round((s0 - sh) * SR_A)); a1 = int(round((s1 - sh) * SR_A))
                    a0 = max(a0, 0); a1 = min(max(a1, a0 + 1), NS)
                    if v == 'PP' and c == 'jawOpen': cible[c][a0:a1] = 0.0
                    elif v == 'PP' and c == 'mouthClose': cible[c][a0:a1] = 1.0
                    else: cible[c][a0:a1] = val
                # accents
                if p['cls'] == 'V' and p['acc'] == 2: stress_t.append(((s0 + s1) / 2, 1.0))
                elif p['cls'] == 'V' and p['acc'] == 1: stress_t.append(((s0 + s1) / 2, 0.5))
            # PP : mouthClose a priorité sur l'ouverture des voisins voisins -> déjà imposé ; jawOpen des phonèmes suivants démarre ensuite
            # fins de proposition + questions + mots mis en avant
            mots = a['mots_ph']
            idx_mot = {}
            for j, (s0, s1, p) in enumerate(seq):
                if p['role'] == 'ph': idx_mot.setdefault(p['mot'], [s0, s1]); idx_mot[p['mot']][1] = s1
            for mi, (syms, pc) in enumerate(mots):
                if mi not in idx_mot: continue
                a0, a1 = idx_mot[mi]
                if pc:
                    fin_prop.append(a1)
                    if '?' in pc:
                        # sourcils : montée sur les ~0,7 s qui précèdent la fin (dernier mot accentué en tête)
                        questions.append((max(a0 - 0.25, t0), a1 + 0.15))
                    if '!' in pc: ev_sourcils.append((a0 + 0.5 * (a1 - a0), 0.45))
                    if mi >= 0 and any(s[1] == 2 for s in syms):
                        ev_sourcils.append((a0 + 0.35 * (a1 - a0), 0.30))
                # mot long ou accent primaire : petit coup de sourcil sur une partie des mots
                if any(s[1] == 2 for s in syms) and len(syms) >= 3 and rng.random() < 0.55:
                    ev_sourcils.append((a0 + 0.3 * (a1 - a0), 0.22))
            fin_prop.append(seq[-1][0] if False else t0 + r['d'])
        # lissage bouche
        bouche = {}
        for c in CANAUX_BOUCHE:
            y = ressort(cible[c], TAU[c], VMAX[c])
            bouche[c] = np.clip(y, 0, 1)
        # mouthClose : on garde le plafond atteint (pas de dépassement) ; les ressorts critiques ne dépassent pas
        # ---------- respiration
        resp = 0.18 * (0.5 + 0.5 * np.sin(2 * np.pi * ts_i / 3.9 + rng.uniform(0, 6.28)))
        for r in mes:
            a = r['a']; t0 = r['t0']
            deb = t0 + next((p['t0'] for p in a['phon'] if p['role'] == 'ph'), 0)
            resp += 0.75 * gauss(ts_i, deb - 0.22, 0.10) * (1 if deb > 0.4 else 0.4)
            for p in a['phon']:
                if p['role'] == 'pause' and p['t1'] - p['t0'] > 0.25:
                    resp += 0.5 * gauss(ts_i, t0 + p['t1'] - 0.1, 0.07)
        resp = np.clip(resp, 0, 1)
        inspi = np.clip(resp - 0.25, 0, 1)
        bouche['jawOpen'] = np.clip(bouche['jawOpen'] + 0.10 * inspi, 0, 1)
        # ---------- émotions (visage + tête + regard)
        emo_c = {c: np.zeros(NS) for c in TOUS + ['rx', 'ry', 'rz', 'gx', 'gy', 'eyeBlinkBase']}
        for r in res:
            em = r['emotion']; par_moi = r['qui'] == k
            prof = EMOT.get(em, {}) if par_moi else ECOUTE.get(em, {})
            if not par_moi:
                prof = {kk: vv for kk, vv in prof.items()}
            env = fenetre(ts_i, r['t0'] - (0.12 if par_moi else -0.2), r['t0'] + r['d'] + (0.1 if par_moi else 0.0), 0.28, 0.50 if par_moi else 0.7)
            for kk, vv in prof.items():
                emo_c[kk] += vv * env
        # ---------- sourcils : questions & mots accentués
        sourcils = np.zeros(NS); brow_inner = np.zeros(NS); brow_down = np.zeros(NS)
        for (a0, a1) in questions:
            sourcils += 0.55 * smoothstep((ts_i - a0) / max(a1 - a0, 0.2)) * (1 - smoothstep((ts_i - a1) / 0.35))
            brow_inner += 0.30 * smoothstep((ts_i - a0) / max(a1 - a0, 0.2)) * (1 - smoothstep((ts_i - a1) / 0.35))
        for (te, am) in ev_sourcils:
            sourcils += am * gauss(ts_i, te + 0.03, 0.09) * 0.8
        # ---------- clignements (2-6 s, 120 ms) ; déterministes
        blink = np.zeros(NS); tb = rng.uniform(0.6, 2.0); instants_blink = []
        while tb < TOTAL:
            instants_blink.append(tb); tb += rng.uniform(2.0, 6.0)
        for r in mes: # un clignement près du début de la phrase (rupture de regard)
            if rng.random() < 0.6: instants_blink.append(r['t0'] + rng.uniform(-0.15, 0.05))
        instants_blink = sorted(instants_blink); ok = []
        for x in instants_blink:
            if not ok or x - ok[-1] > 1.2: ok.append(x)
        for x in ok:
            # fermeture 40 ms, tenue 20 ms, ouverture 60 ms = 120 ms
            f = np.interp(ts_i - x, [0, 0.04, 0.06, 0.12], [0, 1, 1, 0], left=0, right=0)
            blink = np.maximum(blink, f)
        # ---------- regard : saccades
        gx = np.zeros(NS); gy = np.zeros(NS)
        tcur = 0.0; cx, cy = 0.0, 0.0; cibx = np.zeros(NS); ciby = np.zeros(NS)
        pos = [(0.0, 0.0, 0.0)]
        while tcur < TOTAL:
            tcur += rng.uniform(0.35, 1.3)
            # direction vers l'interlocuteur quand on écoute
            parle_alors = next((r for r in res if r['t0'] <= tcur <= r['t0'] + r['d']), None)
            biais_y = 0.0
            if parle_alors and parle_alors['qui'] != k:
                src = ordre.index(parle_alors['qui']); biais_y = 0.22 * np.sign(ci - src) * -1 if src != ci else 0   # panneaux empilés : regarde vers le haut si l'autre est au-dessus
                biais_y = 0.2 * (1 if src < ci else -1)
            cx = float(np.clip(rng.normal(0, 0.06), -0.15, 0.15)); cy = float(np.clip(rng.normal(0, 0.05) + biais_y, -0.4, 0.4))
            if rng.random() < 0.12: cx += rng.choice([-1, 1]) * 0.18   # regard qui s'échappe
            pos.append((tcur, cx, cy))
        pos = np.array(pos)
        for j in range(len(pos)):
            a0 = int(pos[j, 0] * SR_A); a1 = int(pos[j + 1, 0] * SR_A) if j + 1 < len(pos) else NS
            cibx[a0:a1] = pos[j, 1]; ciby[a0:a1] = pos[j, 2]
        gx = ressort(cibx, 0.022, 40.); gy = ressort(ciby, 0.022, 40.)   # saccade rapide (~ 60 ms)
        gx += ressort(emo_c['gx'], 0.20, 3.); gy += ressort(emo_c['gy'], 0.20, 3.)
        # ---------- tête
        def bruit_lent(sig, tau, amp):
            n = np.zeros(NS)
            pts = rng.normal(0, 1, int(TOTAL / tau) + 4)
            xs = np.arange(len(pts)) * tau
            n = np.interp(ts_i, xs, pts)
            n = np.convolve(n, np.hanning(int(tau * SR_A * 0.9)) / np.hanning(int(tau * SR_A * 0.9)).sum(), mode='same')
            return amp * n / (np.std(n) + 1e-6)
        rz = bruit_lent(1, 2.8, 0.7) + ressort(emo_c['rz'], 0.25, 20.)
        ry = bruit_lent(1, 3.5, 1.0) + ressort(emo_c['ry'], 0.25, 20.)
        rx = bruit_lent(1, 3.0, 0.5) + ressort(emo_c['rx'], 0.25, 20.)
        rx += 0.35 * (resp - 0.2) * -1.0   # la tête remonte à l'inspiration
        # hochements sur syllabes accentuées (min 0,45 s d'écart, probabilité 0,7 pour l'accent primaire)
        dernier = -9
        for (te, fo) in sorted(stress_t):
            if te - dernier < 0.45: continue
            if rng.random() > (0.75 if fo >= 1 else 0.25): continue
            dernier = te
            am = 1.6 * fo * rng.uniform(0.8, 1.2)
            rx += am * (gauss(ts_i, te + 0.04, 0.07) - 0.35 * gauss(ts_i, te + 0.22, 0.12))
            rz += rng.choice([-1, 1]) * 0.35 * gauss(ts_i, te, 0.15)
        for (a0, a1) in questions:   # fin de question : tête qui se penche un peu
            rz += 2.0 * smoothstep((ts_i - a0) / max(a1 - a0, 0.2)) * (1 - smoothstep((ts_i - a1) / 0.5))
            rx -= 1.0 * smoothstep((ts_i - a0) / max(a1 - a0, 0.2)) * (1 - smoothstep((ts_i - a1) / 0.5))
        # ---------- écoute : hochements en fin de proposition de l'autre, micro-sourire
        for r in ecoutes:
            fins = []
            for p in r['a']['phon']:
                if p['role'] == 'pause' and p['ponct'] and p['t1'] - p['t0'] >= 0.0:
                    fins.append(r['t0'] + p['t0'])
            fins.append(r['t0'] + r['d'] - 0.05)
            for j, tf in enumerate(fins):
                if rng.random() < (0.85 if j == len(fins) - 1 else 0.45):
                    am = rng.uniform(2.0, 3.2) if j == len(fins) - 1 else rng.uniform(1.2, 2.0)
                    # hochement d'écoute : 2 oscillations amorties
                    rx += am * (gauss(ts_i, tf + 0.10, 0.09) - 0.55 * gauss(ts_i, tf + 0.34, 0.10) + 0.25 * gauss(ts_i, tf + 0.54, 0.10))
        # ---------- assemblage canaux
        C = {}
        for c in CANAUX_BOUCHE: C[c] = bouche[c].copy()
        # lèvres closes => la mâchoire se relève (on ne peut pas fermer les lèvres mâchoire grande ouverte)
        C['jawOpen'] = C['jawOpen'] * (1 - 0.9 * np.clip(C['mouthClose'], 0, 1))
        for c in ('lowerLipDown', 'mouthStretch', 'mouthFunnel'): C[c] = C[c] * (1 - 0.8 * np.clip(C['mouthClose'], 0, 1))
        C['mouthSmile'] = np.clip(C['mouthSmile'] + ressort(emo_c['mouthSmile'], 0.20, 4.), 0, 1)
        C['mouthStretch'] = np.clip(C['mouthStretch'] + ressort(emo_c['mouthStretch'], 0.15, 4.), 0, 1)
        C['jawOpen'] = np.clip(C['jawOpen'] + ressort(emo_c['jawOpen'], 0.15, 4.), 0, 1)
        C['mouthFrown'] = np.clip(ressort(emo_c['mouthFrown'], 0.2, 4.), 0, 1)
        C['browOuterUp'] = np.clip(ressort(emo_c['browOuterUp'] + sourcils, 0.07, 14.), 0, 1)
        C['browInnerUp'] = np.clip(ressort(emo_c['browInnerUp'] + brow_inner + 0.4 * sourcils, 0.07, 14.), 0, 1)
        C['browDown'] = np.clip(ressort(emo_c['browDown'], 0.15, 6.), 0, 1)
        sq = np.clip(ressort(emo_c['eyeSquint'] + 0.25 * np.clip(C['mouthSmile'] - 0.2, 0, 1), 0.15, 5.), 0, 1)
        C['eyeSquint'] = sq
        C['eyeWide'] = np.clip(ressort(emo_c['eyeWide'], 0.08, 12.), 0, 1)
        base_lid = ressort(emo_c['eyeBlinkBase'], 0.2, 3.)
        # paupières suivent un peu le regard vers le bas et se ferment en partie sous le regard baissé
        C['eyeBlink'] = np.clip(np.maximum(blink, base_lid + 0.25 * np.clip(-gy, 0, 1)), 0, 1)
        C['respiration'] = resp
        # ---------- échantillonnage 30 i/s (fermetures : max sur ±1/60 s pour ne pas rater un p/b/m court)
        fi = np.arange(NF) / FPS
        def echant(y, mode='pt'):
            if mode == 'pt': return np.interp(fi, ts_i, y)
            out = np.zeros(NF); h = int(SR_A / FPS / 2)
            for i, tt in enumerate(fi):
                j = int(round(tt * SR_A)); out[i] = y[max(0, j - h):min(NS, j + h + 1)].max()
            return out
        canaux = {}
        for c in TOUS:
            canaux[c] = echant(C[c], 'max' if c == 'mouthClose' else 'pt')
        canaux['eyeBlink'] = echant(C['eyeBlink'], 'max')
        g = lambda y: [round(float(v), 3) for v in y]
        sortie[k] = dict(
            canaux={c: g(np.clip(v, 0, 1)) for c, v in canaux.items()},
            tete={'rx': g(echant(rx)), 'ry': g(echant(ry)), 'rz': g(echant(rz))},
            regard={'x': g(np.clip(echant(gx), -1, 1)), 'y': g(np.clip(echant(gy), -1, 1))})
    meta = [dict(i=r['i'], qui=r['qui'], t0=r['t0'], d=round(r['d'], 3), texte=r['texte'], emotion=r['emotion']) for r in res]
    anim = dict(fps=FPS, duree=TOTAL, nbImages=NF, lignes=meta, personnages=sortie)
    chemin = os.path.join(DIR, 'anim.json')
    json.dump(anim, open(chemin, 'w'), separators=(',', ':'), ensure_ascii=False)
    al = dict(fps=FPS, replique=[dict(i=r['i'], qui=r['qui'], t0=r['t0'], d=round(r['d'], 3), texte=r['texte'], ipa=r['a']['ipa'], metriques=r['a']['metriques'], phonemes=r['a']['phon']) for r in res])
    json.dump(al, open(os.path.join(DIR, 'anim-align.json'), 'w'), ensure_ascii=False, indent=0)
    print(f'{chemin} : {NF} images, {TOTAL:.2f} s, {os.path.getsize(chemin) // 1024} Ko')
    for r in res: print(r['i'], r['qui'], r['a']['metriques'])

if __name__ == '__main__':
    main()
