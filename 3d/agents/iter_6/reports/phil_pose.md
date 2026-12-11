# phil_pose.py (agent C, it.6)

## (a) Fait (MESURE, Phil place a (2,24 ; 0,35 ; 0), rot_z -90, comptoir boite x 1,13-1,85, y -0,30..2,33, haut 0,92)
- `studio_spring/phil_pose.py` : `POSES = {barista_idle, serve_cup, place_cup (alias)}`, `apply(ns, name, **kw)`, `look_at(ns, pt)`. `ns` = namespace d'import_phil (`.rig`) ou l'armature. kw : `counter_top`, `counter_box=(x0,x1,y0,y1)`, `cup=(x,y,z)`, `lean_deg`, `look`. Defauts lus dans `cafe_layout` (COUNTER_TOP, MILA_SPOT, COUNTER_X0/X1...) -> a re-verifier apres les constantes de l'architecte (sinon passer les kw).
- Controle de main reel = `IK-MSTR-Wrist.L/R` (parent monde `root`), PAS `IK-Wrist.*` (simple suiveur Copy Location) ; IK bras laisse actif (`ik_left/right_arm = 1.0`), pole `IK-POLE-Arm.*` derriere/dehors/haut (coudes releves au-dessus du plateau), torse penche via `MSTR-Spine_Chest` (10 deg idle, 12 serve) autour des hanches + compensation z pour garder l'epaule a 1,021, tete `FK-Head` (60 % de l'ecart, <= 40 deg), yeux `MSTR-TGT-Eyes`. Aucun `rotation_mode` ecrit, aucune action assignee, reset par `matrix_basis` seulement.
- Mesures (les 2 poses) : poignets a 0,0 cm de la cible ; os bras 0,262 + 0,222 m (= repos, +-0 %) ; **penetration max avec le comptoir 0,1 mm** (sommets evalues de GEO-phil_* hors cheveux vs boite) ; epaule z 1,021 = comptoir + 0,101 ; pieds `IK-Foot` inchanges ; pose en 0,15-0,25 s ; yeux : axe des os `CTR-Eye.*` vers la cible = 0,0 deg.
- `serve_cup` : main droite a 0,075 m de la tasse (cup par defaut (1,65 ; 0,35 ; top)), paume vers elle, pouce en haut, doigts semi-ouverts ; gauche a plat sur le comptoir.
- VU (2 rendus 640x360, Cycles 16 spp, sous flock, sans Mila, comptoir/tasse en boites) : idle = Phil penche, 2 mains a plat posees, aucun bras etrange ni deformation d'epaule ; serve = main droite ouverte pouce en haut a cote de la tasse, tenue lisible.

## (b) Imparfait
- Angle regard mesure sur les maillages (centre oeil -> centre eyedot) ~10 deg : biais de mesure (axe des os = 0 deg) ; non verifie visuellement avec Mila dans le cadre.
- Pas de doigts refermes autour de la tasse (coupe prevue) ; "bras tendu" modere (poignet a x 1,74, ~0,42 m de l'epaule) ; visage neutre.
- Tasse non verifiee en contact (boite de remplacement) ; la hauteur de paume `CUP_PALM_Z = 0,075` est a recaler si la tasse differe.

## (c) Demandes
- Architecte : passer `counter_top/counter_box/cup` en kw depuis les anchors finaux (ou verifier que les defauts de `cafe_layout` suivent apres edit) ; Phil doit etre place avant `apply` (`place()` : (2,24 ; 0,35 ; 0), -90 deg).
