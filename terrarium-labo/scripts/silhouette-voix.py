#!/usr/bin/env python3
"""
Prépare les voix d'une vidéo « silhouette » : videos/voix-ia/<id>/f1/l1..l4.wav = accroche, indice, réponse, « Un like si t'as tout trouvé ! ».
  python3 scripts/silhouette-voix.py <id> <accroche.wav> MOT
L'indice et la réponse viennent de la bibliothèque videos/voyages/voix-mots.json ; la phrase « Un like… » est celle de `final`.
"""
import json, os, shutil, sys
R = os.path.join(os.path.dirname(__file__), '..')
ident, hook, mot = sys.argv[1], sys.argv[2], sys.argv[3].upper()
lib = json.load(open(os.path.join(R, 'videos/voyages/voix-mots.json'))); w = lib['mots'][mot]
F = os.path.join(R, 'videos/voix-ia', ident, 'f1'); os.makedirs(F, exist_ok=True)
cp = lambda src, dst: shutil.copy(src if os.path.isabs(src) else os.path.join(R, src), dst)
cp(hook, f'{F}/l1.wav'); cp(w['clue'], f'{F}/l2.wav'); cp(w['reponse'], f'{F}/l3.wav'); cp(lib['final'], f'{F}/l4.wav')
print(ident, mot, w['indice'], '|', w['texte'])
