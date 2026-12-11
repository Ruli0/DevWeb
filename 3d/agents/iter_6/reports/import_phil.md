# import_phil.py (agent A, it.6) - MESURE (bpy headless, Spring + Phil dans la meme scene, sans rendu)

## Fait
- `append_phil(scene) -> ns(rig, geo_objs[15], hair_objs[GEO-phil_hair.scalp], height, forbidden_assets, unresolved_drivers, root, new_objects)`, `place`, `set_hair_lod` (alias `set_phil_particle_lod`), `set_visible`, `set_quality`, `credit_line`, + `used_materials`, `rendered_objects`, `measure_height`.
- Append 2,8-3,6 s (< 5 s) ; 81 objets ajoutes ; **0 collision** (aucun `.00x` sur objet, 0 objet Spring renomme) ; materiaux Phil 24 tous prefixes `phil.*`, aucun commun avec Spring.
- Hauteur (corps + coiffure via `GEO-phil_hair.mesh`) **1,592 m** (corps seul 1,514) : dans 1,60 +- 0,03. Echelle 1,0 forcee.
- `place(ns,(3,0,0),-90)` : `IK-Wrist.L` monde = attendu, **erreur 0,0 mm**.
- hide_render : widgets, helpers, lattices, `hair.mesh`, `groom_base`, proxys `scalp-base/thin/loose`, variante distressed -> caches (les proxys et groom_base etaient `hide_render=False` dans le fichier, seulement `hide_viewport` pilote : ajoute). Dents carrees cachees par driver. 16 objets rendus (15 geo + scalp). `set_visible(False)` -> 0 objet Phil rendu (collections), `True` restaure 16. Drivers hide_* du fichier conserves.
- Action du rig : `None` au chargement, NLA vide ; les 12 actions `RIG.Phil_*`/`Phil_face_*` restent (utilisees par contraintes) et ne sont jamais assignees.
- LOD : half = base 400->200, thin 100->50 (loose 2, sans enfants : inchange) ; off = `show_render=False` des 3 modifieurs ; full restaure.
- `set_quality` ecrit `Properties_Character_Phil['Quality']` (0/1/2). `credit_line()` = « Phil - Sprite Fright, Blender Studio | studio.blender.org | CC-BY 4.0, modifie ».
- `forbidden_assets == []`, `unresolved_drivers == []`, 8 images, toutes packed (chemins `assets/phil_dl/maps/*` absents du disque, sans importance), 0 manquante.

## Materiaux/images utilises
Materiaux : phil.body, eyebrows, eyes, eyes_dots, eyes_pupils, flipper_{blue,green,loop,orange,purple,red,sole,yellow}, gums, hair-particles, head, inner_mouth, shirt, shorts, shorts_rim, teeth, tongue (+ hair_mesh, hair-particles.distressed charges mais non rendus).
Images : phil.skin, head_freckles, food_stains, dirt_map, bruise_map, clothes, **phil_shirt_logo.png + .sdf.png (Union Jack : encore 2 noeuds dans phil.shirt, a supprimer par B `neutralize_shirt`)**.

## Imparfait / Demandes
- RAM/temps de rendu non mesures ici (pas de rendu) ; `check_phil` et architecte : VmHWM cup cheveux full.
- Architecte : `place` ne gere pas la hauteur d'estrade (z libre via `loc`) ; Phil au sol z=0.
- Pas teste : `set_visible` combine a un rendu reel (driver `hide_render` de scalp gere par la collection racine).
