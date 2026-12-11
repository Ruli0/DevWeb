# SON-B (it.9) rapport

Fichiers : studio_spring/sound_mix.py (build_film_audio, mix numpy, ducking, master -14 LUFS + limiteur look-ahead 5 ms + verif TP x4, WAV + AAC 160k, mix_report.json), studio_spring/check_audio.py (Q1-Q12, GO/NOGO), studio_spring/build_film.py (bloc audio : try sound_mix sinon repli voice_mix, fichier propre avant edition), agents/iter_9/reviews/son.md.
Film test : out/spring/iter_9/film_test_son.mp4 (plans iter_8, 10,0 s) ; sons : out/spring/iter_9/audio.m4a/.wav ; spectrogrammes out/spring/iter_9/sound/spec_mix_events.png.
Metriques : -14,2 LUFS, TP -1,53 dBTP, voix-fond 31 dB, M max -8,2 LUFS, audio = video 10,000 s, md5 identique sur 2 builds, check_audio GO (12/12). 4 timelines variantes (xf=True, S3a/S3b absents, S1+S2+S5, S0 present) : GO.
Corrections SON-A au mixage : pas bois +3 dB aigu, nappe + harmoniques 450-3500 Hz, cloche queue raccourcie (tau 0,16 s).
Reserves : timeline en repli constantes (fallback, +-2 frames) tant qu'anim_events.json est absent ; criterion Q3 base sur le LUFS momentaire (M >= -12) plutot que S ; bande sombre ~600 Hz au spectrogramme a surveiller. build_film.py lit toujours iter_8 (chemin F) : le coordinateur le passe en iter_9.
