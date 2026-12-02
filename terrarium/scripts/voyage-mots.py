#!/usr/bin/env python3
"""
« Voyage de mots » : générateur RÉUTILISABLE d'une vidéo en 4 étages (un mot par étage, du plus facile au plus long), hibou qui parle,
accroche en gros plan, fond au choix. Premier usage : « 4 princesses, 2e partie » (videos/voyages/princes.json).
  python3 scripts/voyage-mots.py videos/voyages/<id>.json
    → videos/episodes/<id>-{1..4}.json et videos/studio/<id>/plan.json ; puis voyage-rendre.sh <id> (voix, rendu des étages, assemblage).
Spécification JSON (tout est facultatif sauf id, mots, accroche) :
  id, titre ; fond : "chemin" (voyage 3D vers le château, studio/avis/chemin3d.js) ou "reve" (dégradé rose-violet 2D) ;
  costume : "prince" (couronne et cape) ou absent ; croisiere : vrai par défaut avec fond "chemin" (le hibou vole en continu) ;
  costumes : 4 ids (elsa, belle, raiponce, cendrillon) : le hibou se déguise à la révélation ; rapide : { pas (1,5 s), battements (57) } ;
  mots : 4 × { mot (A-Z sans espace), indice (≤ 7 mots, lu à voix haute et affiché), reponse (« C'est Belle ! », dit par le hibou) } ;
  reactions : 4 phrases courtes (« Trop facile ! », « Ça se corse… », …) ; accroche : { texte, sous, voix, taille, tailleSous, glow, ombre, voile, opaciteVoile } ;
  final : phrase de fin du dernier étage ; cta : appel à commenter (étiquette en haut) ; etiquette : « PRINCESSE » (→ « PRINCESSE 1/4 ») ;
  publication : { texte, hashtags, commentaire } ; fond3dOpts : réglages du voyage 3D (vitesse, flash, porte, lueur… voir chemin3d.js).
Voix : dossier videos/voix-ia/<id>/f1..f4/ (l1.wav…) : f1 = accroche, indice, réaction, réponse ; f2 et f3 = indice, réaction, réponse ;
f4 = indice, réaction, réponse, final (voir production/BIBLIOTHEQUE.md).
"""
import json, copy, os, sys
R = os.path.join(os.path.dirname(__file__), '..')
spec = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(R, 'videos/voyages/princes.json')))
ID = spec['id']
BASE = json.load(open(os.path.join(R, 'videos/episodes/jeu-mots-mirage-hibou.json')))
X = 0.3; TEMPS = 60 / 108
M = spec['mots']; assert len(M) == 4, '4 mots exactement'
if spec.get('emojis'):   # indices en emojis (décision 111) : ils remplacent le texte de l'indice
    for _k, _e in enumerate(spec['emojis']): M[_k]['indice'] = _e
