# lighting.py (it.4)
## Fait
- `setup(scene,bounds)` : monde bleu nuit uniforme (0.012,0.020,0.045), pas de HDRI, AgX ; Key area 3000 K (120 W*h², côté -X/-Y), Fill froid faible (5 W*h², énergie key/fill = 24:1), Rim froid arrière (170 W*h²) ; 3 caméras (full 50 mm, three_quarter 70 mm az 35°, face 85 mm f/2.8), TRACK_TO, DOF. Propriété perso `cam['look_target']` = position monde de la caméra (pour viser l'os `look`).
- `configure_cycles(scene,spp,res)` : CPU, adaptive, OIDN, 6 bounces, 24 fps.
## MESURÉ (640x360, 24 spp, T-pose de repos, particules actives, sous flock)
- Luminance moyenne PNG : full 0,149 ; face 0,252 (cible 0,10-0,30 : OK).
- Peau du visage : 0,0 % de pixels noirs (<0,02) ; R/B = 1,42 (joue éclairée R>B : OK). Moitié clé / moitié ombre de la peau : 0,54 / 0,37 (PNG, ratio lumière réel plus fort).
- Temps : ~27 s par image (hors chargement).
## VU (Read)
- full : personnage entier cadré, fond bleu nuit, tunique rouge chaude, modelé lisible, rim discret.
- face : visage complet sans découpe, ombre du nez côté droit, reflets de cornée visibles, peau chaude ; regard NON vers la caméra (os `look` pas piloté en T-pose, voir Demandes).
## Imparfait
- Rim peu visible sur le plein pied ; three_quarter non rendu (budget) ; cadrage `full` testé en T-pose bras écartés (bounds x ±0,4) : à re-vérifier avec la pose idle_stand.
## Demandes
- pose.py/build_spring : appeler `look_at(rig, cam['look_target'])` pour la caméra rendue. Passer `bounds` = bbox monde du rig évalué (mn, mx).
