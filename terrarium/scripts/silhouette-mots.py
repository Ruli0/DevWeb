#!/usr/bin/env python3
"""
« Silhouette qui se dévoile » (décision 108) : vidéo courte (~11 s) d'UNE princesse. Le hibou, déguisé en elle, est une silhouette noire au centre ;
accroche « QUI EST-ELLE ? », indice, décompte, puis révélation (il passe en couleur, le mot s'écrit) et « Un like si t'as tout trouvé ! » avec un cœur.
  python3 scripts/silhouette-mots.py videos/voyages/silhouette-<mot>.json   →  videos/episodes/<id>.json (+ videos/studio/<id>/plan.json, 1 étage)
Spécification : id, mot (A-Z), indice, reponse, costume (elsa | belle | raiponce | cendrillon), accroche {texte, voix, duree, taille}, final, publication,
  pas (1,5 s), battements (19 temps de 0,5556 s = boucle).
Voix : dossier videos/voix-ia/<id>/f1/ : l1 = accroche, l2 = indice, l3 = réponse, l4 = « Un like… » (préparées par scripts/silhouette-voix.py).
Rendu : bash scripts/voyage-rendre.sh <id> <id> ne convient pas (4 étages) : utiliser bash scripts/silhouette-rendre.sh <id>.
"""
import json, copy, os, sys, subprocess
R = os.path.join(os.path.dirname(__file__), '..')
spec = json.load(open(sys.argv[1])); ID = spec['id']
BASE = json.load(open(os.path.join(R, 'videos/episodes/jeu-mots-mirage-hibou.json')))
TEMPS = 60 / 108; pas = spec.get('pas', 1.5); NB = spec.get('battements', 19)
AC = spec['accroche']; mot = spec['mot'].upper()
def duree_voix(i, defaut):
    f = os.path.join(R, f'videos/voix-ia/{ID}/f1/l{i}.wav')
    if not os.path.exists(f): return defaut
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())
fin_ac = round(max(1.9, 0.3 + duree_voix(1, 1.5) + 0.2), 2)       # l'accroche reste à l'écran le temps de la phrase
deb = round(fin_ac + 0.1, 2)                                        # l'indice démarre juste après
rep = round(deb + 3 * pas - 0.5, 3)
t_rep = round(rep + 0.52, 2); t_like = round(t_rep + duree_voix(3, 1.0) + 0.3, 2)
PUB = round(NB * TEMPS, 4); TOT = round(PUB + 0.4, 4)
assert TOT >= t_like + duree_voix(4, 1.7) + 0.6, f"vidéo trop courte : {TOT} s ; il faut au moins {t_like + duree_voix(4, 1.7) + 0.6:.2f} s (augmenter battements)"
d = copy.deepcopy(BASE); d['id'] = ID; d['titre'] = spec.get('titre', ID); d['numero'] = 90
d['musique'] = 'aucune'; d.pop('voixOff', None)
if 'publication' in spec: d['publication'] = spec['publication']
pl = d['plans'][0]
pl['mots'][0]['texte'] = mot; pl['mots'][0]['indice'] = {'texte': spec['indice']}
o = [len(mot) - 1, round(len(mot) / 2)]
pl['muet'].update({'debuts': [deb], 'reponses': [rep], 'fin': round(TOT - rep, 4), 'etapes': {'pas': pas, 'ordre': o}})
pl['regle'] = spec.get('etiquette', 'QUI EST-ELLE ?'); pl['decor'] = 'reve'; pl['animation'] = 'aucune'
pl['fondAnime'] = 'chateau-noel'
pl['fondAnimeOpts'] = {'t0': 0.0, 'L': PUB, 'cles': [[0, 0.55], [TOT, 0.8]]}
P = pl['presentateur']; P.pop('corniche', None); P['danse'] = False; P['costume'] = 'prince'; P['revele'] = spec['costume']
P['silhouette'] = {'echelle': spec.get('echelle', 1.2)}
P['lignes'] = [{'t': 0.3, 'texte': AC['voix'], 'emotion': 'defi'}, {'t': deb, 'texte': spec['indice'] + '…', 'emotion': 'neutre', 'lecture': True},
               {'t': t_rep, 'texte': spec['reponse'], 'emotion': 'joie'}, {'t': t_like, 'texte': spec.get('final', "Un like si t'as tout trouvé !"), 'emotion': 'joie'}]
P['accroche'] = {'texte': AC['texte'], 'sous': AC.get('sous', ''), 'fin': fin_ac, 'taille': AC.get('taille', 150), 'tailleSous': AC.get('tailleSous', 46), 'opaciteVoile': AC.get('opaciteVoile', 0.85)}
for c in ('glow', 'ombre', 'voile'):
    if c in AC: P['accroche'][c] = AC[c]
P.pop('vol', None); P.pop('cta', None); P['coeur'] = {'t': t_like}
pl['sons'] = [{'f': f, 't': t, 'v': v} for f, t, v in [('whoosh.wav', 0.3, .4), ('pouf.wav', fin_ac, .35), ('whoosh.wav', round(rep + 0.4, 2), .3), ('merveille.wav', t_rep, .5), ('trouve.wav', t_like, .35)]]
open(os.path.join(R, f'videos/episodes/{ID}.json'), 'w').write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
os.makedirs(os.path.join(R, f'videos/studio/{ID}'), exist_ok=True)
json.dump({'etages': [{'id': ID, 'debut': 0.0, 'duree': TOT}], 'fondu': 0.3, 'total': TOT, 'publie': PUB, 'tempo': 108},
          open(os.path.join(R, f'videos/studio/{ID}/plan.json'), 'w'), indent=2)
print(ID, mot, 'accroche jusqu\'à', fin_ac, 's, indice', deb, 'révélation', rep, 'like', t_like, 'total', TOT, 'publié', PUB)
