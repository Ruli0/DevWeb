
## Agent T (objets/décor/caméras) — Workbench 360x640, 1 thread, nice 15 (images dans out/tasse/test/T/, planches sheet_1.png / sheet_2.png)
Toutes lues avec Read (planches de 5 images). Constats après correction (v2 des images) :
- CAM_P1 f24 : large 3/4, ELLE (rose) à gauche, LUI (vert) à droite, pot rouge tenu par LUI, tasse bleue en D, éponge jaune à gauche : lisible. Table coupée à gauche (focale 48 mm), acceptable.
- CAM_P2 f78 : insert table, tasse en transit vers C, éponge, miette + auréole (disque brun) en D : lisible.
- CAM_P3 f130 : tasse C en 1er plan (nette, pas de flou en Workbench), pot ouvert + nuage PUFF_POP, couvercle jaune en vol : lisible.
- CAM_P4 f150 : gros plan ELLE à 35 deg : corps + tête proxy ; pas de visage (proxy) ; cadrage tête OK.
- CAM_P5 f182 : vue haute, table entière avec C et D, pot en versement, billes : lisible mais petit.
- CAM_P6 f242 : moyen 2 pers., éponge qui frappe la poitrine de LUI : lisible.
- CAM_P7 f284 : gros plan LUI 3/4 : tête un peu basse dans le cadre (à recaler sur le rig de Phil).
- CAM_P8 f330 : vue haute, pot en équilibre sur le bord de la tasse (C), nuage d'éternuement entre eux : lisible.
- CAM_P9 f400 / CAM_P9B f420 : 2 pers. poudrés (pâte sur LUI) ; insert tasse C lisible.
Défauts corrigés pendant la preuve : (1) repère miroir (x droite caméra + y vers caméra = main gauche) : ELLE apparaissait à DROITE -> conversion `tasse_set.W` (Y_blender = -y_plan), caméra à y_b=-1,50 qui regarde +Y, rigs Spring (regard -Y) face caméra ; (2) pieds de table et têtes proxy mal parentés (matrice inverse non à jour) -> parentage supprimé.

- [S] DEMANDE pour P (et T) : `tasse_guide.py timeline` mesure les instants de tasse_state.json contre FINAL §1 (+-2 images) : F1 70 (OK), H1 180 (OK), F2 244 vs 252 (-8), H2 305 vs 324 (-19), hasard 341 vs 348 (-7). Decaler : coup d'eponge (swipe fin) a ~10,5 s, eternuement a ~13,5 s, pot sur la bord de la tasse a ~14,5 s (ou dire a S d'adopter d'autres instants de reference). Source unique : out/tasse/guide/timeline.json.

