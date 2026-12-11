# Notes du coordinateur après lots 0-1 (valent AU-DESSUS de FINAL.md en cas de conflit)
- Porte : open_deg=80 (couloir 0,54 m). Mila entre épaules de face ou de 3/4 ; si collision corps/battant → élargir l'ouverture dans door_street (C1 peut demander) ou passer porte déjà ouverte (repli §4).
- Portemanteau : rack_hook=(-3.2, 0.7, 1.55) (A2 le plaçait dans le mur). Crochet au-dessus de la tête de Mila : le geste S3a vise le COL / épaules, pas le crochet.
- anim_walk v2 : cadence 134-139 pas/min sort hors cible ; accepter ≤ 140. À 0,65 m/s, 36 frames = 0,6 m seulement : S1 (rue) = distance ≤ 1,2 m en 18 images uniques (36 frames) avec already_walking=True, ou S1 raccourci. Jamais de glissement.
- build_speech(blinks=False) dès que build_gaze(blink=True) est appelé.
- Mains : utiliser anim_hands.rot_of (pas anim_cup.rot_of, rotation impropre → poing parasite).
- S5 (tasse pleine main) NON VALIDÉ : build_cup_full échoue (pénétration 20-42 mm). C1 : essayer UNE fois hold=(0.40,-0.04,1.0) sur la vraie tasse ; si pénétration > 3 mm → S5 supprimé (repli §4), ne pas insister.
- Hero (S4) : décor et lumière GELÉS maintenant (cafe_decor.py, cafe_lighting.py : plus de modification).
- Vérifier sourire sur cam_hero dans C2 (image regardée).
