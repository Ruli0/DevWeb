# FINAL – Itération 1 (direction révisée, AUTONOME : les 8 agents ne lisent que ce fichier)

Rappels contrat : tu possèdes UN fichier, tu ne touches ni common.py, ni skeleton.py, ni pipeline/*. Valide avec
`cd 3d && .venv/bin/python pipeline/build_character.py --iter 99 --check`. Rapport : `agents/iter_1/reports/<role>.md`.
Ordre de build (fixé par le chef de projet) : skeleton -> shapes_body -> shapes_head -> face_expressions -> face_eyes ->
materials_skin -> materials_outfit -> anim_locomotion -> anim_secondary ; stage en dernier.
**Tout mesh sans matériau est rendu en magenta ET fait échouer le build : `materials_missing` doit être vide. Tout objet créé par
n'importe quel module doit être ajouté à `ctx.meshes` avec `obj['mat']`.**

## 1. Vision du personnage (FIXE jusqu'à l'itération 5)
**Mila**, 24 ans, coursière-exploratrice urbaine. Style animation 3D moderne (Pixar/Arcane-lite) : formes douces, yeux grands,
silhouette lisible avant le réalisme. Curieuse, légèrement souriante, allure décontractée-confiante.
- Proportions : 1.80 m, tête 0.27 m de haut (menton z 1.53 -> sommet crâne 1.80), visage en cœur, cou court, épaules étroites,
  hanches un peu plus larges, mains et pieds un peu grands. Squelette fixe : on s'y adapte.
- Peau brun clair chaud, joues légèrement rosées ; cheveux châtain-roux foncé, carré court + frange asymétrique, EN MÈCHES (6 à 8) ;
  yeux noisette/ambre.
- Tenue : blouson/sweat oversize jaune moutarde (col montant), t-shirt crème visible au col, pantalon cargo slim bleu marine,
  baskets blanc cassé, liseré corail.
- Palette sRGB (référence unique) : peau #C98B66 ; cheveux #4A2A1E ; blouson #D9A21B ; pantalon #2A3A63 (un peu éclairci pour
  se détacher du fond) ; t-shirt #EFE6D2 ; baskets #ECE8E0 ; accent #F0624D ; iris #8A5A2B.
- Ambiance : studio sombre bleu-gris, key chaude douce, rim froid, sol un peu plus clair qui détache les jambes.

## 2. Constat honnête sur iter_0 (corrigé)
Bons points : pipeline complet sans erreur ; plan `full` déjà correct (personnage ~80 % de la hauteur d'image, à NE PAS changer) ;
éclairage et fond agréables. Pires défauts : (1) plan `face` mal cadré : la caméra est calculée avec le ratio 16:9 mais rendue en
360x360, donc tête petite et pointes d'épaules dans le cadre ; (2) visage vide : yeux blancs sans iris, pas de bouche, pas de
sourcils ; (3) tête ellipsoïde nue, cheveux = calotte ; (4) corps en pièces détachées (pointes des cônes `limb`, pieds gris détachés,
mains flottantes, cou cylindrique à bord net) ; (5) marche raide : le « rebond » est sur le mauvais axe (loc z pousse le bassin
en Y monde) et la torsion sur le mauvais axe ; jaw_open déforme toute la moitié basse du crâne.

## 3. Priorités de CETTE itération (max 5)
1. Plan `face` recadré (carré, z 1.52 -> 1.84) sans pointes ni coupe ; `full` inchangé.
2. Corps continu : capsules, jonctions (épaule, coude, poignet, cheville, cou) fermées, aucune fente en marche.
3. Tête sculptée avec repères publiés (`ctx.landmarks`) + cheveux en mèches + sourcils.
4. Visage lisible : yeux grands avec iris/pupille, paupières, sourcils animés, sourire doux, mâchoire locale.
5. Marche vivante : rebond (axe correct), torsion, bras opposés, pieds posés au sol par IK analytique.

## 4. Décisions numériques figées (toutes en mètres, repères monde, personnage face à -Y, +X = gauche)
**Articulations = positions du squelette `skeleton.py`** (source de vérité) : hanches 0.95, genoux 0.52, chevilles 0.09, épaules 1.42
(x ±0.19), coudes 1.15 (x ±0.21), poignets 0.90 (x ±0.22), neck 1.45-1.55, head 1.55-1.79. Les anciennes cotes de DIRECTION.md sont
annulées.

**Tête (shapes_head)** : face avant y ≈ -0.10 au niveau des yeux ; largeur de crâne 0.19 (x ±0.095) ; profondeur y de -0.10 à +0.105.
Repères cibles (shapes_head les ajuste d'au plus ±0.004 pour coller à son maillage et les publie réels) :
- menton : (0, -0.075, 1.53) ; pointe du nez : (0, -0.118, 1.638) ; base du nez z 1.625
- bouche : centre (0, -0.098, 1.585), demi-largeur 0.027 ; lèvre sup. z 1.592, lèvre inf. z 1.578, coins (±0.027, -0.093, 1.585)
- yeux : centres (±0.0375, -0.086, 1.69) ; **globe r = 0.018 (diamètre 0.036)** ; face avant de l'œil dans l'axe -Y
- sourcils : centres (±0.038, -0.090, 1.728), long. 0.040 x ép. 0.008
- oreilles : (±0.093, 0.0, 1.665), coque simple ; sommet du crâne z 1.80 ; cheveux jusqu'à z ≤ 1.815
- pivot mâchoire : (0, -0.010, 1.60)
- cou : de z 1.43 à 1.58, rayon x 0.048, y 0.045, **dans le crâne d'au moins 0.02** et fondu dans le torse (pas de bord net).

**`ctx.landmarks`** : dict nom -> `mathutils.Vector` (monde, pose de repos), posé par shapes_head (`ctx.landmarks = {...}`) avec les clés :
`chin, nose_tip, mouth_center, mouth_corner_L, mouth_corner_R, lip_upper, lip_lower, eye_L, eye_R, brow_L, brow_R, ear_L, ear_R,
jaw_pivot, crown`. Les modules face_* lisent `getattr(ctx, 'landmarks', {})` et prennent les cotes ci-dessus comme valeurs par défaut
si une clé manque. Aucun seuil de z/y codé en dur dans face_*.

**Origines d'objet** : `Eye_L/R`, `Lid_L/R`, `Brow_L/R` ont leur origine au CENTRE de l'objet (centre du globe / du sourcil) : créer la
géométrie centrée sur (0,0,0) puis `obj.location = centre` AVANT `bind_rigid`. Test fait : une rotation d'objet pivote bien autour de cette
origine malgré le modificateur Armature. Convention de regard : yaw = `rotation_euler.z`, pitch = `rotation_euler.x`, regard neutre = -Y,
amplitude <= ±15° ; sourcils : location <= 0.006 m, rotation autour de Y <= 12°.

**Propriétés (fin de toute ambiguïté)** :
- shapes_head : crée `Head`, `Eye_L/R`, `Brow_L/R` (label hair, rigides sur `head`), `Hair_*`, nez, oreilles. Bouche = creux/lèvres
  modelés DANS `Head`. Pas de dents ni langue (hors périmètre).
- face_expressions : shape keys sur `Head` UNIQUEMENT : `jaw_open`, `smile` (option `frown`). Aucun sourcil, aucun blink.
- face_eyes : possède Eye_*, Brow_* (animation), le regard et le clignement ; crée `Lid_L/R` (paupière supérieure, coque de rayon 0.0195
  autour du centre du globe, étiquette `skin`) et éventuellement `Lash_*` (étiquette `hair`) ; blink = rotation de Lid_* (pas de shape key).
- Shape keys : chaque module qui en crée utilise le helper défensif `if head.data.shape_keys is None: head.shape_key_add(name='Basis')`.

**Étiquettes matériau** : skin, hair, eye, teeth, tongue -> materials_skin ; `cloth`, `cloth_pants`, `cloth_shirt`, `shoe`, `shoe_sole`,
`accent` -> materials_outfit. Règle : materials_outfit gère `^(cloth|shoe|accent)` ; **tout label inconnu non géré par skin -> fallback
`cloth`**. Brow_*/Hair_*/Lash_* = hair ; Lid_* = skin ; pantalon = `cloth_pants` (jamais `cloth` : jaune réservé au blouson).

