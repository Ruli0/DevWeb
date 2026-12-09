# Itération 4 – DIRECTION (architecte) : Mila = vrai rig Spring (CC-BY)

Tout ce qui suit est MESURÉ sur `assets/spring_dl/spring/spring/spring.blend` (Blender 5.3.1 headless, 4 coeurs CPU, 15 Go RAM,
scripts désactivés). Scripts d'exploration : `/tmp/claude-0/s/768850255363/scratchpad/ex*.py` (jetables, non versionnés).

## 1. FAITS

### 1.1 Contenu, rendu, coût
- Scène : 1 scène, 0 lumière, 0 caméra, monde « World », moteur Cycles, fps 60 (à forcer à 24). Taille réelle du perso : **z 0 → 1,37 m**
  (une fillette, pas 1,8 m), face à **-Y**, gauche = **+X** (`hand_ik_ctrl_L` x=+0,389).
- Collections (flag `hide_render` DÉJÀ correct dans le fichier, rien à basculer) :
  `spring.rig` (armature `RIG-Spring` + sous-collections widgets/lattices/mesh_def_cages/helpers/helper_rigs/hair_sim : toutes hide_render=True),
  `spring.geo.head` (tête, bras/mains `GEO_spring_arms`, yeux, gencives, dents : rendus), `spring.geo.eye_transparent` (cornées, rendues ; hide_viewport=True mais OK au rendu),
  `spring.geo.clothes` (13 objets : `GEO-spring_jacket`, `GEO-spring_pullover`, `GEO_spring_scarf`, `GEO_spring_pants(+_stitches,_button)`, `GEO_spring_boots.l/.r(+stitches)`, `GEO_spring_hairband_*`, `GEO_spring_jacket_stitches` : tous rendus),
  `spring.geo.hair_particles` (émetteurs : cheveux, tresses, queue de cheval, mèches, sourcils, cils ; rendus, hide_viewport=True), `spring.geo.hair_proxy` (6 meshes proxy, hide_render=True : ne pas les montrer).
