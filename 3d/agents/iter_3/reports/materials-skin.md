# materials-skin, iteration 3 (rendu --iter 73)

## Changé
- `materials_skin.py` réécrit : tout en Emission, ombrage via `toon.cel` (rim=0 ; kwargs filtrés selon la signature réelle de toon.cel ; fallback `[TOON-FALLBACK] materials_skin`).
  Tête, oreilles, paupières, cou, cheveux et dents utilisent `FACE_LIGHT_DIR` avec thr 0.10 ; mains et chevilles utilisent LIGHT_DIR.
- Peau #F2C4A8, ombre rose-violet (tint (0.82,0.55,0.68), 72 %, mul 0.88), rougeur joues/nez/oreilles en aplat, lèvres #D2766E (lipmask OU ellipse), aucun spéculaire.
- Cheveux : base #6B4228 + mèche sombre #4A2A1A en bandes dures (bruit étiré, aléa par objet) + ombre cel violette. Sourcils = matériau propre. `LidRim_*` = trait de cils plat #2A1A2E.
- Yeux plats, par objet, rayons en FRACTIONS du globe (valables pour 0.018 comme pour 0.028) : sclère + ombre de paupière, iris 0.017/0.028 en 2 tons (haut sombre / bas clair) + anneau limbique, pupille 0.0075/0.028, 2 catchlights (grand en haut à gauche, petit en bas à droite).
- Dents blanc ombré violet ; langue aplat #D9707A ; `mouth_in` aplat #4A1820 ; `Mouth_Slit` (ancien label tongue) lu comme mouth_in.
  Aucun plantage si `Mouth_Slit` est absent (par nom, pas de dépendance).

## Vu / mesuré (face.png 360x360, iter_73)
- Visage propre, cel net, contour OK, yeux lisibles. 2 catchlights blancs par oeil (composantes de 3 px et 23 px), sclère visible de chaque côté de l'iris (~17 px sur ~38 px).
- Lum moyenne moitié gauche/droite du visage = 1.00 (critère >= 0.85 OK). Pas de reflet spéculaire.
- Piège trouvé : `Hair_Cap` (shapes_head) affleure à travers les lèvres et le menton (taches marron vues en debug magenta). Contournement dans MON fichier : Hair_Cap transparent sur le devant du bas du visage (obj z<1.635, y<-0.05, |x|<0.075). À retirer quand shapes-head corrige.

## Reste faux
- Fente de bouche : ligne sombre de 25 px seulement (critère >= 30) : c'est `Mouth_Slit` d'it.2 (géométrie), la vraie bouche dépend de shapes-head.
- Les mèches de la frange en cap ressemblent encore à des taches, pas à de vraies mèches (bruit procédural sur coordonnées objet).
- Cou crème/blanc en three_quarter : vient du col (materials_outfit) ou du matériau du cou ; non vérifié de près.
- Cils/paupières et demi-clos dépendent de face_eyes (le trait de cils est beau mais le regard est un peu en colère).

## Demandes
- shapes-head : descendre Hair_Cap sous la peau aussi au niveau lèvres/menton, ou le tronquer sous la ligne des yeux ; ensuite je supprime le contournement.
- materials-stage : conserver `from . import toon` ; je passe `rim=0` et lis `FACE_LIGHT_DIR`, `cel(...)` avec kwargs filtrés.
