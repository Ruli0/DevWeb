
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