- Cheveux/fourrure = **systèmes de particules HAIR** (head : 5 systèmes, 500-4000 enfants ; pull, veste, bottes, écharpe : fuzz 200-13000 particules). Se rendent correctement (rendu test : visage + plan large OK, pull rouge usé, écharpe, bottes, jean).
- Rendu mesuré (Cycles CPU, denoise, `bpy.data.libraries.load` de CH-spring dans scène vide + soleil + monde) :
  - 640x360 : 16 spp = 21,9 s ; 48 spp = 22,7 s (coût FIXE ≈ 21 s = construction scène/BVH des particules ; l'échantillonnage est quasi gratuit à cette taille).
  - 1920x1080 : 24 spp = **48,7 s** ; 64 spp = **80,8 s** (≈ 29 s fixes + 0,8 s/spp). Estimation 3840x2160 : ≈ 4x les termes par-pixel, soit ~3 min à 24 spp.
  - **RAM pic 6,5 Go (640x360) à 7,8 Go (1080p)** : UN SEUL rendu à la fois sur cette machine (la file « 2 rendus » du CONTRACT est dangereuse : 2 x 7,8 Go > RAM libre).
  - Particules coupées (`show_render=False` sur tous les PARTICLE_SYSTEM) : 640x360/16 spp = **8,3 s** et RAM **3,1 Go**. Les particules coûtent donc ~13,6 s et ~3,4 Go par image : levier majeur (LOD : fuzz du pull/bottes OFF au-delà de 3 m, enfants réduits).
  - Évaluation de la pose (depsgraph) : 0,18 s par changement de pose ; ouverture/append : 3,4 s ; première évaluation 0,34 s.
  - Budget animation à 1080p/24 spp : 49 s x 24 i/s = ~20 min par seconde de film (rendu « sur 2 » = 12 images uniques/s : ~10 min/s). Un film de 30 s ≈ 5-10 h CPU : à planifier it.8.
- Matériaux : 28, images : 35, **toutes externes** (`maps/…`). Après append elles pointent en chemin absolu vers `assets/spring_dl/…/maps/` et sont toutes trouvées (0 manquante) : ne jamais déplacer le dossier `assets/spring_dl`.
- Les deux vêtements `jacket` (z 0,51-1,05) et `pullover` (z 0,76-1,07) sont tous deux visibles ; le rendu plein pied montre une tunique rouge-orange, écharpe marron, jean, bottes. Quel objet donne le rouge à vérifier en it.4 (masquer l'un, comparer).

### 1.2 Pose / animation (noms exacts, vérifiés par déplacement mesuré)
- Armature `RIG-Spring` : 2259 os BlenRig, 0 animation de corps. L'action `RIG-SpringAction` (1 image, 4196 fcurves) est l'état de repos : **la retirer (`rig.animation_data.action=None`) ou la remplacer par une action neuve avant de poser** (précaution ; effet sans retrait non mesuré).
- **Commutateurs IK/FK = propriétés personnalisées des os `properties_*`** : `pb['properties_arm_L']['ik_arm_L']` (idem `_R`), `pb['properties_leg_L']['ik_leg_L']`, `pb['properties_torso']['ik_torso']`, `pb['properties_head']['ik_head']`. **Convention BlenRig inversée : 0.0 = IK, 1.0 = FK** (mesuré : bras/jambes à 0 = IK ; torse et tête à 1 = FK par défaut). Autres : `hinge_arm_L`, `toon_arm_L`, `properties_head['look_switch']` (=3), `hat_free`, `HAIR_SIM_ACTIVE`(=0).
- **Racine** : `master` (sans parent, XYZ) = déplacement global ; `master_torso` (XYZ) = bassin/torse.
- **Torse** (FK par défaut) : `torso_fk_ctrl`, `torso_ik_ctrl`, `torso_inv_ctrl`, `spine_1..4_ik_ctrl` (XZY).
- **Tête/cou** : `head_fk` (ZXY), `head_ik_ctrl` (XZY), `neck_fk_ctrl` (YXZ), `neck_ik_ctrl`.
- **Bras IK** : `hand_ik_ctrl_L/R` (ZYX) + `elbow_pole_L/R` (QUATERNION) ; **FK** : `arm_fk_*` (ZXY), `forearm_fk_*` (YZX), `hand_fk_*` (XZY) ; épaules `shoulder_L/R` (XYZ), `shoulder_rot_*`.
- **Jambes IK** : `foot_ik_ctrl_L/R` (XZY), `knee_pole_L/R` (QUAT), `foot_roll_ctrl_L/R` (roulis), `toes_ik_ctrl_L/R` ; **FK** : `thigh_fk_*`, `shin_fk_*`, `foot_fk_*`, `toe_*_fk_*`.
- **Mains** : `hand_close_L/R` (QUAT, échelle Y pilote l'action `zrig_hand_close`, poing), `fing_spread_L/R` (écartement), doigts `fing_{ind,mid,ring,lit,thumb}_ctrl_L/R` et `_2/_3/_4_*`. Jeu de vérif : 5 doigts par main, geo `GEO_spring_arms`.
- **Regard** : os `look` (ZXY, enfant de `look_mstr`) = cible unique à 0,55 m devant le visage ; `look_L/R`, `eye_ctrl_L/R` (XZY) = cibles par oeil ; `look_mstr` suit corps/torse/tête par 3 Copy Transforms. Axes locaux retournés : `look` local +X = monde -X.
- **ATTENTION axes locaux** : les os de contrôle ont des axes locaux roulés (ex. `hand_ik_ctrl_L` local (0,0.1,0.1) a déplacé la main de (0.389,0,0.815) à (0.415,-0.001,0.676) ; `master` local +X = monde -X). Poser par position MONDE (`pb.matrix` / convertir via `bone.matrix_local`), jamais en valeurs locales devinées.
- **`rotation_mode` PILOTÉ par driver** (`ROT_MODE` sur l'os) : ne jamais l'affecter ; écrire `rotation_euler` ou `rotation_quaternion` selon le mode existant, ou changer `pb['ROT_MODE']`.
- **Actions utilisables** : aucune marche ni pose de corps (les 25 actions sont `zrig_*` = actions câblées dans des contraintes ACTION : NE PAS TOUCHER/ASSIGNER). Seule utile : **`Spring.facials_spread`** (914 fcurves, fake user) = **bibliothèque de poses faciales à 27 marqueurs** (frame 1 Relaxed ; 2-4 Smile 1-3 ; 5-7 Laugh 1-3 ; 8-9 Smug ; 10-11 Skeptical ; 12-14 Serious ; 15-18 Angry ; 19-21 Surprised ; 22-24 Sad ; 25 Squash ; 26 Blink ; 27 Symmetry), os `mouth_corner_L/R`, `mouth_main`, `eyelid_*_ctrl_*`, `tongue_3_ik`, `maxi`, `mouth_mstr_ctrl`… À appliquer en évaluant les fcurves à la frame du marqueur puis en les écrivant sur les os. **Marche, saisie, assise : à créer** (poses sur contrôles IK + `master`).
- Pas de cheveux dynamiques par défaut : `HAIR_SIM_ACTIVE=0`, cloth des 2 `SIM-Hair_sim.*` en `show_render=False` (cheveux suivent l'armature, pas de simulation → 0 risque de cache).

### 1.3 Bouche / parole (mesuré, déplacement d'os → déplacement de sommets)
- **Mâchoire** = `mouth_ctrl` **location locale Z négative, limitée à ±0,04 m** : -0,04 ⇒ dents du bas -31,7 mm, tête jusqu'à 48 mm sur 25 200 sommets. (La rotation de `mouth_ctrl`/`mouth_main` n'a AUCUN effet ; `JAW_ROTATION=45` est une propriété interne.) Y de `mouth_ctrl` : <1 mm, inutile.
- **Lèvre basse / U-M** : `mouth_low_ctrl` location Y (limite ±0,02 ; pilote `zrig_U_M`) : 0,015 ⇒ 7,5 mm max (lèvre qui avance/rentre : O/U vs M/B/P). `mouth_up_ctrl` idem côté haut.
- **Commissures** : `mouth_corner_L/R` location X (-0,08…+0,02 : étirer/serrer, I/E vs O/U), Z (-0,032…+0,05 : sourire/moue), Y (-0,04…+0,045 : avant/arrière) ; 0,02 ⇒ 18-19 mm. Actions câblées `zrig_mouth_corner_*`, `zrig_mouth_frown`.
- **Langue** : `tongue_3_ik` (+ `tongue_1_fk`, `tongue_str`), os dédiés ; dents `GEO_spring_teeth_*`, gencives, intérieur `MAT_spring.head.mouth_inside` présents.
- **Paupières/clignement** : `eyelid_up_ctrl_L/R` (Z -0,01 ⇒ 7 mm) ; clignement complet = marqueur 26 `Blink`.
- `head_fk` porte des curseurs `mouth shape`, `smile lines`, `cheek lines`, `cheek up`.
- **Synchro audio** : FAISABLE sans TTS ni réseau. `numpy` 2.5.5 et `ffmpeg` présents (mp3→wav). Pas d'audio fourni (CONTEXT : fichier utilisateur 3-6 s, wav/mp3 ; son de test synthétique en attendant). Visèmes simplifiés recommandés : A (ouvert), E/I (large), O/U (arrondi), M/B/P (fermé, lèvres pincées), F/V (dents/lèvre basse), repos. Pilotage : enveloppe RMS (fenêtre 1/24 s, lissage) → `mouth_ctrl` Z ; centroïde spectral / rapport de bandes → classe de voyelle → `mouth_corner_*` X et `mouth_low_ctrl` Y ; creux d'énergie → M/B/P fermé. Un outil de phonèmes (Rhubarb) n'est pas installé : option, github.com est autorisé mais risque binaire + licence → hors chemin critique.

### 1.4 Drivers et scripts désactivés
- 1704 drivers sur `RIG-Spring` (+ 598 sur shape keys, 0 matériau/nodegroup) : MAX 1162, SCRIPTED 528, AVERAGE 14 ; sur shape keys SCRIPTED 115.
- **Tous les SCRIPTED du rig sont des expressions simples** (`var1 - var2`, `max (var1,var2) - var3`, `radians(...)`…) évaluées par le moteur d'expressions simples de Blender, **sans auto-exécution** : `is_simple_expression` vrai pour 100 %, 0 import/bpy/nom interdit.
- Cibles de variables non résolues : **3 sur 3302** : `RIG-Spring.pass_index` (sans effet visuel) et `hide_viewport` des deux `SIM-Hair_sim.*` (variable `HAIR_SIM_ACTIVE`, sans effet au rendu). **Rien de cassé en pratique.**
- `generate_customprops.py` (texte du .blend, 65 978 car.) : handlers d'auto-masquage des os (`bone_auto_hide`) → purement UI, inutile en headless. Aucune fonction de driver ne dépend de lui. Ne pas l'exécuter.
- Piège connu : `use_scripts_auto_execute=False` suffit ; ne pas le réactiver.

### 1.5 Importer Mila dans la scène du café
- **Append** (mesuré OK) : `with bpy.data.libraries.load(SRC, link=False) as (s,d): d.collections=['CH-spring']` puis `scene.collection.children.link(c)` : 3,4 s, 543 objets (3 armatures : `RIG-Spring`, `ponytail_rig`, `side_hair_rig`), 25 actions, 1704 drivers conservés, textures retrouvées, rendu correct. À privilégier (le **lien/override** du ReadMe exige save+reload pour scripts : inutile ici et la pose d'override complique `pose.py`).
- Au retrait de l'action de repos ; fps scène 24 ; positionner `master` (pas l'objet armature) pour placer Mila, ou parenter l'objet `RIG-Spring` à un Empty « MILA_ROOT ».
- Sans `read_factory_settings` : le .blend du café sera construit à part ; Mila est appendée dans un build script (`import_spring.py`) à chaque rendu (pas de .blend intermédiaire lourd : le fichier source fait 426 Mo).
- Attribution obligatoire au générique : « Spring Rig (CC-BY) Blender Foundation | studio.blender.org » (+ auteur du rig du serveur, §1.6).

### 1.6 Serveur : rigs masculins CC-BY (pages `studio.blender.org/characters/<nom>/`, vérifiées par curl)
| Personnage | Licence | Taille | Blender | Téléchargement sans compte | Rendu test 640x360/16 spp |
|---|---|---|---|---|---|
| **Einar** (`/einar/v1/`, 14 déc. 2022, Demeter Dzadik) | CC-BY | **553,0 Mo** (zip 579 834 421 o, `einar_release_v1.blend`) | 3.5+ | **OUI** : `GET /download-source/files/41/419e83fb…/419e83fb75f30b989adf7920dec7a21c.zip` → 302 → 206/200 vérifié (téléchargé en 40 s) | 20,7 s ; s'ouvre en 5.3 ; vieil homme réaliste barbu, bonnet, veste, **bras robotique**, sacoche ; rig CloudRig 799 os ; cheveux en courbes ; 915 drivers scriptés dont **7 non simples** (helpers turntable/caméra, sans effet) ; 13 poses de visage + actions de bouche |
| **Phil** (`/phil/v1/`, 23 nov. 2021, Sprite Fright) | CC-BY | **14,4 Mo** (15 081 086 o, .blend zstd) | 3.0-3.6 | **OUI** : `/download-source/files/c1/c1a19179…/c1a19179f6136a2f8c7b802d1201ea3b.blend` (téléchargé) | 9,1 s ; s'ouvre ; **gros bonhomme cartoon** (t-shirt Union Jack, short en jean, tongs), 1,48 m, CloudRig 1383 os, 1120 drivers scriptés tous simples, actions de bouche (`JawOpen+Lips…`) et 7 poses de visage |
| **Vincent** (`/vincent/v2/`, 2 janv. 2023, Beau Gerbrands) | CC-BY | non affichée | 3.4 | **NON** : bouton « Login to Download » (BlenRig) | non testé |
- Non vérifiés : Rex, Victoria (listés sur la page des personnages, hors demande).
- **Recommandation serveur** : **Einar** pour la crédibilité « serveur » (humain adulte), mais style réaliste/sale + 553 Mo + bras robot à cacher (`einar.geometry.arm`) : écart de style avec Spring (cartoon doux) à compenser par l'éclairage/colorimétrie ; **Phil** en plan B (même univers cartoon, 14 Mo, mais silhouette/tenue peu « serveur », chemise à substituer). Décision au démarrage de l'it.6 après essai de rendu en lumière café. Mentions de licence à ajouter au générique pour celui retenu.

## 2. PLAN PAR ÉTAPES
- **It.4 – Mila Spring posée, 3 vues, éclairage de soirée** (cet itération).
- **It.5 – Café** : décor (comptoir, tables, baies, ambiance soirée), Mila posée assise/debout dedans, 3 caméras, lumières pratiques.
- **It.6 – Serveur** : import Einar (ou Phil), habillage/retrait bras robot, pose, accord colorimétrique avec Spring.
- **It.7 – Animation** : marche (IK pieds + `master`), parole (visèmes), saisie/tendre un objet (main IK + `hand_close`), clignements, regard `look`.
- **It.8 – Plans + rendu final** : montage des plans, rendu 1080p ~24-32 spp sur 2 sur 1, mux audio ffmpeg, générique CC-BY.

## 3. IT.4 : RÉPARTITION DES AGENTS (1 fichier chacun, tous dans `3d/studio_spring/`, nouveau paquet)
Réutiliser de `pipeline/render.py` : logique de `add_camera` (TRACK_TO, DOF, `pad`) et `configure_render` ; NE PAS importer `studio/*.py` (obsolètes). `build_spring.py` (chef de projet/architecte, hors agents) = orchestrateur : `import_spring.append()` → `pose.apply()` → `lighting.setup()` → `face_speak.rest()` → 3 caméras → rendu.

| Agent | Fichier | Responsabilité it.4 |
|---|---|---|
| import | `studio_spring/import_spring.py` | `append_spring(scene)->SimpleNamespace(rig, geo, hair_objs, bounds)` ; retire l'action de repos ; fps 24 ; applique LOD particules (`set_particle_lod(level)`) ; vérifie `hide_render` des collections ; compte des drivers non résolus (doit être 3) ; cache `hair_proxy` et `rig.*` |
| pose | `studio_spring/pose.py` | helper `set_bone_world(rig, bone, matrix)` (axes locaux roulés) ; `IK/FK` via `properties_*` ; poses nommées `idle_stand`, `three_quarter_lean`, `hand_on_chin` ; regard sur la caméra via `look` ; mains détendues (`hand_close` ~) ; garde-fous (pas de pénétration pull/écharpe visibles) |
| lighting | `studio_spring/lighting.py` | éclairage de SOIRÉE : clé chaude (lampe/tungstène ~2700-3200 K) latérale, rim bleu froid de fenêtre, remplissage faible, monde sombre bleu-violet, quelques bokeh pratiques ; vue AgX ; 3 caméras (plein pied, 3/4, gros plan visage) avec les focales de `render.py` ; fonction `setup(scene, bounds)` et `render_views(out_dir, preset)` |
| face | `studio_spring/face_speak.py` | `FACE_POSES` depuis `Spring.facials_spread` (marqueurs → valeurs os) ; `apply_pose(rig, name, w)` ; `set_viseme(rig, v, w)` pour A/E/I/O/U/M/FV/rest ; `rest()` = Relaxed+léger sourire ; test de 8 visèmes sur 8 images 640x360 gros plan. (Audio→visèmes = it.7 ; en it.4 seulement la table visème→os.) |
| QA | `studio_spring/check_spring.py` | `--check` rapide sans rendu : append OK, 3 drivers non résolus max, objets rendus attendus, hauteur 1,37±0,05 m, pose appliquée (déplacement de `hand_def_L` > 5 cm vs repos), jaw open 31±5 mm à -0,04 |

Chaque agent : rapport `agents/iter_4/reports/<agent>.md`, ne modifie QUE son fichier, preuve visuelle obligatoire (3 images regardées). Un seul rendu simultané (RAM).

## 4. CRITÈRES MESURABLES (it.4)
1. `python studio_spring/check_spring.py` retourne 0 en < 30 s, sans rendu.
2. Append : ≤ 5 s ; 0 image manquante ; drivers non résolus = 3 exactement (listés) ; aucun objet `hair_proxy`/`rig.*` rendu.
3. Rendu 3 vues (plein pied, 3/4, visage) à 1280x720, 32 spp, denoise : **≤ 70 s par vue** (cible : < 45 s avec LOD), **pic RAM ≤ 6 Go**, bruit résiduel visible nul au Read (pas de « sel et poivre » comme `out/spring_test_face.jpg`).
4. Visage vu en 85 mm : iris verts nets, 2 yeux avec reflets cornée, sourcils/cils présents, cheveux sans transparence noire, pull/écharpe/boots texturés.
5. Pose : mains ≠ T-pose (écart main-hanche > 10 cm vs repos), pieds au sol (z pieds 0 ± 1 cm), pas d'interpénétration visible bras/pull ; regard vers la caméra (pupille décentrée < 15 % du rayon oeil).
6. Éclairage soir : histogramme moyen de luminance 0,10-0,30 ; rapport clé/remplissage ≥ 3:1 ; teinte clé > rim (R > B sur la joue éclairée), visage lisible (pas de noir pur > 5 % sur la peau).
7. 8 visèmes distincts : écart de position bouche (dents du bas / commissures) entre visèmes mesuré ≥ 3 mm ; `M` ferme (dents du bas ≈ haut ≤ 2 mm).
8. Mention CC-BY dans `out/…/credits.txt`.

## 5. RISQUES (classés)
1. **RAM/temps** : 7,8 Go à 1080p ; particules = 62 % du temps fixe : un seul rendu à la fois ; LOD fuzz obligatoire ; 20 min de calcul par seconde de film à 1080p/24 spp : ajuster longueur/qualité/rendu « sur 2 ».
2. **Axes locaux/IK** : poser par valeurs locales casse (mesuré) ; tout passer par positions monde ; `rotation_mode` piloté par driver, ne jamais l'écraser.
3. **Action de repos** `RIG-SpringAction` et actions `zrig_*` câblées : ne jamais les assigner ; retirer l'action de repos avant keyframing ; slots d'action Blender 5 (utiliser les helpers existants, pas `action.fcurves`).
4. **Parole** : mâchoire = loc Z (pas rotation) ; limites ±0,04 m : saturer proprement ; pas d'audio fourni, pas de TTS : prévoir un son de test synthétique ; les visèmes vocaliques par heuristique spectrale seront approximatifs (acceptable, vérifiable image par image).
5. **Dépendances fichier** : 426 Mo + textures absolues dans `assets/spring_dl/` (gitignoré) : si le dossier est déplacé/absent, tout casse ; documenter dans `check_spring.py`.
6. **Écart de style serveur** : Einar réaliste (553 Mo, Blender 3.5, CloudRig différent de BlenRig : poses/visage à refaire séparément, 7 drivers non simples ignorables) vs Spring cartoon ; Vincent exige un compte (exclu) ; mention de licence à chaque personnage ; Phil trop atypique.
7. **Vêtements en pose** : pull/veste/écharpe suivent par `MESH_DEFORM` + shape keys pilotées : poses extrêmes (bras levés) peuvent traverser ; limiter les amplitudes et vérifier en 3/4.
8. **Cheveux** : pas de simulation (cloth désactivé) : bruit/flou de mouvement non cohérent entre images au rendu animé (particules stables car suivent les os) à valider en it.7 sur 24 images.