## Agent D (decor jungle + serpent) — Workbench 360x640, 1 thread, nice 15 (images dans out/tasse/test/D/, planche sheet_snake.png ; toutes lues avec Read)
- jungle_CAM_P1_f024 (decor large) : terrasse en bois + balustrade, vallee derriere : montagnes lointaines bleutees, collines vert/bleu-vert, riviere bleue, palmiers (troncs + palmes courbes), ciel clair en haut. Lisible, couches distinctes. Limite : l'horizon est a ~55 % de la hauteur (hauteur d'oeil fixee par les cameras de T), pas « bas ».
- snake_dresse_CAM_P1_f216 (10,0 s... 9,0 s) : serpent vert, tete jaune, dresse AU-DESSUS et ENTRE les deux tetes, dans le tiers haut du cadre ; lisible.
- snake_recul_CAM_P6_f258 (10,75 s) : tete jaune rejetee en arriere a gauche, au-dessus d'ELLE (recul apres l'eponge) ; visible en haut a gauche de P6.
- snake_attaque_CAM_P8_f346 (14,42 s) : corps en arc au-dessus d'ELLE, tete vers la table (lancee depuis le fond).
- snake_impact_CAM_P8_f349 (14,54 s) : tete au-dessus de la tasse bleue en C, corps en S epais ; le pot rouge est a cote (voir DEMANDE).
- snake_tasse_CAM_P8_f374 (15,6 s) : tete (jaune) dans la tasse C, corps qui monte en arc vers le haut gauche (queue qui s'agite) ; lisible.
- Longueur du corps mesuree sur 456 images : 1,189 a 1,200 m. 8 images, 6 s de rendu au total.
- [D] DEMANDE pour T/P (tasse_trajectoires / tasse_choreo) : (1) le pot lance par LUI doit etre au point d'impact serpent a 14,5 s : Blender (-0,10 ; +0,08 ; 1,02) = plan (-10 ; -8 ; 102) cm, vol natif 24 img/s de ~14,0 a 14,5 s ; apres le choc le pot RETOMBE SUR LA TABLE a cote de la tasse (ex. plan (-5 ; -12)), PAS en equilibre sur la tasse : le serpent occupe la tasse de 14,9 a 16,3 s. (T a aujourd'hui eternuement 12,7 / bord de tasse 13,2-14,8 : decale d'environ +1,5 s.) (2) cameras : `tasse_jungle.fix_cameras()` apres `tasse_cam.build_cameras()` (clip_end 20 -> 60 m). (3) apres `tasse_set.setup_render`, remettre `scene.world.color = tasse_jungle.COL["sky"]` (setup_render met un gris). (4) tasse_clay : une seule categorie « hill » pour montagnes/collines (palette unique) -> profondeur perdue en mode categorie ; ajouter hill_far / hill_mid si on veut des couches. (5) ELLE leve la tasse a 17,0 s : le serpent est hors de la tasse (tete sortie a 16,0 s, tombe de la table a gauche 16,9-17,5 s) : OK.

## Agent P (choregraphie) - Workbench 360x640, out/tasse/test/P/
- f072 table (F1, glissade D->C) : main D d'ELLE a plat au flanc de la tasse, lisible ; sonde : penetration doigts/tasse 26 mm (hors cible <= 3 mm).
- f176 wide (H1, verse) : pot a la main de LUI, mais tete de LUI tournee du MAUVAIS cote (signe du lacet, corrige dans le code, non revu a l'image).
- f252 wide (F2, coup d'eponge) : bras d'ELLE tendu vers LUI, tete de LUI baissee : lisible.
- f322 wide (H2, atchoum) : LUI penche, pot en main gauche ; tete de nouveau du mauvais cote (meme cause).
- f348 table (hasard) : bras de LUI jete vers -x, pot couche au-dessus de la table : lisible. Pot/serpent = agents T/D.
- Axe image : camera au sud (y+) regardant -y => +x est a GAUCHE de l'image : LUI (x=+0,32) apparait a gauche. A trancher (miroir x ou camera).

## Agent T v4 (iter.13) : 10 images Workbench 360x640 (out/tasse/test/T/, planches sheet_1/2.png), lues avec Read
P1 f24 : ELLE gauche, LUI droite, tabouret violet + torchon cyan à droite (hors table), pot rouge tenu ; P2 f80 : tasse vers C, miette/auréole en D ; P3 f130 : couvercle en vol, tasse C au 1er plan ;
P4/P7 : gros plans (proxies sans visage) ; P5 f182 : pot incliné, billes ; P6 f252 : éponge sur la poitrine de LUI ; P8 f334 : pot couché à gauche de la tasse, nuage entre eux, tabouret visible ;
P9a f376 : large, torchon encore sur le tabouret (repli : piste lui_R de P incohérente) ; P9b f420 : tasse en C, torchon au visage de LUI en repli. Défaut vu et corrigé : cube par défaut resté dans la scène (clear='set' ne l'efface pas) -> tests en clear=True.

## Agent P v5 (tasse_times, ELLE gauche / LUI droite) - out/tasse/test/P/v5_*.png (Workbench 360x640, camera large)
- v5_f072 : ELLE a gauche, LUI a droite (convention T respectee) ; main d'ELLE au flanc de la tasse (decalee +2,5 cm), lisible.
- v5_f180 : LUI tourne la tete vers ELLE (lacet corrige, vu), pot incline dans sa main.
- v5_f370 : ELLE figee, mains sur les yeux (lisible) ; LUI penche vers le tabouret, tete hors cadre a droite (camera large de test).
- v5_f400 : LUI redresse, main au visage (essuie) ; ELLE toujours mains sur les yeux (ouvre a 410).
