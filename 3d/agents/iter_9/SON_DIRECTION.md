# SON_DIRECTION it.9 - architecte sonore (workflow architecte -> critique -> production)

Projet /home/user/DevWeb/3d, `.venv/bin/python`. Film vertical ~8-11 s, 24 fps, audio 48 kHz stereo AAC. Aucun rendu video ici. Aucun reseau : tout est synthetise (numpy + ffmpeg lavfi). **scipy n'est PAS installe** (verifie) : filtres via numpy (FFT, biquad maison, lfilter-like par `np.convolve`/FFT) ou ffmpeg (`highpass/lowpass/equalizer/aecho/acompressor`). Tout est genere => libre de droits (a noter dans credits.txt : "Sons : synthese procedurale originale").

## 0. Constats lus dans le depot (faits, pas hypotheses)
- `voice_mix.py` : `build_audio(shot_start_s, voice, total_s, out, ambience=None)` ; voix posee a `shot_start + 0.1 s`, loudnorm mono-passe sur la voix, ambiance -26 dB, fondu final 0,05 s. A conserver comme REPLI (mode "voix seule").
- `assemble_video.py` : `assemble(shots, out_mp4, audio=None)` ; crossfade_in = 4 images par defaut (xfade, donc la duree totale = somme frames - 4 par fondu), coupes franches sinon. Le plan audio doit donc etre calcule avec la MEME arithmetique (voir 1.2). Piste AAC 128k : le mixeur produit un .m4a/.wav, `assemble(..., audio=)` le mux (`-t dur`).
- `build_night.SHOTS` : S1 (0,35) S2 (0,47) S3a (0,35) S3b (0,47) S4 (0,35) S5 (0,35) en frames RENDU ; FINAL.md : S1 24 img/s natif, autres 12 img/s doubles, S0 bar large (12 img = 24 frames), maintien fige 0,25 s fin S0 et S4. Frames reelles = celles dont les PNG existent (`assemble.shot_frame_files`) -> la timeline DOIT lire ce nombre, pas les constantes.
- Voix `assets/audio/voice_mila.wav` : **16 kHz mono, 1,36 s** (ffprobe ; l'enonce parlait de 1,41 s, c'est la valeur mp3/duree commerciale ; utiliser la mesure ffprobe), 3 syllabes-groupes separes par silences ~0,60-0,76 s et ~1,24-1,36 s => le dernier silence est de la queue : la parole utile = 0,00-1,24 s. Resampler 16->48 kHz (ffmpeg soxr/`aresample`) ; ne pas "rehausser" au-dela de 8 kHz : ajouter une legere reverb de salle pour la fondre dans le cafe.
- Evenements image : porte = `door_street.animate_door(ns, f0, f1, open_deg=80)` keyfames paires, smoothstep ; S2 construit par `build_push_door` (porte ouverte vers f0+4..f1-6) ou repli f0+2..f0+20. Pas = `anim_walk.plan_walk(...)["t"][1:]` (frames d'appui k=1..N, T frames/pas, cadence cible 100-125 pas/min, `side_of(k)` donne G/D). Pour S1 : `already_walking=True`, depart f0=0, settle=0.
- Hors scope sonore : S0 (bar large) peut manquer (bascule T+5h15 supprime S0) -> la timeline doit etre robuste a un plan absent.

## 1. Architecture (3 fichiers, fonctions pures, graine fixe `SEED = 9_0001`, `np.random.default_rng(SEED + hash_stable(nom))`)

### 1.1 `studio_spring/sound_design.py` - synthese (aucune E/S sauf `render_all(out_dir)`)
SR = 48000, float32 mono ou stereo (N,2), crete <= 0,9 avant mixage, chaque son a un nom, une duree, un RMS cible documentes. Fonctions (signatures `f(dur_s, rng, **p) -> np.ndarray`) :
| fonction | recette |
|---|---|
| `rain_loop(dur, intensity)` | bruit blanc -> passe-bande 1-8 kHz (biquad) + couche "gouttes" : impulsions Poisson (200/s) filtrees 3-6 kHz ; boucle sans clic par crossfade 0,5 s ; stereo decorrelee (2 graines) |
| `wind_loop(dur)` | bruit rose, lowpass 400 Hz module par LFO lent 0,15-0.4 Hz (+-6 dB), un sifflement faible (bande 900 Hz, Q=8) |
| `footstep_wet(rng, var)` | pas sur pave mouille : thump 90 Hz (decay 60 ms) + clap bruit 1-4 kHz (8 ms) + "flaque" : queue d'eclaboussure bruit 2-7 kHz 120 ms enveloppee ; variation +-1,5 dB, +-4 % hauteur, alterne G/D (timbre leg. different) |
| `footstep_wood(rng, var)` | plancher bois : toc 180 Hz + resonance 320/540 Hz (modes amortis 90 ms) + craquement leger rare (5 %) |
| `door_open(dur)` | loquet (clic 2 kHz, 15 ms) + frottement/gond : bruit passe-bande 300-900 Hz module en glissando 5 Hz + grincement sinus 420->380 Hz tres bas niveau + butee douce |
| `door_bell(rng)` | clochette porte : 3 partiels inharmoniques (2,64 / 3,97 / 5,3 kHz x f0=1,32 kHz), decay 0,9 s, 2 frappes rapprochees (60 ms) |
| `cafe_murmur_loop(dur)` | brouhaha : 6-8 "voix" = bruit filtre formantique (500/1500/2500 Hz) module syllabiquement 3-5 Hz a profondeurs variables, lowpass 3 kHz, niveau tres doux, stereo large ; jamais intelligible |
| `espresso_machine(dur)` | sifflement vapeur bruit 2-6 kHz + gargouillis < 400 Hz, attaque 0,3 s, sustain, relache 0,5 s (en fond, panoramique droite) |
| `cup_clink(rng)` / `spoon_stir(dur)` | tintements : 2 partiels 3,1/4,7 kHz decay 150 ms ; cuiller = 3-5 micro-tintements aleatoires |
| `room_tone(dur)` | bruit rose -50 dB + 50 Hz tres bas pour eviter les blancs numeriques |
| `vinyl_crackle(dur, dens)` | optionnel : impulsions rares + bruit 6-10 kHz -45 dB |
| `pad_chords(dur, prog=[Am9,Fmaj7,Cmaj7,G6])` | nappe lofi : 3-4 sinus/triangle desacordes +-4 cents, attaque 1,2 s, lowpass 1,8 kHz, chorus leger, LFO tremolo 0,2 Hz ; progression sur 8-11 s ; niveau le plus bas du mix |
| `whoosh_cut(dur=0.25)` | bruit passe-bande balaye 300 Hz -> 4 kHz (ou inverse), enveloppe asymetrique, -> peu audible |
| `reverb_ir(rt60, rng)` | IR exponentielle bruitee ; `apply_reverb(x, rt60, wet)` par FFT (convolution), 3 profils : `rue` (0,3 s wet 0,10), `cafe` (0,7 s, 0,18), `voix_cafe` (0,5 s, 0,12, predelay 15 ms) |
| utilitaires | `biquad(x, kind, f, q)`, `db(x)`, `fade(x, in, out)`, `loopify(x, xfade)`, `pan(x, p)` (loi equi-puissance, p in [-1,1]) |
`render_all(out_dir)` ecrit chaque son en WAV 48 kHz dans `out/spring/iter_9/sound/stems/*.wav` + `catalog.json` (nom, duree, RMS dBFS, crete) pour QA. Test : `python -m studio_spring.sound_design --selftest` (determinisme : 2 appels = hash identique ; aucune valeur NaN ; crete < 0,95).

### 1.2 `studio_spring/sound_timeline.py` - timeline en SECONDES (sans audio)
`build_timeline(shots, fps=24, voice_path, blend_dir="out/spring/iter_9/shots") -> dict(total_s, shots=[...], events=[...], voice=...)`.
- Entree : liste ordonnee `[{"name","frames":n_reel,"crossfade_in":bool|int}]` (identique a celle passee a `assemble`, n reel par `shot_frame_files`).
- Debut de plan : `t0[i] = t0[i-1] + (n[i-1] - xf_i)/fps` (xf_i = images de crossfade de i, 0 si coupe franche). `total_s = sum(n) - sum(xf)` / fps.
- Evenements (chaque event = `dict(id, sound, t, pan, gain_db, bus, fx, shot, frame)`, `t` arrondi a la frame : `t = t0 + frame_locale/fps`) :
  - Porte : `frame_open` lu dans `S2.blend` (via `blender -b ... --python-expr` OU, plus simple et sans Blender, cache JSON `out/spring/iter_9/sound/anim_events.json` ecrit par `build_night.py` apres `animate_door` : cles de porte + frames de pas) ; REPLI : constantes S2 = ouverture commence f0+4 (clic de loquet) et ouverte a f1-6 ; clochette = debut du mouvement + 2 frames.
  - Pas : lire `anim_events.json["S1"]["footfalls"]` (= `plan_walk(...)["t"][1:]` + `side_of`) ; REPLI : cadence 112 pas/min -> un pas toutes les 0,536 s, premier appui a t0_S1+0,10 s, jusqu'a la frame d'arret ; pas bois (S2 fin, S3b depart) mm methode, sinon cadence.
  - Voix : `t_voice = t0[S5] + VOICE_OFFSET_S` ; `VOICE_OFFSET_S` MESURE (pas suppose) : `voice_offset_from_lips()` correle l'enveloppe de la voix a `face_speak`/cles de bouche S5 (corr. >= 0,7 deja mesuree 0,77), sinon 0,10 s (`voice_mix`). La voix ne doit pas deborder du plan S5 (+ 0,15 s de queue max ; sinon decaler/rogner le silence final 1,24-1,36 s).
  - Coupes : whoosh de coupe sur chaque coupe SEULEMENT si mouvement fort (S1->S2, S3b->S4) a `t0[i] - 0,08 s`, -24 dB ; les crossfades ont fondu d'ambiance, pas de whoosh.
  - Ambiances par "scene" : EXT (S1, S2 1ere moitie : pluie+vent+rue), INT (S2 apres porte, S3a, S3b, S4, S5 : murmure+machine+pad+room tone) ; bascule centree sur le point d'ouverture de la porte (crossfade 0,35 s : la pluie passe en lowpass 2 kHz -> -18 dB, le cafe monte) ; S0 (bar large, si present, souvent AVANT S1 ou apres porte selon montage) = INT.
- Sortie JSON `out/spring/iter_9/sound/timeline.json` + un `--print` tabule. Test : `python -m studio_spring.sound_timeline --selftest` (5 cas : coupes, crossfade 4, S0 absent, plan supprime, frames partielles).

### 1.3 `studio_spring/sound_mix.py` - mixage multipiste
`mix(timeline, stems_dir, out_wav, out_m4a=None, mode="full"|"voice_only") -> dict(metriques)`.
1. Pistes (bus) : `amb_ext`, `amb_int`, `music`, `foley` (pas/porte/tasse), `fx` (whoosh/clochette), `voice`. Chaque event place par ajout a l'echantillon `round(t*SR)` (numpy, +pan equi-puissance, +reverb du profil indique).
2. Ducking : enveloppe de la voix (RMS 20 ms, lissage attaque 15 ms / release 250 ms) -> gain dB applique sur `amb_int`, `amb_ext`, `music` : -9 dB sous la voix (-12 dB sur music) ; foley non ducke sauf pas du plan S5 (aucun). Implemente en numpy (sidechain maison), PAS par ffmpeg sidechaincompress (non deterministe sur longueurs).
3. Crossfades aux coupes : chaque bus ambiance a un gain-courbe par plan (equi-puissance, 8 frames = 0,33 s aux crossfades video, 3 frames aux coupes franches). Foley/fx : fade 5 ms aux bords des echantillons (pas de clic).
4. Master : somme des bus -> egaliseur doux (highpass 60 Hz, -2 dB a 300 Hz sur amb) -> compression douce voix (ratio 2:1) -> **mesure LUFS** (K-weighting + gating BS.1770 implementes en numpy, ou `ffmpeg ebur128`) -> gain pour -16 LUFS integre -> limiteur look-ahead 5 ms pour pic reel <= -1 dBTP (suréchantillonne x4 pour verifier) -> fondu final 0,25 s (cosinus) et fondu d'entree 20 ms.
5. Longueur EXACTE : `n_samples = round(total_s*SR)` = (frames_video/24)*48000 (multiple de 2000, exact), puis AAC (`-c:a aac -b:a 160k -ar 48000 -ac 2`, `-t` = duree video) ; verifier ffprobe audio vs video (tolerance 1 frame = 41,7 ms ; l'AAC ajoute 1024 echantillons d'amorce : utiliser `-af apad` + `-t` et `-movflags +faststart` ; verification apres mux).
6. Sortie metriques JSON `out/spring/iter_9/sound/mix_report.json` : lufs, true_peak, pic_sample, ratio_voix_amb par fenetre de parole, plus long blanc, durees, retards pas/porte mesures par detection d'attaque.
Integration : `assemble(shots, out_mp4, audio=out_m4a)` (aucun changement de `assemble_video.py` : il mux deja). `voice_mix.py` reste en repli.

## 2. Tableau des evenements sonores (temps relatif au debut du plan ; frames a 24 fps ; niveaux = gain avant normalisation globale, 0 dB = voix a niveau de dialogue)

Bus d'ambiance de fond constants : `room_tone` -42 dB (toujours, partout : evite les blancs), pad musical -26 dB (de S0/S3a a la fin, entree 1,0 s, ducke -12 dB sous la voix).

| Plan | t rel | Son | Niveau | Pan | FX |
|---|---|---|---|---|---|
| S0 bar large (si present) | 0,00-fin | `cafe_murmur_loop` | -22 | stereo large | reverb cafe |
| | 0,00-fin | `espresso_machine` (vapeur 0,3-1,3 s) | -26 | +0,6 (droite) | reverb cafe |
| | ~0,5 s | `cup_clink` | -28 | +0,3 | reverb cafe |
| | 0,00 | `pad_chords` entree | -26 | stereo | - |
| S1 rue (24 img/s, marche) | 0,00-fin | `rain_loop` | -20 | stereo | reverb rue 0,3 s |
| | 0,00-fin | `wind_loop` | -30 (-24 si coup de vent a ~0,4 s) | stereo | - |
| | appui de chaque pas (`footfalls`, ~0,54 s ; 2 a 3 pas) | `footstep_wet` G/D alternes | -14, variation +-1,5 dB | -0,15 (G) / +0,15 (D) (+0,1 -> 0 en s'eloignant ; camera 3/4 arriere : centre) | reverb rue |
| | dernier pas + 0,0 s | arret : eclaboussure douce seule | -22 | 0 | - |
| | derniere frame - 3 | `whoosh_cut` (vers S2) | -24 | 0 | - |
| S2 porte (12 img/s doubles) | -0,1 s (coupe) | pluie/vent continuent (meme bus EXT) | -20 / -30 | - | - |
| | frame_open (f0+4 ~ 0,17 s) | `door_open` loquet+gond | -10 | porte a droite -> +0,3 | reverb rue |
| | frame_open + 2 images | `door_bell` clochette | -16 | +0,3 | reverb cafe 0,3 |
| | milieu d'ouverture (porte a ~50 %) | bascule ambiance EXT -> INT (crossfade 0,35 s) ; pluie lowpass 2 kHz, -18 dB ; entree `cafe_murmur_loop` -22 | - | stereo | reverb cafe |
| | apres seuil franchi (S2 fin) | `footstep_wood` x1-2 | -14 | -0,1 | reverb cafe |
| | fin du plan | `door_close` (butee douce, version courte de door_open inversee) | -18 | +0,3 | - |
| S3a portemanteau (dos) | 0,00-fin | murmure -24 ; machine -28 ; pad -26 | | | reverb cafe |
| | pic du geste (mains au col) | froissement tissu (bruit 1-5 kHz module 8 Hz, 0,3 s) | -26 | 0 | - |
| S3b veste/pull | 0,00-0,3 s | cliquetis cintre/crochet (2 micro-tintements metal) | -22 | -0,2 | reverb cafe |
| | depart vers le bar | `footstep_wood` x2 (cadence marche/rig) | -16 | -0,2 -> 0 | reverb cafe |
| S4 hero (visage) | 0,00-fin | murmure -26 (rapetisse : plan intime), pad -26 + legere montee 0,6 s | | | reverb cafe |
| | ~0,3 s | `spoon_stir`/`cup_clink` lointain | -30 | +0,5 | - |
| S5 voix | `VOICE_OFFSET_S` (mesure, defaut 0,10 s) | **voix** « Un cafe, s'il vous plait » (1,36 s) | 0 dB (ref, -16 LUFS integre film cible) | 0 (centree) | `voix_cafe` 0,5 s wet 0,12 + leger EQ presence +2 dB 3 kHz |
| | pendant la voix | ducking amb/musique | -9 / -12 | | |
| | silence 0,6-0,76 s de la voix | amb remonte de ~-3 dB (respiration) | | | (release 250 ms) |
| | fin du plan | fondu de TOUT sur 0,25 s ; dernier tintement de tasse -30 (optionnel) | | | |

Reglage "lecture TikTok" (telephone) : pas de basses sous 80 Hz utiles ; voix bien presente 1-4 kHz ; ne pas mettre les sons rares sous -30 dB (inaudibles sur haut-parleur).

## 3. Criteres mesurables et procedure QA

| # | critere | seuil | outil |
|---|---|---|---|
| Q1 | clipping | 0 echantillon a |x| >= 0,999 ; vrai pic <= -1,0 dBTP | numpy + ffmpeg `ebur128=peak=true` |
| Q2 | loudness | integre -16 LUFS +-1 ; LRA <= 8 | `ffmpeg -i f -af loudnorm=I=-16:TP=-1:LRA=7:print_format=json -f null -` (mesure) |
| Q3 | intelligibilite | pendant la parole (fenetre de voix +-0) : RMS voix - RMS (reste du mix SANS voix) >= 12 dB | `mix_report` (stems rejoues sans voix) |
| Q4 | synchro porte | attaque du loquet = frame_open +-1 frame (41,7 ms) | detection d'attaque (energie 1-4 kHz) vs timeline ; la timeline elle-meme est verifiee contre `anim_events.json` / `.blend` |
| Q5 | synchro pas | chaque attaque de pas = frame d'appui +-1 frame ; 0 pas "fantome" (pas sans appui) | idem + comparer `footfalls` |
| Q6 | blancs | aucun trou de RMS < -60 dBFS > 0,3 s (fenetre 50 ms) | numpy, `silencedetect=n=-60dB:d=0.3` |
| Q7 | durees | |duree_audio - duree_video| <= 41,7 ms apres mux | ffprobe sur MP4 (stream v et a) |
| Q8 | format | AAC, 48000 Hz, 2 canaux, 160 kb/s | ffprobe |
| Q9 | voix dans le plan | debut voix >= t0_S5 et fin <= fin du film | timeline.json |
| Q10 | coupes sans clic | |delta| sample-a-sample < 0,2 aux frontieres d'event (fade 5 ms) | numpy |
| Q11 | determinisme | 2 builds = meme md5 du WAV | `md5sum` |

Procedure (ordre) : (1) `python -m studio_spring.sound_design --selftest` ; (2) `python -m studio_spring.sound_timeline --selftest --print` (lire la table : t des evenements vs frames) ; (3) `python -m studio_spring.sound_mix` -> WAV + `mix_report.json` ; (4) spectrogramme PNG : `ffmpeg -y -i mix.wav -lavfi showspectrumpic=s=1600x600:legend=1:scale=log mix_spec.png` + une version avec marqueurs (script matplotlib absent -> PIL : lignes verticales aux t des evenements) ; **le QA REGARDE l'image** (Read PNG) : repere visuel du loquet/clochette (barre large haute frequence), des pas (barres periodiques), de la voix (formants 300-3000 Hz), de la bascule EXT/INT (disparition du bruit > 4 kHz de pluie) ; (5) `ffmpeg ... loudnorm print_format=json` ; (6) `ffprobe -show_entries stream=codec_name,sample_rate,channels,duration` sur le MP4 muxe ; (7) test A/B (voir 4.3). Rapports dans `agents/iter_9/reviews/son.md` avec GO/NOGO par critere.

## 4. Plan d'execution (3 agents max, 1 cycle <= 60 min chacun ; tout `nice -n 19`, aucun besoin de Blender/GPU, aucun rendu video)

Preambule commun : lire ce fichier, `FINAL.md` §0, `voice_mix.py`, `assemble_video.py` ; interdits : modifier SHOTS/build_night (sauf l'ajout 4.2), assemble_video.py, les .blend ; graine fixe ; pas de reseau ; commits avec les lignes d'attribution du projet.

### 4.1 Agent SON-A « SYNTHESE » - possede `studio_spring/sound_design.py`, `out/spring/iter_9/sound/stems/`, `catalog.json`
Livre les 14 fonctions du 1.1 + `render_all` + selftest. Critere de sortie : chaque stem ecoute via spectrogramme (1 PNG planche `sound/stems_sheet.png`) + RMS/crete dans catalog.json ; pluie a bruit large sans tonalite, pas mouilles distincts des pas bois, murmure non intelligible, clochette 3 partiels audibles. Repli : si un son est mediocre, version simplifiee (bruit filtre + enveloppe) PLUTOT qu'absence ; priorite P1 = pas, porte, pluie, murmure, clochette ; P2 = machine, tasse, pad ; P3 = vinyl, whoosh, tissu.

### 4.2 Agent SON-B « TIMELINE + MIX » - possede `studio_spring/sound_timeline.py`, `sound_mix.py`, `out/spring/iter_9/sound/{timeline,mix_report}.json` ; dependance : stems de SON-A (travailler d'abord sur des stems "placeholder" bruits/sinus generes par ses soins pour ne pas attendre, puis rebrancher)
(a) Une seule modification autorisee hors de ses fichiers : dans `build_night.py`, apres le build d'un plan, ecrire `out/spring/iter_9/sound/anim_events.json` (frames de porte via `door.open_deg` keys, `plan_walk` t[1:] + `side_of`) -- 15 lignes, protege par try/except ; si le coordinateur interdit, replis par constantes (2.). (b) timeline + mix + ducking + loudnorm + exact length + AAC. (c) `python -m studio_spring.sound_mix --shots spec.json --out out/spring/iter_9/film_audio.m4a` (spec = meme json que `assemble --spec`). Critere : Q1, Q2, Q6, Q7, Q8, Q11 verts sur la timeline des PNG deja rendus (`final/S*`, frames reelles) et sur une timeline synthetique 10 s.

### 4.3 Agent SON-C « QA + A/B » - possede `agents/iter_9/reviews/son.md`, `studio_spring/check_audio.py` (mesures Q1-Q11 en un appel JSON, sans modifier autre code), `out/spring/iter_9/sound/ab/`
Mesure les criteres, produit le spectrogramme + PNG annote, ecoute "analytique" (extraits : pics, energies) ; **test A/B** : (A) piste `voice_mix.build_audio` (voix seule + ambiance simple) vs (B) mix complet : meme MP4 rendu en 2 versions (mux sans re-encoder la video : `ffmpeg -i film.mp4 -i audio.m4a -c:v copy -map 0:v -map 1:a`) ; comparatif chiffre (LUFS, ratio voix/amb, nb d'evenements, blancs) et verdict ecrit ; GO si Q1-Q11 verts, sinon liste classee des defauts renvoyee a SON-A/SON-B (1 boucle de correction max). Joue aussi 3 tests de robustesse : S0 absent ; S1 a 12 img/s ; film 8 s vs 11 s.

Ordre : SON-A et SON-B en parallele (B avec placeholders) ; SON-C commence quand A+B ont un premier jet (T+40 min) ; 1 boucle de correction ; le coordinateur ne fait que `assemble(...audio=)` final.

## 5. Risques et replis
| risque | repli |
|---|---|
| scipy absent -> filtres | biquad maison (cookbook RBJ, boucle numpy ou FFT), ou `ffmpeg -af` pour filtres IIR ; verifier le temps (10 s x 48 k = 480 k echantillons : OK) |
| frames de pas/porte illisibles (.blend non rejoué, plan_walk indisponible hors bpy) | `anim_events.json` absent -> constantes (cadence 112 pas/min, porte f0+4) ; marquer "REPLI constantes" dans timeline.json, tolerance de synchro Q4/Q5 elargie a +-2 frames (a signaler au coordinateur) |
| plan S0 absent/supprime, plan partiel | timeline recalculee a partir des frames reelles ; l'ambiance s'adapte (premier plan = EXT par defaut) |
| crossfade video change la duree | `total_s` recalcule avec `-xf` (1.2) ; Q7 le detecte |
| voix 16 kHz sonne etroite | EQ presence + reverb courte ; ne pas essayer de la "restaurer" ; si le ratio Q3 est trop juste -> ducking -12 dB et machine espresso coupee pendant la voix |
| lufs -16 en mixte non atteignable sans limiter agressif | prioriser Q3 (voix) : ramener la musique/ambiance de -3 dB plutot que d'ecraser ; accepter -17,5..-14,5 LUFS avec note |
| synthese peu convaincante (pluie "sifflante", pas "plastique") | simplifier (bruit rose filtre), baisser le niveau de 3 dB ; un son discret vaut mieux qu'un faux ; l'ambiance + la voix suffisent (repli total = `voice_mix.build_audio` avec ambiance synthetisee) |
| derive AAC/ffmpeg sur la longueur | `apad` + `-t` ; verif Q7 apres mux ; si > 1 frame, sortie WAV PCM + AAC re-encode `-shortest` |
| charge CPU en parallele des rendus | `nice -n 19`, pas de `multiprocessing`, tous les calculs < 1 min |
| credits | ajouter "Sons : synthese procedurale originale (numpy/ffmpeg), libre" dans `credits.txt` (`assemble_video.CREDITS`, via le coordinateur) |
