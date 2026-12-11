# Prompt maître — vidéo-vers-vidéo « La tasse » (à coller dans l'appli)

## ENTRÉE
Vidéo guide en boîtes colorées : `tasse_boxes_v2.mp4` (720x1280, vertical 9:16, 24 img/s, 456 images = 19,000 s, plan par plan P1..P9b).
Pour chaque plan : clip `P#.mp4` + (si ton appli le permet) masque `tasse_boxes_mask.mp4` et profondeur `tasse_boxes_depth.mp4`. Légende des couleurs : `legende_boites.png`.

## CONSIGNE
Transforme cette vidéo de boîtes en un court métrage d'animation 3D de dessin animé, style film d'animation soigné (type studio), couleurs vives, lumière chaude de jungle colombienne.
**Respecte EXACTEMENT le guide : même cadrage vertical 9:16, mêmes positions, mêmes silhouettes, même durée, même timing, mêmes mouvements. Ne rajoute aucun mouvement, n'en retire aucun, ne change aucune coupe.** Chaque boîte = une pièce d'un personnage ou d'un objet ; la couleur identifie l'élément. Ajoute les détails (visage, cheveux, vêtements, plis, textures) À L'INTÉRIEUR de la silhouette de chaque boîte, sans la dépasser.

## SCÈNE
Une terrasse en bois dans la jungle colombienne (palmiers, bananiers, montagnes vertes et rivière au loin, ciel clair). Un couple à une table : ELLE (Mila, à gauche) et LUI (Phil, à droite). Comédie muette, enchaînement de gaffes autour d'une tasse blanche. Un serpent vert, sur un poteau derrière LUI, guette. Ton comique, jamais violent.

## PERSONNAGES (images de référence : `ref/mila.png`, `ref/phil.png`)
- **ELLE = Mila** : jeune femme, visage rose clair, cheveux brun-violet en chignon/tresses, veste orange sur pull rouge, écharpe jaune anis, jean bleu nuit, bottes noires. Garde ses traits identiques sur TOUS les plans.
- **LUI = Phil** : créature bleue à la peau lisse, gros visage, chemise jaune pâle, short bordeaux, palmes orange. Même apparence sur tous les plans.
- La petite boîte rose vif (Mila) ou vert d'eau (Phil) sur la tête est un **repère de nez** : elle indique où la tête regarde. Remplace-la par un vrai nez / visage orienté pareil, et ne la laisse pas visible.
- Mains à 5 doigts propres, sans déformation.

## OBJETS
Tasse = céramique blanche avec une anse (creuse, on voit dedans). Poudre = poudre de café brune. Pot = pot vert à couvercle vert foncé. Éponge = jaune. Torchon = cyan. Tabouret = violet. Serpent = serpent vert vif, souple, UN corps continu (les 8 boîtes + la tête forment un seul serpent), sans sang, sans crocs gore.
Couleur du guide → matière réelle : voir `legende_boites.json` et les fichiers `prompt_boites_P1..P9b.txt` (un par plan).

## DÉROULÉ (images @ 24 img/s)
1. P1 (0–47) : LUI lève le pot, couvercle coincé, fier. Le serpent se dresse sur le poteau. ELLE essuie la table.
2. P2 (48–107) : ELLE décale la tasse pour nettoyer dessous (glissade vers C, image 72).
3. P3–P4 (108–155) : LUI, tête tournée, verse à côté de la tasse (versement ≈ 166) : poudre sur la table.
4. P5 (156–203) : le couvercle saute ; LUI regarde ELLE, la poudre part à côté.
5. P6 (204–263) : ELLE éponge et éclabousse (≈ 252).
6. P7 (264–295) : LUI éternue.
7. P8 (296–343) : le pot lui échappe (atterrit ≈ 334) et la poudre vole sur ELLE, aveuglée, mains sur les yeux.
8. P9a (344–407) : LUI se baisse (354) pour le torchon ; le serpent se détend (360), bondit (366) au-dessus de sa tête, rate, tombe dans la tasse (372).
9. P9b (408–455) : ELLE ouvre les yeux, les deux rient, la tasse est repoussée.

## CONTRAINTES TECHNIQUES (important pour le résultat)
- Force de transformation basse (denoise 0,3–0,45) ; garde le guide en contrôle fort (profondeur/silhouette). Image de référence des personnages activée. Image clé toutes les 12 images.
- Traite plan par plan (clips fournis) avec le même seed et la même référence, puis recolle dans l'ordre ; ne change JAMAIS la durée d'un plan (chaque plan en images exactes : 48,60,30,18,48,60,32,48,64,48).
- Pas de ré-échantillonnage ni d'interpolation : 24 img/s en entrée = 24 img/s en sortie. Si ton modèle travaille à 12 img/s, utilise les clips `_12fps` puis double chaque image (pas d'interpolation floue).
- Sortie 720x1280 minimum, 9:16. Pas de texte, pas de logo, pas de sous-titres.
- Son : je fournis `tasse_sound.wav` (19,000 s) ; ne pas régénérer le son, juste le caler.

## NÉGATIF
texte, sous-titres, logo, sang, morsure visible, gore, déformation des mains, visages différents d'un plan à l'autre, silhouettes modifiées, caméra qui bouge en plus, flicker, changement de décor, personnages en trop, format horizontal.
