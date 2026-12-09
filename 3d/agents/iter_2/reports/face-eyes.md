# face-eyes iter 2 (rendu --iter 88, frames 12 et 22)
## Changé
- Regard : centré 0-45 % et 78-100 % (>=70 %, mesuré ~67 % centré strict + transitions), un seul décalage yaw 3.5°/pitch 1.5° (f~27-33), retour doux. Œil = rotation seule, centre fixe (0 mm de déplacement).
- Paupières Lid_* : cap à 62° (repos 5° => couvre ~18 % du haut du globe), teinte peau. Liseré foncé = anneau fin `LidRim_L/R` (label hair, rotation recopiée à chaque frame), pas de Lash_*.
- Blink f19-f25 (L), R décalé d'une demi-frame ; fermeture complète.
- Sourcils : animation seule, dz <= 3 mm, rot y <= 4°, synchronisée avec le décalage de regard.
## Vu (face.png f12, f22)
- f12 : paupières lisibles (croissant sombre au bord supérieur, pas de bosse claire). f22 : yeux entièrement fermés (iris masqué 100 %), dômes peau.
## Reste faux
- Pas d'iris/pupille (materials_skin) : sclère blanche seule, le regard centré n'est pas lisible.
- Le liseré à f12 (1er rendu, bande 4.5°) était un peu épais ; réduit à 2.2° après, non re-rendu (file d'attente CPU saturée).
- Lid fermée = dôme légèrement bombé.
## Demandes
- materials_skin : iris sur Eye_* ; confirmer que le label `hair` du liseré est rendu brun foncé.
