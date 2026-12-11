# Rapport agent S (iter.12) — mode CLAY, build, driver, assemblage, sons

Changement de demande : la vidéo Blender minimaliste (clay) sert de guide à l'appli vidéo-vers-vidéo de l'utilisatrice. Aucun Cycles lancé ; Workbench/Eevee, `nice -n 15`, 1 thread, 1 process à la fois.

## Fichiers (tous créés, aucun fichier existant modifié)
- `studio_spring/tasse_clay.py` : `apply_clay` (remplace TOUS les matériaux par des aplats : Mila rouge, Phil bleu, table beige, tasse blanche, poudre/grains brun, pâte brun foncé, nuages brun clair, pot vert, couvercle vert foncé, éponge jaune, auréole/miette, yeux noirs ; coupe particules/cheveux, widgets `cs_*`, `PROXY_*`, EXT_*), Workbench FLAT + cavité + contour + ombres, AA 8, sans texture, couleurs EXACTES (conversion sRGB->linéaire, vue Standard). `setup_mask` : aplats ID purs sans AA/dither (R = Mila, B = Phil, vert = pot...). `setup_depth` : Eevee + matériau de remplacement (Camera Data View Z Depth -> Map Range 0,8..2,6 m, blanc = près), vue Raw, SANS compositor. `render_frames` : PNG par image, reprise, `.part.png`.
- `studio_spring/tasse_build.py` : `--shot P1..P9 [--layer clay|depth|mask] [--frames a:b] [--res] [--out] [--blend base.blend] [--save] [--cubes [--chars]] [--build-only] [--list]`. Plages d'images globales 0..455 (48,60,29,19,48,60,31,60,101 = 456 = 19,0 s). Scène réelle = `tasse_trajectoires.build_all` (appelle `tasse_set.build_set`, efface tout) -> Spring + Phil -> `tasse_choreo.build_all` -> `tasse_cam.build_cameras/use_shot`. Imports tardifs avec message clair si un module manque. `--blend` : la base (chorégraphie lente) est construite une fois puis rouverte pour chaque plan/couche.
- `out/run_tasse_clay.sh` : driver idempotent (9 plans, 720x1280, 24 img/s natifs, `nice -n 15`, verrou `/tmp/tasse_clay.lock`, `--check` = comptage par plan/couche ; variables LAYERS, SHOTS, RES, CUBES). NB : `out/` est ignoré par git -> ajouté avec `git add -f`.
- `studio_spring/tasse_assemble.sh` : concatène P1..P9 dans l'ordre, 24 img/s, sans interpolation, libx264 crf 14 ; sorties `out/tasse/final/tasse_clay.mp4` (+ `tasse_depth.mp4`, `tasse_mask.mp4` si complets ; refuse si des images manquent).
- `studio_spring/tasse_sound.py` : 6 sons numpy (couvercle, poudre, éponge mouillée, éternuement, pot sur tasse, soupir), lit `out/tasse/anim_events.json` (sinon repli écrit avec `"fallback": true`), mixe 19 s -> `out/tasse/final/tasse_sound.wav` (mesuré -15,9 LUFS, crête -2,9 dBFS ; loudnorm ffmpeg à la livraison), `--mux` -> `tasse_clay_son.mp4`. NB : P écrit ses événements dans `out/tasse/choreo_tracks.json` (clé `events`), pas dans `anim_events.json` : raccord à faire (format attendu `{"events":[{"name","frame"}]}`, noms lid/powder/sponge/sneeze/pot_cup/sigh).

## Preuves
- Environnement : le conteneur n'avait pas libEGL -> Workbench/Eevee plantaient ; `apt-get install libegl1 libegl-mesa0 libgl1-mesa-dri libgbm1` règle (llvmpipe). A refaire si le conteneur est recréé.
- Cubes provisoires, trio clay/masque/profondeur lu avec Read (`scratchpad/trio.png`) : aplats lisibles, masque exact (valeurs 0/127/255 après dither=0), profondeur dégradée correcte.
- Vrais Spring + Phil (mode `--cubes --chars`, P1 540x960) : Mila rouge, Phil bleu, table beige, tasse blanche, pot vert, éponge jaune, miette brune ; image lue avec Read. 36 s de build, rendu < 1 s.
- Driver complet sur cubes 180x320 : 456/456 images clay en 36 s ; `tasse_assemble.sh clay` -> mp4 24 img/s, 456 images (ffprobe). Fichiers de test effacés avant tout vrai rendu.
- Sons : 6 wav + mix mesurés (voir ci-dessus).

## Limites / à faire
- Chaîne réelle T+P+S (`tasse_build.py --shot P1` sans `--cubes`) : lancée, build de la chorégraphie > 15 min (1 thread, nice) au moment de la rédaction -> NON vérifiée de bout en bout ; elle est écrite sur l'API réelle de T/P (build_all, build_cameras, use_shot). Premier essai à faire par le coordinateur : `out/run_tasse_clay.sh` construit la base une fois (`out/tasse/tasse_base.blend`).
- `tasse_choreo.TABLE_Z = 0,74` vs plateau T 0,70 : à recaler (sonde Q0).
- Profondeur Eevee sur llvmpipe : 3 s/image à 360x640 ; à 720x1280 compter ~10 s/image (456 img = ~75 min) : lancer `LAYERS="clay"` d'abord.

## Leçons (pour MEMOIRE H)
- Workbench/Eevee exigent libEGL dans le conteneur (apt) ; sans lui le process bpy sort sans message au premier rendu.
- Palette sRGB -> linéaire avant `diffuse_color`, vue Standard, dither 0 : sinon couleurs ternies et masques à ±1.
- `tasse_set.build_set(clear=True)` efface toute la scène : toujours le construire AVANT d'importer les rigs.
- Build de chorégraphie lent : le sauver une fois en .blend de base et rouvrir par plan.
