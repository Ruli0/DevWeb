# FINAL iter.12 — « La tasse » v3 : plan corrigé (critique intégrée). 19,0 s, 9:16 720x1280, muet, 2 allers-retours, 1 hasard
Chaque agent commence par « Lis agents/MEMOIRE.md ». Aucun build/rendu bpy tant que run_final11 tourne (écrire le code OK). Noms : ELLE = Mila, LUI = Phil.

## 1. Chaîne finale (alternance stricte ELLE-LUI-ELLE-LUI, cause visible >= 1 s, téléphone SUPPRIMÉ)
| # | t | Cause visible (plan précédent) | Gaffe | Conséquence visible | Lecture muette < 1 s |
|---|---|---|---|---|---|
| F1 | ~3 s | Miette + auréole sous la tasse en D (P1) ; LUI, yeux sur le couvercle coincé | ELLE : glisse/soulève la tasse de D en C sans prévenir | Tasse en C (22 cm à gauche), table propre, D vide | « elle a déplacé sa tasse » |
| H1 | ~7,5 s | Couvercle saute (P3), ELLE lui sourit (P4) | LUI : verse en la regardant, pas la tasse | Tas de poudre sur la table propre en D, tasse vide à côté | « il verse à côté » |
| F2 | ~10,5 s | Tas sur sa table propre (P6 début) | ELLE : grand coup d'éponge mouillée vers lui | Pâte sur le pull, nuage vers son visage (il est accoudé au bord) | « elle rend pire » |
| H2 | ~13,5 s | Poudre dans le nez (P7), main libre qui pince le nez | LUI : éternue sans poser le pot | Bras part à GAUCHE : pot lancé, nuage sur ELLE | « atchoum » |
| Hasard | ~14,5 s | Tasse en C visible dès P2/P3/P5 (ironie) | UN SEUL : le pot retombe en équilibre sur le bord de la tasse et se vide dedans | But atteint par accident | « ça tombe pile » |
Fin (4 s) : ils se regardent poudrés, sourire doux (pas de dents) ; une poudre tombe des cheveux d'ELLE sous la tasse, elle la soulève : coupe sèche sur P1 (boucle de gag). Écarts entre gaffes >= 2,5 s.

## 2. Géométrie fixe (cm ; x droite caméra, y vers caméra ; table 100x60, plateau z 0,70 à recaler sur la ceinture d'ELLE +/- 5 cm : sonde Q0)
ELLE pieds (-30,-50), LUI (+32,-50), tous deux au nord face caméra (caméra principale sud y+150, z 1,2 m). Zones : D (cible) = (+2,-5) ; C (hors zone) = (-20,-5). Éponge (-35,-15), miette (+2,-5). Tasse O 9 cm (ouverture > pot 6 cm), pot cylindre 6x10, couvercle séparé.
Axe 180° : ELLE à gauche regarde vers la droite, LUI à droite regarde vers la gauche ; aucun plan côté nord. Gros plans à +/-35 deg dans le même demi-plan.
Fichier d'état unique `out/tasse_state.json` (par image : pos tasse/pot/éponge, visibilité tas/pâte/nuages, jeu de matériaux propre/poudré) lu par tous les plans.

## 3. Découpage : 9 plans, 19,0 s, 156 images rendues (12 img/s uniques, interpolées en 24 ; vol du pot natif 24)
| P | s | Durée | Cadre | Action | Img rendues |
|---|---|---|---|---|---|
| 1 | 0-2,0 | 2,0 | Large 3/4 | Hook : LUI lève le pot, couvercle coincé (grimace fière) ; ELLE essuie loin ; miette sous la tasse en D | 16 |
| 2 | 2,0-4,5 | 2,5 | Insert table, mains | Main d'ELLE glisse/soulève la tasse D->C, essuie, repose ; auréole révélée | 24 |
| 3 | 4,5-5,7 | 1,2 | Moyen 2 pers., tasse C au 1er plan flou | LUI, yeux sur le couvercle ; il saute (cause) ; fierté | 12 |
| 4 | 5,7-6,5 | 0,8 | Gros plan ELLE | Sourire (Smile) vers lui : cause du regard de LUI | 6 |
| 5 | 6,5-8,5 | 2,0 | Large vue haute (C et D visibles) | LUI verse en regardant ELLE ; tas en D ; tasse C vide | 20 |
| 6 | 8,5-11,0 | 2,5 | Moyen 2 pers. | ELLE voit le tas, éponge ; grand coup ; pâte + nuage sur LUI | 24 |
| 7 | 11,0-12,3 | 1,3 | Gros plan LUI 3/4 profil | Poudre au nez, main libre pince le nez, tête en arrière puis en avant | 12 |
| 8 | 12,3-14,8 | 2,5 | Large vue haute | Atchoum : pot lancé (24 img/s natifs 0,5 s), nuage sur ELLE, pot sur le bord de la tasse, se vide | 28 |
| 9 | 14,8-19,0 | 4,2 | 2 pers. puis insert tasse | Regards, sourires ; poudre tombe sous la tasse, ELLE la soulève ; cut sur P1 | 14 |
Total 156 img. Maintiens = images répétées (réactions, fin). Interdit : doublage brut sur un mouvement d'objet sans validation à l'oeil.