**Œil (matériau, coordonnées d'objet centrées)** : face avant = pôle -Y ; rayon iris 0.0085, pupille 0.0035, limbe sombre à 0.0085,
cornée brillante + 1 reflet fixe (pas de textures image).

**Contraintes de volume (shapes_body, squelette fixe)** : demi-largeur du blouson x <= 0.19 partout ; axe des manches = os upperarm/forearm,
rayon manche <= 0.055 (haut) / 0.045 (coude) / 0.04 (poignet) ; épaule = sphère r 0.06 ; chaque jonction se recouvre de >= 0.03 m ;
blouson = volume chest + ourlet lié à `hips` qui descend à z 0.93 et chevauche le volume chest de >= 0.04 (ou `bind_weights` lissé
sur z 1.0-1.3) ; pantalon (`cloth_pants`) jusqu'à la cheville z 0.09, cheville peau/chaussette r 0.04 entrant de 0.03 dans la chaussure ;
chaussure = un seul volume baskets + semelle (`shoe_sole`) + liseré `accent` ; main = sphère de poignet + paume (pas de flottement) ;
tris totaux < 300 000.

**Axes des os (FAUX dans le code actuel, à respecter)** : pour les os verticaux, X local = X monde, **Y local = long de l'os (= Z monde)**,
Z local = -Y monde. Donc : balancer avant/arrière = rotation **x** ; **torsion autour de la verticale = rotation y** ; inclinaison
latérale = rotation z ; **déplacement vertical = `key_loc(y=...)`** ; loc z = avant/arrière. Chaque agent d'animation vérifie le signe
de ses rotations par un script (position monde de la queue d'os) et l'écrit dans son rapport.

**Marche (cycle 48 frames, p = 2π·i/48, i = frame-1 ; jambe gauche : thigh.L.x = A·sin(p), positif = genou vers -Y, signe vérifié par
anim_locomotion)** :
- anim_locomotion : `hips` loc y = 0.010·cos(2p) (±1 cm, point bas aux contacts p = π/2, 3π/2), loc x = 0.012·sin(p) ; `hips` rot y = +6°·sin(p),
  `spine` rot y = -7°·sin(p), `chest` rot y = -7°·sin(p) (torsion monde du chest ≈ -8° par rapport au bassin, opposée au bassin ; la jambe
  gauche avançant, la hanche gauche avance et l'épaule gauche recule) ; légère inclinaison avant `spine` x = 3°.
  **IK analytique de jambe obligatoire** : os thigh/shin de 0.43 m ; pour chaque pied on se donne l'ancrage de cheville cible
  (avance a(p) = ±0.20 sin·, hauteur de la cheville = 0.09 en appui, 0.09 + 0.07·soulevé en transfert), on calcule thigh.x et shin.x par
  la loi des cosinus en tenant compte du rebond de `hips` ; genou plié uniquement vers l'avant ; `foot.x` compense pour que la semelle reste
  parallèle au sol en appui. Critère : par script, min z des os foot dans [-0.005, 0.03] aux frames d'appui ; pas de jambe tendue
  au-delà de 98 % de 0.86 m.
- anim_secondary : bras gauche en opposition à la jambe gauche : `upperarm.L` x = -25°·sin(p) (même convention de signe que thigh.L), coude
  `forearm.x` = 10° + 20°·max(0, signe avant) ; R en opposition de phase (+π). `shoulder` léger (±3°) ; **tête stabilisée** : le chest tourne
  de -8°·sin(p) en y, donc `neck` rot y = +4.5°·sin(p) et `head` rot y = +3.5°·sin(p) (annulation ~100 %, résidu < 1°) ; léger hochement
  `head` x = 1.5°·cos(2p). La main suit le poignet avec un décalage de phase de 0.3 rad.

**Caméras (stage.py)** : `full` et `three_quarter` inchangés (déjà ~80 % de hauteur ; ne pas y toucher sauf éclairage). `face` : stage.py
construit la caméra lui-même pour un rendu 360x360 (ne pas utiliser le ratio de la scène) : objectif 85 mm, capteur 36 mm
(`sensor_fit='AUTO'`), position (0, -0.78, 1.68), regard +Y horizontal, ce qui cadre ~0.33 m de haut, z 1.515 -> 1.845. Aucune épaule
ne doit apparaître. Éclairage : key chaude, rim froid net (détache le pantalon marine), sol/fond un peu plus clair derrière les jambes.

**Rendu** : SSS en Burley (rayon court), pas de bump haute fréquence, pas de volume ni caustiques ; cheveux = spéculaire doux (pas
d'anisotropie coûteuse) ; 24 samples + OIDN restent valables.

## 5. Tâches par agent (critères mesurés à 640x360 pour full/three_quarter, 360x360 pour face)
1. **shapes-body** : corps continu selon les contraintes ci-dessus (capsules, épaules, blouson + ourlet, pantalon, baskets, cheville, poignet, cou).
   Accept. : en `three_quarter` aucune pointe ni fente visibles ; `materials_missing` vide ; silhouette jaune/marine/blanc lisible ;
   personnage >= 290 px de haut en 640x360.
2. **shapes-head** : Head dense (>= 6000 sommets) avec crâne, joues, menton, orbites, arête et pointe du nez, lèvres/creux de bouche,
   oreilles simples ; Eye_*/Brow_*/Hair_* ; publie `ctx.landmarks`. Accept. : dans `face`, tête >= 280 px de haut, on lit nez, bouche, sourcils,
   cheveux en mèches (6 à 8), yeux enfoncés dans les orbites ; origines des Eye/Brow au centre.
3. **anim-locomotion** : marche ci-dessus. Accept. : sheet montre 6 poses distinctes, bassin qui monte/descend, pieds posés (mesure script), boucle f1 = f49.
4. **anim-secondary** : bras/épaules/cou/tête ci-dessus. Accept. : bras opposés aux jambes, tête quasi stable (rot y monde < 1°), aucune main
   dans le pantalon.
5. **materials-skin** : peau SSS Burley chaude, joues rosées, cheveux avec 1 reflet doux, œil à iris/pupille/cornée selon la spec ci-dessus.
   Accept. : en `face` iris et pupille visibles, peau ni plastique ni blanche.
6. **materials-stage** : matériaux outfit avec fallback `cloth` ; caméras (face recalculée) ; lumière (rim, sol plus clair). Accept. : face sans
   coupe ni pointe d'épaule, jambes marine détachées du fond, `materials_missing == []`.
7. **face-expressions** : `jaw_open` (déplacement local autour de `jaw_pivot` : poids = smoothstep de z 1.60 (0) à 1.53 (1), seulement y < -0.02,
   amplitude max 0.4, valeur animée <= 0.25) et `smile` (coins de bouche +0.008 en z, +0.004 en x vers l'extérieur, falloff 0.03 m autour des
   `mouth_corner_*`). Animation : smile tenu ~0.5, micro-ouverture de mâchoire douce. Accept. : le crâne ne se déforme pas, sourire lisible en `face`.
8. **face-eyes** : yeux, `Lid_*`, `Brow_*` : regard stable avec 1 ou 2 changements doux, un clignement dans le cycle (6 frames, f20-f25), sourcils
   légèrement expressifs. Aucune micro-saccade. Accept. : au frame de blink la paupière couvre le globe ; pivots corrects (l'œil ne se
   déplace pas de plus de 1 mm en gaze).

## 6. Réponse au critique
| Point | Décision | Raison |
|---|---|---|
| 1.1 « full 80 % » faux | **Retenu** | Vérifié : full déjà ~80 % ; seul `face` est faux (ratio 16:9 vs 360x360). Stage reconstruit la caméra face ; critères en 640x360. |
| 1.2 Pas d'IK / pieds glissants | **Retenu** | IK analytique de jambe exigée (15 lignes de trigo), critère mesuré par script ; marche en place donc glissement relatif admis. |
| 1.3 Axes d'os | **Retenu** | Torsion = rot y, rebond = loc y, loc z = avant/arrière, amplitudes loco/secondary coordonnées et écrites. |
| 1.4 Yeux trop petits | **Retenu** | Globe r 0.018 (0.036), iris 0.017 de diamètre. |
| 1.5 Sourcils/blink propriété | **Retenu** | Brow_* modélisés par shapes_head, animés par face_eyes seul ; blink via Lid_*. |
| 1.6 jaw_open sans cavité | **Retenu** | Amplitude max 0.4, animée <= 0.25, dents/langue hors périmètre. |
| 2 Ordre de build | **Retenu (déjà fait par le chef)** | + fallback des labels et build en échec si mesh sans matériau. |
| 2 Étiquettes | **Retenu** | Règle `^(cloth|shoe|accent)` + fallback `cloth` ; Brow/Hair/Lash = hair ; Lid = skin. |
| 2 Pivots des yeux | **Retenu** | Origine au centre pour Eye/Lid/Brow ; test bpy fait : la rotation d'objet pivote bien autour de l'origine. |
| 2 Interface bouche | **Retenu** | Cotes figées + `ctx.landmarks`, défauts dans face_*. |
| 2 Shape keys Basis | **Retenu** | Helper défensif dans chaque module. |
| 2 Rig rigide / jonctions | **Retenu** | Recouvrements >= 0.03 m, ourlet sur hips ou bind_weights. |
| 2 Épaules oversize | **Retenu** | x <= 0.19, manches r <= 0.055 / 0.045 / 0.04. |
| 2 Cheveux/Subsurf | **Retenu** | 6 à 8 mèches, subsurf <= 1, rigides sur head, tris < 300k. |
| 2 Rendu (SSS/bruit) | **Retenu** | Burley, pas de bump haute fréquence. |
| 2 Propriété des os | **Retenu** | Amplitudes explicites (chest y -7°·sin, neck +4.5°, head +3.5°). |
| 3 Perfectionnisme coûteux | **Retenu** | Narines = 2 creux, oreilles simples, pas de poignets côtelés/languette/micro-saccades ; liseré corail = 1 volume. |
| 4 Pieds/mains/cou | **Retenu** | Spécifiés comme jonctions prioritaires dans shapes_body. |
| 4 Genou « inversé » | **Retenu** | Genou plié vers l'avant seulement, vérifié par script. |
| 4 Pantalon jaune par défaut | **Retenu** | `cloth_pants` obligatoire pour le pantalon. |
| 4 Contraste marine/fond | **Retenu (adapté)** | Pantalon #2A3A63 + rim + sol plus clair. |
| 4 Proportions tête | **Partiellement retenu** | Tête 0.27 m conservée (squelette fixe) ; lecture stylisée par yeux plus grands, cou court, pas de nouveau squelette. |
| 5 Trois changements indispensables | **Retenus** | Tous intégrés ci-dessus. |