REAC = spec.get('reactions', ['Trop facile !', 'Ça se corse…', "Ouh là, c'est dur !", 'Personne trouve celle-là !'])
AC = spec['accroche']; FOND = spec.get('fond', 'chemin'); ET = spec.get('etiquette', 'ÉTAPE')
def ordre(n): return [n - 1, round(n / 2)]
# L'accroche parlée dure accroche.duree (s) : l'indice du 1er étage ne démarre qu'après (3,2 s au minimum), et tout le 1er étage se décale d'autant.
SH = max(0.0, round(0.4 + AC.get('duree', 2.2) + 0.15 - 3.2, 2))
ETAGES = [
  dict(m=M[0], deb=round(3.2 + SH, 2), pas=2.0, d=round(11.55 + SH, 2),
       lignes=[(0.4, AC['voix'], 'panique', None, False), (round(3.2 + SH, 2), M[0]['indice'] + '…', 'neutre', None, True), (round(5.22 + SH, 2), REAC[0], 'defi', None, False), (round(9.22 + SH, 2), M[0]['reponse'], 'joie', None, False)],
       sons=[('whoosh.wav', 2.11, .45), ('whoosh.wav', 2.2, .4), ('ailes.wav', 2.2, .3), ('ailes.wav', round(3.72 + SH, 2), .25), ('pouf.wav', round(4.52 + SH, 2), .5), ('whoosh.wav', round(5.22 + SH, 2), .3), ('merveille.wav', round(9.3 + SH, 2), .4)]),
  dict(m=M[1], deb=0.25, pas=2.0, d=8.6,
       lignes=[(0.25, M[1]['indice'] + '…', 'neutre', None, True), (2.27, REAC[1], 'choc', None, False), (6.27, M[1]['reponse'], 'joie', None, False)],
       sons=[('whoosh.wav', 2.27, .3), ('merveille.wav', 6.4, .4)]),
  dict(m=M[2], deb=0.25, pas=2.0, d=8.6,
       lignes=[(0.25, M[2]['indice'] + '…', 'neutre', None, True), (4.27, REAC[2], 'panique', 'tremble', False), (6.32, M[2]['reponse'], 'joie', None, False)],
       sons=[('hou-hou.wav', 4.29, .4), ('merveille.wav', 6.45, .4)]),
  dict(m=M[3], deb=0.25, pas=2.4, d=None,
       lignes=[(0.25, M[3]['indice'] + '…', 'neutre', None, True), (5.07, REAC[3], 'agace', None, False), (7.47, M[3]['reponse'], 'joie', 'emerveille', False), (8.75, spec.get('final', "Un like si t'as tout trouvé !"), 'joie', None, False)],
       sons=[('hou-hou.wav', 5.1, .4), ('merveille.wav', 7.42, .55), ('whoosh.wav', 10.7, .3)]),
]
# --- Mode « musical » (décision 106) : les lettres jouent des notes alignées sur le rythme de la Rêverie (108 bpm) ---
# Indices tous les 3 temps (étage 1) puis 4 temps ; le début de chaque étage est calé sur un temps de la musique ; les lettres tombent sur les croches
# (option de plan `rythme`) ; le hibou, les lumières et l'anneau du décompte battent avec la musique.
MUS = bool(spec.get('musical'))
if MUS:
    import math
    bt = 60 / 108
    al = lambda t: math.ceil(t / bt - 1e-9) * bt          # prochain temps de la musique (temps global)
    PU = round(70 * TEMPS, 4); TO = round(PU + 0.4, 4)
    pas1, pas = 3 * bt, 4 * bt
    deb1 = round(al(0.4 + AC.get('duree', 2.2) + 0.15), 4); rep1 = deb1 + 3 * pas1 - 0.5; d1 = rep1 + 2.6
    G = [0.0, d1 - X]; deb = [deb1]; rep = [rep1]; D = [d1]
    for k in (1, 2, 3):
        dk = round(al(G[k] + 0.25) - G[k], 4); rk = dk + 3 * pas - 0.5; deb.append(dk); rep.append(rk)
        D.append(rk + 2.6 if k < 3 else TO - (D[0] + D[1] + D[2]) + 3 * X)
        if k < 3: G.append(G[k] + D[k] - X)
    assert D[3] >= rep[3] + 3.3, f"étage 4 trop court : {D[3]:.2f} s (il faut {rep[3] + 3.3:.2f})"
    fin4 = rep[3] + 0.52
    ETAGES = [
      dict(m=M[0], deb=round(deb[0], 4), pas=pas1, d=round(D[0], 4),
           lignes=[(0.4, AC['voix'], 'panique', None, False), (deb[0], M[0]['indice'] + '…', 'neutre', None, True), (deb[0] + pas1 + 0.02, REAC[0], 'defi', None, False), (rep[0] + 0.52, M[0]['reponse'], 'joie', None, False)],
           sons=[('whoosh.wav', 2.11, .45), ('whoosh.wav', 2.2, .4), ('ailes.wav', 2.2, .3), ('ailes.wav', deb[0] + 0.52, .25), ('pouf.wav', deb[0] + 1.32, .5), ('whoosh.wav', deb[0] + pas1 + 0.02, .3), ('merveille.wav', rep[0] + 0.6, .4)]),
      dict(m=M[1], deb=deb[1], pas=pas, d=round(D[1], 4),
           lignes=[(deb[1], M[1]['indice'] + '…', 'neutre', None, True), (deb[1] + pas + 0.02, REAC[1], 'choc', None, False), (rep[1] + 0.52, M[1]['reponse'], 'joie', None, False)],
           sons=[('whoosh.wav', deb[1] + pas + 0.02, .3), ('merveille.wav', rep[1] + 0.65, .4)]),
      dict(m=M[2], deb=deb[2], pas=pas, d=round(D[2], 4),
           lignes=[(deb[2], M[2]['indice'] + '…', 'neutre', None, True), (deb[2] + 2 * pas + 0.02, REAC[2], 'panique', 'tremble', False), (rep[2] + 0.52, M[2]['reponse'], 'joie', None, False)],
           sons=[('hou-hou.wav', deb[2] + 2 * pas + 0.04, .4), ('merveille.wav', rep[2] + 0.65, .4)]),
      dict(m=M[3], deb=deb[3], pas=pas, d=None,
           lignes=[(deb[3], M[3]['indice'] + '…', 'neutre', None, True), (deb[3] + 2 * pas + 0.02, REAC[3], 'agace', None, False), (rep[3] + 0.52, M[3]['reponse'], 'joie', 'emerveille', False), (fin4 + 1.28, spec.get('final', "Un like si t'as tout trouvé !"), 'joie', None, False)],
           sons=[('hou-hou.wav', deb[3] + 2 * pas + 0.04, .4), ('merveille.wav', rep[3] + 0.6, .55), ('whoosh.wav', fin4 + 3.0, .3)]),
    ]
    ETAGES = [dict(e, lignes=[(round(a, 3), b, c, d_, f) for a, b, c, d_, f in e['lignes']], sons=[(f, round(t, 3), v) for f, t, v in e['sons']]) for e in ETAGES]
    CTA_T = round(fin4 + 0.93 + 0.28, 3)
