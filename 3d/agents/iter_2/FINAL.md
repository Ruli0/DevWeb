# FINAL – Itération 2 (direction révisée, AUTONOME : les 8 agents ne lisent que ce fichier)

Rappels contrat : tu possèdes UN fichier ; tu ne touches ni common.py, ni skeleton.py, ni pipeline/*, ni le fichier d'un autre. Check :
`cd 3d && .venv/bin/python pipeline/build_character.py --iter 99 --check`. PREUVE VISUELLE : `--iter <8x> --stills` puis Read des PNG ;
corrige, recommence. Rapport : `agents/iter_2/reports/<role>.md` (ce que tu as VU, ce qui reste faux, Demandes). `materials_missing == []` obligatoire.
Ordre de build : skeleton -> shapes_body -> shapes_head -> face_expressions -> face_eyes -> materials_skin -> materials_outfit -> anim_locomotion -> anim_secondary ; stage en dernier.
Skills (/home/user/DevWeb/.claude/skills/<nom>/SKILL.md) : TOUS : blender-core, blender-asset-qa. shapes-body : blender-character-rigging, blender-clothing.
shapes-head : blender-facial-shapekeys, blender-hair-grooming. face-expressions : blender-facial-shapekeys. face-eyes : blender-facial-shapekeys, blender-animation.
materials-skin : blender-pbr-materials, blender-hair-grooming. materials-stage : blender-lighting-lookdev, blender-rendering, blender-pbr-materials.
anim-locomotion / anim-secondary : blender-animation, blender-character-rigging.
Mesures en pixels : face = 360x360 ; full / three_quarter = 640x360 ; lis les pixels sur l'image (Read), annonce les valeurs dans ton rapport.

## 1. Vision (FIXE jusqu'à l'itération 5 ; Mila d'iter 1)
**Mila**, 24 ans, coursière-exploratrice urbaine. Animation 3D moderne (Pixar/Arcane-lite) : formes douces, grands yeux, silhouette lisible.
Curieuse, légèrement souriante, allure décontractée-confiante. 1.80 m, tête 0.27 m (menton z 1.53 -> sommet crâne 1.80), visage en cœur doux
(menton ARRONDI, pas pointu), cou court, épaules étroites en PENTE, hanches un peu plus larges, mains et pieds un peu grands.
Palette sRGB (référence unique) : peau #C98B66 ; cheveux #4A2A1E ; blouson #D9A21B ; pantalon #2A3A63 ; t-shirt #EFE6D2 ; baskets #ECE8E0 ;
accent #F0624D ; iris #8A5A2B ; lèvres #B4574A ; sclère #E8E0D4 (crème, jamais blanc pur).
Ambiance : studio sombre bleu-gris, key chaude douce, rim froid, sol continu un peu plus clair derrière les jambes.

## 2. Constat honnête sur iter_1 (vérifié sur sheet, full, three_quarter, face, clips)
Bons points : corps continu sans pointes, silhouette jaune/marine lisible ; cheveux en mèches + sourcils présents ; pipeline stable (8 modules OK).
Pires défauts : (1) face.png : menton et bouche coupés, yeux à y~230 au lieu de ~160, car la tête est abaissée d'environ 4.5 cm par l'animation (HIPS_DROP -0.04 + rebond) alors
que la caméra est calée sur le repos ; (2) yeux = disques blancs sans iris ; paupières en bosses claires ; regard de côté 2/3 du temps ; (3) FloorGlow = dalle grise 5 m aux arêtes
dures (gradient sphérique inversé : tout le plan émet) ; pieds « fondus » dans le sol ; (4) bande sombre à gauche du visage = mèche latérale `Hair_Lock_*` qui dépasse du crâne
derrière l'oreille (ce n'est PAS un problème de normales) ; nez à bout lumineux trop saillant ; visage long (ratio 1.38) ; (5) corps : boules d'épaule qui dépassent au-dessus du
col (mannequin T), ourlet du blouson dentelé en créneaux à la taille, mains = petits museaux pâles sans pouce, bas de pantalon évasé en cloche, chaussures minuscules (~0.16 m)
avec semelle corail en pointe ; (6) marche : bras du même côté que la jambe (amble), abduction qui FERME les bras, stance en ciseaux frame 12, tête qui vire de +16° (neck/head de
anim_secondary avec le mauvais signe) ; anim_locomotion a DÉJÀ les bons signes (hips y -6°, spine/chest +7°) ; (7) pas de bouche modélisée, sourire illisible.

## 3. Priorités de CETTE itération (max 5)
1. Cadrage `face` robuste à l'animation (caméra attachée à la tête) ; tête entière visible.
2. Yeux lisibles (iris, pupille, paupière à liseré) et sourcils ; en full, yeux = points sombres.
3. Bouche modélisée + sourire lisible.
4. Sol propre (FloorGlow supprimé), pieds qui se détachent du sol.
5. Marche contralatérale, bras dégagés et pliés, tête stable ; corps : épaules en pente, ourlet propre, mains/chaussures/pantalon corrigés.

## 4. Décisions numériques figées (mètres, monde, perso face à -Y, +X = gauche)
**Squelette** (skeleton.py = vérité) : hanches 0.95, genoux 0.52, chevilles 0.09 (queue foot z 0.04), épaules 1.42 (x ±0.19), coudes 1.15 (x ±0.21), poignets 0.90 (x ±0.22),
neck 1.45-1.55, head 1.55-1.79.
**Axes des os verticaux** : X local = X monde, Y local = long de l'os (= Z monde), Z local = -Y monde. Balancer = rot x ; torsion verticale = rot y ; inclinaison latérale = rot z ;
vertical = `key_loc(y=...)`, loc z = avant/arrière. Chaque animateur vérifie ses signes par la position monde de la queue d'os et l'écrit dans son rapport.
**Cinématique de marche (p = 2π·i/48, i = frame-1 ; jambe gauche : thigh.L.x = A·sin p ; contact gauche à p = π/2 où thigh.L.x < 0 = pied gauche devant)**, valeurs TRANCHÉES :
- anim_locomotion (inchangé pour les signes) : hips rot y = -6°·sin p ; spine rot y = +7°·sin p ; chest rot y = +7°·sin p ; hips loc y = 0.010·cos 2p, loc x = 0.012·sin p ; spine x = 3°.
- anim_secondary : **upperarm.L x = +25°·sin p** (bras gauche en ARRIÈRE quand la jambe gauche est devant) ; upperarm.R x = -25°·sin p ; **abduction : upperarm.L z = -8°, upperarm.R z = +8°**
  (z positif ramène le bras L vers le corps ; vérifier : x de la queue de hand.L > 0.23) ; forearm x = 15° + 25°·max(0, sens avant) ; shoulder ±3° ; **neck rot y = -4.5°·sin p ;
  head rot y = -3.5°·sin p** (somme monde hips+spine+chest+neck+head = -6+7+7-4.5-3.5 = 0) ; head x = 1.5°·cos 2p ; main décalée de phase 0.3 rad.
- Tests communs obligatoires dans les DEUX rapports : (a) rotation monde de head autour de Z < 1° en crête (matrix_world de la pose, 48 frames) ; (b) à p = π/2 : `hand.L.tail.y` (monde) > `foot.L.tail.y` ;
  si locomotion change d'amplitude, secondary doit suivre : l'écrire dans les docstrings ; aucun import croisé.
**Tête (shapes_head)** : on garde le crâne z 1.53 -> 1.80 (jaw_pivot (0,-0.010,1.60) et la fenêtre de mâchoire z 1.53-1.60 de face_expressions restent valables) ET on ÉLARGIT :
demi-largeur de crâne 0.095 -> 0.102 (x ±0.102 vers z 1.68), menton arrondi (largeur du menton >= 45 % de la largeur de mâchoire). Ratio cible : hauteur (menton -> sommet des cheveux, ~0.285)
/ largeur max du crâne OREILLES EXCLUES, cheveux inclus (~0.22) <= 1.32 mesuré sur face.png. Repères cibles (publier les valeurs réelles dans `ctx.landmarks`, clés : chin, nose_tip, mouth_center,
mouth_corner_L/R, lip_upper, lip_lower, eye_L/R, brow_L/R, ear_L/R, jaw_pivot, crown) : menton (0,-0.075,1.53) ; yeux (±0.0375,-0.086,1.69), globe r 0.018 ; sourcils centres (±0.038,-0.090,1.728) ;
bouche centre (0,-0.098,1.585), demi-largeur 0.027, lèvres sup z 1.592 / inf z 1.578. Nez : réduire la saillie (pointe y >= -0.112, base z 1.625), pas d'ajout de détails.
**Bouche = fente + lèvre supérieure + lèvre inférieure + coins** (pas de philtrum/narines : invisibles). shapes_head écrit sur `Head` : vertex groups `lip_upper`, `lip_lower`, et un attribut de sommet
flottant `lipmask` (1 sur la peau des lèvres, 0 ailleurs, lissé sur ~3 mm) écrit AU REPOS. **Aucune étiquette `lip`** : les lèvres restent `skin` (materials_outfit n'a pas `lip` dans SKIN_LABELS ->
sinon jaune blouson).
**Sourcils** : `Brow_L/R` appartiennent à shapes_head (maillage : largeur 0.045 x épaisseur 0.010, étiquette hair, origine au centre) ; face_eyes ne fait que les ANIMER.
**Cheveux** : mèches latérales `Hair_Lock_*` à <= 3 mm de la peau derrière l'oreille (pas de bande sombre qui dépasse), 6-8 mèches, rigides sur head, subsurf <= 1.
**face_expressions** : lit `ctx.landmarks` (jaw_pivot, chin, crown, mouth_corner_*) et `lip_upper/lip_lower` ; aucune cote codée en dur sauf défauts. `smile` : coins +0.010 z, +0.006 x (extérieur),
**falloff gaussien σ 0.012-0.015 m** autour des `mouth_corner_*`, poids du centre de bouche ~0 (pondération (|x|/0.027)^2 ou masque x), la lèvre inférieure ne passe jamais au-dessus de la supérieure ;
tenu à ~0.6. `jaw_open` : max 0.4, animé <= 0.25, poids smoothstep z 1.60 -> 1.53, y < -0.02.
**Yeux** : origine Eye_/Lid_/Brow_ au CENTRE de l'objet ; regard yaw = rot z, pitch = rot x (+ = bas), neutre = -Y. Globe visible ~ r 0.011 (affleure de 4 mm) : le diamètre de l'iris (0.017 m) se mesure
en LARGEUR. Regard : centré >= 70 % du cycle ; un seul décalage doux yaw <= 4°, pitch <= 2°, bref. `Lid_*` : repos couvre ~15-20 % du haut du globe, liseré foncé sur l'arête (matériau/vertex group ou rebord
épaissi, PAS d'objets `Lash_*`), non lues comme « arcades » (même teinte de peau, pas de bosse claire). Blink f20-f25.
**Iris (materials_skin)** : iris noisette #8A5A2B, anneau de limbe sombre, pupille noire, cornée brillante + 1 reflet ; PAS de fibres bruitées ; sclère #E8E0D4. Méthode : (1) rendu ISOLÉ d'une sphère
avec le matériau (5 s, Cycles 8 samples) avant tout rebuild ; hypothèses : ramp (éléments réordonnés), `ShaderNodeMix` data_type/sorties, coat 1.0 qui lave tout ; (2) si le shader résiste : REPLI par
`polygon.material_index` (3 slots sur `Eye_*` : sclère/iris/pupille selon le dot de la normale de face avec (0,-1,0)), indépendant des coordonnées de texture. Lèvres : teinte #B4574A pilotée par
l'attribut `lipmask` (ShaderNodeAttribute) ou, à défaut, coordonnées Generated (repos) ; JAMAIS la position Object déformée. Mains/pieds de peau : label skin.
**Caméras (stage seul propriétaire)** :
- `face` : 85 mm, capteur 36, rendu 360x360, cadre ~0.34 m de haut (~1060 px/m), caméra ATTACHÉE à la tête : contrainte Copy Location sur `ctx.rig` sous-cible `head` (axes x et z, avec offset), y
  libre ; DOF f/4.5 avec `Face_focus` contraint au même bone. Accept. mesuré sur les frames 1, 12, 25, 37 de `--frame N` : menton et sommet des cheveux à >= 20 px des bords, yeux entre y 130 et 180,
  bouche entièrement visible, tête dans les marges à toutes les frames.
- `full` et `three_quarter` : stage règle la marge pour que le personnage mesure >= 300 px de haut en 640x360 (full : sommet <= y 30, pieds >= y 330) ; iter_1 = ~284 px ; ce critère est à stage, pas à shapes-body.
**Sol** : SUPPRIMER `FloorGlow` (ne pas le reconstruire par gradient). Sol = shadow catcher/plan continu du build + éventuel halo par une lumière douce nommée `FloorSpot` (nom distinct de Key/Fill/Rim,
car `_tune_lights` agit par nom). **Décision d'interface** : materials_outfit appartient à materials-stage : pas de label `lip` ; stage garde fallback `cloth` pour labels inconnus.
Accept. sol : profil vertical de la colonne x=320 en full et three_quarter sans marche ni arête (écart entre lignes voisines < 8 niveaux hors ombre/semelles), aucun bord de dalle ; contraste chaussures/sol visible.

## 5. Tâches (une par agent, critère mesurable et réaliste)
1. **shapes-body** (corps seulement ; la hauteur en pixels n'est PAS à toi) :
   a) épaules en pente continue : ligne col -> pointe d'épaule descendante, plus de boule d'épaule au-dessus de la ligne du col ; col montant crème visible ;
   b) ourlet du blouson : bord inférieur continu, lié à `hips`, qui recouvre le pantalon d'au moins 1 cm sans créneaux ni z-fighting (vérifier à `--frame 12` et `--frame 1`) ;
   c) mains : mitaine arrondie (paume plate + pouce séparé), ~0.09 m de long, label skin, couleur de peau, plus de museau pointu ;
   d) bas de pantalon : tube droit se rétrécissant doucement, rayon bas <= 0.065, pas d'évasement en cloche ; chaussures ~0.27 m de long x 0.09-0.11 de haut, semelle `shoe_sole`, liseré `accent` fin seulement
   (pas de semelle corail en pointe).
   Accept. (three_quarter) : plus de boule d'épaule, ourlet continu, mains avec pouce lisibles (>= 8 px de long), chaussures >= 38 px de long, aucune pointe/fente.
2. **shapes-head** : tête élargie et arrondie (voir §4, ratio <= 1.32), bouche (fente + 2 lèvres + coins, groupes `lip_*` et attribut `lipmask`), orbites creusées, nez moins saillant, Brow_* épaissis
   (0.045 x 0.010), mèches latérales rapprochées (<= 3 mm), `ctx.landmarks` à jour. Accept. (face) : ratio mesuré <= 1.32 ; bouche = ligne foncée >= 40 px de large avec lèvre sup. et inf. distinctes ;
   aucune bande sombre à gauche > 10 px ; sourcils visibles >= 35 px de large chacun.
3. **anim-locomotion** : signes déjà bons, ne pas les changer ; pieds : min z des SOMMETS évalués (depsgraph) des objets shoe/shoe_sole en appui = 0 ± 5 mm (pas la queue d'os foot) ; stance : écart latéral des
   centres de semelle >= 0.14 m aux frames de croisement/contact et légère rotation externe (~8°), plus d'aspect « ciseaux » en three_quarter f12 ; rebond 1 cm ; boucle f1 = f49. Accept. : script imprimé
   (min z semelle, écart x, hips y, spine y, rot monde head) ; sheet : 6 poses, pieds posés (pas de pointe flottante > 3 px en appui).
4. **anim-secondary** : cinématique §4 exacte (bras L = +25°·sin p, abduction L z -8° / R z +8°, neck -4.5°, head -3.5°). Accept. : tests (a) et (b) §4 imprimés ; x de hand.L.tail > 0.23 ; en three_quarter les
   bras ne se rejoignent plus devant la cuisse, coude plié >= 15° visible sur >= 2 poses, jour entre bras et torse >= 6 px à mi-bras (full), tête droite.
5. **materials-skin** : iris/sclère/cornée/lèvres selon §4 (rendu isolé d'abord, repli material_index) ; peau sans reflet plastique ; cheveux avec 1 reflet doux ; Lid_* de teinte peau avec liseré foncé.
   Accept. : en `face`, iris de >= 14 px de LARGEUR avec pupille noire visible dans chaque œil ; lèvres nettement plus rouges que la peau ; en `full` les yeux se lisent comme 2 points sombres (iris plus sombre que
   la sclère, >= 3 px) ; lèvres alignées sur la bouche à smile 0 et 1 (décalage < 2 px).
6. **materials-stage** : supprimer FloorGlow, sol propre (§4), caméra face attachée à la tête (§4), caméras full/three_quarter >= 300 px, lumière (rim froid net, contraste chaussures/sol). Garder
   materials_outfit (fallback `cloth`, pas de label `lip`). Accept. : critères §4 (cadre face sur 4 frames, profil de sol, 300 px) mesurés et listés dans le rapport.
7. **face-expressions** : `smile` et `jaw_open` selon §4 (σ 0.012-0.015, centre ~0, lèvres via vertex groups). Accept. : deux stills face (smile 0 et 1) comparés dans le rapport ; à smile 0.6 les coins de bouche
   sont >= 3 px plus hauts que le centre de la bouche ; la lèvre inférieure reste sous la supérieure ; le crâne ne se déforme pas.
8. **face-eyes** : regard centré >= 70 % du cycle (un seul décalage doux <= 4°/2°), Lid_* repos 15-20 % avec liseré foncé, blink f20-f25 ; animation seule des Brow_* (loc <= 4 mm, rot y <= 5°), SANS recréer de
   mesh de sourcil ni `Lash_*`. Accept. : en `face` paupières lisibles (ligne foncée au bord, pas de bosse claire), iris centré au repos ; au frame de blink l'iris est masqué à >= 80 % ; l'œil ne se déplace pas
   de plus de 1 mm en gaze.

## 6. Réponse au critique
| Point | Décision | Raison |
|---|---|---|
| 1.1 Locomotion déjà bonne, secondary seul faux | **Retenu** | Vérifié : locomotion a hips -6° / spine, chest +7° ; tâche locomotion = pieds + stance + rebond ; test de rotation monde de head exigé des deux. |
| 1.2 Bras L = +25°·sin p | **Retenu** | Contact gauche p = π/2 : thigh.L.x < 0 (avant) ; contralatéral = bras L en arrière ; critère script hand.L.tail.y > foot.L.tail.y ; le sheet iter_1 montre bien l'amble. |
| 1.3 Abduction signée | **Retenu** | L z = -8°, R z = +8° ; vérification x de hand.L.tail > 0.23. |
| 1.4 Smile σ 0.035 impossible | **Retenu** | σ 0.012-0.015, centre pondéré ~0 ; critère abaissé à 3 px (écart réaliste ~1.5 mm à 1060 px/m n'est pas suffisant seul : les coins montent de +10 mm à smile 1, +6 mm à 0.6, + étirement x). |
| 1.5 Ratio tête contradictoire | **Retenu** | On garde z 1.53-1.80 (jaw_pivot/mâchoire intacts) et on élargit à ±0.102 ; ratio <= 1.32 oreilles exclues, cheveux inclus (au lieu de 1.25, trop dur sans changer le menton). |
| 1.6 Bande sombre = mèche latérale | **Retenu** | Diagnostic juste ; tâche : offset <= 3 mm des `Hair_Lock_*`, pas de normales. |
| 1.7 Iris 14 px à 1 px près | **Retenu** | Cadre 0.34 m (1060 px/m, iris ~18 px), mesure en largeur, paupière au repos 15-20 %. |
| 1.8 290 px attribué à shapes-body | **Retenu** | Passé à stage (300 px) ; retiré à shapes-body. |
| 1.9 Brow_* propriété | **Retenu** | shapes_head crée et épaissit ; face_eyes anime seulement. |
| 1.10 Pieds mesurés sur sommets | **Retenu** | min z des sommets shoe/shoe_sole évalués = 0 ± 5 mm. |
| 2a Caméra face suit la tête | **Retenu** | Cause = tête abaissée par l'animation ; Copy Location head (x, z) + DOF contraint ; cadre 0.34 m ; vérifié sur 4 frames. |
| 2b Propriété couplage torsion | **Retenu** | Test commun dans chaque rapport, docstrings croisées sans import. |
| 2b Landmarks / jaw_pivot / vertex groups lips | **Retenu** | landmarks publiés et relus ; groupes `lip_upper`/`lip_lower` pour contraindre le smile. |
| 2c Étiquette `lip` | **Rejeté `lip`, retenu skin + attribut** | `lip` finirait en cloth jaune ; lèvres = skin + attribut `lipmask` (repos) ou coordonnées Generated ; personne n'a à modifier SKIN_LABELS. |
| 2 Masque lèvres sur position déformée | **Retenu** | Attribut écrit au repos (ou Generated). |
| 2 Iris : triage + repli | **Retenu** | Rendu isolé d'une sphère d'abord ; repli par material_index. |
| 2 Sol / FloorGlow | **Retenu** | FloorGlow supprimé, pas refait par gradient ; halo éventuel par spot `FloorSpot` (nom distinct de Key/Fill/Rim). |
| 3 Perfectionnisme (fibres, philtrum, Lash) | **Retenu** | Fibres iris, philtrum/narines et `Lash_*` retirés ; liseré de paupière à la place ; mitaine suffisante. |
| 4.1 Boules d'épaule | **Retenu** | Ajouté à shapes-body (épaule en pente, plus au-dessus du col). |
| 4.2 Ourlet dentelé | **Retenu** | Ajouté (bord continu, >= 1 cm de recouvrement). |
| 4.3 Mains en museaux | **Retenu** | Mitaine + pouce, 0.09 m. |
| 4.4 Pantalon évasé, chaussures minuscules, semelle corail | **Retenu** | Ajoutés à shapes-body (0.27 m, rayon bas <= 0.065) ; stance en ciseaux = anim-locomotion. |
| 4.6 Visage en full | **Retenu** | Critère : yeux = points sombres >= 3 px en full (materials-skin). |
| 4.7 Regard de côté 2/3 du temps, Lid en bosses | **Retenu** | Regard centré >= 70 %, un décalage <= 4° ; Lid teinte peau avec liseré. |
| 4.8 Nez trop saillant | **Retenu** | Pointe y >= -0.112, rien ajouté. |
| 4.9 Pieds fondus dans le sol | **Retenu** | Résolu par suppression de FloorGlow + critère de contraste chaussures/sol. |
