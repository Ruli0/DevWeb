# FINAL iter.13 : « La tasse » v5 = v4 corrigé par la critique. 19,0 s (456 img, 24 img/s natifs), 9:16 720x1280, muet, clay -> v2v
Chaque agent commence par « Lis agents/MEMOIRE.md » puis ce fichier. Aucun build/rendu bpy tant que run_final11 (Cycles) tourne : on écrit du code et on lance seulement les tests Python purs (§6). Plan : x droite caméra, y vers caméra, z haut, cm ; monde Blender = W(p)=(x,-y,z) (un seul `W`, dans `tasse_set`). ELLE=Mila (-30,-50), LUI=Phil (+32,-50), caméra au sud.

## 1. Chaîne finale (2 allers-retours, causes >= 24 img, UN hasard)
| # | Qui | Cause visible (>= 24 img avant) | Gaffe / geste | Conséquence visible |
|---|---|---|---|---|
| F1 | ELLE | miette + auréole sous la tasse en D (P1) | glisse la tasse D -> C pour essuyer dessous | D propre, tasse 22 cm à gauche (visible tout le film) |
| H1 | LUI | couvercle saute (128), sourire d'ELLE (146) | verse en la regardant | tas en D, tasse vide en C |
| F2 | ELLE | tas sur sa table propre (192) | grand coup d'éponge mouillée vers lui | pâte sur son pull, nuage vers son visage ; il regarde alors le torchon (260) |
| H2 | LUI | poudre au nez (264), main qui pince (272) | éternue sans poser le pot | pot lâché à gauche, nuage sur ELLE (330) qui se frotte les yeux |
| R | LUI | ELLE aveuglée (330) + sa propre pâte + torchon vu en 260 et 344 | se baisse (354) pour le torchon sur le tabouret : il veut s'essuyer (réaction, pas gaffe) | tête 33 cm plus bas, de profil, dos tourné au perchoir |
| Serpent | autonome SANS minuterie | enroulé et tenu dès 336 (bruit du pot, 334) ; verrou sur la nuque à 354 | prédateur à détente par mouvement : se détend 6 img après le premier mouvement de LUI | passe 26 cm au-dessus de sa tête, continue en ligne droite, tombe dans la tasse de F1 |
HASARD UNIQUE : la tasse posée en C par ELLE (F1) est pile sur le prolongement de l'attaque (diagonale perchoir - tête de LUI - tasse, composée dès P8). Le reste est causal (H2 -> bruit -> menace ; H2 -> baisse -> détente).
Règles : ni LUI ni ELLE ne regardent jamais le serpent ; ELLE FIGÉE (dos de la main sur les yeux, tête détournée, pas de clignement tenu) 336-408, elle ouvre les yeux à 410 quand il a quitté le cadre ; LUI : torchon sur le visage 396-420 = il ne voit pas la tasse ; aucun contact serpent/personnage (surface >= 8 cm) ; max 2 mobiles au tir (serpent + LUI) ; son très bas (pas de réaction d'ELLE au « tonk »). Pas de morsure, pas de sang.
Fin (boucle) : ELLE soulève la tasse (426), la ramène en D (434-450), coupe sur P1. Défaut annoncé : torchon en main à 19 s vs sur le tabouret à 0 s (décision 3).

## 2. TABLEAU D'ÉVÉNEMENTS = SOURCE UNIQUE (copier tel quel dans `studio_spring/tasse_times.py`, images ENTIÈRES PAIRES, 24 img/s)
```
FPS=24; N=456; TABLE_Z=72   # cm ; plateau (sonde Q0 : ceinture d'ELLE +-5)
SHOTS={P1:0,P2:48,P3:108,P4:138,P5:156,P6:204,P7:264,P8:296,P9a:344,P9b:408}   # fin 456 ; longueurs 48,60,30,18,48,60,32,48,64,48
EV={ELLE_REACH:48, ELLE_LIFT:60, F1:72, CUP_AT_C:84, WIPE_D0:88, CRUMB_GONE:92, WIPE_D1:108,
 LID_POP:128, SMILE_PEAK:146, POUR0:168, H1:180, POUR1:192, SEE_PILE:210, SPONGE_GRAB:220, WINDUP:238, F2:252,
 LUI_LOOK_TOWEL_1:260, NOSE:264, PINCH:272, HEADBACK:292,
 H2:322, POT_RELEASE:326, CLOUD_ELLE:330, POT_LAND:334, SNAKE_COIL:336, ELLE_EYES_SHUT:334, LUI_LOOK_ELLE:334,
 LUI_LOOK_TOWEL_2:344, POT_REST:348, BEND0:354, SNAKE_LOCK:354, LAUNCH:360, BEND1:370, PASS:366, CUP_IN:372,
 TOWEL_GRAB:376, RISE0:378, SNAKE_DAZED0:376, RISE1:394, SNAKE_OUT:392, SNAKE_OUT1:398, SNAKE_SLIDE1:408, SNAKE_GONE:408,
 DAB0:396, DAB1:420, ELLE_EYES_OPEN:410, LAUGH0:416, GRAINS0:420, LAUGH1:446, CUP_LIFT0:426, CUP_LIFT1:434, CUP_BACK_D:450}
SOUNDS={lid:128, powder:180, sponge:252, sneeze:322, pot_land:334, snake_coil:336(très bas), whoosh:360, tonk:372, towel:396}
```
Contrôles (par `--check`) : somme des plans 456 ; tout pair ; gaffes F1 72 / H1 180 / F2 252 / H2 322 (écarts 108/72/70 >= 60) ; cause -> effet >= 24 img (CLOUD 330 -> BEND0 354 = 24 ; COIL 336 -> LAUNCH 360 = 24 ; LOOK_TOWEL_1 260 -> BEND0 = 94) ; bond : 12 img (360 -> 372). Tolérance de test +-2 img (7 événements : 72, 180, 252, 322, 360, 366, 372).

## 3. Géométrie (cm, plan) et atteignabilité (recalculée)
- TABLE 100x60 (y -30..+30), z 72 ; D (2,-5), C (-20,-5), éponge (-35,-15) ; tasse Ø9 h9 (bouche z 81, ouverture intérieure 8,2) ; pot au repos couché z 75.
- Tabouret STOOL Ø30 h50 à (66,-40) (y -55..-25 ; x >= 51 : hors table). TOWEL 24x16x1,5, dessus z 51,5, couleur clay unique (ΔE Lab >= 25 contre toute la légende, à tester ; pas magenta = occulteur IoU).
- LUI debout : hanches z 78, épaule 123, centre de tête 140, portée épaule->paume 58 (hyp. LUI_SCALE 1,25). Baissé (370) : lean 62°, yaw +85° (face à +x), tête (87,-47,107), épaule centre (72,-48,99). Main du torchon = côté caméra (+y ; droite anatomique à yaw 85), épaule (72,-28,99), paume (66,-38,54) : 46-47 cm = 80-81 % de 58 (la valeur 79 % du plan v4 ignorait l'écart d'épaule de 20 cm : 86-90 %). Porte Q0b : <= 85 %, repli lean 70° ou tabouret h55.
- Pot (H2) : palme (-14,-26,92) à 326 (82 % de 58 ; l'ancien (-20,-20,94) = 92 %), vol 8 img (326 -> 334), atterrit couché (-36,-24,75), roule jusqu'à (-43,-24) à 348 ; reste >= 5 cm de la tasse et de l'éponge (-35,-15).
- Serpent (courbe + hooks existants de D, longueur 120, Ø5, tête 6x8x5, vert-jaune unique `snake`) : poteau (74,-86) h100 + balustrade h100 à y=-86 ; 3 spires Ø14 ; tête au repos z 100-115 ; recul d'armement vers L=(83,-94,112) pendant 336-358. Bond : L à 360, vz +183 cm/s, v horizontale 272 cm/s, 12 img, apex 129 cm (img 363,5), passe (32,-50) à 127 cm à 366, arrivée (-20,-5,81) à 372. Distance min centre-centre tête LUI/serpent 26 (corps 25) à ~364 ; écart de surface >= 8 (tête LUI r ≈ 13, hyp.). Ne pas retarder BEND0 au-delà de 354 (356 -> 22). Le serpent quitte entièrement le poteau (dessin animé, assumé).
- Tasse en C : tête Ø5,5 plonge de 6 cm 372-376, tasse oscille +-4° amortie jusqu'à 392 ; corps en tas <= 35x8 entre la tasse et le bord nord ; sort 392-398 ; glisse vers +y jusqu'à y=+30 en 10 img (hors cadre par le bas) ; contrôle corps/ELLE >= 8 cm sur 372-392.
- Caméras (cm ; Blender = W) : P1 pos (30,150,120) cible (15,-50,98) 40 mm ; P8 38 mm cible décalée de +10 cm en x ; P9a pos (18,95,130) cible (18,-50,95) 30 mm, clip_end 60 m ; P9b pos (0,85,115) cible (0,-50,112) 50 mm (têtes ~160 px, ELLE 19 %, LUI 83 %). Marges (x 8-92 %, y 12-78 %, calcul sténopé) : P1 tabouret 88 %, poteau 79 %, ELLE 23 % ; P9a tasse 18 %, tête baissée 90 %, perchoir 79 %, pot 14 % ; action P9a entre 33 et 62 % de la hauteur.
- Exposition du serpent (3 apparitions avec mouvement) : P1 dressage 36 -> 60 ; P5 langue/balancement ; P8 enroulement. P3 (cadre serré) et P7 ne comptent pas.

## 4. Tâches ORDONNÉES par agent (fichiers propres ; `git add <fichier>` seulement ; `git add -f` pour `out/` ; rapport `agents/iter_13/reports/<X>.md` ; leçons -> MEMOIRE H)
**S0 (30 min, d'abord, seul)** : `studio_spring/tasse_times.py` (§2 + §3 en constantes, sans bpy) + `studio_spring/check_times.py` (--check §2, §3 physique du bond/portées/projection sténopé, scan de littéraux de temps dans T/P/D/S) ; geler, bump de version obligatoire pour toute modification ; `times_hash` à écrire dans tous les JSON.
**En parallèle après S0** (T, P, D n'importent que `tasse_times`, jamais le code des autres) :
- T : `tasse_set.py` (importer TABLE_Z/SHOTS ; `build_set(clear='set')` n'efface que la collection du décor ; retirer WALL, réduire FLOOR ; ajouter STOOL, TOWEL ; clip_end 60), `tasse_trajectoires.py` (EV de §2 ; pot : plus de bascule/billes dans la tasse, 25 billes à l'atterrissage ; `post_choreo(tracks)` : pot depuis `lui_L`, TOWEL suit la main à 376, oscillation de tasse 372-392 ; écrire `tasse_state.json`), `tasse_cam.py` (caméras §3, supprimer P9B, SHOTS P9a/P9b ; fonction pure `project_report()`).
- P : `tasse_choreo.py`, `tasse_faces.py` (T dict -> tasse_times ; LUI : lean 0 -> 62° et yaw 0 -> +85° de 354 à 370, main du torchon à 376, remonte 378-394, torchon au visage 396-420 ; regards LUI : ELLE 334, torchon 260 et 344, ELLE 394 ; ELLE figée mains sur les yeux 334-408, ouverture 410, rire 416-446 ; visage de Phil <= 3 s cumulées ; `lui_R`/`lui_L` à CHAQUE image ; `events` dans `choreo_tracks.json` ET `anim_events.json` ; sonde Q0b).
- D : `tasse_jungle.py`, `tasse_serpent.py` (garder courbe + hooks ; renommer les racines ; trajectoire §3 une clé LINEAR/img ; enroulement 336 tenu, balancement croissant seulement avant ; `snake_events()` = noms de tasse_times ; `snake_state.json` ; ne touche plus aux caméras ni à WALL/FLOOR ; vallée dégagée, palmiers, rivière ; couleur unique `snake`).
**S1 (après T, P, D)** : `tasse_build.py` (ordre : base rigs+P une fois -> T.set -> D -> T.post_choreo -> caméras ; `--blend` refuse un hash périmé ; mode clay = cloth/cheveux désactivés AVANT toute boucle `frame_set`), `tasse_clay.py` (couleurs `towel`, stool*, post_*, rail*, snake ; IoU), `tasse_guide.py`, `tasse_sound.py` (9 sons, -14 LUFS), `tasse_assemble.sh` + `out/run_tasse_clay.sh` (plages lues dans tasse_times ; P9a/P9b ; échantillon 12 img/s = images paires GLOBALES).

## 5. Budget (hyp. à mesurer, un process, `nice -n 15`, après run_final11)
Base rigs + chorégraphie : cible <= 20 min, UNE fois (`out/tasse/tasse_base_<hash>.blend`, sauvegardes d'étape) ; ensuite par plan : ouverture ~5 s. Clay Workbench 456 img ~8 min, masque ~8 min ; profondeur Eevee llvmpipe ~76 min (facultative). Tests de code en `--cubes` (36 s, S). Si la base dépasse 25 min : deux bases (ELLE, LUI) construites séparément puis assemblées.

## 6. Portes de qualité chiffrées (bloquantes, dans l'ordre)
- G0 sans bpy : `check_times --check` 0 erreur ; 0 littéral de temps hors tasse_times ; marges sténopé §3 dans x 8-92 % / y 12-78 % pour P1, P5, P8, P9a, P9b ; ΔE Lab minimal de la légende >= 25 ; noms STOOL/TOWEL/SNAKE*/snake_* présents.
- Q0/Q0b (headless, 0 rendu, après run_final11) : portée ELLE->D <= 90 % ; portée LUI->torchon <= 85 % ; palme du pot <= 85 % ; ceinture d'ELLE = plateau ±5 cm ; pénétration doigts/tasse <= 3 mm ; distance surface serpent/LUI >= 8 cm sur 354-380, serpent/ELLE >= 8 cm sur 336-408 ; tête de LUI baissée <= 1,10 m à 370 ; jeu tête/ouverture de tasse <= 5 mm de pénétration.
- Q1 storyboard clay 360x640 (4 images par plan clé, 36 images) : 3 lecteurs sans texte, 6 questions (F1, H1, F2, H2, « il se baisse pour le torchon », « le serpent rate et tombe dans la tasse ») : >= 5/6 comprises par >= 2/3 lecteurs et les 2 dernières >= 2/3 chacune ; personne ne regarde le serpent (test sur les listes de regard). Limite honnête : des images fixes ne prouvent pas la lisibilité < 1 s (vidéo -> utilisatrice).
- Q2 timings : 7 événements à +-2 img du §2 dans `timeline.json` ; durée 456 +-0 ; sons +-2 img.
- Q3 IoU Mila/Phil >= 0,88 en moyenne, aucune image < 0,85 sur P2:80, P5:182, P8:330, P9a:366 (après gonflement des volumes clay de cheveux/pull de +1,5-2 cm) ; serpent >= 12 px ; tasse >= 50 px.
- Q4 vertical : ffprobe 720x1280 ; 100 % des images 9:16 ; zones de sécurité (10 % haut/bas) < 50 % de personnage.
- Q5 test v2v : UN clip P9a (64 img) passé dans l'appli de l'utilisatrice (dénoise 0,3-0,45, référence serpent/torchon, image clé tous les 12) avant les 9 plans : identité, serpent reconnaissable, aucune morsure.
- Q6 livraison : critique >= 8/10 sur images, aucun plan < 7 ; limites annoncées (visage de Phil, serpent détaché, boucle du torchon, 720p).

## 7. Décisions pour l'utilisateur (défaut appliqué sans réponse, il ne répond pas la nuit)
1. Hasard = alignement tasse/attaque ; serpent à détente par mouvement : défaut oui. 2. P9 coupé en P9a large + P9b moyen (têtes 160 px) : défaut oui. 3. Boucle : torchon en main à 19 s, annoncé (sinon LUI le repose : 1 s de plus, baisse profonde) : défaut annoncé. 4. LUI s'essuie lui-même (pas ELLE) : défaut oui. 5. Serpent détaché du poteau (dessin animé) : défaut oui. 6. Test v2v d'un clip avant le reste : défaut oui. 7. Profondeur Eevee (76 min) : défaut non, clay + masque seulement. 8. 19 s, 720x1280, 24 img/s : défaut oui.
