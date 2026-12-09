# import_spring (it.4) - MESURÉ (aucun rendu)
## Fait
- `studio_spring/import_spring.py` : `append_spring(scene)` + `set_particle_lod(ns, 'full'|'half'|'off')`.
- Mesures : append 3,9 s ; hauteur 1,377 m ; unresolved_drivers = 3 (SIM-Hair_sim.ponytail/side_hair hide_viewport, RIG-Spring pass_index) ; 28 geo_objs, 5 hair_objs ; rig.action None ; fps 24 ; 0 image manquante ; aucun objet rig.*/hair_proxy avec hide_render=False.
- `forbidden_assets` : 46 entrées (objet | matériau | fichier), principalement MAT_spring.jacket (fabrics/*, grunge/*), listées telles quelles.
- LOD : 'off' = show_render du modificateur particules coupé ; 'half' = rendered_child_count x0,5 ; 'full' = restauré.
## Imparfait
- Hauteur : les 2 cornées ont une bbox aberrante au repos (±5,9 m), ignorées (objets > 2,5 m de haut) ; sans cela 11,7 m.
- LOD non mesuré en rendu (budget), seulement en état Python.
## Demandes
- Aucune. `ns` porte aussi `root` (collection CH-spring).
