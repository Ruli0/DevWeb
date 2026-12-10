# FINAL it.10 - « La commande secrete » (20 s, 9:16). Ce fichier gagne sur PLAN.md (critique : CRITIQUE.md)
Lis agents/MEMOIRE.md en premier. Projet /home/user/DevWeb/3d, branche claude/busy-newton-adcoav, `.venv/bin/python`. Interfaces it.9 gelees (FINAL it.9 §0.5). Aucun build/rendu avant la fin du final it.9.

## 0. Decisions
1. 8 plans, 20,0 s, 720x1280 PARTOUT (hero 1080 abandonne : 113 min pour 2 s), 12 img/s doubles sauf S1 (marche, 24 img/s deja rendu) ; maintiens (images dupliquees) en fin de plan.
2. Plan B facial nominal = machoire (os jaw/mouth) + sourcils + paupieres ; levres/shape keys seulement si la sonde les trouve en < 30 min. Pas de saisie de tasse, pas d'insert tasse (bascule +).
3. Timeline = tache 0 du COORDINATEUR (pas d'agent) : `film_s1.py` lit les durees des mp3 (trim silence a 0,05 s via ffmpeg) et fige les plages de frames dans `agents/iter_10/timeline_s1.json` AVANT tout build.
4. Habillage : Mila en pull rouge + ecarpe (toujours) ; veste `worn` en hook/S1/S2 ; `off` de S3b a la fin (veste-prop vue seulement en S3b). Hook = `jacket="worn"` (raccord avec S1) ; repli pull seul si poke-through (3 images test).

## 1. Liste ferme des plans (24 f/s ; f = frames)
| # | t (s) | Plan / camera | Contenu | Img neuves |
|---|---|---|---|---|
| 1 HOOK | 0-2,0 | `cam_hero` (S5) | mila_1 chuchote (jaw_scale 0,45), clignement, regard off puis camera ; 0,5 s de maintien | 18 |
| 2 RUE | 2,0-3,0 | S1 `cam_street` | marche pluie, 24 img/s | 0 (rendu) |
| 3 PORTE | 3,0-4,4 | S2 `cam_door_in` | pousse la porte ; 14 img + maintien | 0 (rendu) |
| 4 PATERE | 4,4-5,8 | S3b `cam_rack` | pull rouge, veste pendue, regard vers le comptoir (S3a coupe) | 10 |
| 5 BAR | 5,8-8,4 | S0 `cam_bar_wide` | Phil essuie un verre, leve la tete, sourire en coin ; Mila masquee | 18 |
| 6 CHAMP | 8,4-11,2 | `cam_mila_ots` (neuve) | mila_2 ; epaule/nuque de Phil au bord, flou | 26 |
| 7 CONTRECHAMP | 11,2-16,2 | `cam_phil_cu` (neuve) | phil_1, beat 0,2, mila_3 « Justement » HORS CHAMP (Phil reagit, 4 img + maintien), phil_2, regard vers la tasse (basse du cadre) | 44 |
| 8 FINAL | 16,2-20,0 | `cam_hero` (= plan 1) | mila_4, sourire, retour pose du hook (boucle), cloche | 24 |
Total 140 img neuves. Somme des durees = 20,0 s (a recaler sur la timeline).
Axe 180 : Mila a gauche d'ecran en champ, Phil a droite ; croquis vue de dessus (cameras + phil_spot 2,64 ; 1,25 + Mila ~1,9 ; -0,2) valide AVANT code.

## 2. Budget de rendu (720x1280 ~1,0-1,1 min/img ; x1,15 contention)
| Plan | Img | min/img | min |
|---|---|---|---|
| 1 hook | 18 | 1,1 | 20 |
| 4 patere | 10 | 1,0 | 10 |
| 5 bar | 18 | 1,0 | 18 |
| 6 champ | 26 | 1,1 | 29 |
| 7 phil CU (cheveux half, spp 12) | 44 | 1,2 | 53 |
| 8 final (spp 16) | 24 | 1,1 | 26 |
Total 156 min x 1,15 = ~180 min = 3 h. Tests (3 img/plan, 540x960, 8 spp, ~25 s/img) ~20 min en plus, hors budget.
Ordre de rendu (independant de Phil parle d'abord) : 1, 4, 6, 8, 5, puis 7 (dernier, attend phil_speak). Un seul rendu Cycles a la fois (`--threads 4`, `nice -n 10`) ; builds/tests des agents : 1 thread, 540x960, 8 spp.
Bascules (decidees par le coordinateur a T+1 h 30 de rendu) :
- Retard > 20 % : plan 7 a 10 img/s (-6 img) ; plan 5 a 12 img (-6) ; plan 1 a 12 img (-6) ; hold plus long.
- Retard > 40 % : plan 6 a 8 img/s dans les phrases et plan 7 spp 8 ; couper plan 4 (veste hors champ, 0 img).
- En avance de > 30 min : ajouter l'insert tasse (12 img, 12 min), puis S3a (8 img) ; jamais de 1080.

## 3. Trois agents de production (fichiers propres, aucun recouvrement)
- **PHIL-FACE** : `phil_face_probe.py`, `phil_speak.py` (API = `anim_speak.build_speech`, env_follow=1, sans phones manuels), `phil_eyes.py`, ajouts seuls a `phil_pose.py` (`look_at`, sourire), `agents/iter_10/reports/phil_face.{json,md}`. T+15 min : sonde (os jaw/mouth/lip/lid/brow, shape keys, actions Phil_face_*). T+45 : machoire pilotee sur enveloppe, test 3 img par phrase. Voix de repli acceptee tant que mp3 absents.
- **SHOTS** : `shots_s1.py` (cam_mila_ots, cam_phil_cu, plages de frames lues du JSON), `build_night.py` (SHOTS « S6 OTS », « S7 CU », « S8 final », « S1H hook » ; masque Mila/Phil par FLAG de plan et non par nom de camera ; ne pas toucher aux autres entrees), `cafe_lighting.py` (SEULEMENT cles de `SHOTS` d'eclairage ; cle meme sens de P6 a P7), `render_queue.py` si besoin. Mila et Phil dans une meme scene : test collision comptoir/pieds en 1 image avant tout.
- **MONTAGE/SON** : `film_s1.py` (JSON durees), `assemble_video.py` (FILM_ORDER = hook, S1, S2, S3b, S0, S6, S7, S8 ; maintiens ; cadence mixte), `sound_timeline.py`, `sound_mix.py`, `voice_mix.py`, `fallback_voices.py`, `check_audio.py`. Sons : pluie continue, pas, cloche (plan 3 et 8), tissu (4), musique douce `pad` (5), machine espresso discrete (7), ducking sur voix.
Coordinateur : timeline (§0.3), lancements `run_final10.sh`, 1 image/plan, commits/push. Max 3 agents ; en cas de blocage > 20 min, passer au plan B facial.

## 4. Critiques de reussite (mesures, notees dans JOURNAL.md)
- Duree film 20,0 s +/- 0,3 ; 8 plans ; 140 +/- 10 img neuves ; temps de rendu total <= 3 h 15 (mur).
- Sync : correlation machoire/enveloppe >= 0,7 pour CHAQUE phrase ; decalage levres/son <= 1 img (12 img/s) ; bouche close sur m/b/p.
- Yeux : angle max oeil/tete <= 28 deg, 0 image a globes blancs (`check_png.py` sur toutes les images de plans 1, 6, 7, 8).
- Raccord : dernier cadre du plan 8 vs premier du plan 1 : ecart de pose < 5 % ; meme habillage (veste/ecarpe) dans chaque plan selon §0.4.
- Mains : aucune main de Phil de pres ; mains de Mila hors cadre dans 6-8 ; 0 image a doigts deformes sur triptyque 1/4.
- Audio : LUFS -16 +/- 1,5 ; voix >= 6 LU au-dessus du bed ; pas d'ecretage ; cloche aux plans 3 et 8.

## 5. Audio : correspondance repliques -> fichiers (A CONFIRMER PAR L'UTILISATEUR)
| Replique | Fichier | Duree attendue |
|---|---|---|
| 1 MILA « Chut... ne dis rien a Phil. » | `assets/audio/mila_1.mp3` | ~1,4 s |
| 2 MILA « Salut Phil ! Le d'habitude, s'il te plait. » | `mila_2.mp3` | ~2,3 s |
| 3 PHIL « Le d'habitude ? Tu viens a peine d'entrer... » | `phil_1.mp3` | ~2,6 s |
| 4 MILA « Justement. » | `mila_3.mp3` | ~0,8 s |
| 5 PHIL « Il est deja pret. » | `phil_2.mp3` | ~1,2 s |
| 6 MILA « Tu me connais trop bien. » | `mila_4.mp3` | ~1,6 s |
Le scenario nomme mila_1..4 et phil_1..2 : l'ordre numerique par personnage donne la correspondance ci-dessus (a confirmer). Question ouverte : durees reelles ; si une voix depasse de > 0,3 s sa fenetre, la timeline s'allonge (plan 7/8 absorbent via maintiens).
Si fichiers absents : `fallback_voices.py` (flite -> repli numpy), drapeau `FALLBACK`, jamais melange aux vrais ; au retour des mp3, relancer `film_s1.py` et re-keyer seulement plans 1, 6, 7, 8 (~110 min de rendu au pire).

## 6. Premieres actions
1. Coordinateur : timeline + croquis axe 180 (30 min) ; `mkdir -p out/spring/iter_10/{shots,test,final}` ; journal `agents/iter_10/JOURNAL.md`.
2. Lancement simultane PHIL-FACE (sonde) et MONTAGE/SON ; SHOTS apres le JSON (stub phil_speak accepte).
3. Premier rendu (plans 1, 4) des que le final it.9 libere le CPU.
