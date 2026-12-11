# DIRECTION – Itération 1 (socle -> silhouette et visage lisibles)

## 1. Vision du personnage (FIXE pour les 5 itérations)
**Mila**, 24 ans, jeune coursière-exploratrice urbaine. Style « personnage d'animation 3D moderne » (Pixar/Arcane-lite) : formes
douces, grands yeux expressifs, lisibilité de silhouette avant le réalisme.
- Taille 1.80 m (contrat) mais lecture stylisée : tête ~0.27 m de haut (6.5 têtes), crâne un peu plus large que le menton (visage en
  cœur doux), cou court-moyen, épaules étroites, hanches légèrement plus larges, jambes longues (entrejambe ~0.88 m), mains et
  pieds un peu grands (lisibilité). Yeux grands (diamètre iris ~0.022 m, globe ~0.026 m), écartés de ~0.075 m.
- Peau chaude brun clair (sous-surface chaude, joues légèrement rosées). Cheveux châtain-roux foncé, carré court à frange
  asymétrique (mèches en plaques épaisses, pas de calotte). Yeux noisette/ambre.
- Vêtements : blouson/sweat oversize **jaune moutarde** (col montant, poignets côtelés, manches arrondies), t-shirt crème visible
  au col, pantalon cargo slim **bleu marine**, baskets **blanc cassé** à semelle épaisse avec liseré **corail** (accent).
- Ambiance : studio sombre bleu-gris, key light chaude douce + rim froid ; le jaune moutarde ressort sur le fond. Humeur : curieuse,
  légèrement souriante, allure décontractée-confiante.
- Palette (sRGB approx.) : peau #C98B66, cheveux #4A2A1E, blouson #D9A21B, pantalon #1F2A44, t-shirt #EFE6D2, baskets #ECE8E0,
  accent #F0624D, iris #8A5A2B.

