# SON_FINAL it.9 - plan executable (2 agents)

Projet `/home/user/DevWeb/3d`, python `.venv/bin/python` (numpy 2.x, PAS de scipy), ffmpeg `/usr/bin/ffmpeg`. Pas de rendu video, pas de reseau, tout en `nice -n 19`. Base : SON_DIRECTION.md corrige par SON_CRITIQUE.md (en cas de conflit, SON_FINAL gagne).

## Decisions
- Scope : 9 sons seulement (pluie+vent fusionnes, pas mouilles, pas bois, loquet+souffle de porte, clochette, murmure de cafe, tasse/cuiller, nappe 2 accords, room tone) + reverb. Coupes : whoosh, vinyl, tissu, cintre, door_close, machine espresso (P2 si temps).
- Cible : -14 LUFS integre (accepte -15..-13), TP <= -1,0 dBTP, voix prioritaire (court-terme voix >= -12 LUFS-S, voix - fond >= 10 dB).
- Fondu final 0,25 s sur ambiance/nappe SEULEMENT ; la voix (fin ~1,34 s dans S5 de 1,46 s) n'est jamais fondue (20 ms).
- Aucune modification de `build_night.py`, `assemble_video.py`, `voice_mix.py`. `build_film.py` : un seul bloc (voir SON-B).
- Timeline = frames REELLES (`len(av.shot_frame_files(s))`) de la liste `shots` de build_film, `crossfade_in` lu (True->4, int->N).
- Repli global : si une etape echoue -> `voice_mix.build_audio` (comportement actuel).

## Contrat d'interface (fige, les 2 agents le suivent des T+0)
Stems : WAV 48 kHz float, dossier `out/spring/iter_9/sound/stems/`, noms : `rain.wav` (12 s stereo), `room_tone.wav` (12 s), `murmur.wav` (12 s stereo), `pad.wav` (12 s stereo), `step_wet_L.wav`, `step_wet_R.wav`, `step_wood_L.wav`, `step_wood_R.wav` (0,5 s mono chacun), `door_latch.wav` (0,4 s mono), `bell.wav` (1,2 s mono), `cup_clink.wav` (0,5 s mono), `spoon.wav` (0,8 s mono). `catalog.json` : `{nom: {dur_s, rms_dbfs, peak}}`.
Python : `sound_design.render_all(out_dir) -> dict catalog` ; `sound_design.SR=48000`.
Timeline : `sound_timeline.build_timeline(shots, fps=24, events_path="out/spring/iter_9/sound/anim_events.json") -> {"total_s", "fallback": bool, "shots":[{name,t0,t1,scene}], "events":[{id,stem,t,gain_db,pan,bus,reverb}], "voice":{"t":float,"path":str}}` ; `shots` = liste de dicts `{name, dir, crossfade_in?}` comme `assemble`.
Schema optionnel `anim_events.json` (ecrit par l'integrateur s'il veut) : `{"S1":{"footfalls":[{"frame":int,"side":"L|R"}]},"S2":{"door_open_start":int,"door_open_end":int}}` (frames locales du plan). Absent ou cle manquante -> repli constantes ci-dessous, `fallback=true`, tolerance synchro +-2 frames.
Mix : `sound_mix.build_film_audio(shots, out_m4a, voice_path, mode="full") -> dict metriques` ; ecrit aussi `out_m4a` remplace par WAV `.wav` a cote.

## Constantes de repli
S1 (24 img/s) : premier appui t0+0,10 s, cadence 112 pas/min (0,536 s), alternance G/D, pas "wet", dernier pas avant la fin du plan - 0,15 s. S2 : loquet a la frame locale 4, clochette a la frame 6, bascule EXT->INT a la frame 12 (crossfade 0,35 s), 1 pas bois vers la fin du plan (frame n-6). S3b : 2 pas bois (frames 8 et 20). S4 : cuiller/tasse a 0,3 s. S5 : voix a `t0_S5 + 0,10`. Scene : EXT jusqu'a la bascule de S2, INT ensuite ; S0 present = INT ; plan absent = ignore.

## Niveaux (dB relatifs, voix = 0 ; avant normalisation)
voix 0 ; pas wet -14 ; pas bois -16 ; loquet -10 ; clochette -16 ; tasse -28 ; pluie EXT -20 (INT : lowpass 2 kHz -30) ; murmure INT -24 ; nappe -26 (entree S3a, ducking -12 sous voix) ; room tone -42. Ducking ambiances -9 dB sous la voix, look-ahead 80 ms, release 250 ms.