else: CTA_T = 8.4
# --- Mode « rapide » (décision 107) : environ 4 s entre l'indice et la réponse (pas 1,5 s) ; durées d'étage recalculées, boucle sur `battements` temps ---
RAP = spec.get('rapide'); COMPACT = bool(RAP and RAP.get('compact') and not MUS); MEL = spec.get('melange') if COMPACT else None; EMO = spec.get('emojis') if COMPACT else None; SOLO = bool(MEL or EMO); HOOK = bool(COMPACT and RAP.get('accroche'))
if RAP and not MUS:
    pas = RAP.get('pas', 1.5); NB = RAP.get('battements', 57)
    def duree_voix(n, i, defaut):
        f = os.path.join(R, f'videos/voix-ia/{ID}/f{n}/l{i}.wav')
        if not os.path.exists(f): return defaut
        import subprocess
        return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())
    deb = [round(3.2 + SH, 2), 0.25, 0.25, 0.25]; rep = [d_ + 3 * pas - 0.5 for d_ in deb]
    reac = [round(deb[k] + max(pas, duree_voix(k + 1, 2 if k == 0 else 1, 2.2) + 0.08) + 0.02, 2) for k in range(4)]
    queue = [2.85, 2.85, 2.85, 4.5]
    D = [round(rep[k] + queue[k], 2) for k in range(4)]
    PUBR = round(NB * TEMPS, 4)
    D[3] = round(PUBR + 0.4 - (sum(D[:3]) - 3 * X), 2)
    assert RAP.get('compact') or D[3] >= rep[3] + 3.3, f"étage 4 trop court : {D[3]} (il faut {rep[3] + 3.3:.2f}) : augmenter battements"
    rp = [round(r_ + 0.52, 2) for r_ in rep]
    ETAGES = [
      dict(m=M[0], deb=deb[0], pas=pas, d=D[0],
           lignes=[(0.4, AC['voix'], 'panique', None, False), (deb[0], M[0]['indice'] + '…', 'neutre', None, True), (reac[0], REAC[0], 'defi', None, False), (rp[0], M[0]['reponse'], 'joie', None, False)],
           sons=[('whoosh.wav', 2.11, .45), ('whoosh.wav', 2.2, .4), ('ailes.wav', 2.2, .3), ('ailes.wav', round(deb[0] + 0.52, 2), .25), ('pouf.wav', round(deb[0] + 1.32, 2), .5), ('whoosh.wav', reac[0], .3), ('merveille.wav', round(rep[0] + 0.6, 2), .4)]),
      dict(m=M[1], deb=deb[1], pas=pas, d=D[1],
           lignes=[(deb[1], M[1]['indice'] + '…', 'neutre', None, True), (reac[1], REAC[1], 'choc', None, False), (rp[1], M[1]['reponse'], 'joie', None, False)],
           sons=[('whoosh.wav', reac[1], .3), ('merveille.wav', round(rep[1] + 0.65, 2), .4)]),
      dict(m=M[2], deb=deb[2], pas=pas, d=D[2],
           lignes=[(deb[2], M[2]['indice'] + '…', 'neutre', None, True), (reac[2], REAC[2], 'panique', 'tremble', False), (rp[2], M[2]['reponse'], 'joie', None, False)],
           sons=[('hou-hou.wav', round(reac[2] + 0.02, 2), .4), ('merveille.wav', round(rep[2] + 0.65, 2), .4)]),
      dict(m=M[3], deb=deb[3], pas=pas, d=D[3],
           lignes=[(deb[3], M[3]['indice'] + '…', 'neutre', None, True), (reac[3], REAC[3], 'agace', None, False), (rp[3], M[3]['reponse'], 'joie', 'emerveille', False), (round(rp[3] + 1.28, 2), spec.get('final', "Un like si t'as tout trouvé !"), 'joie', None, False)],
           sons=[('hou-hou.wav', round(reac[3] + 0.02, 2), .4), ('merveille.wav', round(rep[3] + 0.6, 2), .55), ('whoosh.wav', round(rp[3] + 3.0, 2), .3)]),
    ]
    CTA_T = round(rp[3] + 1.28 + 0.93 + 0.28, 3)
    if RAP.get('compact'):   # décision 109 : pas d'accroche ni de réactions, la question démarre à 0,25 s ; réponse dite dès la révélation
        HOOK = bool(RAP.get('accroche'))
        fin_ac = round(RAP.get('accrocheFin') or (0.3 + duree_voix(1, 1, 1.8) + 0.25), 2) if HOOK else 0.0   # accroche courte : le temps de la phrase (ou `accrocheFin`, la voix finit pendant la 1re question)
        deb = [round(fin_ac + 0.1, 2) if HOOK else 0.25, 0.25, 0.25, 0.25]
        rep = [round(deb[k] + (pas - 0.5 if SOLO else 3 * pas - 0.5), 3) for k in range(4)]; rp = [round(r_ + 0.2, 2) for r_ in rep]
        queue = [1.8, 1.8, 1.8, 4.2 if EMO else 3.5]
        D = [round(rep[k] + queue[k], 2) for k in range(4)]
        import math
        besoin = sum(D[:3]) - 3 * X + D[3]
        NB = max(NB, math.ceil((besoin - 0.4) / TEMPS)); RAP['battements'] = NB
        D[3] = round(NB * TEMPS + 0.4 - (sum(D[:3]) - 3 * X), 2)
        fin_txt = spec.get('final', "Un like si t'as tout trouvé !")
        ETAGES = [dict(m=M[k], deb=deb[k], pas=pas, d=D[k],
                       lignes=([(0.3, AC['voix'], 'defi', None, False)] if (HOOK and k == 0) else []) + ([] if EMO else [(deb[k], M[k]['indice'] + '…', 'neutre', None, True)]) + [(rp[k], M[k]['reponse'], 'joie', 'emerveille' if k == 3 else None, False)] + ([(round(rp[3] + 1.28, 2), fin_txt, 'joie', None, False)] if k == 3 else []),
                       sons=[('whoosh.wav', 0.25 if not (HOOK and k == 0) else 0.3, .3), ('merveille.wav', round(rep[k] + 0.3, 2), .45)] + ([('whoosh.wav', round(rp[3] + 3.0, 2), .3)] if k == 3 else [])) for k in range(4)]
        CTA_T = round(rp[3] + 2.4, 3)
