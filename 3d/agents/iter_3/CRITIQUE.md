# CRITIQUE – Itération 3 « Mila anime » (agent critique)

Sources lues : CONTEXT, CONTRACT, ORCHESTRATION, DIRECTION it.3, FINAL/CRITIQUE/rapports it.2, code `studio/*.py` + `build_character.py`.
Rendus it.2 regardés : sheet, full, three_quarter, face, clip_full/f_003+f_008, clip_face/f_003+f_008.
**Tests bpy faits** (scratchpad, hors dépôt, personnage complet, Cycles 5.3, 640×360, 12 échantillons) : cel Emission/Lambert + coque inversée
Solidify sur TOUS les meshes (Armature, Subsurf des mèches, shape keys de Head actifs). Images : `scratchpad/{full,three_quarter,face}.png`
(coque) et `fs_*.png` (Freestyle).

## 0. Résultats des tests techniques (réponses a, b, c)

**(a) Cel maison + coque inversée : VIABLE, avec 4 corrections.**
- Emission = mix(ombre, lumière, smoothstep(dot(Geometry.Normal, LIGHT_DIR))) : fonctionne en Cycles 5.3, **aucun bruit**, ~5,3 s/image 640×360 à
  12 éch. (face 2,7 s). Couleur « Standard » = couleur voulue exactement (émission, pas d'éclairage).
- Solidify après Armature (+Subsurf) avec les shape keys de Head : OK (les shape keys s'évaluent avant la pile de modificateurs ; jaw_open/smile
  déforment la coque). Aucun trou visible sur corps, mèches, chaussures ; pas de pic d'épaisseur notable.
- **Piège n°1 (câblage) : la DIRECTION est ambiguë et la lecture naïve donne un personnage ENTIÈREMENT NOIR.** Ma première version (Backfacing →
  émission sombre, sinon transparent) a rendu toute la silhouette noire : avec `use_flip_normals`, la face extérieure de la coque est une face
  arrière, vue de face partout. Le bon câblage : **Backfacing = 1 → Transparent ; Backfacing = 0 → émission sombre** (c.-à-d. on rend les faces
  *avant* de la coque retournée, visibles seulement au bord de silhouette). À écrire noir sur blanc dans l'API de `toon.outline_material`, et
  `thickness` **négatif + offset 1 + flip** a été validé tel quel (coque vers l'intérieur de la normale d'origine vue de la caméra → bord).
- **Piège n°2 (épaisseur) : une épaisseur en mètres ne peut PAS donner « 1-2 px » dans les deux cadrages.** Plan large : ~170 px/m → 2,5 mm = 0,4 px
  (contour quasi invisible sur full.png, constaté) ; gros plan : ~1060 px/m → 1,5 mm = 1,6 px. Il faut une épaisseur dépendante de la caméra :
  `toon.py` enregistre un handler `bpy.app.handlers.render_pre` (et frame_change_pre) qui règle `thickness = px · distance_caméra / focale_px`
  (px ≈ 1,6 en 640×360, scalé en 1080p) sur tous les modificateurs « Outline ». Ça marche dans le process de build actuel (même process que le rendu) ;
  sans changer `build_character.py`. Tel quel : ~0,008-0,010 m en plan large, ~0,0015 m en face.
- **Piège n°3 (couleur d'ombre impossible) : « ombre = base × violet (0.62,0.52,0.82) × 0.80 » ne peut jamais donner B/R ≥ 0.9 sur le blouson
  #D9A21B.** En linéaire le jaune a B≈0,011 ; B·0,82·0,8 ≈ 0,007 contre R ≈ 0,34 : B/R ≈ 0,02 → l'ombre est BRUNE, pas violette (le critère de
  l'item 1 est donc infaisable, et le cahier « ombre violette, pas grise » n'est pas tenu). La multiplication ne teinte que les canaux qui existent.
  Correction : `shadow = mix(base × 0.70, SHADOW_COLOR_violet, 0.35)` avec une constante violette (ex. linéaire (0.28, 0.14, 0.42)) — ou ajout
  additif. Reformuler le critère : **teinte de l'ombre décalée vers le violet (B_ombre/B_lumière ≥ 1.5 ou hue Δ ≥ 25°)**, pas B/R ≥ 0,9.
- **Piège n°4 (ombre qui coupe le visage en deux).** Avec LIGHT_DIR (-0.45,-0.55,0.70), la tête (matériau peau, normales lisses) est coupée en deux
  par un terminateur dur : tout le côté droit du visage + ombre de nez en violet (face.png de test). C'est le défaut (e) en direct : le visage perd
  sa lecture, la moitié du sourire/de l'œil est « dans l'ombre ». Correction : pour les labels `skin`/`hair` de la tête, utiliser une direction
  quasi frontale-haute (ex. (-0.15,-0.80,0.55)) et un seuil plus bas, de sorte que l'ombre ne couvre qu'un croissant sous le menton/côté du nez ;
  `toon.cel(..., light_dir=None)` en paramètre optionnel. Le corps garde LIGHT_DIR global.
- **Freestyle (alternative) : à écarter.** Testé : +60 % de temps (8,9 s vs 5,3 s), épaisseur en px constante (bien), MAIS trace l'horizon du fond
  (ligne parasite à y=105 sur full.png), des lignes de crête dans le visage (trait vertical sur le nez, lignes aux lèvres), et sera instable
  en animation (lignes qui clignotent d'une image à l'autre). Line Art/Grease Pencil : mêmes risques + complexité. EEVEE : changerait tout le
  pipeline (CPU Mesa, éclairage divergent du reste) - hors de question à l'itération 3. **Garder la coque.**
- Points mineurs coque : (i) Denoiser OIDN (activé dans `render.py`) à 12 éch. risque d'adoucir les traits de 1 px : désactiver le denoise pour
  les persos cel ou vérifier ; (ii) la coque s'applique aussi à `Lid_*`/`LidRim_*` (label skin) : les EXCLURE (clog des paupières), ainsi que
  `Mouth_Slit`, sourcils épaisseur ≤ 1 px ; (iii) lignes internes aux jonctions (ourlet du blouson, poignets) : visibles sur le test à y=185 -
  acceptable, voire souhaitable, mais à regarder ; (iv) la coque n'est qu'un modificateur : **absente du .glb** (le `.glb` sera donc sans contour -
  décision à acter, c'est normal) ; (v) ombres portées du décor : le perso émissif ne reçoit AUCUNE ombre/lumière de la scène → critère 6 du CONTEXT
  (« ombres cohérentes ») ne sera tenu pour Mila que par la direction fixe ; l'accepter explicitement ou prévoir un terme « ombre de la fenêtre »
  en it.5-8.

**(b) Propriété de toon.py : pas de conflit de build, MAIS 2 bugs d'intégration réels.**
- Ordre : `toon.py` n'est pas dans PIPELINE, il est importé ; `stage.setup` (dernier) voit tous les meshes. Pas de cycle. L'import avec `try/except`
  est sain **à condition que le fallback soit visible** (sinon materials-skin livre du PBR silencieusement) : logguer `[TOON-FALLBACK] <module>`.
- **Bug 1 : `materials_outfit.SKIN_LABELS = {"skin","hair","eye","teeth","tongue"}` NE CONTIENT PAS `mouth_in`.** Or materials_outfit s'exécute
  APRÈS materials_skin et fait `o.data.materials.clear()` + `append(cloth)` pour tout label inconnu : `Mouth_Cavity` deviendrait un **blouson jaune
  moutarde** dans la bouche. Il faut que l'architecte demande à materials-stage d'ajouter `mouth_in` (et `teeth`,`tongue` y sont déjà) - ou mieux :
  que `materials_outfit` ignore tout label qui n'est PAS `cloth*|shoe*|accent*` plutôt que de le convertir en cloth. À mettre dans DIRECTION.
- **Bug 2 : propriété.** materials-stage possède désormais 3 fichiers (toon.py, materials_outfit.py, stage.py), CONTRACT/ORCHESTRATION disent « UN
  fichier » ; mise à jour de CONTRACT nécessaire sinon l'agent refuse ou le critère « un seul fichier » est violé. De plus, materials-skin
  *dépend* d'une API qui n'existe pas au lancement : livrer d'abord un `toon.py` minimal sur un cube est bien, mais **imposer que l'architecte (ou
  le chef de projet) écrive lui-même le squelette de toon.py avec les 4 corrections ci-dessus avant de lancer les 8 agents** (< 40 lignes ; je l'ai
  essentiellement écrit dans `scratchpad/t1.py`). Sinon 2 agents attendent le 3e.

**(c) Bouche en objets séparés : faisable, mais PAS avec des drivers sur la rotation des objets.**
- **Piège n°5 (point de pivot) :** les objets ont un modificateur Armature (os `head`) ; une `rotation_euler` d'objet tourne autour de l'origine
  de l'objet **fixe dans l'espace du rig au repos**, alors que l'os `head` se déplace/s'incline (rebond, inclinaison 4° demandée). Dès que la
  tête bouge, la mâchoire tourne autour d'un point qui n'est plus le pivot réel : dents inférieures qui glissent hors de la bouche. Il n'existe pas
  d'os de mâchoire (skeleton.py gelé).
- **Alternative robuste (testable, 0 dépendance) :** donner à `Teeth_Lo`, `Tongue` (et `Mouth_Cavity` si elle doit s'ouvrir) une shape key
  `jaw_open` construite avec LA MÊME fonction de rotation autour de `jaw_pivot`, et piloter sa `value` par un driver SINGLE_PROP lisant
  `Head.data.shape_keys.key_blocks["jaw_open"].value`. Les shape keys s'évaluent avant Armature : le pivot suit la tête. Bonus : exportable en
  morph targets dans le .glb (les drivers d'objet ne s'exportent pas ; il faudra de toute façon cuire).
- **Piège n°6 (la shape key actuelle n'ouvre quasiment pas) :** dans `face_expressions.py`, w = smoothstep((1.60−z)/0.07) ; à la lèvre
  (z=1.585) w≈0,12 ; ang = 0,4·0,35·w ≈ 0,017 rad → déplacement de lèvre ≈ 3 mm à jaw_open=1 (≈3 px sur face.png). Le critère « ouverture ≥12 px à
  0,5 » est **infaisable avec cette formule** ; et iter 2 animait 0.04-0.2 (invisibles : cf. clip_face f_003 vs f_008, bouche identique). Il faut
  réécrire le poids : ≈1 sous la lèvre inférieure (z ≤ 1.57), 0 au-dessus de la lèvre supérieure (z ≥ 1.595), angle max ~0,25 rad (≈10-12 mm). Et
  publier **`ctx.landmarks['jaw_max_angle']`** par shapes-head (ou une constante dans DIRECTION) pour que dents/langue/lèvres utilisent le même angle.
- Ouvrir une vraie bouche *dans* Head (boucle de lèvres ouverte) est la tâche la plus risquée de shapes-head : Head est une UV-sphère remappée
  (23 k sommets) ; supprimer des faces au bord interne et créer un bord interne qui ne laisse pas voir à travers → prévoir une **cavité fermée**
  (Mouth_Cavity en poche ouverte vers l'avant) et vérifier de côté. Risque haut ; fallback acceptable : bouche = Head fermé + `Mouth_Cavity` visible
  seulement par la fente creusée (inset), sans dents visibles au repos.

## 1. À ne pas faire

1. **Critères contradictoires dans DIRECTION (d) — à corriger avant lancement.**
   - « Tête ≈ 0,25 m » + « largeur 0,20-0,21 m » + « H/L ≤ 1,05 » : 0,25/0,205 = 1,22. Impossible. (En plus, Head fait aujourd'hui 1,53→1,80 = 0,27
     de haut ; la mesure 1,18 sur face.png comptait cheveux+perspective, pas la géométrie : 0,27/0,204 = 1,32.) Pour H/L ≤ 1,05 avec 0,25 m il faut
     ~0,24 m de large (tête-ballon, c'est le style visé « tête ronde ») ; ou garder 0,205 et descendre à 0,215 de haut (≈1/8,4 : ok chibi-mince mais
     pas 1/7). **Décider : largeur 0,23-0,235, hauteur 0,245-0,25.** Revoir ensuite `KEYS` (profil) et la posture cou/épaules (shapes-body).
   - « Œil ≥ 21 % de la largeur du visage » : globe r 0,024 = 0,048 m ; partie visible ≈ 0,043 m → 0,043/0,205 = 21 % (ok) mais **si le visage passe à
     0,235, il faut r ≈ 0,028** (0,050/0,235). Les deux chiffres EYE_R=0,024 et largeur doivent être liés (`EYE_R = 0.12 × largeur`). Lié aussi aux paramètres
     iris/pupille (0,0145/0,0062).
   - « Yeux ±0,034 » vs « écart entre yeux ≈ 1 largeur d'œil » : à ±0,034 avec r 0,024 l'écart interne est 0,020 m = **0,42** largeur d'œil (yeux
     presque collés, regard louche/« poisson »). Pour 1 largeur d'œil il faut ±0,049 (et sur un visage de 0,235 de large c'est cohérent). Choisir
     ±0,046-0,05, pas ±0,034.
   - « Hauteur d'œil visible/largeur 0,50-0,65 » ET « iris ≥ 55 % de la hauteur visible » ET « paupière sup. couvre 28 % de l'iris » : OK
     arithmétiquement (diamètre d'iris 0,029 > hauteur visible 0,022-0,028 → iris occupe ~100 % de la hauteur : regarde-t-on un iris coupé en haut
     ET en bas ? Oui, c'est le look anime ; prévoir la **sclère visible aux coins seulement**, sinon le « regard posé mi-clos » devient « regard
     assoupi »). Spécifier « sclère visible ≥ 8 % de la largeur de chaque côté de l'iris ».
2. **Critères en pixels sur des images à 640×360 / 360×360 de choses de 4 px.** Sur full.png, la tête fait ~45 px de haut, l'œil ~4 px, la bouche ~6 px :
   les critères « 2 catchlights ≥2 composantes blanches par œil », « trait de cils continu ≥ 80 % », « fente ≥ 40 px » ne se mesurent que sur face.png ;
   écrire « sur face.png uniquement » partout. « Chaussure ≥ 28 px de long » : vue de face = raccourci, prendre three_quarter.png.
3. **« 2 plateaux de luminance dominants, aucune rampe > 15 % »** : le tissu actuel a une trame (`weave`, bruit) et un blouson avec une ombre portée
   par la cellule donnerait 2 plateaux + 1 contour + anti-aliasing : mesure fragile. Remplacer par : « ≤ 3 clusters de couleur sur le blouson (k-means),
   pas de dégradé > 10 % de pixels ». Et **supprimer le bruit/la trame du blouson/pantalon** dans `materials_outfit` (le cel ne tolère pas le bump,
   Emission l'ignorera de toute façon ; coût inutile).
4. **Ne pas demander « 2 niveaux » ET un rim bleu ET une joue rosée ET un contour** sur le même matériau sans définir la priorité** : le rim (0,22) en
   émission pure donnera un liseré clair sur l'ombre ET sur la lumière → 3 niveaux. Restreindre le rim à la zone d'ombre (rim · (1−lit)), ou le
   supprimer pour l'it.3 (le CONTEXT demande « lumière de contour douce » = it.8 au plus tard).
5. **Ne pas tester le cel à `--samples 12` sans désactiver le denoiser** (voir mineurs ci-dessus), ni avec DOF f/4,5 sur face cam (`stage._face_camera`) :
   le flou de profondeur (iris/cils nets mais oreille/cheveux flous) est inutile en cel et crée du bruit : f/16 ou DOF off.
6. **Ne pas imposer « test de contrainte : section d'aisselle dans [0,7 ; 1,3]× repos »** : mesure floue (quel plan de coupe ? quelle section ?) → l'agent
   passera du temps à écrire le script plutôt qu'à corriger. Remplacer par 3 images de pose extrême (bras levé 90° devant, 70° latéral, repos) et
   inspection visuelle.

## 2. Pièges d'intégration

- **materials_outfit/mouth_in** : voir Bug 1. **Labels `shoe_sole`, `cloth_pants`, `cloth_shirt`** existent déjà : toon.cel doit les gérer tous via le
  même chemin ; ne pas laisser `apply_outlines` exclure par `mat ∈ {...}` seulement : les labels sont nombreux (`shoe_sole` etc.).
- **Noms d'objets/ctx** : shapes-head doit créer `Teeth_Up/Teeth_Lo/Tongue/Mouth_Cavity` AVANT face_expressions (ordre PIPELINE OK : shapes_head →
  face_expressions) ; face_eyes aussi lit Head. `Mouth_Slit` est supprimé : face_expressions it.2 et materials_skin it.2 (lignes 237-283, `_lips`
  avec `lipmask`/`mouth`) en dépendent → prévoir que materials_skin ne plante pas si `Mouth_Slit` absent. Le shader `_lips` lit des vertex groups
  `lip_upper/lower` et un attribut `lipmask` : s'ils changent de nom/topologie (ouverture réelle), la peau perd ses lèvres : dire à shapes-head de
  **conserver `lip_upper`, `lip_lower`, `lipmask`** ou de les documenter.
- **Shape keys ↔ drivers ↔ keyframes** : face_expressions it.2 insère des **keyframes** sur `smile`/`jaw_open` (lignes ~75-83) ; la direction dit
  « drivers (jamais de keyframes) » pour les dents. OK mais **ne pas confondre** : les keyframes de valeur restent sur les shape keys de Head
  (source), les drivers seulement sur les objets bouche. L'it.7 pilotera `jaw_open` par le son : prévoir dès maintenant que `jaw_open.value` est
  l'entrée unique.
- **`stage.setup` appelle `apply_outlines` AVANT le handler camera** : le handler doit être enregistré dans toon (idempotent : retirer l'ancien à
  chaque `setup` pour éviter les doublons si `--stills` puis rendu dans le même process).
- **`scene_bounds`** est calculé avant stage : la coque (modificateur) n'affecte pas les bornes ; OK. Mais **le handler `render_pre` a besoin de
  `ctx.cameras`** : le récupérer via `bpy.context.scene.camera`.
- **Armature → Solidify** : si materials-stage ajoute le modificateur Solidify *avant* qu'un autre agent ajoute `Subsurf` (finish() est appelé dans
  shapes_*, donc avant : OK), mais `bind_*` ajoute Armature en premier : l'ordre actuel (Armature, Subsurf, Outline) est correct ; **jamais
  de `bpy.ops.object.modifier_apply`** sur ces meshes.
- **CPU** : coût mesuré ~5,3 s/image 640×360 12 éch. : OK. Le gros plan avec lèvres ouvertes et coque sur 23 k sommets : OK. 8 agents × 3 images
  × ~10 s est acceptable ; ne pas relancer des sheets complets.
- **Régression probable : locomotion/épaules** : réduire les amplitudes de −20 % dans anim_secondary tout en gardant la phase du contrat avec
  locomotion (hips/spine/chest ±7° en opposition avec neck/head) : si anim-secondary ajoute une inclinaison de tête constante z≈4° sans l'annuler
  dans le cycle, le bone `neck` y (−4,5°·sin p) continue de torsionner : le critère « torsion de tête monde ≤ 0,5° » ne tient que si les facteurs
  −6/+7/+7/−4,5/−3,5 restent liés ; avertir l'agent de **ne pas toucher ces coefficients** sans prévenir locomotion.

## 3. Perfectionnisme coûteux (ne se verra pas à 640×360)

- Catchlights, 2 tons d'iris, cils continus, dents inférieures « suivant le millimètre » : visibles seulement en face.png (360 px). Garder pour le
  plan 2, **zéro effort** sur full/three_quarter pour la tête (la tête y fait 45 px : un disque foncé avec 2 points blancs suffit).
- Test de contrainte de section d'aisselle chiffré (voir §1.6) ; tableau de 8 mesures locomotion (garder 3 : glissement pied, pénétration sol, saut de boucle).
- Rim lumineux, joue rosée « fixe » : invisibles en plan large ; ne pas prioriser avant la bouche et le contour.
- Langue visible : au gros plan, bouche ouverte ≤ 12 mm : la langue est un détail de 3 px. Un rose plat sous les dents suffit.

## 4. Ce que l'architecte ne voit pas / minimise (images it.2)

- full.png : le **bas du pantalon n'est pas seulement évasé : il paraît bleu pâle/translucide et brumeux** (reflet de sheen + Fresnel, f_003/f_008
  « bas de jean laiteux ») ; le cel Emission règle ça (plus de sheen), à noter comme gain attendu, pas à corriger séparément.
- full.png/f_003 : **épaules en « pastilles »** au-dessus des manches (bosse nette au sommet du bras, x≈290/355, y≈100) : un renflement circulaire, pas un
  deltoïde ; la coque noire va souligner cette bosse. À corriger dans shapes-body (priorité avant le contour).
- three_quarter.png (frame 12) : **jambe arrière croisée devant la jambe avant**, les deux chaussures se chevauchent (x≈310-340, y≈315-335) avec la
  languette corail visible → posture de pas à vérifier, et le contour aggravera l'illisibilité des pieds qui se superposent. La critère
  « sans jambe croisée » doit être testé sur 3 frames, pas 1 sur 6.
- sheet.png ligne 2 : **bras presque rigides, symétriques, collés au torse** sur 5 phases sur 6 (mêmes poses) ; l'animation de bras semble très
  amortie : « amplitudes −20 % » + « shoulder ≤ 2° » va l'aplatir encore plus. Risque : Mila « robot » ; garder le bras légèrement fléchi et décalé
  du torse plutôt que réduire l'amplitude.
- face.png / clip_face : **le visage n'a aucune expression d'une frame à l'autre** (f_003 vs f_008 : bouche identique à 1 px près) ; le sourire
  smile=0,55-0,65 ne se voit pas. Le sourire en coin (smirk) exige d'abord de **déplacer les coins** (≥ 5 mm à smile=1) et de remonter le bas des
  yeux (joues) — sinon le critère « coin gauche ≥ 4 px plus haut » à 1060 px/m = 3,8 mm : atteint seulement si smirk=0,4 déplace de ≥ 9 mm (le key
  actuel déplace de 10 mm à smile=1 → 4 mm à 0,4 : limite).
- face.png : les **yeux sont très écartés et la distance œil-sourcil est grande** ; les sourcils sont des pavés plats sans forme ; l'expression
  « cool » repose sur sourcils bas + paupière mi-close : ne pas laisser face-eyes seul sur ce point.
- face.png : le **cheveu est un bonnet lisse** (casque brillant) avec une raie : le cel va en faire un aplat marron + une barre de lumière ; prévoir
  2 valeurs de cheveux (mèches) sinon « bonnet de bain » : au moins une ombre de mèche suffit (materials-skin `_hair`).

## 5. (e) Risque style anime vs expression : mitigations

- Contour qui bouche les yeux : exclure `Lid_*`, `LidRim_*`, `Eye_*`, `Mouth_Slit` de la coque ; sourcils : épaisseur de coque ×0,6. Le contour des
  paupières doit venir du **LidRim noir** (mesh, face-eyes), pas de la coque.
- Ombre sur le visage : lumière dédiée tête (§0 piège 4). Sous le nez et sous le menton uniquement ; jamais sur l'œil (yeux déjà plats).
- Teintes : ombre de peau = peau × 0,85 + rose-violet (0.55,0.30,0.45), pas la violette froide du blouson, sinon visage « cadavérique »
  (visible sur mon test : joue droite mauve-grise).

## 6. Verdict : 3 changements INDISPENSABLES avant lancement

1. **Écrire `toon.py` (squelette fonctionnel, ≤ 40 lignes) AVANT de lancer les agents, avec les corrections validées** : (i) coque : Backfacing=1 →
   Transparent / 0 → émission sombre, flip + thickness négatif ; (ii) épaisseur par caméra via handler `render_pre` (~1,6 px) ; (iii) ombre = mix vers
   constante violette (pas multiplication) + direction de lumière tête dédiée ; (iv) exclure Lid*/LidRim*/Eye*/Mouth* de la coque ; (v) ajouter `mouth_in`
   à `materials_outfit.SKIN_LABELS` (ou règle « ignorer tout label non cloth/shoe/accent ») ; (vi) mettre à jour CONTRACT : materials-stage
   possède 3 fichiers.
2. **Rendre cohérents les chiffres de la tête et des yeux** (voir §1.1) : largeur 0,23-0,235 / hauteur 0,245-0,25 (H/L ≈ 1,05), `EYE_R` ≈ 0,12×largeur
   (≈0,028), yeux à ±0,047 ; critères mesurés **sur face.png seulement**, pas sur full.
3. **Bouche : shape keys partagées (pas de drivers sur rotation d'objet) et refonte des poids de `jaw_open`** : `Teeth_Lo`/`Tongue` reçoivent une shape
   key `jaw_open` (même formule, `jaw_max_angle` publié dans ctx.landmarks) pilotée par driver sur la valeur de la key de Head ; poids de mâchoire ≈1 sous
   la lèvre inférieure, angle max ~0,25 rad (≥ 10 mm d'ouverture à 1,0) ; conserver `lip_upper/lip_lower/lipmask` ; fallback prévu si l'ouverture
   réelle dans Head échoue (inset + cavité).
