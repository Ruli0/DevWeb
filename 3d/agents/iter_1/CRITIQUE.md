# CRITIQUE – Itération 1

Fait vérifié sur le code et les rendus iter_0 (full.png 640x360, face.png 360x360, sheet.png).
Ce qui est bon dans DIRECTION.md : Mila/palette/section 5 de cotes unique (cotes quasi compatibles avec skeleton.py : genoux 0.52,
chevilles 0.09, épaules 1.42 vs 1.44, coudes 1.15 vs 1.12, poignets 0.90 vs 0.88, hanches 0.95 vs 0.98 : écarts <= 3 cm, tolérables ;
mais l'architecte doit écrire « articulations = positions du squelette » et pas des cotes concurrentes) ; objectifs d'itération réalistes.

## 1. À ne pas faire
1. **Priorité 1 « full remplit ~80 % » : diagnostic faux.** Sur full.png le personnage va de y≈35 à y≈325 sur 360 = déjà ~80 %
   (add_camera, pad 1.18). Ce qui est vrai : 16:9 laisse ~85 % de largeur vide, et le plan `face` est mal cadré parce que
   `render.add_camera` calcule fov_v avec le ratio de la scène à l'instant du setup (16:9) alors que `face` est rendu en 360x360
   (build_character.py l. 108/116) : couverture réelle ≈ 0.58 m de haut (≈ 625 px/m), d'où la tête petite et les pointes d'épaules
   (z 1.39-1.45) dans le cadre. Alternative : stage.py construit lui-même la caméra face (position/focale calculées pour un carré,
   cadre z 1.52→1.84 ≈ 1100 px/m) et ne touche presque pas à `full`. Critère « >= 1100 px de haut en 1920x1080 » : invérifiable
   (le build rend 640x360) -> remplacer par « >= 290 px de haut en 640x360 ; tête >= 280 px de haut dans face 360 ».
2. **« pieds sans glissement » + rebond du bassin en FK pur** : il n'y a pas d'IK. Baisser `hips` de 2 cm avec jambes tendues fait
   pénétrer le sol ou flotter les pieds. Demander à anim-locomotion de calculer analytiquement thigh/shin (2 os de 0.43 m) pour
   garder la plante au sol (≈ 15 lignes de trigo), sinon retirer le critère. Marche « en place » : le glissement relatif est normal.
3. **Axes d'os mal compris (déjà faux dans le code actuel).** Os verticaux : X local = X monde, Y local = long de l'os (monde Z),
   Z local = monde -Y. Donc : torsion bassin/torse = rotation **y**, pas z (`spine z=` actuel = inclinaison avant/arrière
   d'un lacet... en réalité une bascule latérale/avant selon l'os) ; rebond vertical = `key_loc(y=...)`, pas `z=` (le `z=0.015`
   actuel de `hips` pousse le bassin le long de Y monde, ce qui explique l'absence de rebond sur sheet.png). Le critère
   « ±6° bassin, ±8° chest » est inatteignable si l'agent copie l'existant. À écrire dans FINAL.md.
4. **Taille d'yeux contradictoire** : « grands yeux expressifs » mais globe 0.026 m (iris 0.022). Dans `face` (≈1100 px/m) = 29 px
   de globe, ~6 px de pupille, plus petit que l'ellipsoïde actuel (r=0.017 -> 0.034 de diamètre). Pour un style Pixar-lite :
   globe ~0.034-0.038, iris 0.8 de la cornée visible. Sinon yeux « de poupée de cire » sur le visage de 0.19 m de large.
5. **`brow_up`/`brow_down` en shape keys sur Head alors que `Brow_L/R` sont des objets** (shapes_head) : un shape key de Head ne bouge
   pas un autre objet. De plus CONTRACT/face_expressions interdit de toucher les sourcils (propriété face_eyes). Trancher :
   Brow_L/R sont possédés et animés par **face-eyes** (rotation/location d'objet, origine au centre du sourcil) ; face-expressions
   ne garde sur Head que `jaw_open`, `smile`, `cheek_puff`/`frown` optionnel. Idem `blink` : ne le donner qu'à face-eyes.
6. **Mâchoire `jaw_open` + bouche fermée « fente creusée »** : s'il n'y a pas de cavité (teeth/tongue), jaw_open au-delà de ~0.3
   montre un trou noir/peau étirée. Personne ne modèle dents/langue (materials-skin « dents/langue présents » n'a rien à
   habiller). Alternative : jaw_open max 0.4 d'amplitude, animé seulement par un micro-mouvement ; dents = hors périmètre.

## 2. Pièges d'intégration
- **ORDRE DE BUILD (le plus grave)** : PIPELINE = shapes → materials_skin → materials_outfit → face_expressions → face_eyes.
  Tout objet créé dans face_* (Lid_*, cils, Mouth_*) est ajouté à `ctx.meshes` APRÈS l'application des matériaux : il reste sans
  matériau (gris Cycles par défaut), `materials_missing` non vide. Demandé : l'architecte/orchestrateur déplace `materials_*`
  après `face_*` (face ne dépend pas des matériaux), ordre = skeleton, shapes_body, shapes_head, face_expressions, face_eyes,
  materials_skin, materials_outfit, anim_*. Sinon interdire la création d'objets dans face_*. Pipeline appartient à l'architecte.
- **Étiquettes** : materials_outfit n'a aujourd'hui que cloth/shoe/accent et ignore le reste ; `cloth_pants`, `cloth_shirt`,
  `shoe_sole` -> aucun matériau si l'agent rendu oublie. Fixer la règle : outfit gère `^(cloth|shoe|accent)`, tout label inconnu
  non couvert par skin -> fallback `cloth` (jamais d'objet nu). Brow_* label `hair`, Lid_* label `skin` : à écrire dans FINAL.
- **Pivots des yeux** : `ellipsoid()` met l'origine de l'objet en (0,0,0) monde (sommets déjà décalés). Le face_eyes actuel fait
  `Eye.rotation_euler` : rotation autour de l'origine du monde, pas du globe -> l'œil est balayé de ~2 cm. Le contrat « origine au
  centre du globe » n'est pas tenu par la fonction commune. shapes_head doit créer yeux (et Lid_*, Brow_*) avec `obj.location`
  = centre et sommets locaux (ou `origin_set`), avant `bind_rigid`. Même exigence pour paupières (rotation X autour du centre du globe).
- **Interface bouche/visage non figée** : face_expressions (actuel : seuils z<1.64 et y<-0.02 en dur) travaille sur la géométrie
  que shapes_head réécrit en parallèle. Aucune cote de bouche dans §5 (centre bouche, coins, lèvres, pointe du nez, menton).
  À ajouter : bouche z≈1.585, y≈-0.098, demi-largeur 0.027, lèvre sup. z 1.592, inf. 1.578, pointe nez z 1.638 y -0.118, menton
  z 1.53, y -0.075. De plus shapes_head publie `ctx.landmarks = {...}` (dict de Vector) et face_expressions lit avec valeurs
  par défaut = ces cotes (ctx est un SimpleNamespace, setattr libre). Sans cela, jaw/smile partent dans le mauvais endroit.
- **Shape keys partagés** : `_key()` crée Basis seulement si absent ; si face_expressions échoue, face_eyes (blink) n'a pas de
  Basis. Chaque module doit appeler un helper défensif identique (créer Basis si None). Le contrôle 'face_animated' ne vérifie
  que l'existence d'une action.
- **Rig rigide + « corps continu »** : chaque volume est rigide sur UN os ; marche = torsion chest ±8° / hips ±6° autour de
  hips/spine/chest (pivots 0.95/1.05/1.25) -> fentes visibles entre pantalon/blouson/cou si les volumes ne se chevauchent pas
  d'au moins 3-4 cm et si les jonctions ne sont pas des sphères du rayon des deux côtés. Prévoir : blouson = torse(chest) +
  jupe/ourlet (hips) qui chevauche, ou `bind_weights` sur le blouson (fonction fournie) avec poids sur z 1.0-1.3. Le jaune oversize
  descend sous la taille -> sinon cargo visible à travers.
- **Épaules oversize contre squelette fixe** : upperarm.L part de x=0.19, le torse est r=0.17 : un blouson plus large que
  ~0.20 de demi-largeur entre en collision avec les bras (balancement ±25°). Fixer : torse blouson x ≤ 0.19, manche r ≤ 0.055
  (axe à x 0.19-0.21) ; « manches plus larges » = rayon 0.06 max aux coudes, sinon intersection torse/bras visible en 3/4.
- **Cheveux/Subsurf** : `finish(..., subsurf=1)` rétrécit les plaques minces ; 6-12 mèches = solidify + subsurf 1 maximum, et rester
  rigides sur `head` (head ±3°). 8 s/image : tris < 300k.
- **Rendu** : 24 samples + denoiser OIDN (render.py l.264-268) ; SSS random-walk + cheveux anisotropes + rim = bruit, temps ~x1.5.
  Imposer : SSS en `BURLEY` ou rayon limité, pas de bump haute fréquence (invisible à 640x360), pas de volume/caustiques.
- **Propriété des os** : OK en l'état (loco: root,hips,spine,chest,thigh,shin,foot ; secondary: shoulder.. neck, head). Mais
  « torsion du chest » est demandée à loco et « contre-mouvement de la tête » à secondary : la tête hérite de la rotation du
  chest -> secondary doit compenser avec la valeur de loco (même phase p = 2πi/n, amplitude connue) : écrire les amplitudes dans
  DIRECTION (chest ±8° en y, tête −0.4× en y).

## 3. Perfectionnisme coûteux (invisible à 640x360 / 360x360)
- Narines creusées, oreilles détaillées, rides, pores : face = 1100 px/m au mieux, une narine = 5 px. Garder oreilles simples (une
  coque), narines = 2 petits creux.
- Liseré corail des baskets, poignets côtelés (0.03 m = 3 px en full), languette de basket : un seul volume + 1 matériau suffit.
- Anisotropie fine des cheveux, SSS réaliste, bump du tissu : budget bruit/temps ; 1 spéculaire doux suffit.
- Micro-saccades du regard (≈ 0.3° = < 1 px) : invisible. Garder un regard stable + 1-2 changements.
- Têtes de mèches par agent à 12 objets : 6-8 suffisent.

## 4. Ce que l'architecte ne voit pas / sous-estime
- Sur sheet.png les **pieds sont des ellipsoïdes translucides-gris** détachés des jambes (fin du pantalon à z=0.10 : pas de
  cheville) et les mains flottent : les 3 jonctions (poignet, cheville, cou) sont ce qui ressortira le plus.
- Le plan `face` actuel montre **le cou en cylindre blanc cassé avec bord net** (cou 0.045 vs tête) et des pointes d'épaules en
  bas à gauche/droite ; ce sont les cônes de `limb` (cap_tris=False). Les capsules corrigeront ; attention à limiter l'épaule
  à sphère r≈0.06 en haut du bras pour fermer le trou torse-bras.
- En 3/4 (sheet, 2e vignette) la jambe arrière a un genou « plié inverse » : shin avec x>0 (arrière) uniquement, mais thigh
  oscille ±28° symétriquement : les phases L/R n'ont qu'un pic ; vérifier genou plié en phase de passage uniquement.
- Les bras dans le full ont une couleur jaune-bleu avant même la palette : vérifier que `cloth` (jaune) n'est pas appliqué aux
  jambes (pantalon doit être `cloth_pants` dans shapes_body : à répéter, sinon pantalon jaune par défaut).
- L'éclairage actuel (key froide + fond gris) : la direction ambiance « studio sombre bleu-gris + key chaude + rim froid » =
  contraste faible avec pantalon marine #1F2A44 sur fond bleu-gris : la jambe disparaîtra. Demander à stage.py un rim qui
  détache le pantalon et un fond un peu plus clair derrière les jambes, ou un sol clair réfléchissant.
- Cohérence de proportion : la tête de §1 (0.27 m = 1/6.7) est « réaliste » ; le texte demande une lecture stylisée/« grands
  yeux ». Pour être stylisée il faudrait head=0.25-0.26 de crâne mais cou plus court + yeux plus grands, pas de nouveau squelette.
  Jambes « longues » : entrejambe 0.88 = déjà 49 % de 1.80 ; ne pas demander plus (bones fixes).

## 5. Verdict : 3 changements indispensables avant lancement
1. **Réordonner PIPELINE (materials_* après face_*) et imposer le fallback de label** (cloth_* , shoe_sole, Lid_*, Brow_* ;
   aucun objet sans matériau) ; vérifier `materials_missing == []` dans l'acceptation de chaque agent.
2. **Figer l'interface visage** dans FINAL.md : cotes de bouche/nez/menton + `ctx.landmarks` publié par shapes_head ; origines
   d'objet au centre pour Eye/Lid/Brow ; Brow_* et blink possédés par face-eyes seul ; face-expressions = jaw_open (local),
   smile, frown ; yeux globe ≈ 0.034-0.038 (pas 0.026).
3. **Corriger les faits d'animation et de cadrage** : torsion = rotation y, rebond = key_loc y ; IK analytique de jambe ou
   retrait du critère « sans glissement » ; retirer « full 25 % » (déjà 80 %), remplacer par : caméra face recalculée pour
   360x360 (cadre 1.52→1.84), critères mesurés à 640x360 ; amplitudes loco/secondary coordonnées (chest y ±8°, tête compense).
