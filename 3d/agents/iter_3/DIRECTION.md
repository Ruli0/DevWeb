# DIRECTION – Itération 3 « Mila anime » (brouillon architecte, avant critique)

Lire d'abord `3d/CONTEXT.md` (prime sur tout). FINAL.md de l'itération 3 sera produit après la critique ; ce fichier est la base.

## 1. Vision (décidée, on ne dérive pas)
- Mila, ~24 ans, **anime 3D** : tête ronde (hauteur/largeur <= 1.05, menton court arrondi), **grands yeux** bas sur le visage,
  petit nez, visage « beau et cool ». Attitude : paupières mi-closes, léger sourire en coin (smirk), tête légèrement inclinée.
- Palette (sRGB, valeurs fixes) : peau #F2C4A8, cheveux châtain #6B4228, blouson moutarde #D9A21B, jean #2A3A63,
  baskets blanc cassé #ECE8E0, **ombre = base × violet doux (0.62, 0.52, 0.82) × 0.80** (jamais gris), contour #2A1A2E.
- Proportions : 1.80 m, tête ~0.25 m (≈ 1/7). Pas de halo, pas de particules.

## 2. Constat sur l'itération 2 (images vues : sheet, full, face)
Meilleurs points : (1) cadrage face.png propre, tête entière ; (2) marche contralatérale lisible, pas de glissement flagrant ;
(3) palette blouson/jean lisible. Pires défauts : (1) rendu PBR « plastique », aucun cel ni contour, silhouette molle ;
(2) visage long (1.18), yeux petits écartés = disques sans regard ; (3) bouche = deux lèvres pâles floues, pas de fente/dents/langue,
rigide ; (4) manches épaisses collées au torse (aucun jour bras/torse), bas de jean évasé ; (5) chaussures minuscules à semelle claire
indistincte, expression figée.

## 3. Priorités (5)
1. **Toon** : cel 2 niveaux + ombre violette + contour + rim, partout, un seul module commun. 2. Visage rond, grands yeux, regard mi-clos.
3. Vraie bouche (fente, dents, langue) qui suit la mâchoire. 4. Épaules/bras/pantalon/chaussures propres. 5. Vérifier la marche (poses, pieds).

