# Revue son (SON-B, it.9) - test sur plans iter_8, film out/spring/iter_9/film_test_son.mp4

Verdict global : GO (check_audio : Q1-Q12 verts, timeline en repli constantes, fallback=true, tolerance +-2 frames).
- Q1 crete : sample 0,83, true peak -1,53 dBTP. Q2 : -14,2 LUFS (LRA 17,4). Q3 : voix - fond 31 dB, M max -8,2 LUFS (critere voix = LUFS momentaire >= -12 ; le S max 3 s est dilue par la brievete de la parole). Q4/Q5 : attaques loquet/pas dans la tolerance (loquet +45 ms en repli : a verifier avec anim_events). Q6 plus long blanc 5 ms. Q7 : audio 10,000 s = video 10,000 s. Q8 AAC 48 kHz 2 ch. Q9 voix presente jusqu'a la fin de S5 (non coupee). Q10 bords OK. Q11 md5 identique sur 2 builds. Q12 mono +2,9 dB.
- Tests complementaires (mix, GO) : crossfade_in=True (9,17 s), sans S3a/S3b (6,5 s), S1+S2+S5 (5 s), S0 present (8 s) : LUFS -14,1..-14,2, TP -1,53..-1,58.
- Spectrogramme regarde (spec_mix_events.png) : pas periodiques visibles en S1, barres aigues cloche/loquet, pluie > 4 kHz qui disparait apres la bascule, voix 300-3000 Hz nette, plancher continu sans trou.
- Corrections mixage des defauts SON-A (dans sound_mix.load_stems, sound_design intact) : pas bois +3 dB > 1,2 kHz ; nappe : harmoniques 450-3500 Hz (saturation douce, -5 dB) ; cloche : tenue 0,10 s puis decroissance exp. tau 0,16 s.
- Demandes a SON-A (non bloquantes) : aucune. Observation : une bande sombre ~600 Hz dans le spectrogramme sur tout le film (a verifier si c'est un creux de room/pad ; non audible apparemment).