## 2. Constat honnête sur iter_0
Meilleurs points : (1) pipeline complet, 10 modules OK, 0 erreur ; (2) cycle de marche bouclable lisible en 3/4 ; (3) éclairage
et fond déjà agréables (dégradé, ombre au sol).
Pires défauts : (1) personnage minuscule en `full` (~25 % de la hauteur d'image) ; (2) `face` trop serré, tête coupée par le
cadre bas et pointes de cônes (épaules/bras) visibles : `limb` laisse des extrémités plates/pointues, à remplacer par capsules ;
(3) visage vide : yeux blancs sans iris/pupille, pas de bouche, pas de sourcils, nez ellipsoïde posé ; (4) tête ellipsoïde nue,
cheveux = calotte collée ; (5) corps en pièces détachées (ellipsoïdes/cônes disjoints, trou entre torse et bras) et marche raide
(bras figés, pas de rebond de bassin) ; la mâchoire (`jaw_open`) déforme toute la moitié basse du crâne.

## 3. Priorités de CETTE itération (max 5)
1. Cadrage : `full` remplit ~80 % de la hauteur ; `face` montre tête+cou sans pointes, marge confortable.
2. Corps continu et propre : torse/bassin/membres sans pointes, jointures recouvertes (sphères d'articulation / capsules), proportions de Mila.
3. Tête sculptée (crâne, mâchoire, nez, oreilles, lèvres) + cheveux en mèches : fini la calotte.
4. Visage lisible : yeux avec cornée/iris/pupille/reflet, sourcils, bouche fermée souriante ; mâchoire pondérée localement.
5. Marche vivante : rebond du bassin, contre-rotation torse/bassin, bras qui balancent, pas de raideur ; matériaux jaune/marine/peau chauds.

## 4. Tâches par agent (critère vérifiable à l'image)
- **shapes-body** : remplacer `limb` par capsules/ellipsoïdes allongés fusionnés ; torse en deux volumes (poitrine + taille) ; épaules
  arrondies ; blouson oversize (manches plus larges, poignets) ; pantalon ; baskets (semelle + tige + languette). Étiquettes : cloth
  (blouson), `cloth_pants`, `cloth_shirt`, shoe, `shoe_sole`, accent (liseré). Accept. : en `three_quarter` aucune pointe, aucun
  interstice visible aux épaules/hanches/genoux ; silhouette lisible comme Mila.
- **shapes-head** : `Head` dense (>=6000 sommets) : crâne + joues + menton doux, orbites, arête nasale, narines, lèvres modelées
  (fente de bouche creusée), oreilles ; `Eye_L/R` centrés aux orbites ; cheveux = 6-12 mèches (frange asymétrique + carré) en objets
  `Hair_*` ; sourcils `Brow_L/R` (étiquette hair). Accept. : en `face` on lit nez, bouche, sourcils, cheveux en mèches ; yeux enfoncés
  naturellement dans les orbites.
- **anim-locomotion** : marche 48 frames avec rebond vertical du bassin (2 pics/cycle, ~0.02 m), rotation bassin +-6°, contre-rotation
  chest +-8°, pose de contact/passage nette, pieds sans glissement visible, boucle parfaite. Accept. : sheet montre 6 poses distinctes
  jambes alternées, bassin qui monte/descend.
- **anim-secondary** : balancement des bras opposé aux jambes (±25° épaule, coude plié 10-35° qui augmente en avant), tête stabilisée
  (contre-mouvement léger, ±3°), cou qui suit, léger drag des mains. Accept. : bras jamais raides ni synchrones avec la jambe du
  même côté ; tête regarde droit.
- **materials-skin** : peau chaude #C98B66 avec SSS visible (rayon rouge-orangé), joues rosées via gradient, rugosité 0.45 ;
  cheveux #4A2A1E anisotrope/spéculaire doux ; iris détaillé procédural (anneau ambre, limbe sombre, pupille noire) ; cornée
  brillante ; dents/langue présents. Accept. : peau non plastique-blanche, cheveux avec reflet, iris visible en `face`.
- **materials-stage** (outfit + stage) : matériaux cloth (jaune moutarde, tissu avec bump léger), cloth_pants (marine), cloth_shirt
  (crème), shoe/shoe_sole/accent ; **caméras** : `full` cadrage ~80 % hauteur (marge 5 %), `three_quarter` idem az 35°,
  `face` cadrant z 1.52→1.84, m. Éclairage key chaude + rim froid. Accept. : personnage ≥1100 px de haut dans full 1920x1080,
  face sans coupe ni pointe.
- **face-expressions** : shape keys sur Head : `jaw_open`, `smile`, `blink` (si pas géré par yeux), `brow_up`, `brow_down` ; jaw_open
  déplace UNIQUEMENT lèvre inférieure/menton (masque par distance au point de menton, falloff 0.05 m) ; boucle d'expression douce
  (sourire léger + 1 clignement). Accept. : mâchoire n'écrase pas le crâne ; sourire lisible en `face`.
- **face-eyes** : yeux avec regard (pupille suivant une cible légèrement mobile), clignement sur 2-3 paupières (objets `Lid_*` ou
  shape key), 1 clignement toutes ~2 s décalé, micro-saccades discrètes. Accept. : en `face` pupilles visibles, paupières
  recouvrent le globe lors du blink, regard vers l'avant légèrement vers le haut.

## 5. Interfaces / décisions partagées
- Hauteur 1.80 m ; centre tête z=1.66, sommet crâne 1.80, menton z≈1.53, yeux z≈1.69, x=±0.037, face avant y≈-0.10.
- Épaules z≈1.44, x=±0.18 ; coudes z≈1.12 ; poignets z≈0.88 ; hanches z≈0.98 ; genoux z≈0.52 ; chevilles z≈0.09.
- Noms : Head, Eye_L/R, Brow_L/R, Hair_*, Lid_L/R, Mouth_*, Body_*, Hand_*, Foot_*. Étiquettes : skin, hair, eye, teeth, tongue, cloth,
  cloth_pants, cloth_shirt, shoe, shoe_sole, accent. Les agents rendu doivent gérer tout nouveau libellé (fallback cloth).
- Palette de la section 1 = référence unique ; ne pas dériver.
- Shape keys sur Head : Basis, jaw_open, smile, brow_up, brow_down, blink.
- Contrainte coût : rendu ~4 min ; pas de nouvelle dépendance ; tout reste procédural.
