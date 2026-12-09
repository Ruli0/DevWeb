# cafe_lighting.py (it.5)
## Fait
- `setup(scene, cafe, mila_bounds)` -> `{wide, face, cup}` ; `cafe` peut être None (défauts DIRECTION §2). Anchors lues si présentes : `window_center`, `bar_top_center`, `table_cup`, `camera_wide`, `camera_cup` ; objets du layout dont le nom contient hanging/suspension/lamp -> source ponctuelle chaude 2800 K.
- Monde : `pond_bridge_night_1k.hdr` x (0.6,0.8,1.0), visible seulement par `Is Camera Ray`, sinon noir 0.002. AgX.
- Lumières : suspension (point 110 W), key latérale bar 3000 K (area 150 W), lampe comptoir (15 W), area bleue baie (150 W), rim bleu (110 W), fill faible (14 W). Caméras : wide 28 mm f/5.6, face 85 mm f/2.8 (3/4 côté -X), cup 85 mm f/4 ; `cam['look_target']` conservé. `set_hair_lod_for`: wide half / face full / cup half.
- `configure_cycles(spp=16, res)` : clamp spp 8-24, adaptive 0,04 min 8, OIDN + albédo/normal, bounces 5, clamp indirect 3, caustiques off, light tree.
## MESURÉ (2 rendus 640x360, 16 spp, LOD half, sous flock, décor provisoire en boîtes, 1re version des puissances)
- face 18,1 s, wide 15,7 s ; VmHWM 5,2 Go (half, 640x360, boîtes).
- Luminance moyenne PNG (lecture bpy, à interpréter prudemment) : face 0,57, wide 0,49 -> TROP CLAIR (cible 0,10-0,30) ; saturés 0,0 / 0,07 % ; noirs 0,03 / 0,01 %.
## VU (Read)
- wide : Mila entière, bar à droite, fenêtre bleue au fond, HDRI visible à gauche (pas de mur), mais pièce délavée, sol rose, peu de contraste chaud/froid.
- face : image INVALIDE (Mila décalée : j'ai déplacé `rig.location`, ce qui déforme le mesh ; regard/oeil en vrac). Visage non évalué.
## Corrigé après mesure, NON re-rendu (budget 2 rendus épuisé)
- Puissances réduites (~-40 à -70 % : 220->110, 260->150, 500->150, 150->110, 35->15) pour viser 0,10-0,30 ; à vérifier.
## Imparfait / Demandes
- Visage < 5 % noirs et lum 0,10-0,30 non démontrés ; cadrage face/cup non validés. Ne pas déplacer `rig.location` : poser Mila via le mécanisme de `pose.apply`/build_cafe, et passer `bounds` mesurés après pose.
- Layout : exposer anchors `window_center`, `bar_top_center`, `table_cup`, `camera_wide`, `camera_cup`, et nommer la suspension avec `hanging`/`lamp`. Un rendu de réglage (puissances) à faire dans build_cafe avec le vrai décor.
