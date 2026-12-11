# Rapport agent D (decor tropical + serpent) — iter.12, scenario v3
Fichiers crees : `studio_spring/tasse_jungle.py`, `studio_spring/tasse_serpent.py` (aucun fichier existant modifie). Preuve : 8 images Workbench 360x640 dans `out/tasse/test/D/` (+ `sheet_snake.png`), lues avec Read, notees dans JOURNAL.md.

## Usage
- `tasse_jungle.build_jungle(scene)` apres `tasse_set.build_set()` : masque FLOOR/WALL de T (hide_render), ajoute terrasse + pilotis + balustrade (z 0,80), tronc du serpent, vallee. `fix_cameras()` releve clip_end a 60 m (T le fixe a 20 m).
- `tasse_serpent.build_snake(scene)` : courbe NURBS `snake_body` (12 points) + 12 hooks `snake_ctl_NN` + `snake_head`, yeux, langue ; une cle LINEAR par image (456). `snake_events()` : 13 evenements {name, t, frame, desc}.
- Test : `nice -n 15 .venv/bin/python studio_spring/tasse_serpent.py --test out/tasse/test/D --all` (≈6 s) ; decor seul : `tasse_jungle.py --test <dossier>`.
- Noms compatibles tasse_clay : terrace_*, palm_*, leaf_*, hill_*, river_*, sky_*, snake_* (yeux snake_eye_*).

## Evenements serpent (24 img/s, image = round(t*24))
apparition 4,3 s (f103, glisse sur la lisse depuis la gauche) ; dressage 5,7 s (f137) ; balancement 7,0 s (f168) ; 1er recul 10,5 s (f252) ; reprise 12,0 s (f288) ; anticipation 13,8 s (f331) ; attaque 14,3 s (f343, 5 images) ; impact du pot 14,5 s (f348) ; dans la tasse 15,0 s (f360) ; queue qui s'agite 15,0-16,3 s ; sort la tete groggy 16,0 s (f384) ; quitte la table a gauche 16,9 s (f406) ; masque 18,3 s (f439).
Longueur du corps recalculee a chaque image : 1,189-1,200 m (bissection). Aucune morsure, aucun contact avec un personnage.

## Coordonnees (Blender = tasse_set.W(plan))
Tasse C Blender (-0,20 ; +0,05), bouche z 0,79 ; impact (-0,10 ; +0,08 ; 1,02) = plan (-10 ; -8 ; 102) cm ; tete du serpent dressee Blender (-0,02 ; 1,22 ; 1,65) entre les deux tetes, passage de l'attaque dans le couloir x≈-0,05 entre ELLE et LUI ; tronc (-0,78 ; 1,55).

## Limites honnetes
- Horizon a ~55 % du cadre (hauteur d'oeil des cameras de T ; plus bas demanderait de relever le tangage des cameras). La balustrade (z 0,80) cache le sol proche : la vallee n'est vue qu'a partir de y 7 m ; la riviere est une bande fine (foreshortening).
- Palette clay en mode categorie : une seule couleur pour collines/montagnes (couches perdues) ; mes couleurs par couche ne valent que pour le Workbench de test.
- Le serpent traverse le tiers bas du cadre pendant la chute (14,5-15,0 s) et dans la tasse : inevitable. Son apparition (4,3-5,7 s) est hors champ de P3 (cadre serre sur LUI) : premiere vue nette en P5 (dresse).
- Choc pot/serpent : la trajectoire du pot actuelle de T (eternuement 12,7 s, bord de tasse 13,2 s) ne correspond pas : voir DEMANDE dans JOURNAL.md. Le serpent n'est pas physique (pas de collision) : la tete traverse la paroi de la tasse de quelques mm.
- Pas de motif jaune sur le corps (corps vert, tete + yeux/langue distincts) pour garder une silhouette plate et fiable ; croisements corps/proxy ELLE possibles a la chute (a verifier sur les rigs reels).

## Lecons (a reporter en MEMOIRE H)
- Un fond vu par-dessus une balustrade a hauteur d'oeil n'est visible qu'a grande distance : calculer l'angle de rayon (z_oeil - z_balustrade)/distance avant de modeler la vallee ; le clip_end des cameras (20 m) coupe un fond a 100 m : compresser la profondeur du decor.
- Courbe + Hook par empty (points au repos a l'origine) + une cle LINEAR par image : corps de longueur constante en resolvant la forme par bissection ; fiable en bpy 5.3.
- Plan « etroit » : verifier qu'un personnage secondaire (serpent) est dans le cadre de CHAQUE plan ou il doit agir (P6 etroit : le placer entre les deux tetes plutot qu'a gauche).
