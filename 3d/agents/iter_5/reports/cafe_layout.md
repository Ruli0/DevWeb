# cafe_layout (it.5) - MESURE + VU
## Fait
- `studio_spring/cafe_layout.py` : `build_cafe(scene, assets_loader=None)` -> SimpleNamespace(root 'CAFE', objs, anchors, metrics) ; `poly_count(cafe)`.
- Contenu : sol plank_flooring_04, plafond, murs droit/gauche/fond (mur avant absent), fenetre 3,0 m (cadre + exactement 2 montants + plan emissif bleu nuit, pas de verre), porte (cadre + noir chaud), comptoir (corps + plateau a 1 chanfrein, dark_wood), espresso (boite + 2 cylindres), 3 tabourets (instances liees, echelle 0,88), 1 table ronde + theiere, tasse + soucoupe tea_set_01 sur le comptoir, 2 bouteilles, 1 etagere murale, 1 suspension, plante sur l'appui.
- IMPORTANT : Spring ne peut pas etre deplace (poses IK en monde, meshes non parentes : deformation mesuree en bougeant `rig.location`). Le decor est donc translate pour que `mila_spot` = (0,0,0). Tous les anchors sont dans ce repere.
- MESURE : build 0,2 s ; 50 948 polys ; stool assise 0,66 m (0,751 x 0,88) ; table 0,746 ; comptoir 1,02 ; fenetre 3,0 m, 2 montants ; ecart tasse/soucoupe -0,002, soucoupe/comptoir 0,000 ; aucun chevauchement > 2 cm hors pieces d'un meme modele (plante) ; aucun meuble a < 1 m de Mila ; `apply_cafe_materials` OK (21 mats, rugosite min 0,45 = metal).
- Projection camera : `camera_cup` (85 mm) tasse+soucoupe x 0,29-0,71, y 0,23-0,65 de l'image (42 % de large, centre) ; `camera_wide` (28 mm, cible = camera_wide + (0,4.7,-0.25)) comptoir x 0,66-0,90 (tiers droit), fenetre x 0,38-0,70.
- VU : `out/spring/iter_5/layout_wide.png` (640x360, 16 spp, LOD half, lumieres de test, 17,7 s, VmHWM 3,97 Go) : Mila entiere (~47 % de hauteur), porte a gauche, fenetre bleue au centre, bar + tabourets + suspension + tasse a droite, parquet lisible.
## Imparfait
- 3 rendus faits (2 premiers invalides : Mila deplacee) ; le plan `cup` n'a PAS ete rendu, verifie par projection seulement.
- Fenetre : bleu plat (plan emissif), 3 vitres identiques ; eclairage de test uniquement, a refaire par cafe_lighting. Murs plats sans plinthe. Etagere vide, orientation (face -X) non verifiee en gros plan.
- Comptoir adosse libre cote service (X 2,55-3,2 = 0,65 m) : serveur a loger en it.6.
## Demandes
- build_cafe.py : ne pas bouger `rig` ; utiliser anchors tels quels (Mila a l'origine). Cameras suggerees : wide = anchors['camera_wide'] vers camera_wide+(0,4.7,-0.25), cup = anchors['camera_cup'] vers table_cup+(0,0,0.05).
- cafe_lighting : source chaude a la suspension (anchor `lamp` non fourni : lampe a (2.5,0.7,1.54) ; sa base z=1,535).
