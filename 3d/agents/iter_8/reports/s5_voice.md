# S5 voix (gros plan « Un café, s'il vous plaît ») - build_night.py (S5 seul), anim_speak.py, voice_mix.py
## Fait (mesure)
- `build_night.py --shot S5` ok (~55 s, VmHWM 1,0 Go). 720x1280, 20 spp, cheveux full, 36 frames (0..35), cles paires, jacket off, lumiere preset `hero` (S4).
- Camera `cam_s5` (creee par `make_camera` dans `_choreo_s5`, cafe_lighting intact) : 3/4 oppose a S4 (cote +X, S4 = cote -X), 78 mm, f/2.2, 1,55 m, DOF sur l'oeil proche.
- Voix : `envelope_from_wav(voice_mila.wav)` (33 valeurs) ; phonemes aligned sur l'enveloppe mesuree (Un 0,07-0,19 | ca 0,22-0,34 | fe 0,44-0,61 | silence 0,61-0,76 | s'il 0,77-0,90 | vous 0,92-1,03 | plait 1,06-1,24) ; `build_speech(f0=2, blinks=False, env_follow=0.7)`. Nouveau parametre `anim_speak.build_speech(env_follow=0.0)` (defaut = comportement inchange) : melange l'ouverture de machoire des voyelles avec l'amplitude reelle.
- Correlation machoire (courbe `mouth_ctrl.z` lue dans le .blend) / enveloppe, aux frames cles : 0,77 (0,63 sans env_follow ; 0,84 sur la serie interne). Machoire max ~22 mm sur « fe », fermee dans le silence 0,61-0,76 (frames ~16-18).
- Smile `anim_smile` 0,35 : debut f16, pic f34, poids ~0,75 du pic a f36. Regard `anim_gaze` : camera f0-18 (hochements de cible -7 cm a f12), puis ailleurs (-0,5, -1,3, 1,4) cote -X (« Phil »), hochement f28 ; 1 clignement, 1 saccade ; erreur d'oeil build : max 2,2 deg.
- `voice_mix.build_audio(shot_start_s, voice, total_s, out_path, ambience=None)` : voix a shot_start+0,1 s (adelay), loudnorm -16 LUFS + limiteur, AAC 48 kHz stereo 192k. Teste (ffprobe : aac, 2 ch, 48000 Hz, duree exacte 10,000 s ; silencedetect : fin de voix a 7,85 s pour shot_start 6,5). Test ambience aussi ok.
## check_it8
- `check_it8.py S5_draft.blend` : 1 bloquant `eye_angle` (ecart median 3,04 deg > 3,0 ; max 3,8) : check_it8 prend par defaut la cible Phil pour S5 ; avec mes cibles (meta gaze_targets) l'ecart median reste ~3,0 (saccade + calibration en tete tournee). Marginal, pas de pic > 7,5. Autres criteres ok (0 cle impaire, rig 0, pas de flip main). Cadrage non verifie par moi.
## Imparfait / honnete
- La synchro est a 12 images/s (on twos) : syllabes de 80-120 ms = 1-2 cles ; lisible comme « ca parle vite », pas phonetique. Voir rendus ci-dessous.
- QA `head` mesure 0 mouvement de tete (limite du QA aussi sur S4) : hochement visible surtout via le regard.
## Demandes
- Coordinateur : S5 est mis dans ORDER (dernier). check_it8 : mettre PHIL_HEAD par defaut pour S5 est faux pour ce plan (cibles = camera puis (-0,5,-1,3,1,4)). Audio : `build_audio(shot_start_s, 'assets/audio/voice_mila.mp3', total_s, out)`.
## Rendus regardes (360x640, 6 spp, cheveux off, out/spring/iter_8/s5r/)
- f14 (« fe », pic d'enveloppe) : bouche ouverte, langue visible, regard camera ; f18 (silence 0,61-0,76) : bouche fermee, clignement en cours (blink tombe sur le silence, bien). Ouverture/fermeture nettement visibles ; cadrage = tete + epaules, 3/4 cote +X lisible. Visage plus « surpris » sur « fe » (sourcils accent) : baisser brows si trop.
- Note : render_queue prend deja le flock : ne PAS l'envelopper dans `flock /tmp/render.lock` (auto-interblocage).
