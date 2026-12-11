# CRITIQUE it.4 (rig Spring) - ce que l'architecte NE doit PAS demander

## Faits vérifiés par le critique
- Machine : 15 Go RAM total, 12 libres, 0 swap, 4 coeurs. Un rendu = 6,5-7,8 Go => 2 rendus simultanés = OOM garanti.
- `spring_test_face.jpg` : fond NOIR (pas de monde/lumière), bruit sel-et-poivre massif sur peau ET cheveux (16 spp), pas de reflet cornée visible. Le critère 4 est donc loin d'être atteint.
- Licences : le zip ne contient AUCUN fichier de licence/crédit (44 entrées : 1 .blend + 34 images + dossiers). `maps/` = 16 `char/spring/maps/TEX_spring_*` (originaux Blender Studio, CC-BY) ; 15 `maps/fabrics/*` (noms type textures.com/Poly Haven, SOURCE ET LICENCE NON VÉRIFIABLES localement) ; 2 `maps/grunge/*` (idem) ; 1 `maps/hdri/rocky_ridge_2k.hdr` (nom Poly Haven = CC0, non vérifié). Le CC-BY du perso est affiché sur la page studio.blender.org, pas dans le zip : copier la mention de la page dans `credits.txt`.

## 1. Faisabilité (8 critères, 5 modules)
- Trop pour une itération : 5 modules + `build_spring.py` + QA. Réaliste : import + pose statique `idle_stand` + éclairage + 3 caméras + `check_spring.py`. `face_speak` limité à `apply_pose` (marqueurs) ; la table de 8 visèmes et sa mesure en mm = it.7.
- Critère 3 inatteignable tel quel : RAM <= 6 Go à 720p/32 spp (mesuré 6,5-7,8 Go sans LOD) ; exiger LOD particules ET mesurer, sinon relâcher à <= 8 Go. Critère 5 « pupille décentrée < 15 % » : non mesurable simplement, remplacer par un Read visuel. Critère 6 (luminance 0,10-0,30, rapport 3:1) : à mesurer sur le PNG, OK mais subordonné à l'éclairage réel ; critère 7 (visèmes >= 3 mm) : reporter.
- Ne PAS demander plus de 3 images de rendu par agent et par cycle (21 s fixes chacune).

## 2. Animation du rig : ordre sûr
1) Retirer `RIG-SpringAction`, lire `pb['ROT_MODE']`, ne jamais écrire `rotation_mode`. 2) Pose STATIQUE uniquement : `master` (déplacement), `hand_ik_ctrl_*` en position monde (convertir via `bone.matrix_local`, axes roulés), jambes laissées en IK (0.0 = IK, inversé), torse/tête FK (1.0). 3) Vérifier par `pb.matrix` mesurée, jamais par valeurs locales. 4) Marche = it.7 après pose OK, d'abord cycle 2 poses clés (contact/passing) sur `foot_ik_ctrl` + `master`, puis interpolation. Ne pas demander de bras levés/assise en it.4 (vêtements MESH_DEFORM traversent).

## 3. Coût rendu final
Mesuré 1080p : 49 s (24 spp), 81 s (64 spp) ; les 21 s de particules ne se mutualisent pas (armature animée => BVH refait par image). 180 images totales = 90 uniques « sur deux » : 24 spp = 1,2 h ; 64 spp = 2 h ; avec LOD (-13 s) ~0,9 h. 180 images uniques : 2,5 h / 4 h. Ajouter ~30 % pour 3 plans à compositions différentes et re-rendus d'erreurs : budget réaliste 3-5 h CPU, un seul process. Interdire 4K (~3 min/image => 9 h).

## 4. Licences / serveur
- Générique : « Spring - Blender Foundation | studio.blender.org | CC-BY 4.0 » + rig/auteur ; vérifier la page d'auteur avant it.8. Inclure aussi les crédits tiers des fabrics/HDRI si on les garde : sinon NE PAS utiliser le HDRI du zip (le café aura le sien).
- Serveur : Einar (553 Mo, Blender 3.5, CloudRig, style réaliste, bras robot) = risque de style et d'espace disque ; Phil (14 Mo, CC-BY) est le choix pragmatique. Décider en it.6, jamais télécharger Einar en it.4. Aucun nouveau téléchargement en it.4.

## 5. Corrections CONTRACT
- Remplacer « file d'attente à 2 rendus simultanés » par « 1 SEUL rendu à la fois (15 Go RAM, 7,8 Go par rendu) » ; verrou `flock /tmp/render.lock` obligatoire. Tests agents : `--check` sans rendu ; une image 640x360 seulement avec particules coupées (3,1 Go, 8 s) sauf pour valider cheveux. Le CONTRACT mentionne encore studio/, « tout procédural, pas d'assets externes », 1,8 m et un squelette obsolètes : réécrire (perso 1,37 m, assets externes autorisés).

## 6. À couper
Phrases « bokeh pratiques », garde-fous de pénétration, audio->visèmes, test de 8 visèmes en 8 images, 1080p 64 spp, rig serveur, hand_on_chin et three_quarter_lean (garder `idle_stand` + 1 pose), module lighting qui fait aussi `render_views`.
