# SON-A (it.9) rapport

Fichiers : studio_spring/sound_design.py, studio_spring/sound_timeline.py (commits 9411fc7 + suivant). Stems + catalog.json dans out/spring/iter_9/sound/ (ignores par git).

## sound_design
- 12 stems du contrat (48 kHz float32), `render_all(out_dir)`, `apply_reverb(x, profil)` (rue/cafe/voix_cafe, FFT, RT60 0,3-0,5 s), selftest `--selftest` PASS : determinisme (hash identique), pas de NaN, crete max 0,80, energie <80 Hz <= -20 dB, centroide pas wet 1792 Hz vs bois 206 Hz, cloche 3 partiels a +66 dB du plancher, pluie sans raie (max +12,7 dB < 15), murmure : bosse 3-5 Hz +1,9 dB (< 6).
- Niveaux : lits RMS -26 dBFS (room_tone -30), evenements crete 0,8 (voir catalog.json : dur, rms, crete, centroide).
- Spectrogrammes regardes (3 planches) : pluie large bande sans tonalite ; murmure a structure formantique avec silences ; nappe 2 accords visibles ; pas wet = corps + chuintement 2-6 kHz, pas bois = corps grave amorti ; loquet = 2 clics puis souffle grave ; cloche = 4 partiels inharmoniques ; tasse 3 modes.
- Defauts : pad a energie surtout 100-400 Hz (peu audible sur telephone, c'est voulu bas) ; pas bois pauvres en aigu (centroide 206 Hz, le mixeur peut les remonter de ~3 dB) ; cloche a decroissance plutot longue (fondamental ~0,55 s) ; cuiller/tasse tres pures (partiels ceramique nets).

## sound_timeline
- `build_timeline(shots, fps, events_path)` : frames reelles via assemble_video.shot_frame_files, crossfade_in lu (True->4, int->N), plans <2 frames ignores. Selftest PASS (coupes franches, crossfade 4, S0 present, S3a absent, S5 partiel, anim_events lus, t arrondis a la frame).
- Champs ajoutes au contrat (inoffensifs) : `scene_switch_t`, `fps`, evenements "bed_*" (rain bus amb_ext avec gain_int_db=-30 / lowpass_int_hz=2000, murmur amb_int, room_tone room, pad music duck_db=-12) ; `voice.t` = t0_S5+0,10 (non arrondi).
- Repli constantes actif tant que anim_events.json est absent (fallback=true).
