# cafe_materials (it.5) - MESURÉ + VU
## Fait
- `studio_spring/cafe_materials.py` créé : `replace_spring_fabrics(ns)` et `apply_cafe_materials(cafe)` (cette dernière non testée : pas de décor encore).
- Méthode : chaque Image Texture `fabrics|grunge` -> image générée en mémoire (sans chemin) = structure luminance de `wool_boucle_diff_1k` (tissus) ou `brown_leather_albedo_1k` (bottes) x couleur moyenne de l'image d'origine (désaturée 15 %). Normal-maps tweed -> normale plate. Grunge/bump/disp -> masque gris moyen. Liens de nœuds inchangés ; roughness Principled non liée >= 0,6 sur les matériaux laine. `TEX_spring_*` intacts.
- `brown_leather` téléchargé (albedo/rough/nor_gl 1k jpg, 2 Mo) dans `assets/polyhaven/textures/brown_leather/textures/`. Manifest non mis à jour (hors de mon fichier).
- MESURÉ : 49 images remplacées en 5,7 s ; `remaining_forbidden == []` ; recomptage `import_spring._forbidden_assets` : **46 -> 0** (aucun matériau restant).
- VU : `out/spring/iter_5/mats_full.png` (640x360, LOD full, 1 rendu, 24,6 s) vs `out/spring/iter_4/full.png`. Pull toujours rouge-orangé lisible avec trame de laine, bottes brun cuir OK, cheveux inchangés.
## Imparfait
- Pull un peu plus sombre/saturé, perd le dégradé orange et les points ; poignets crème devenus brun foncé ; écharpe et pantalon plus sombres (les images servaient de masques/ramps, la moyenne x structure laine les assombrit).
- Le visage paraît plus sombre sur ce rendu 640x360 (non lié aux matériaux a priori, éclairage lighting.py ; non vérifié).
- Les images générées sont dérivées de CC0 PH mais n'ont pas de chemin fichier : le crédit Poly Haven reste à la charge de credits.txt.
## Demandes
- build_cafe.py : appeler `cafe_materials.replace_spring_fabrics(ns)` juste après `append_spring`, puis recompter `forbidden_assets = import_spring._forbidden_assets(ns.geo_objs)` (ns.forbidden_assets est figé à l'append).
- Si poignets crème voulus : itération suivante, éclaircir le matériau jacket (poignets).