## 4. Budget rendu (<= 3 h, un seul rendu à la fois, 4 coeurs)
- Finales : 156 img x 1,0 min = 156 min. Tests basse définition 360x640 (0,25 min/img) : 30 img = 8 min. Reprises : 10 img = 10 min. Total 174 min = 2 h 54.
- Porte B0 (mesure) : 1 image 720x1280 réelle de P5 (la plus chargée) avant tout engagement ; si > 1,1 min/img -> 540x960 (0,6 min) pour P1,3,5,8,9 (plans larges), 720x1280 pour P2,4,6,7.
- Ordre de rendu par risque : P2, P8, P5, P6, P7 (les gags), puis P3, P4, P1, P9. Blocs <= 12 img (watchdog), driver idempotent `out/run_tasse.sh`, `(setsid nohup ... &)`, effacer les `*.part`.

## 5. Trois agents de production (fichiers disjoints, `git add <fichier>`, rapports `agents/iter_12/reports/{T,P,S}.md`)
- **T (objets/décor)** : `studio_spring/tasse_set.py` (table, tasse, pot+couvercle, éponge, billes 3 mm, tas, pâte, nuages sprites), `tasse_trajectoires.py` (Child-Of tasse/pot, balistique du pot, équilibre sur le bord, écrit `tasse_state.json`), `tasse_cam.py` (9 caméras, §2 en constantes).
- **P (personnages)** : `tasse_choreo.py` (poses aux temps du §1, regards clamp 26 deg, éternuement, sourire ; appelle `anim_hands`, `anim_cup`, `anim_gaze`, `anim_smile`, `phil_pose`, `phil_anim` sans les modifier), `tasse_faces.py` (paupières/jaw de Phil ; sourcils/coins : sonde puis repli).
- **S (son + assemblage)** : `tasse_sound.py` (numpy : couvercle, poudre, éponge mouillée, éternuement, pot sur tasse, soupir ; `anim_events.json` en frames réelles), `tasse_build.py` (`--shot P1..P9`, aligné sur build_night), `out/run_tasse.sh`, `tasse_assemble.sh` (ffmpeg minterpolate 12->24 + maintiens, mix -14 LUFS).
Contrat entre agents : noms d'objets `CUP`, `POT`, `LID`, `SPONGE`, `PILE`, `PASTE`, `PUFF_*` ; coordonnées §2 ; état §2. Ni T ni P ne lisent le code de l'autre.

## 6. Portes de qualité chiffrées (bloquantes, dans l'ordre)
- Q0 sondes (headless, 0 rendu, après run_final11) : pénétration doigts/tasse <= 3 mm sur 3 images ; mains/corps >= 5 mm ; plateau = ceinture ELLE +/- 5 cm ; portée ELLE->D <= 90 % longueur de bras. Échec -> repli saisie (§7).
- Q1 storyboard clay 360x640, 1 spp, 27 images (3 par plan, 5 min) : 3 lecteurs sans texte décrivent F1,H1,F2,H2,hasard : >= 5/5 compris par >= 2/3 ; cause visible de chaque gaffe >= 24 images.
- B0 budget mesuré (voir §4).
- Q2 géométrie : positions tasse/pot/éponge par plan = §2 (écart <= 2 cm, par script d'état) ; axe 180 respecté 9/9.
- Q3 fluidité : diff moyenne d'images consécutives > 0,5 hors maintiens ; minterpolate sans fantôme sur P2 (vérif. à l'oeil sur 6 images) sinon doublage uniquement sur plans de réaction.
- Q4 image HQ (1 img/plan, 9 + 9 aux pics) : critique >= 8/10 moyenne, aucun plan < 7 ; aucune bouche à langue ; pupille <= 26 deg ; plans visage Phil cumulés <= 3 s.
- Q5 son : -14 LUFS +/- 1, TP <= -1 dBTP, 6 événements calés +/- 2 images (`check_audio` avec la durée 19 s).
- Q6 durée/format : 456 +/- 6 images à 24 img/s, 720x1280, crédits ; limites annoncées avant livraison (visage Phil, billes, saisie cadrée, 720p).
Après chaque plan : contact sheet 3 images lue par le coordinateur (pas de rendu suivant sans cette lecture). Pas de livraison sans critique >= 8/10 (MEMOIRE H it.9).

## 7. Plan B (déclenché par une porte)
- Q0 saisie échoue : tasse glissée à plat (22 cm), paume `push_flat` au flanc, sans levage (existe dans anim_hands). Gag intact.
- Q0 faces Phil échouent : P7 de dos/3/4 arrière (bras et nuage seuls), pas de bouche ; jamais de plan face de Phil.
- Budget dépasse 3 h après P2+P8+P5 (60 img) : P4 supprimé (sourire intégré à P3), P9 réduit à 2,5 s, 540x960 plans larges (-35 %). Durée 17 s.
- Gag illisible à Q1 : réécrire le maillon le plus mal compris AVANT tout rendu ; si H2 reste confus, remplacer l'éternuement par « la poudre dans le nez le fait tousser » identique en cadrage.
- Dernier recours : version 12 s à UN aller-retour (F1,H1,F2 + hasard) : ne satisfait pas l'exigence « deux allers-retours » -> à annoncer.

## 8. Décisions utilisateur (défauts documentés ; l'utilisateur ne répond pas la nuit, donc on applique les défauts)
1. Durée 19 s (au lieu de 20 s) pour tenir 3 h : défaut = 19 s.
2. 720x1280 (pas 1080x1920 : 5 min/img impossible) : défaut = 720p.
3. 12 img/s interpolés en 24 (sauf vol du pot natif), à valider à l'oeil : défaut = oui, repli doublage sur réactions.
4. Phil visible mais face limitée (<= 3 s cumulé, nez pincé) : défaut = oui.
5. Téléphone supprimé, hasard = pot sur le bord de la tasse (pas « dedans ») : défaut = oui.
6. Pipeline B (habillage vidéo externe) : non lancé ; seulement si l'utilisateur le demande, test sur P5 d'abord.
