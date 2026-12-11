# materials-skin, iter 2 (rendu --iter 85)
## Vu
- Cause du "oeil blanc" d'iter 1 : (a) ramp d'iris avec positions >1 puis divisées (éléments clampés/réordonnés), (b) coordonnées Object fausses dans la scène complète (d > 12 mm partout) alors qu'elles marchent en rendu isolé. Corrigé : rampe normalisée + coordonnées Generated (indépendantes de l'échelle/parent). Rendu isolé sphère validé, puis face.png : iris noisette ~22 px de large, pupille noire, limbe sombre, sclère crème, 1 reflet peint (cornée mate : les grosses softbox saturaient tout en blanc avec coat/spec).
- Lèvres : #B4574A via `lipmask` (si présent) OU ellipse Generated au repos ; visibles en face.png et full.png (rouge net vs peau). Pas encore de lèvre 3D distincte (shapes_head).
- Paupières : matériau skin_lid avec liseré foncé sur l'arête (Generated). Cheveux : spéculaire adouci (reflet doux, sheen 0).
- full.png : yeux = points sombres lisibles.
## Reste faux
- Peau encore pâle/rosée en face.png : surexposition de l'éclairage studio (Key trop fort), j'ai déjà assombri la base de ~10 %.
- Contour lèvres = ellipse, pas la forme exacte des lèvres ; alignement smile 1 non mesuré (Generated = repos, la bouche bouge).
- Iris un peu saturé orange ; reflet peint tourne avec le regard.
## Demandes
- stage : baisser l'exposition/key sur le visage (peau pâle).
