# Rapport agent T (objets / décor / trajectoires / caméras) — iter.12, pipeline B « clay »
Fichiers créés (aucun existant modifié) : `studio_spring/tasse_set.py`, `studio_spring/tasse_trajectoires.py`, `studio_spring/tasse_cam.py`.
Preuve : 10 images Workbench 360x640 (9 caméras + P9B) dans `out/tasse/test/T/` (CAM_Px_fNNN.png, planches sheet_1/2.png), lues avec Read, notées dans `agents/iter_12/JOURNAL.md`. Temps de build + 10 rendus : ~4 s.

## Usage
- Test complet : `nice -n 15 .venv/bin/python studio_spring/tasse_cam.py --test out/tasse/test/T`
- État par image : `.venv/bin/python studio_spring/tasse_trajectoires.py` -> `out/tasse_state.json` (457 images : f, t, cup_cm, pot_cm, pot_tilt_deg, lid_cm, sponge_cm, cup_zone, visibilités PILE/PASTE/CUP_FILL/MOTE/STAIN/PUFF_*, matériaux propre/poudré ELLE/LUI/TABLE). Positions en cm DANS LE REPÈRE DU PLAN.
- API : `tasse_trajectoires.build_all(proxies, state_path)` (construit set + anime + état) ; `tasse_cam.build_cameras()`, `tasse_cam.use_shot("P5")` (caméra + plage d'images) ; `tasse_set.setup_render(engine="WORKBENCH"|"EEVEE", res)`.
- Pour les agents P/S : ne pas importer le code de T sauf ces fonctions. `tasse_set.build_set(proxies=False)` pour la scène sans silhouettes.

## POINT CRITIQUE : repère
§2 (x droite caméra, y vers caméra, z haut) est un repère main gauche : tel quel, ELLE (x=-30) apparaissait à DROITE. Conversion unique `tasse_set.W(p) = (x, -y, z)` : monde Blender Y = -y du plan. Conséquences : caméra principale à Blender (0, -1,50, 1,20) qui regarde +Y ; table plan y -30 -> Blender Y +30 ; ELLE pieds Blender (-0,30, +0,50), LUI (+0,32, +0,50) ; les rigs Spring (regard -Y par défaut, yaw 0) sont face caméra. Le plan reste en coordonnées §2 dans les constantes et dans `tasse_state.json` ; tout agent qui place un personnage en monde Blender doit appliquer W (ou y_b = -y).

## Conformité §2 / §5
- Table 100x60 cm, plateau z 0,70 (à recaler sonde Q0), pieds ELLE (-30,-50) / LUI (+32,-50), zones D (+2,-5) et C (-20,-5), éponge (-35,-15), miette (+2,-5) : constantes en tête de `tasse_set.py`.
- Objets : CUP (O 9 cm, h 9, anse côté ELLE -x, parent CUP_HANDLE, CUP_FILL), POT cylindre 6x10 creux, LID séparé, SPONGE 10x6x3, BEAD_000..119 (billes 3 mm, maillage partagé) + BEADH_0..3, PILE (cône), PASTE (galette sur le pull de LUI), MOTE + STAIN, PUFF_POP/WIPE/NOSE/SNEEZE/CUP, TABLE, FLOOR, WALL, silhouettes PROXY_ELLE/LUI (à masquer quand les rigs arrivent). Palette clay plate (CLAY_* : tasse bleue, pot rouge, couvercle jaune, éponge jaune, poudre crème, pâte beige-brun, nuages blancs).
- Child-Of : CUP, POT, LID, SPONGE portent une contrainte `HAND` (influence 0). `grab(obj, empty_ou_armature, os, f_on, f_off, ramp=6)` la branche avec rampe 0->1 sur 6 images et matrice inverse sans saut (non testée sur un vrai os : à sonder par P/S ; elle suppose bake_all() fait avant). Les clés de position du bake restent sous la contrainte : à la prise, désactiver/clés figées si besoin.
- Chronologie (EV, en s, 24 img/s, 456 images) : tasse D->C 2,4-3,9 ; éponge essuie D 3,2-4,4, miette/auréole effacées 3,8 ; couvercle saute 5,2 (atterrit 5,7) ; versement 6,6-8,5 (70 billes 7,0-8,0, tas) ; éponge F2 8,8 -> coup 9,6-10,15 (tas balayé 9,6-9,9, pâte 10,2, nuage 10,15) ; éternuement 12,7, pot en vol balistique 0,5 s (12 images natives) ; équilibre sur le bord 13,2-14,2 (balancement amorti, pivot au bord) ; basculement 14,2-14,8 (40 billes dans la tasse, nuage) ; LUI reprend le pot 15,3-16,4 ; fin : tasse soulevée 17,0, 3 grains de poudre des cheveux, tasse ramenée en D 17,7-19,0 (miette/auréole reviennent sous la tasse : boucle).
- Caméras (spec en constantes `CAMS`) : P1 large 3/4 (0,45;1,50;1,20 f48), P2 insert (f36), P3 moyen + flou f/2,8, P4 gros plan ELLE +35 deg (f72), P5 vue haute (f40), P6 moyen (f66), P7 gros plan LUI -35 deg, P8 vue haute (f38), P9 2 pers. (f60) + P9B insert tasse (10e caméra de confort). Toutes au sud (axe 180 respecté 10/10 par construction). Capteur 36 mm horizontal, rendu portrait.

## Limites honnêtes
- Hauteurs de têtes (ELLE 1,22 m, LUI 1,40 m) et point d'impact de l'éponge sur LUI (30;-38,5;98 cm) sont des hypothèses : à recaler sur les rigs ; cadrages P4/P7 à ajuster ensuite.
- Pas de physique : billes/pot/couvercle sont analytiques ; le « pot en équilibre » est un pivot au bord de la tasse avec balancement amorti (pas de contact réel pot/tasse, interpénétration possible de quelques mm).
- La saisie des objets par les mains n'est pas animée ici (clés libres ; `grab()` prévu). Le flou de profondeur P3 n'est pas visible en Workbench (visible en Eevee/Cycles).
- Rendu Cycles/Eevee non testé (consigne) ; Workbench uniquement. Éclairage Workbench « studio » : ombres présentes.
- Pas de visage : les plans P4/P7/P9 montrent des silhouettes proxy.

## Leçons (pour la section H de MEMOIRE.md, à reporter par le coordinateur)
- Un plan en « x droite caméra, y vers caméra, z haut » est main gauche : appliquer UNE conversion centralisée (Y_b = -y) et vérifier par image que ELLE est bien à gauche avant tout reste.
- Ne pas parenter des objets créés par script avec `matrix_parent_inverse = parent.matrix_world.inverted()` avant `view_layer.update()` : la matrice est fausse (pieds de table flottants).
- Pour un film clay, 1 clé par image en LINEAR sur trajectoires analytiques donne des positions exactes aux images rendues et un état JSON fiable ; build + 10 rendus Workbench en ~4 s.