## Ordre
1. SON-A et SON-B demarrent ensemble (B utilise des stems placeholder generes par lui des T+0, selon le contrat). 2. A livre un premier lot des stems P1 (pluie, pas, loquet, clochette, murmure) en <= 25 min et le signale en committant. 3. B rebranche sur les vrais stems, fait QA + spectrogrammes, 1 boucle de correction (B ne modifie jamais `sound_design.py` : il ecrit ses demandes dans `agents/iter_9/reviews/son.md`, A relit). 4. Dernier : B edite `build_film.py`. Budget total ~60 min.

## Prompt SON-A (synthese + timeline)
```
Tu es SON-A, projet /home/user/DevWeb/3d (python .venv/bin/python, numpy sans scipy, nice -n 19, aucun rendu video, pas de reseau). Lis agents/iter_9/SON_FINAL.md (contrat d'interface) et SON_CRITIQUE.md §2 (recettes realistes).
Tu possedes UNIQUEMENT : studio_spring/sound_design.py, studio_spring/sound_timeline.py, out/spring/iter_9/sound/stems/, out/spring/iter_9/sound/catalog.json, timeline.json. N'edite aucun autre fichier (surtout pas build_night.py, build_film.py, assemble_video.py).
1) sound_design.py : SR=48000 ; graine zlib.crc32(nom) + 90001 (pas hash()) ; filtrage par FFT (reponse Butterworth en rfft) ou biquad numpy, jamais scipy ; fonctions rain, room_tone, murmur (impulsions glottales + formants + silences, PAS un bruit module), pad (2 accords Am9->Fmaj7, wow lent), step_wet(side), step_wood(side) (corps 150-300 Hz + clic 1-3 kHz + chuintement pour wet), door_latch (2 clics + souffle < 500 Hz), bell (partiels 1:2,76:5,40:8,93 decays distincts), cup_clink, spoon, apply_reverb(x, profil in {rue, cafe, voix_cafe}) par FFT (RT60<=0,5 s, wet 8-15 %), render_all(out_dir) ecrit les 12 stems du contrat + catalog.json ; `python -m studio_spring.sound_design --selftest` : determinisme (2 appels = meme hash), pas de NaN, crete < 0,95, pas de contenu < 80 Hz significatif.
2) sound_timeline.py : build_timeline(shots, fps=24, events_path=...) selon le contrat ; t0[i]=t0[i-1]+(n[i-1]-xf_i)/fps avec n=len(assemble_video.shot_frame_files(s)) ; lit anim_events.json s'il existe sinon repli constantes (fallback=true) ; t arrondi a la frame ; voix a t0_S5+0,10 ; plan absent ou <2 frames ignore ; scene EXT/INT selon SON_FINAL. `--selftest --print` : 5 cas (coupes franches ; crossfade 4 ; S0 present ; S3a absent ; S5 partiel) + table lisible.
Criteres : selftests verts ; catalog.json : RMS/crete par stem ; pas wet != pas bois (centroide spectral distinct, mesure et ecrit) ; murmure : pas de pic de modulation 3-5 Hz > 6 dB au-dessus du fond ; clochette 3 partiels mesures ; pluie sans raie tonale (> 15 dB au-dessus du plancher). Priorite P1 : pas, loquet, pluie, murmure, clochette ; si un son est mediocre, le baisser de 3 dB plutot que le supprimer.
Commits : `git add studio_spring/sound_design.py studio_spring/sound_timeline.py` (jamais -A ni .), puis commit avec le message court et les lignes finales :
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01T49q4XEJXBD2V4iiWv5VWY
Commit des le premier lot P1 (T+25 min) pour debloquer SON-B, puis le reste. Rapport final <= 6 lignes (fichiers, resultats des selftests, defauts connus).
```