somme = sum(e['d'] for e in ETAGES[:3]) - 3 * X
PUB = round((RAP.get('battements', 57) if (RAP and not MUS) else 70) * TEMPS, 4); TOT = round(PUB + 0.4, 4)
ETAGES[3]['d'] = round(TOT - somme, 4)
R4 = round(ETAGES[3]['deb'] + ETAGES[3]['pas'] * (1 if SOLO else 3) - 0.5, 4)   # instant de la révélation de l'étage 4 (6,95 s au rythme d'origine)
G, t = [], 0.0
for e in ETAGES: G.append(round(t, 4)); t += e['d'] - X
for k, e in enumerate(ETAGES):
    d = copy.deepcopy(BASE); n = k + 1; mot = e['m']['mot'].upper()
    d['id'] = f'{ID}-{n}'; d['titre'] = f"{spec.get('titre', ID)}, étage {n} ({mot.lower()})"; d['numero'] = 80 + n
    d['musique'] = 'aucune'; d.pop('voixOff', None)
    if 'publication' in spec: d['publication'] = spec['publication']
    pl = d['plans'][0]
    pl['mots'][0]['texte'] = mot; pl['mots'][0]['indice'] = {'texte': e['m']['indice']}
    o = [] if SOLO else ordre(len(mot)); nh = len(o); rep = round(e['deb'] + e['pas'] * (nh + 1) - 0.5, 4)
    pl['muet'].update({'debuts': [e['deb']], 'reponses': [rep], 'fin': round(e['d'] - rep, 4), 'etapes': {'pas': e['pas'], 'ordre': o}})
    if MUS: pl['rythme'] = {'q': round(bt / 4, 5), 't0': G[k]}
    pl['regle'] = f'{ET} {n}/4'; pl['decor'] = 'reve'; pl['animation'] = 'aucune'; pl.pop('fondAnime', None)
    if FOND == 'chemin':
        pl['fond3d'] = 'chemin'; pl['fond3dRes'] = [720, 1280]; pl['fond3dOpts'] = dict({'t0': G[k], 'L': PUB}, **spec.get('fond3dOpts', {}))
    if FOND in ('chateau2d', 'noel2d'):   # château dessiné en SVG (voir dessins-animes.py) : la caméra s'approche à chaque mot, la porte s'ouvre à la fin
        pl['fondAnime'] = 'chateau-noel' if FOND == 'noel2d' else 'chateau'
        pl['fondAnimeOpts'] = {'t0': G[k], 'L': PUB, 'cles': [[0, 0.55], [G[1], 0.72], [G[2], 0.9], [G[3], 1.15], [G[3] + R4 + 0.45, 1.4], [G[3] + R4 + 1.55, 1.55], [G[3] + R4 + 3.55, 8.0]],
                               'ouvre': [round(G[3] + R4 + 2.35, 3), round(G[3] + R4 + 3.35, 3)], 'flash': [round(G[3] + R4 + 3.25, 3), round(G[3] + R4 + 3.7, 3), round(G[3] + R4 + 4.25, 3)]}
        if COMPACT: pl['fondAnimeOpts'].update({'cles': [[0, 0.55], [G[1], 0.72], [G[2], 0.9], [G[3], 1.15], [G[3] + R4 + 0.3, 1.4], [G[3] + R4 + 1.0, 1.55], [G[3] + R4 + 2.6, 8.0]],
                               'ouvre': [round(G[3] + R4 + 1.6, 3), round(G[3] + R4 + 2.4, 3)], 'flash': [round(G[3] + R4 + 2.3, 3), round(G[3] + R4 + 2.7, 3), round(G[3] + R4 + 3.2, 3)]})
        if MUS: pl['fondAnimeOpts']['battue'] = True
    P = pl['presentateur']; P.pop('corniche', None); P['danse'] = False
    if MUS: P['battue'] = True
    if spec.get('costume'): P['costume'] = spec['costume']
    if spec.get('costumes'): P['revele'] = spec['costumes'][k]   # le hibou prince se déguise en la princesse à la révélation
    if spec.get('croisiere', FOND == 'chemin'): P['croisiere'] = True
    P['lignes'] = [dict({'t': t0, 'texte': tx, 'emotion': em}, **({'folie': fo} if fo else {}), **({'lecture': True} if lu else {})) for t0, tx, em, fo, lu in e['lignes']]
    if EMO: pl['indiceEmoji'] = {'taille': spec.get('tailleEmoji', 150)}
    if MEL:
        pl['premiereLettre'] = False; pl['melange'] = {'lettres': MEL[k].upper()}
        assert sorted(MEL[k].upper()) == sorted(mot) and MEL[k].upper() != mot, f"mélange invalide pour {mot}"
    if n > 1: pl.pop('amorceBoucle', None)
    if n == 1 and COMPACT and HOOK: P['lignes'][0]['jusqua'] = round(fin_ac + 0.1, 2)   # la bulle de l'accroche disparaît avec elle (la voix continue)
    if n == 1 and (not COMPACT or HOOK):
        P['accroche'] = {'texte': AC['texte'], 'sous': AC.get('sous', ''), 'fin': (fin_ac if COMPACT else 2.45)}
        for c in ('taille', 'tailleSous', 'glow', 'ombre', 'voile', 'opaciteVoile'):
            if c in AC: P['accroche'][c] = AC[c]
        if COMPACT: P.pop('vol', None)   # pas de vol du hibou dans les modes compacts (il restait caché pendant l'accroche)
        if not COMPACT: P['vol'] = {'depart': 2.2, 'arrivee': 3.0, 'pose': round(4.52 + SH, 2), 'x': 855, 'y': -871, 'direct': True}
    else: P.pop('accroche', None); P.pop('vol', None)   # étages 2 à 4 (et étage 1 en mode compact) : pas d'accroche ni de vol
    if n == 4 and spec.get('verdict') and COMPACT: P['verdict'] = {'t': round(rp[3] + 1.28, 2), 'lignes': spec['verdict']}
    if n == 4 and spec.get('cta'): P['cta'] = {'t': CTA_T, 'texte': spec['cta'], 'haut': True}
    else: P.pop('cta', None)
    pl['sons'] = [{'f': f, 't': t0, 'v': v} for f, t0, v in e['sons']]
    open(os.path.join(R, f'videos/episodes/{ID}-{n}.json'), 'w').write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
os.makedirs(os.path.join(R, f'videos/studio/{ID}'), exist_ok=True)
json.dump({'etages': [{'id': f'{ID}-{k+1}', 'debut': G[k], 'duree': e['d']} for k, e in enumerate(ETAGES)], 'fondu': X, 'total': TOT, 'publie': PUB, 'tempo': 108},
          open(os.path.join(R, f'videos/studio/{ID}/plan.json'), 'w'), indent=2)
print(ID, 'mots', [e['m']['mot'] for e in ETAGES], 'début des étages', G, 'total', TOT, 'publié', PUB)
