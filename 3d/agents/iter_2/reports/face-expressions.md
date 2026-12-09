# face-expressions iter 2 (rendu --iter 87)
## Changé
- `smile` : falloff gaussien sigma 0.0135 m autour de mouth_corner_L/R, poids du centre (|x|/demi-largeur)^2 borné (centre ~0), coin +0.010 z / +0.006 x (extérieur), pommette légère (sigma 0.02, +2.5 mm). Le crâne (y > -0.05) n'est jamais déplacé. Tenu à 0.55-0.65 (au lieu de 0.45-0.55). `jaw_open` inchangé (smoothstep z 1.60 -> 1.53, y < -0.02, animé <= 0.2). `frown` gardé. Shape keys : jaw_open, smile, frown.
## Vu (rendus gros plan de mon script, smile 0 / 1 / jaw 0.25, 400x400 ; stills --frame 1 et 14)
- Smile 1 : coins de bouche nettement relevés, joues légèrement remontées, lèvres restent distinctes et la lèvre inférieure ne passe pas au-dessus de la supérieure ; centre de bouche inchangé. Lisible mais subtil.
- Smile 0 : bouche neutre rosée.
## Reste faux
- Sur face.png officiel (360x360) la bouche est COUPÉE par le cadre (menton hors champ) : je n'ai pas pu mesurer "coins >= 3 px au-dessus du centre" sur la caméra du pipeline (cadrage = stage). Mesure numérique fiable impossible (ma fenêtre z plafonnait à 1.60) : preuve = images gros plan.
- jaw_open à 0.25 : bouche presque pas ouverte visuellement (pas de fente/intérieur de bouche/dents modélisés, lip_upper/lip_lower vertex groups absents de Head : non utilisés).
## Demandes
- stage : recadrer face pour inclure la bouche. shapes_head : publier groupes lip_upper/lip_lower + fente pour une vraie ouverture.
