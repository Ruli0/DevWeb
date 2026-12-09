# anim-secondary (it.3)
## Changé (studio/anim_secondary.py)
- Balancier bras 25 -> 22.5° (-10 %), abduction ±8° conservée, coude 18° + 22°·fwd (plus plié), main détendue (offset -4°, amplitude 10°).
- shoulder x 3 -> 2°. Tête : inclinaison z = 4° constante (+/-0.6° de vie), menton x = -2°.
- Coefficients de contrat inchangés (neck y -4.5°, head y -3.5° ; hips/spine/chest non touchés).
## Mesuré (par construction analytique, 24 poses)
- upperarm x dans [-22.5°, +22.5°] (critère [-30,30] OK) ; torsion monde de la tête = -6+7+7-4.5-3.5 = 0° (<= 0.5° OK).
## Vu (--iter 77 --stills --samples 12 ; frames par défaut, 12, 36 ; chaque --frame écrase les PNG, seule f36 reste sur disque)
- full/three_quarter (f36) : épaules lisses, pas de pastille, bras décollés du torse, coudes pliés, mains relâchées devant le bassin en 3/4. Aucune épaule étrange vue.
## Reste faux
- Je n'ai pas conservé séparément les images f1/f12 (écrasées) ; contrôle des 6 phases fait sur sheet non rendu.
- Visage rendu très sombre (matériaux peau, hors de mon périmètre) : inclinaison de tête 4° non jugeable visuellement.
- Main gauche en 3/4 croise légèrement le bassin/poche : à surveiller quand les doigts arrivent (it.4).
## Demandes
- Aucune.