## 4. DÉCISION STRUCTURELLE : propriété du toon
**Nouveau fichier `studio/toon.py`, propriétaire = agent materials-stage** (déjà propriétaire de materials_outfit + stage ; c'est lui
qui applique les contours en fin de pipeline). L'architecte/chef de projet n'a PAS à modifier `build_character.py` : `stage.setup`
(dernier module du pipeline, voit tous les objets) appelle `toon.apply_outlines(ctx)`. Les autres agents **importent** toon.py, n'y écrivent jamais.
**Contrainte moteur : Cycles n'a pas Shader-to-RGB** (réservé EEVEE) → cel « maison », sans éclairage physique : `Emission` pilotée
par un calcul de Lambert contre une direction de lumière FIXE (`toon.LIGHT_DIR = normalize(-0.45,-0.55,0.70)`, monde), seuil dur
(smoothstep largeur 0.02). Conséquence : bruit ~nul, **tester à `--samples 12`** (CPU), lumières de la scène n'affectent que le décor.
**API figée (matériaux-stage la livre EN PREMIER, < 15 min, testée sur un cube ; les autres l'importent avec `try/except` → fallback = matériau actuel)** :
- `toon.cel(nt, color_socket, *, thr=0.10, shadow_tint=(0.62,0.52,0.82), shadow_mul=0.80, rim=0.22, rim_color=(0.80,0.88,1.0)) -> shader_socket`
  (nt = node_tree ; l'appelant construit son graphe de COULEUR, toon renvoie le shader à brancher sur Material Output).
- `toon.outline_material(color=(0.165,0.10,0.18)) -> Material` (émission sombre ; Backfacing → mix Transparent/émission, valable en Cycles).
- `toon.apply_outlines(ctx)` : pour chaque mesh de `ctx.meshes` dont `mat` ∉ {eye, teeth, tongue, mouth_in}, ajoute 2e slot matériau
  + modifier Solidify (après Armature/Subsurf ; thickness -0.0025, offset 1, normales retournées, `material_offset=1`, `use_rim=False`) ;
  tête/cheveux/visage : épaisseur 0.0015.
Répartition : **toon.py + materials_outfit + stage = materials-stage** ; **materials_skin = materials-skin** (peau, cheveux, yeux, bouche) ;
aucun autre agent ne touche aux matériaux. Nouveaux labels autorisés : `mouth_in` (cavité buccale, géré par materials-skin).
Ordre pipeline inchangé (matériaux avant stage ; les contours s'ajoutent après `materials.clear()`).

## 5. Tâches par agent (critères mesurables à l'image ; mesure = script PIL/numpy sur out/studio/iter_X/*.png)
1. **materials-stage** (`toon.py`, `materials_outfit.py`, `stage.py`) : livrer l'API ci-dessus ; convertir cloth/shoe/accent en cel ;
   `stage` : `view_transform = "Standard"`, look None (AgX salit le cel), appeler `apply_outlines`. Fond/sol : dégradé doux inchangé.
   Critère : full.png – jaune blouson lit ≈ #D9A21B (±12 % par canal), ombre ≈ violacée (B > R-0 et B/R >= 0.9 sur la zone d'ombre) ;
   exactement 2 plateaux de luminance dominants sur le blouson (histogramme : 2 pics, aucune rampe > 15 % des pixels) ;
   contour sombre continu 1-2 px autour de la silhouette en 640x360 (pixels < luminance 0.15 sur le pourtour >= 90 %).
2. **materials-skin** (`materials_skin.py`) : peau, cheveux, bouche en cel via `toon.cel` (peau : ombre rosée-violette, joue rosée
   fixe) ; yeux **plats** (sclère, iris dégradé à 2 tons, pupille, 2 catchlights blancs, émission, pas de PBR) avec iris r **0.0145**,
   pupille r 0.0062 (globe r 0.024, cf. §6) ; labels `teeth` (blanc ombré violet), `tongue` (rose #D9707A), `mouth_in` (#4A1820, ~noir rouge).
   Critère : face.png – iris occupe >= 55 % de la hauteur visible de l'oeil ; 2 catchlights (>= 2 composantes blanches par oeil) ;
   fente de bouche : ligne sombre (lum < 0.2) >= 40 px de large ; aucun reflet spéculaire diffus sur la peau.
3. **shapes-head** (`shapes_head.py`) : crâne rond (hauteur/largeur <= 1.05 mesurées sur face.png, largeur 0.20-0.21 m), menton court,
   orbites adaptées à `EYE_R = 0.024`, yeux **plus bas et rapprochés** (centres x ±0.034, z 1.672 ; écart entre yeux ≈ 1 largeur d'oeil),
   nez petit. **Vraie bouche** : ouverture réelle dans `Head` (boucle de lèvres ouverte, bord interne), objets rigides sur `head` :
   `Mouth_Cavity` (label mouth_in), `Teeth_Up`, `Teeth_Lo`, `Tongue` ; origine de `Teeth_Lo`/`Tongue` au pivot de mâchoire
   (`ctx.landmarks['jaw_pivot']`). Publier dans `ctx.landmarks` : eye_L/R, mouth_corner_L/R, lip_upper/lower, jaw_pivot, chin.
   Critère : face.png – ratio H/L <= 1.05 ; largeur d'un oeil >= 21 % de la largeur du visage ; bouche au repos : fente visible,
   dents supérieures apparentes sur >= 30 % de la largeur de bouche à `jaw_open` 0.25 ; pas de mesh visible à travers la peau (test frame 12, 20, 30).
4. **face-expressions** (`face_expressions.py`) : shape keys sur `Head` : `jaw_open`, `smile`, `smirk` (asymétrique L>R), `pucker`, `wide`
   (visèmes de base, it.7 les pilotera) ; **drivers** (jamais de keyframes) faisant tourner `Teeth_Lo` + `Tongue` autour du pivot de mâchoire
   proportionnellement à `jaw_open` (suivent la mâchoire, pas de dents flottantes) ; expression de repos : smile 0.35 + smirk 0.4, micro-variations lentes.
   Critère : 3 images `--frame` 1/12/30 : la fente s'ouvre (hauteur d'ouverture >= 12 px à jaw_open 0.5), dents inférieures bougent avec la lèvre
   inférieure (écart <= 2 px), le coin gauche de la bouche est >= 4 px plus haut que le droit au repos ; aucune lèvre ne traverse les dents.
5. **face-eyes** (`face_eyes.py`) : lids pour globe r 0.024 (`LID_R`) ; **regard mi-clos** : paupière supérieure couvrant ~28 % de l'iris
   au repos, paupière inférieure légèrement relevée (sourire des yeux), cils/trait de paupière noir épais (rim) sur le bord supérieur ;
   sourcils bas relâchés, un peu asymétriques ; clignement conservé ; regard vers la caméra (face cam) +-2°.
   Critère : face.png – hauteur d'oeil visible / largeur = 0.50-0.65 ; trait de cils continu (lum < 0.2) >= 80 % de la largeur de l'oeil ;
   en sheet, au moins 2 frames sur 6 avec une valeur de clignement différente.
6. **shapes-body** (`shapes_body.py`) : manches fines (rayon bras <= 0.045, jour bras/torse >= 0.04 m à hauteur de la poitrine en vue de face),
   épaules arrondies (deltoïde lisse, pas d'angle), cou fin ; bas de jean droit (rayon cheville <= 1.10 × rayon genou) ; chaussures >= 0.27 m de long,
   semelle blanche avec bout arrondi (`shoe_sole` clairement séparée) ; **test de contrainte** (script jetable) : upperarm x±90° et z 70° : largeur
   de la section d'aisselle/épaule dans [0.7, 1.3] × repos, aucun sommet projeté hors du torse > 0.03 m ; rapport = chiffres + 1 image de pose.
   Critère : full.png - silhouette : bras visiblement séparé du torse, pantalon droit ; chaussure >= 28 px de long en 640x360.
7. **anim-secondary** (`anim_secondary.py`) : mouvement lent et assuré (amplitudes bras −20 %), épaule quasi fixe (shoulder x <= 2°) pour éviter
   déformations, tête : inclinaison constante z ≈ 4° + menton 2° vers le bas, léger retard ; main détendue. Critère : sur 24 poses échantillonnées
   (calcul, sans rendu) angle upperarm hors plage [-30°, +30°] x : 0 ; torsion de tête monde |y| <= 0.5° ; 3 images (frames 1, 12, 36) sans épaule étrange.
8. **anim-locomotion** (`anim_locomotion.py`) : **vérification chiffrée** de la marche (script jetable, pas de rendu) : vitesse xy du pied au sol
   <= 0.004 m/image sur toute la phase d'appui, pénétration sol <= 0.005 m, pas d'à-coup (dérivée seconde du bassin continue, saut de pose boucle f48→f1 <= 1°) ;
   corriger ce qui échoue ; talon-pointe pour la semelle plus grande (shapes-body). Critère : tableau de ces mesures dans le rapport + sheet.png sur 6 phases sans
   jambe croisée ni genou inversé.

## 6. Interfaces / valeurs partagées
- Oeil : `EYE_R = 0.024` (shapes-head, face-eyes `LID_R`, materials-skin iris/pupille). Centres yeux x ±0.034, z 1.672, y du landmark.
- `toon.LIGHT_DIR`, couleur de contour #2A1A2E et épaisseurs : dans toon.py (source unique). Labels : skin, hair, eye, teeth, tongue, mouth_in, cloth*, shoe*, accent.
- Noms d'objets : Head, Eye_L/R, Lid_L/R, LidRim_L/R, Brow_L/R, Mouth_Cavity, Teeth_Up, Teeth_Lo, Tongue (Mouth_Slit supprimé). Shape keys : jaw_open, smile, smirk, pucker, wide.
- Pivot mâchoire : `ctx.landmarks['jaw_pivot']`. Contour : jamais sur eye/teeth/tongue/mouth_in. Non demandés ici : doigts, café, serveur, animation finale.
- **CPU** : max 2 rendus simultanés ; tests à 640x360, `--samples 12`, `--stills` (3 images) ; mesures par script sur PNG, pas de rendu de clips ; un seul build complet (sheet + clips) par le chef de projet en fin d'itération.
- Dépendance : materials-stage livre l'API toon.py d'abord ; materials-skin travaille d'abord les couleurs/yeux puis branche `toon.cel` ; shapes-head publie les landmarks/objets bouche tôt pour face-expressions ; sinon fallback documenté dans le rapport.
