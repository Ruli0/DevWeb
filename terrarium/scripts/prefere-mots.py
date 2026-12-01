#!/usr/bin/env python3
"""
« Tu préfères » (décision 112) : une vidéo de ~25 s, deux cartes illustrées (A et B) empilées, le hibou (bonnet de Noël) saute de l'une à l'autre.
  python3 scripts/prefere-mots.py videos/voyages/prefere-<nom>.json  →  videos/episodes/<id>.json (+ videos/studio/<id>/plan.json, 1 étage)
Spécification : id, titre, titreCarte (« TU PRÉFÈRES ? »), cartes : 2 × { lettre, scene ("sobre" | "feerique"), legende (HTML : <em>…</em>, <br>) },
  fin (« A ou B ? »), voix : 4 phrases (accroche, option A, option B, appel au commentaire), publication, battements (boucle, calculé si absent).
Voix : videos/voix-ia/<id>/f1/l1..l4.wav (même ordre que `voix`). Rendu : bash scripts/silhouette-rendre.sh <id> (même chaîne : voix, rendu, musique + boucle).
"""
import json, copy, os, sys, subprocess, math
R = os.path.join(os.path.dirname(__file__), '..')
spec = json.load(open(sys.argv[1])); ID = spec['id']
BASE = json.load(open(os.path.join(R, 'videos/episodes/jeu-mots-mirage-hibou.json')))
TEMPS = 60 / 108
def duree_voix(i, defaut):
    f = os.path.join(R, f'videos/voix-ia/{ID}/f1/l{i}.wav')
    if not os.path.exists(f): return defaut
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())
h = [duree_voix(i + 1, d) for i, d in enumerate((4.5, 5.0, 7.0, 3.5))]
t1 = 0.3; tA = round(t1 + h[0] + 0.35, 2); tB = round(tA + h[1] + 0.4, 2); tC = round(tB + h[2] + 0.4, 2)
fin = tC + h[3] + 0.9
NB = spec.get('battements') or math.ceil((fin - 0.4) / TEMPS); PUB = round(NB * TEMPS, 4); TOT = round(PUB + 0.4, 4)
d = copy.deepcopy(BASE); d['id'] = ID; d['titre'] = spec.get('titre', ID); d['numero'] = 95
d['musique'] = 'aucune'; d.pop('voixOff', None)
if 'publication' in spec: d['publication'] = spec['publication']
pl = d['plans'][0]
pl['mots'][0]['texte'] = 'NOEL'; pl['mots'][0]['indice'] = {'texte': spec.get('titreCarte', 'TU PRÉFÈRES ?')}
pl['premiereLettre'] = False; pl['regle'] = ''; pl['decor'] = 'reve'; pl['animation'] = 'aucune'
pl['muet'] = {'intro': 0.3, 'cadence': 3, 'debuts': [0.25], 'reponses': [round(TOT - 0.3, 3)], 'fin': 0.3, 'tempo': 108, 'titreFixe': True}
pl['fondAnime'] = 'chateau-noel'; pl['fondAnimeOpts'] = {'t0': 0.0, 'L': PUB, 'cles': [[0, 0.55], [TOT, 0.8]]}
pl['prefere'] = {'titre': spec.get('titreCarte', 'TU PRÉFÈRES ?'), 'fin': spec.get('fin', 'A ou B ?'), 'tFin': tC, 'fin_t': TOT,
                 'cartes': [{'lettre': c['lettre'], 'scene': c['scene'], 'legende': c['legende'], 't': round(t1 + (0.35 if k == 0 else 0.7) * h[0], 2), 'focus': [tA, round(tA + h[1], 2)] if k == 0 else [tB, round(tB + h[2], 2)]} for k, c in enumerate(spec['cartes'])]}
pl['prefere']['fin'] = spec.get('fin', 'A ou B ?'); pl['prefere']['fin'] = pl['prefere']['fin']
P = pl['presentateur']; P.pop('corniche', None); P.pop('accroche', None); P.pop('vol', None); P.pop('cta', None); P['danse'] = False
P['costume'] = 'noel'; P['sansBulles'] = True
# le hibou : sur la carte A au début, il saute sur la carte B quand elle parle (pied du hibou : (230, 1470) ; cartes : A 410–880, B 930–1400)
P['deplace'] = [{'t': 0, 'x': 190, 'y': -610, 's': 0.85}, {'t': round(tB - 0.1, 2), 'x': 190, 'y': -90, 's': 0.85, 'd': 0.55}]
P['lignes'] = [{'t': t1, 'texte': spec['voix'][0], 'emotion': 'defi'}, {'t': tA, 'texte': spec['voix'][1], 'emotion': 'joie'},
               {'t': tB, 'texte': spec['voix'][2], 'emotion': 'neutre'}, {'t': tC, 'texte': spec['voix'][3], 'emotion': 'joie'}]
pl['sons'] = [{'f': f, 't': t, 'v': v} for f, t, v in [('whoosh.wav', t1, .35), ('pouf.wav', round(t1 + 0.35 * h[0], 2), .3), ('pouf.wav', round(t1 + 0.7 * h[0], 2), .3), ('whoosh.wav', round(tB - 0.1, 2), .3), ('pouf.wav', tC, .3)]]
open(os.path.join(R, f'videos/episodes/{ID}.json'), 'w').write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
os.makedirs(os.path.join(R, f'videos/studio/{ID}'), exist_ok=True)
json.dump({'etages': [{'id': ID, 'debut': 0.0, 'duree': TOT}], 'fondu': 0.3, 'total': TOT, 'publie': PUB, 'tempo': 108},
          open(os.path.join(R, f'videos/studio/{ID}/plan.json'), 'w'), indent=2)
print(ID, 'voix', [round(x, 2) for x in h], 'A', tA, 'B', tB, 'appel', tC, 'total', TOT, 'publié', PUB)
