# materials-stage (it.3) — toon.py, materials_outfit.py, stage.py — rendu --iter 71

## Changé
- toon.py : `cel()` selon spec (ombre = mix(base*0.70, SHADOW_VIOLET lin (0.28,0.14,0.42), 0.35), `light_dir`, `face=True` -> FACE_LIGHT_DIR (-0.15,-0.80,0.55) + FACE_THR -0.15 ; rim supprimé ; anciens kwargs ignorés).
  Épaisseur : px=1.6 pour 360 px de haut (x h/360 en HD), distance = centre de la bound_box (l'origine des meshes skinnés est 0 -> la face cam avait un contour 2x trop épais),
  sourcils x0.6 seulement (tête non amincie). Handler `render_pre`/`frame_change_pre` idempotent.
  IMPORTANT : `render.configure_render` (appelé APRÈS stage.setup dans build_character.render_all) réactive denoise + AgX ; le handler render_pre de toon.py les REFORCE (denoise off, adaptive off, Standard, look None). Aucune modif de pipeline/ nécessaire.
- materials_outfit.py : tout en cel (cloth, cloth_pants, cloth_shirt, shoe, shoe_sole #F7F4EE, accent), plus de trame/bump/sheen ; `SKIN_LABELS` += `mouth_in` ; label non cloth|shoe|accent ignoré.
- stage.py : appelle `toon.configure_cycles_for_toon(sc)` + `toon.apply_outlines(ctx)` en fin de setup ; DOF face cam off (f/16) ; 3 caméras gardées ; plus d'AgX.

## Vu / mesuré (full.png, 640x360, 12 éch.)
- Blouson jaune lit mesuré (217,162,27) vs cible (217,162,28) : OK. Ombre (172,124,108) = violet-rosé ; B_ombre/B_lumière linéaire ~14 (>=1.5) : OK.
- Blouson : 70 % des pixels = 2 plateaux purs (lit/ombre), reste = bord anti-aliasé et contour/mains/cou dans la fenêtre de mesure ; 2 niveaux nets visibles à l'oeil.
- Contour sombre (lum<0.2 à <=2 px) sur ~80 % du pourtour de silhouette (cible 85 %) : NON atteint. Manquants : bas du jean (bleu marine lum ~0.2, contour de 1 px fondu dans l'anti-aliasing sur fond gris) et chaussures blanches (contour fin) ; px=2.2 n'a pas amélioré (79 %) donc remis à 1.6. Mesure bruitée par l'ombre au sol.
- face.png : contour fin continu autour de la tête, rien dans l'oeil/paupières (Lid*/Eye* exclus) ; pas de silhouette noire (câblage Backfacing OK). Le visage noir vu en début de session venait de materials_skin (pas encore en cel), résolu depuis par leur version.
- Semelle blanche nette, plus de corail sauf accents ; jean bleu avec ombre violette bien lisible.

## Reste faux
- Contour : 80 % < 85 %, trait d'1 px parfois pâle sur chaussures/jean ; essayer px 2.0 + plus d'échantillons (AA) ou épaississement local des chaussures.
- Personnage sans ombre/lumière de scène (assumé) ; .glb sans contour.
- Mains sombres en full (matériau peau / main, hors périmètre).

## Demandes
- Aucune au pipeline (le handler gère denoise/AgX). materials_skin : utiliser `toon.cel(nt, lin_socket, face=True)` pour la tête.