## Prompt SON-B (mix + integration + QA)
```
Tu es SON-B, projet /home/user/DevWeb/3d (python .venv/bin/python, numpy sans scipy, ffmpeg, nice -n 19, aucun rendu video, pas de reseau). Lis agents/iter_9/SON_FINAL.md (contrat, niveaux), SON_CRITIQUE.md §3-5, studio_spring/voice_mix.py, assemble_video.py, build_film.py.
Tu possedes : studio_spring/sound_mix.py, studio_spring/check_audio.py, agents/iter_9/reviews/son.md, out/spring/iter_9/sound/{mix*.wav,mix_report.json,*.png}. Tu es seul a pouvoir toucher studio_spring/build_film.py, et uniquement le bloc d'audio (voir 3). N'edite JAMAIS build_night.py, sound_design.py, sound_timeline.py (A les possede ; envoie tes demandes de correction dans agents/iter_9/reviews/son.md).
1) sound_mix.py : build_film_audio(shots, out_m4a, voice_path, mode="full"|"voice_only") ; importe sound_timeline.build_timeline (en attendant A, genere des stems placeholder bruit/sinus selon le contrat dans un dossier temporaire et une timeline minimale) ; place les events (echantillon round(t*48000), pan equi-puissance, reverb par profil, fade 5 ms) ; bus amb_ext/amb_int (crossfade = duree du fondu video : 4 img, 3 img aux coupes, bascule porte 0,35 s)/music/foley/voice ; voix : gain par RMS de la partie parlee (0-1,24 s), +2 dB presence 3 kHz, reverb voix_cafe, PAS de loudnorm ; ducking numpy (RMS 20 ms, look-ahead 80 ms, attaque 15 ms, release 250 ms ; -9 dB ambiances, -12 dB nappe) ; master : highpass 60 Hz, mesure `ffmpeg -af ebur128=peak=true`, gain pour -14 LUFS (accepter -15..-13, prioriser la voix), limiteur look-ahead 5 ms, verif true peak <= -1 dBTP par sur-echantillonnage x4 ; fondu final 0,25 s sur ambiance/nappe seulement, voix 20 ms ; longueur EXACTE round(total_s*48000) ; WAV puis AAC `-c:a aac -b:a 160k -ar 48000 -ac 2 -t total` ; mix_report.json (lufs, lra, true_peak, voix-fond dB, plus long blanc, mono L+R vs stereo, duree). Mode voice_only = ancien comportement via voice_mix.build_audio. Tout echec -> repli voice_mix.
2) check_audio.py : mesures Q1 (aucun |x|>=0,999, TP), Q2 (-14+-1), Q3 (voix-fond >= 10 dB), Q4/Q5 (attaques loquet/pas = timeline +-1 frame, +-2 si fallback), Q6 (aucun trou < -60 dBFS > 0,3 s), Q7 (|audio-video| <= 41,7 ms apres mux, ffprobe), Q8 (AAC 48000 2 ch), Q9 (voix dans S5), Q10 (pas de clic aux bords), Q11 (md5 identique sur 2 builds), Q12 (mono : L+R >= -3 dB du stereo) -> JSON + GO/NOGO.
3) build_film.py (EN DERNIER) : `git diff --stat studio_spring/build_film.py` avant ; relire le fichier ; remplacer par `Edit` local le bloc `voice_mix.build_audio(...)` par un appel try/except a sound_mix.build_film_audio(shots, audio, voice, ...) avec repli sur voice_mix.build_audio, sans toucher au chemin F, a ORDER ni a la boucle des plans. Si build_film.py a des modifs non committees d'un autre agent : ne PAS le committer, ecrire le patch dans agents/iter_9/reviews/son_patch_build_film.diff et le signaler.
4) QA REGARDEE : ffmpeg showspectrumpic (1600x600, log) du mix -> PNG, puis PIL pour ajouter des lignes verticales aux t des events (timeline.json) ; LIS les PNG avec Read : verifier visuellement loquet/clochette (barre aigue), pas periodiques, voix 300-3000 Hz, disparition de la pluie (> 4 kHz) apres la bascule, plancher continu sans trou. Un test sur timeline reelle (PNG de out/spring/iter_9/final ou iter_8/final selon dispo), un sur timeline synthetique 8 s et 11 s, un avec S0 absent, un avec crossfade_in=True. 1 boucle de correction max. Ecris le verdict GO/NOGO par critere dans agents/iter_9/reviews/son.md.
Commits : `git add` explicite de tes fichiers (sound_mix.py check_audio.py agents/iter_9/reviews/son.md et build_film.py seulement si propre), jamais -A ni `.`. Lignes finales du message :
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01T49q4XEJXBD2V4iiWv5VWY
Rapport final <= 6 lignes (metriques LUFS/TP, criteres rouges, fichiers).
```

## Repli (resume)
- `anim_events.json` absent -> constantes, `fallback=true`, tolerances +-2 frames, noter dans son.md.
- Stem mauvais -> -3 dB ou version simplifiee ; jamais de bloc a 0 dB faux.
- Cible -14 inaccessible sans limiteur dur -> ramener le fond, accepter -16..-14 avec note.
- Echec complet du mix -> `voice_mix.build_audio` (aucun changement de comportement du film).
- Credits : l'integrateur ajoute "Sons : synthese procedurale originale (numpy/ffmpeg), libre" a `assemble_video.CREDITS` ; les agents son ne touchent pas ce fichier.
