# PLAN it.10 - Scenario 1 « La commande secrete » (20 s, 9:16, Mila + Phil qui parlent)
Redige en lecture seule (aucun build/rendu : le final it.9 occupe le CPU). Base : CONTEXT.md, iter_9/FINAL.md, studio_spring/*. Interfaces it.9 gelees (cf. FINAL it.9 §0.5).

## 1. Liste des plans (24 img/s ; 480 f = 20 s ; durees REELLES recalees sur les mp3 par `len(envelope)`, valeurs ci-dessous = provisoires)
| # | t (s) | f | Plan / cam | Perso | Action | Img rendues (12 img/s sauf mention) |
|---|---|---|---|---|---|---|
| P1 | 0-2,0 | 0-48 | HOOK `cam_s5` (3/4 +X, 78 mm, DOF) 720x1280 | Mila | regard camera, sourire complice, « Chut... ne dis rien a Phil » (mila_1) chuchote (mouvement de levres reduit, jaw_scale 0,5), 1 clignement | 24 |
| P2 | 2,0-3,25 | 48-78 | S1 rue `cam_street` | Mila | marche sous la pluie (24 img/s natifs) | 30 |
| P3 | 3,25-4,6 | 78-110 | S2 `cam_door_in` | Mila | pousse la porte, entre | 16 |
| P4 | 4,6-5,9 | 110-142 | S3a+S3b `cam_rack` | Mila | veste (repli it.9 : S3a coupe, S3b veste pendue), regard vers le comptoir | 16 |
| P5 | 5,9-8,9 | 142-214 | S0 `cam_bar_wide` | Phil (Mila hors champ) | Phil essuie un verre, leve la tete, sourire en coin | 36 |
| P6 | 8,9-11,2 | 214-270 | CHAMP `cam_mila_ots` (nouvelle) | Mila (+ epaule/nuque de Phil flou au bord) | mila_2 « Salut Phil ! Le d'habitude, s'il te plait. » | 28 |
| P7 | 11,2-14,0 | 270-336 | CONTRECHAMP `cam_phil_cu` (nouvelle) | Phil | phil_1 « Le d'habitude ? Tu viens a peine d'entrer... » | 33 |
| P8 | 14,0-15,0 | 336-360 | CHAMP (= P6, autre intervalle) | Mila | mila_3 « Justement. » (clin d'oeil/sourire) | 12 |
| P9 | 15,0-17,0 | 360-408 | `cam_phil_cu` | Phil | phil_2 « Il est deja pret. », regard vers le comptoir | 24 |
| P10 | 17,0-18,0 | 408-432 | INSERT `cam_cup_ins` (nouvelle) | tasse sur comptoir | tasse DEJA posee, vapeur/volume faible, leger travelling arriere | 12 |
| P11 | 18,0-20,0 | 432-480 | S4 hero `cam_hero` 1080x1920 | Mila | mila_4 « Tu me connais trop bien. » (touchee), sourire, fin = cadrage/pose de P1 (boucle) | 24 |
Total 255 images (dont 62 P2-P4 et ~24 de P5/P11 deja rendues ou rendables par les `run_final9`). Plans de dialogue : montage serre, 1 coupe ~ toutes les 2-3 s ; cadrages P6/P8 et P7/P9 mutualises (un seul build par camera, 2 plages de frames).

## 2. Existant reutilisable
- Plans prets : S1, S2, S3a/S3b, S0 (bar large, Phil `barista_idle`, Mila masquee), S4 hero, S5 voix (`build_night.SHOTS`, final it.9 dans `out/spring/iter_9/final/*`) : P2, P3, P4 tels quels ; P5 = S0 etendu ; P11 = S4 (+ `_choreo_s5` pour la parole) ; P1 = S5 avec autre wav.
- Mila parle : `anim_speak.build_speech(ns, f0, envelope=envelope_from_wav(...), phrases, jaw_scale, env_follow)` (mouth_ctrl.z = machoire, x = etire/arrondi, lip_up/low_ctrl.z ; clignement `Blink`, sourcils `Surprised 1`) ; exemple d'usage complet `build_night._choreo_s5` (S5_PHONES alignees a la main sur l'enveloppe). `anim_smile.build_smile`, `anim_gaze.build_gaze` (borner les angles : bug yeux blancs it.9).
- Phil : `import_phil.append_phil/place/set_hair_lod/set_quality`, `phil_outfit.dress`, `phil_pose.apply('barista_idle'|'serve_cup'|'place_cup')`, `phil_pose.look_at` ; `cafe_layout.COUNTER_TOP`, anchors `phil_spot`, tasse+soucoupe deja placees sur le comptoir (`cafe_layout` l.235-243, tea_set cup_small).
- Cameras/lumiere : `cafe_lighting.make_camera/make_shot_cameras/light_rig/set_shot_lighting/configure_vertical` (`cam_bar_wide`, `cam_bar` existent), DOF par `dof=(pt, fstop)`.
- Chaine : `render_queue.py` (flock par bloc, --step, reprise idempotente), `assemble_video.py` (holds, crossfade, cadences mixtes), `sound_design/sound_timeline/sound_mix` (pas, pluie, cloche, murmure, tasse/cuillere, mix LUFS, ducking sur la voix), `voice_mix.build_audio`, `check_audio.py`.
- Audio existant : `assets/audio/voice_mila.mp3/.wav` (1,41 s, « Un cafe, s'il vous plait »). Aucun TTS francais installe.

## 3. Ce qui manque, par priorite
**A. Animation faciale/labiale de Phil (bloquant P7, P9, P5 sourire).** Etat : « Phil_face_* » jamais utilise (it.6 : « garder neutre ») ; AUCUN inventaire des shape keys/os de bouche n'a ete fait (rig CloudRig, 1383 os, 12 actions `RIG.Phil_*`/`Phil_face_*` liees par contraintes ; materiaux inner_mouth, teeth, gums, tongue presents). Donc etape 0 = sonde (pas de supposition) :
 1. `studio_spring/phil_face_probe.py` (bpy headless, <1 min, apres le final) : liste os contenant jaw/mouth/lip/tongue/brow/eye/lid/cheek/corner + leurs contraintes (Action constraints : action, prop pilote), custom props de `Properties_Character_Phil`, shape keys de chaque GEO-phil_* (nom, plage, drivers), actions `Phil_face_*` et marqueurs ; ecrit `agents/iter_10/reports/phil_face.json`. Test visuel 1 image 540x960 sur 3 poses (neutre, bouche ouverte max, sourire) par methode retenue.
 2. Choix de pilotage, par ordre de preference : (a) os de visage CloudRig `jaw`/`mouth` en location/rotation (analogue a `mouth_ctrl.z` de Mila, jamais `rotation_mode`) ; (b) propriete/slider qui anime les actions `Phil_face_*` par contrainte Action (cle sur la propriete) ; (c) shape keys directes (open, smile, pucker, mbp) cle sur `value` ; (d) repli : machoire seule (os `jaw`) + sourcils/paupieres, levres fixes, plan serre 3/4 pour masquer.
 3. `studio_spring/phil_speak.py` (nouveau, meme API qu'`anim_speak`) : `build_speech(ns_phil, f0, envelope, phrases=None, jaw_scale, env_follow)` ; reutilise `envelope_from_wav`, `_env_fn`, VISEMES/_timeline (importes), mappe viseme -> (jaw, spread, mbp, fv) du pilotage retenu ; blocage m/b/p : levres closes ; clignement 1 par ~3 s ; sourcils sur syllabes accentuees ; `build_smile_phil(ns, f0, f1, intensity)`. Keys sur frames paires (12 img/s). Controle : correlation machoire/enveloppe >= 0,7 (comme S5 : mesuree et notee).
 4. Regard de Phil : yeux (os `eye`/look CloudRig) vers Mila pendant P5-P9, saccade bornee (|angle| <= 25 deg, bug yeux blancs it.9), tete via `phil_pose.look_at`.
**B. Champ/contrechamp au bar.** Mila cote client (x ~ 1,9, y ~ -0,2, regarde +X/+Y vers Phil) vs Phil derriere le comptoir (`phil_spot`, yaw -90). Nouvelles cameras dans un module neuf `shots_s1.py` (ne PAS toucher aux fonctions gelees de `cafe_lighting`) : `cam_mila_ots` (50-65 mm, 3/4 sur Mila, nuque de Phil floue a gauche, axe 180 deg respecte : Mila gauche cadre, Phil droite), `cam_phil_cu` (85 mm, Phil de 3/4 +Y->-Y, comptoir et tasse en bas), `cam_cup_ins` (50 mm, plongee 30 deg sur la tasse). Phil et Mila doivent etre DANS LA MEME SCENE (Mila actuellement masquee en S0 ; Phil `phil=False` ailleurs) : `build_night._base_scene` accepte `phil` ET Mila visible (voir §4, `mask` par plan). Lumiere : `LR_key` rechauffe + contre-jour fenetre ; verifier raccord entre P6 et P7 (meme direction de key).
**C. Tasse posee, SANS saisie** (la saisie `anim_cup.build_cup_grasp` a echoue it.9 : ne plus l'appeler). La tasse du tea_set (x 2,05, y 1,25, soucoupe) est posee toute la scene au comptoir, cote Phil ; P9 : Phil regarde la tasse, geste = mains sur le comptoir / petit haussement ; P10 insert : tasse fumante seule, Phil absent ou flou, Mila ne la touche pas. Eventuel `cup_steam` : un petit volume/plane additive (pas de simulation). Pose Phil = `phil_pose.serve_cup` (main a plat sans prise) ou `barista_idle`, jamais de fermeture de doigts.
**D. Chuchotement du hook.** Voix chuchotee = mp3 (mila_1). Visuel : `build_speech(... jaw_scale=0.45, env_follow=0.9)`, machoire peu ouverte, levres en avant (pucker +) sur « Chut », sourcils haut, un coup d'oeil off-camera vers Phil (regard 20 deg). Audio : pas de reverb forte, +6 dB de gain doux (RMS -23 dB), pluie/ambiance sous la voix (ducking existant). Plan B voix : voir §7.
**E. Divers** : P5 Phil leve la tete (barista_idle -> look_at Mila en 12 f), P11 sourire final qui revient au neutre de P1 (boucle) ; `build_night.py` : 11 entrees de plan, sons `sound_timeline` (cloche en P3 et P11, machine espresso P9-P10, musique douce = `pad`), `assemble_video.py` : ordre FILM_ORDER etendu, cadences mixtes S1 24 img/s, 1080x1920.

## 4. Decoupage en 3 agents de production (fichiers propres, pas de recouvrement)
- **Agent PHIL-FACE** : `phil_face_probe.py`, `phil_speak.py`, `phil_eyes.py` (regard/cligne), `phil_pose.py` (ajouts seulement : sourire, leve de tete, regards) ; rapport `reports/phil_face.md`. Livre d'abord la sonde (T+15 min), puis un test 540x960 3 images par phrase (voix synthetique de repli si mp3 absents).
- **Agent SHOTS** : `shots_s1.py` (cameras champ/contrechamp/insert, `build_dialogue(P)`, config de plans P1, P5-P11, tasse/vapeur), `build_night.py` (nouvelles entrees SHOTS + `_choreo` pour P1, P6-P11, masque Mila/Phil), `cafe_lighting.py` (SEULEMENT ajouts dans `SHOTS` d'eclairage : cles S6..S11 ; fonctions gelees non modifiees), `render_queue.py` si besoin d'options.
- **Agent MONTAGE/SON** : `assemble_video.py`, `sound_timeline.py`, `sound_mix.py`, `voice_mix.py`, `fallback_voices.py` (voix de repli, §7), `film_s1.py` (timeline 20 s lue depuis durees mp3, regenere les plages de frames de chaque plan -> JSON consomme par SHOTS), `check_audio.py`. Coordinateur : lance les rendus (`run_final10.sh`), regarde 1 image/plan, commits/push.
Ordre : PHIL-FACE et MONTAGE/SON demarrent en parallele ; SHOTS a besoin du JSON de durees (MONTAGE, ~20 min) et de l'API `phil_speak` (stub accepte au debut). Max 3 simultanes, `--threads 2`, `nice -n 10`.

## 5. Budget de rendu (mesures : 720x1280 ~1,0-1,1 min/img, hero 1080x1920 ~4,7-5 min/img, x1,15 volumes/contention)
| Plan | Img | Res | min/img | Total | Statut |
|---|---|---|---|---|---|
| P2-P4 (S1,S2,S3) | 62 | 720 | - | 0 | deja rendus it.9 (a verifier) |
| P1 hook | 24 | 720 | 1,1 | 26 | neuf (S5 + autre wav) |
| P5 bar large +Phil anime | 36 (12 reuse) | 720 | 1,0 | 24 | extension S0 |
| P6+P8 champ Mila | 40 | 720 | 1,1 | 44 | neuf |
| P7+P9 Phil CU | 57 | 720 | 1,2 (cheveux half) | 68 | neuf |
| P10 insert tasse | 12 | 720 | 1,0 | 12 | neuf |
| P11 hero final | 24 (12 reuse) | 1080 | 4,7 | 57 | + 12 neuves |
Neuf = ~231 min x 1,15 = **~4 h 25 de mur** (+ 30 min de re-rendus). Version reduite ~3 h : P11 en 720x1280 (-45 min), P5 18 img (-12), P1 16 img (-9), P6/P8/P7/P9 a 10 img/s (-30) ; jamais < 720x1280. Ordre de rendu : P7, P9, P6, P8 (le dialogue, plus risque), P1, P11, P5, P10. Test avant final : 3 images par plan a 540x960/8 spp (~25 s/img, ~20 min en tout).

## 6. Risques de coherence et criteres de controle
- Mains : jamais de saisie ; P5/P9 mains a plat ou hors champ ; poses `phil_pose` en positions monde seulement. Critere : 5 doigts lisibles ou main non cadree.
- Objets : tasse identique P5/P9/P10 (meme position/rotation/soucoupe) ; veste P4 (repli it.9) ; Mila habillee pareil de P1 a P11 (blouson P2/P3 -> pull rouge P4 ; P1 et P11 en pull rouge : P1 apres coup (le hook est « montage » avant l'entree, tourne sans blouson : pull rouge, OK), a verifier dans la timeline).
- Raccords : axe 180 deg ; Phil toujours a droite de l'ecran en champ, regard Phil vers Mila (eye-line) ; echelle Mila 1,37 m / Phil 1,59 m (hauteur des cameras != identique : cam_phil_cu plus haute) ; eclairage key de meme sens.
- Controles par image (`check_png.py`) : yeux non blancs, bouche close sur m/b/p, correlation jaw/env >= 0,7 pour CHAQUE phrase, decalage son/levres <= 2 images (12 img/s => 1 img), aucune deformation epaule/coude, pas de glissement de pieds P2-P4, dernier cadre P11 = premier cadre P1 (boucle, ecart de pose < 5 %). Triptyque HQ par plan avant le final ; 1 DA regarde 1 image sur 4.

## 7. Audio attendu et plan B
Fichiers utilisateur : `assets/audio/mila_1.mp3` (chuchote, ~1,4 s), `mila_2.mp3` (~2,3 s), `mila_3.mp3` (« Justement. » ~0,8 s), `mila_4.mp3` (~1,6 s) ; `phil_1.mp3` (~2,6 s), `phil_2.mp3` (~1,2 s). 0,2 s de silence aux deux bouts, sans musique. NB : le scenario liste 6 repliques mais 4+2 fichiers ; mapping propose mila_1=rep.1, mila_2=rep.2, mila_3=rep.4, mila_4=rep.6, phil_1=rep.3, phil_2=rep.5 (a confirmer avec l'utilisateur ; sinon l'ordre numerique des fichiers prime).
Plan B si absents (sans reseau) : `fallback_voices.py`, ecrit `assets/audio/_fallback/<nom>.wav` (drapeau `FALLBACK` dans la timeline, jamais mele aux vrais) :
 1. `ffmpeg -f lavfi -i "flite=text='...':voice=slt|awb|rms|kal"` (libflite compile, verifie) : voix ANGLAISES de TTS (slt = feminine pour Mila, awb/rms = masculine grave pour Phil, pitch via `asetrate/atempo`), texte francais ecrit phonetiquement (« chut ne di rien a fil »). Intelligibilite faible mais duree/rythme/enveloppe realistes pour caler la bouche. Chuchotement : meme voix + bruit mixe sur la formante (`anoisesrc` x 0,6) + filtre passe-haut 400 Hz.
 2. Repli ultime : voix formantique synthetique numpy (`sound_design._voice/_glottal/_formant_response`, f0 Mila 220 Hz / Phil 110 Hz), syllabes decoupees selon `PHRASES`, durees fixees par la table ci-dessus.
 Pas d'espeak/pico/scipy/piper dans l'env. Les durees de repli = celles de la table : le film se rend dans tous les cas ; quand les vrais mp3 arrivent, relancer `film_s1.py` puis re-keyer SEULEMENT les plans de parole (P1, P6-P9, P11) : ~65 min de rendu a refaire au pire.
