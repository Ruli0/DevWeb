#!/usr/bin/env python3
"""
Assemble les voix d'un « voyage de mots » à partir de la bibliothèque de mots déjà voyés (videos/voyages/voix-mots.json) :
  python3 scripts/voyage-voix.py <id> <accroche.wav> MOT1 MOT2 MOT3 MOT4 [--fond=noel2d] [--musical] [--compact [--avec-accroche]] [--accroche="TEXTE|sous|phrase dite|durée"]
Écrit videos/voix-ia/<id>/f1..f4 (l1.wav…) et videos/voyages/<id>.json (spécification pour voyage-mots.py).
Les fichiers de voix (videos/voix-ia/) ne sont pas dans le dépôt : si un fichier manque, régénérer la voix (voir BIBLIOTHEQUE.md).
"""
import json, os, shutil, sys
R = os.path.join(os.path.dirname(__file__), '..')
a = [x for x in sys.argv[1:] if not x.startswith('--')]; o = dict(x[2:].partition('=')[::2] for x in sys.argv[1:] if x.startswith('--'))
ident, hook, mots = a[0], a[1], [m.upper() for m in a[2:6]]
lib = json.load(open(os.path.join(R, 'videos/voyages/voix-mots.json')))
base = json.load(open(os.path.join(R, 'videos/voyages/vrai-fan.json')))
F = os.path.join(R, 'videos/voix-ia', ident)
for n in range(1, 5): os.makedirs(f'{F}/f{n}', exist_ok=True)
cp = lambda src, dst: shutil.copy(os.path.join(R, src) if not os.path.isabs(src) else src, dst)
W = [lib['mots'][m] for m in mots]
if 'compact' in o or '--compact' in sys.argv:   # mode compact (décision 109) : indice, réponse (et « Un like… » à la fin), sans accroche ni réactions
    AV = 'avec-accroche' in o or '--avec-accroche' in sys.argv   # l'accroche parlée (étage 1) devient l1 ; l'indice et la réponse se décalent
    for i in range(4):
        d = 1 if (AV and i == 0) else 0
        if d: cp(hook, f'{F}/f1/l1.wav')
        if 'sans-indice' in o or '--sans-indice' in sys.argv: cp(W[i]['reponse'], f'{F}/f{i+1}/l{1+d}.wav')   # emojis : pas de voix d'indice
        else: cp(W[i]['clue'], f'{F}/f{i+1}/l{1+d}.wav'); cp(W[i]['reponse'], f'{F}/f{i+1}/l{2+d}.wav')
    cp(lib['final'], f'{F}/f4/l{2 if ("sans-indice" in o or "--sans-indice" in sys.argv) else 3}.wav')
else:
    cp(hook, f'{F}/f1/l1.wav'); cp(W[0]['clue'], f'{F}/f1/l2.wav'); cp(lib['reactions'][0], f'{F}/f1/l3.wav'); cp(W[0]['reponse'], f'{F}/f1/l4.wav')
    for i in (1, 2, 3):
        cp(W[i]['clue'], f'{F}/f{i+1}/l1.wav'); cp(lib['reactions'][i], f'{F}/f{i+1}/l2.wav'); cp(W[i]['reponse'], f'{F}/f{i+1}/l3.wav')
    cp(lib['final'], f'{F}/f4/l4.wav')
sp = dict(base); sp['id'] = ident; sp['titre'] = f'4 princesses ({ident})'; sp['fond'] = o.get('fond', 'noel2d')
if 'musical' in o or '--musical' in sys.argv: sp['musical'] = True
sp['mots'] = [{'mot': m, 'indice': w['indice'], 'reponse': w['texte']} for m, w in zip(mots, W)]
if 'accroche' in o:
    t, sous, voix, duree = o['accroche'].split('|'); sp['accroche'] = {'texte': t, 'sous': sous, 'voix': voix, 'taille': 150, 'tailleSous': 46, 'duree': float(duree)}
json.dump(sp, open(os.path.join(R, f'videos/voyages/{ident}.json'), 'w'), ensure_ascii=False, indent=2)
print(ident, mots)
