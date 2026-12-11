# Rapport agent P (choregraphie ELLE/LUI, visages Phil) - iter.12

Fichiers : studio_spring/tasse_choreo.py, studio_spring/tasse_faces.py (rien d'autre modifie). Tests : Workbench 360x640, 1 process, nice 15.

## Livre
- `build_all(ns_elle, ns_lui)` : ELLE (anim_hands.place_palm : essuie, glisse la tasse D->C par le flanc, essuie D, prend l'eponge, coup, repousse la tasse C->D), LUI (poses monde par image : pot, couvercle, verse en regardant ELLE, accoude, nez, atchoum, bras jete a gauche), sourire d'ELLE (anim_smile), regards (anim_gaze, clamp 26 deg), visage de Phil (paupieres, machoire <= 0.55, sourcils, coins ; sans langue/dents ; axes mesures a l'execution).
- Timings (images 24/s NATIFS, 456 images) : tasse deplacee 60-84 (milieu ~72 = 3,0 s), couvercle 127, sourire 146, verse 166-199 (milieu 176 = 7,4 s), eponge prise 221, coup 252 (10,5 s), nez 264, atchoum 322 (13,4 s), pot lache 326, pot frappe serpent/tasse 348 (14,5 s), rire 374, ELLE repousse la tasse 384-413.
- `events()` renvoie [{name, frame, t, shot, desc}] ; `shot_frames()` = bornes exactes des 9 plans ; `choreo_tracks.json` (out/tasse/) = paumes par image pour que T parente tasse/pot/eponge, + timeline.
- Natif : cles d'ELLE passees en LINEAR (smooth_keys) avant le regard ; cles de LUI sur toutes les images autour de l'atchoum et du lache.
- V3 serpent : ni ELLE ni LUI ne regardent derriere eux (regards sur l'autre/la table), ils rient a 15,6 s (hochements).

## Q0 (chiffres)
- Plateau : ceinture d'ELLE (pelvis) z=0,725 m ; table 0,74 (ecart +1,5 cm, OK +/-5).
- Portee ELLE->D : epaule (-0,206,-0,515,0,99) a flanc de D = 0,576 m ; bras tendu ~0,51 m (repos main-epaule) => 113 % : HORS PORTEE au sol (-30,-50). L'IK a pourtant atteint le plan (ecart 2,7 mm) en tirant l'epaule/le coude ; a verifier a l'image. Reco : ELLE a (-0,27,-0,44) ou table 10 cm plus proche.
- Penetration doigts/tasse (glissade, images 60/72/84) : 26 mm > 3 mm : ECHEC Q0 (la tasse suit le poignet, pas le flanc). Image 48 : 0,02 mm. Plan B glissade conserve, mais decaler la tasse de +2,5 cm en x le long de la main (T) ou corriger CUP_R.
- Mains/corps : non mesure. Phil : epaule z 1,28 m, hanches 0,69 m.

## Defauts / a faire (honnete)
1. Lacet de LUI du mauvais cote aux images 176 et 322 : signe corrige dans le code APRES le test, NON re-verifie (un build = ~16 min, a cause de place_palm).
2. Axe image : camera au sud regarde -y, donc +x est a GAUCHE : LUI apparait a gauche, ELLE a droite (contraire du §2). Decision coordinateur : miroir x global de T et P, ou cameras au nord.
3. Mains de Phil : doigts non fermes sur le pot (pot ~ pose pres de la paume) ; roulis +/-90/110 non verifie sur gros plan.
4. Visage de Phil : calibration des axes faite, expressions non regardees en gros plan (pas d'image visage).
5. Build lent (949 s) : place_palm x ~30 segments ; ne pas relancer par plan.
6. Pas encore testee avec les vrais CUP/POT/LID de T (cubes provisoires).
