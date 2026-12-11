# FINAL it.9 - plan definitif executable (en cas de conflit, ce fichier gagne sur DIRECTION.md ; critique : CRITIQUE.md)
Projet /home/user/DevWeb/3d, branche claude/busy-newton-adcoav, `.venv/bin/python`. T0 = lancement. 4 lots, <= 3 agents simultanes, 1 cycle (<= 70 min) par agent. Aucun nouveau superviseur : on garde `render_queue.py` (flock PAR BLOC => tests et final s'intercalent).

## 0. Decisions
1. Priorites : (1) bugs : yeux blancs, geste/veste (repli nominal), objet etrange rue, fond bois/carton S2 ; (2) rue de nuit ; (3) decor cafe + plan large bar/Phil ; (4) fluidite ; (5) peau/cheveux/sourire.
2. **Veste = repli nominal** : S3a (dos au portemanteau a <= 12 cm, mains au col, COUPE) puis S3b (pull rouge, veste-prop pendue sur crochet reel < 5 mm, mains le long du corps, aucune main au front). Jamais de veste vue quittant les epaules.
3. **24 img/s uniquement sur S1 (marche)** ; tout le reste 12 img/s doubles. Test gratuit `minterpolate` sur S2/S5 par le coordinateur (§5) ; jamais sur S1.
4. Film ~7-8 s : plans S0 bar large, S1 rue, S2 porte, S3a, S3b, S4 hero, S5 voix. Maintiens d'image figee 0,25 s en fin de S0 et S4 (gratuits).
5. **Interfaces gelees** (aucun agent ne les change) : `door_street.build_exterior(scene, steam=False)`, `build_door`, `cam_street`, `animate_door`, `door_targets` ; `cafe_decor.add_decor(cafe, scene)`; `cafe_lighting.make_shot_cameras/light_rig/configure_vertical` ; `jacket_prop.make_prop/build_coat_rack` ; `anim_gaze.build_gaze(ns,f0,f1,targets,...)`. Nouveautes = a l'interieur de ces fonctions. Un besoin dans un fichier d'autrui = ligne `DEMANDE` dans `agents/iter_9/JOURNAL.md` + rapport.
6. Tout reproductible par `python studio_spring/build_night.py --shot X` ; jamais editer un .blend a la main. Rig Mila jamais deplacee (os `master`), jamais `rotation_mode`, jamais actions `zrig_*`, pas de lecture brute de spring.blend. « skipped / non verifie » = ECHEC.

## 1. Actions du coordinateur AVANT le lot 1 (5 min, pas d'agent)
```
cd /home/user/DevWeb/3d
sed -i 's/MAX_BYTES = 150 \* 1024 \* 1024/MAX_BYTES = 400 * 1024 * 1024/; s/cache assets\/polyhaven > 150 Mo/cache assets\/polyhaven > 400 Mo/' studio_spring/cafe_assets.py
grep -rn "iter_8" studio_spring/build_night.py studio_spring/render_queue.py studio_spring/assemble_video.py | head -20   # remplacer OUT par out/spring/iter_9 (sed -i 's#spring/iter_8#spring/iter_9#' sur ces 3 fichiers si ce ne sont que des chemins de sortie)
mkdir -p out/spring/iter_9/{shots,test,final,sheets} agents/iter_9/{reports,reviews}
printf 'HH:MM | role | plan | fait/mesure | chemin_image | DEMANDE|BLOQUE|OK\n' > agents/iter_9/JOURNAL.md
git add studio_spring/cafe_assets.py studio_spring/build_night.py studio_spring/render_queue.py studio_spring/assemble_video.py agents/iter_9/JOURNAL.md agents/iter_9/CRITIQUE.md agents/iter_9/FINAL.md
git commit -m "it9: plafond cache 400 Mo, chemins iter_9, plan final"   # + attribution
# les .blend it.8 (out/spring/iter_8/shots/*.blend, S*_draft.blend) servent de point de depart/reproduction ; copier si besoin : cp out/spring/iter_8/shots/*_draft.blend out/spring/iter_9/shots/
```

## 2. PREAMBLE (a coller en tete de CHAQUE prompt)
> Projet /home/user/DevWeb/3d, branche claude/busy-newton-adcoav, python `cd /home/user/DevWeb/3d && .venv/bin/python`. Lis `CONTEXT.md` (PIVOT), `agents/iter_9/FINAL.md` §0 et TA fiche, `agents/iter_9/CRITIQUE_VISUELLE.md` (defauts vus sur images), les 30 dernieres lignes de `agents/iter_9/JOURNAL.md`. Video verticale 9:16 (720x1280, hero 1080x1920). Tu ne modifies QUE tes fichiers ; besoin ailleurs = ligne DEMANDE dans le journal + rapport. Interdits : `rotation_mode`, actions `zrig_*`, deplacer le rig Mila (os `master`), lire spring.blend brut, editer un .blend a la main, `git add -A`. Rendus de verification : <= 3 images par essai, 540x960, 8 spp, cheveux off, via `nice -n 10 .venv/bin/python studio_spring/render_queue.py ... --threads 2` (flock par bloc ; ne jamais lancer blender de rendu autrement ; max 1 rendu et 1 build a la fois chez toi), puis REGARDE chaque image avec Read et note ce que tu VOIS (defaut ou non) dans `agents/iter_9/JOURNAL.md` (1 ligne : `HH:MM | role | plan | constat | chemin_image | OK/DEMANDE`). Un « plan prouve » = image regardee, pas une mesure seule. Un seul cycle : > 65 min ou bloque => livre ce qui marche + rapport honnete. Fin : rapport <= 25 lignes `agents/iter_9/reports/<nom>.md` (fait mesure / imparfait / demandes), puis `git add <tes fichiers + ton rapport>` (jamais -A), `git commit <ces fichiers> -m "..."`, `git pull --rebase origin claude/busy-newton-adcoav`, `git push origin claude/busy-newton-adcoav` (3 essais). Ton message de commit se termine par exactement :
> Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
> Claude-Session: https://claude.ai/code/session_01T49q4XEJXBD2V4iiWv5VWY
(Une PR eventuelle se termine par : `🤖 Generated with [Claude Code](https://claude.com/claude-code)` + `https://claude.ai/code/session_01T49q4XEJXBD2V4iiWv5VWY`.)

Commande de rendu de verification type (build puis rendu) :
```
nice -n 10 .venv/bin/python studio_spring/build_night.py --shot S1          # -> out/spring/iter_9/shots/S1.blend + S1_draft.blend
nice -n 10 .venv/bin/python studio_spring/render_queue.py --blend out/spring/iter_9/shots/S1_draft.blend --shot S1 --frames 0:20:10 --res 540x960 --spp 8 --out out/spring/iter_9/test/<ton_nom>/S1 --block 3 --threads 2
```
(adapter `--frames` a la syntaxe reelle de render_queue.py : lire son `--help` ; viser 3 images : debut/milieu/fin.)

## 3. Lots et prompts

### LOT 1 (T0 -> ~T+75) : trois bricks independantes, aucun fichier partage
**Agent 1A « PERSO » - fichiers : `studio_spring/anim_gaze.py`, `import_spring.py`, `anim_smile.py`, `anim_speak.py`, `face_speak.py`, `lighting.py` (look perso seulement)**
Prompt : « Tu es 1A. Mission par priorite. (1) BUG YEUX BLANCS : reproduis d'abord : build/rends S3b frame 34 (out/spring/iter_8/shots/S3b.blend existe ; 540x960 1 image) et confirme les globes blancs. Cause supposee : `build_gaze` place `look_L/R` sans borner l'angle ; cible Phil alors que Mila est de dos/profil ; saccade non bornee ; `calibrate_iter` aggrave. Corrige : yeux relatifs a l'os `head`, clamp +-28 deg yaw / +-18 deg pitch ; tete suit jusqu'a HEAD_YAW_MAX ; cible ignoree (regard devant) si angle corps->cible > 70 deg ; saccade incluse dans le clamp. Preuve : rendre de nouveau frame 34 + 2 autres frames S3b + 1 frame S4, REGARDE : iris + pupille visibles ; mesure `eye_error_deg`/angle max <= 30 deg sur TOUTES les frames de S3b, S4, S5. (2) Iris moins sature (vert acide -> naturel), pupille moins dilatee, reflet corneen, yeux symetriques. (3) Oreille = teinte de la joue ; joues rose plat -> variation. (4) Sourire credible `anim_smile` : commissures + plissement joue + paupieres inferieures, bouche entrouverte permise, intensite ~0,5. (5) SEULEMENT si du temps : pores/bump, SSS par canal, meches parasites cheveux. Garde-fou : S4 est le meilleur plan : fais 2 images S4 540x960 AVANT/APRES (memes frames, memes parametres) ; si APRES moins bon sur peau/cheveux, `git checkout` du fichier concerne. Gate image : 0 frame d'oeil blanc, pas de louchement. »
**Agent 1B « RUE » - fichiers : `studio_spring/door_street.py`, nouveau `studio_spring/street_props.py`**
Prompt : « Tu es 1B. Refais la rue de nuit (cam_street = Mila de 3/4 arriere qui marche vers la porte). Ordre OBLIGATOIRE, regarde une image 540x960 apres chaque etape. (1) Objet brillant non identifie (bas-droite, image 0002/0016/0030 de out/spring/iter_8/final/S1) : projette en cam les objets de la rue (suspects : 70 feuilles, bornes, bornes/bokeh, sphere halo, poubelle, bouche d'incendie) dans la zone bas-droite, liste ceux a materiau brillant, supprime ou remplace par un prop correct (poubelle metal avec rugosite 0,4+, flaque) ; chaque prop = nom declare + ombre. (2) Fond « mosaique » : le HDRI (pond_bridge_night, basse resolution) reste pour l'ECLAIRAGE mais est cache aux rayons camera (Light Path Is Camera Ray -> degrade sombre bleu-nuit + halo orange diffus) ; ajoute 2 rangs d'immeubles lointains (boites, fenetres emissives variees) et un plan de brume degradee (alpha, pas de volume monde). (3) Facades : materiaux PBR Poly Haven en coordonnees OBJET (box-mapped, sans UV) : brique, enduit, pave, asphalte via `cafe_assets.ensure_assets([ids])` (verifie les ids avec 1 requete api.polyhaven.com ; hotes autorises api.polyhaven.com / dl.polyhaven.org ; res 1k ; plafond cache 400 Mo) ; >= 6 materiaux distincts sur la facade (soubassement pierre, brique, enduit, volets bois, gouttieres zinc, ferronnerie) + affiches/numeros. (4) Pluie visible : 2-3 plans transparents emissifs, enfants de la camera, texture de stries dont le Mapping Y est anime en cles lineaires (loop) ; anneaux dans 6-8 flaques (plan emissif a texture anneau, echelle animee) ; mesure : cout < +10 % par image. (5) Vitrine du cafe : interieur visible (comptoir, ampoules chaudes) au lieu du rectangle blanc ; halos lampadaires doux (plan degrade/sprite, pas de volume). (6) `street_light(scene)` appelee depuis `build_exterior` : lampe chaude de rim sur Mila (luminance moyenne visage 0,12-0,30, visage lisible, reflet sur sol sous elle). (7) bonus : vapeur de bouche d'egout (plan sprite), 1 voiture/passant lointain flou. Pave irregulier. Gate image : aucun objet inidentifiable, aucun pixel en bloc, 3 plans de profondeur, pluie visible, >= 6 materiaux. API publique inchangee. »
**Agent 1C « DECOR » - fichiers : `studio_spring/cafe_decor.py`, `cafe_assets.py` (hors MAX_BYTES), `cafe_materials.py`, `cafe_lighting.py`, `cafe_layout.py`**
Prompt : « Tu es 1C. Cafe cosy, realiste, beau. (1) Plan large `cam_bar_wide` (nouvelle camera dans `make_shot_cameras`, 720x1280, vue du fond vers le comptoir, porte au fond a droite) : comptoir zinc/bois patine, machine espresso, moulin, tasses empilees, bocaux, 3 tabourets (bar_chair_round_01), etageres bouteilles/livres/plantes (wine_bottles_01, wooden_display_shelves_01, calathea, potted_plant), ardoise menu, 2-3 ampoules Edison suspendues (hanging_industrial_lamp), desordre naturel (journal, livre, tasse oubliee). Phil derriere le bar (import_phil / phil_pose existants, pose idle, echelle coherente, visible dans cam_bar_wide, eclaire) via `add_decor`. (2) Textures PBR Poly Haven (bois, brique, carrelage, zinc ; ids a verifier, res 1k, cache 400 Mo) sur murs/sol/comptoir. (3) Lumiere : >= 3 poches chaudes visibles (applique, ampoules, lampe de bar), un fill froid tres faible de la rue, brume tres legere de fond (plan/volume borne), reflets sur le comptoir ; luminance moyenne 0,06-0,18, < 2 % de pixels a 255. (4) Entree (`cam_door_in`) : paillasson, lumiere froide de la porte sur le sol ; IDENTIFIE par projection cam et SUPPRIME le « carton beige » et la « planche claire » du mur d'entree et le fond de bois raye etire de S2 plan 0040 (nom + objet fautif dans le rapport). (5) Echelle : NE TOUCHE PAS la patere (jacket_prop = agent ANIM) ; ne change aucune signature. Gate image : >= 15 objets distincts visibles dans cam_bar_wide, >= 8 dans cam_door_in, 3+ sources chaudes visibles, aucun objet non identifiable. »

Critere de sortie lot 1 : 3 rapports + commits, journal rempli. Coordinateur : regarde LUI-MEME 1 image par agent (out/spring/iter_9/test/...), merge etat git, passe au lot 2 sans attendre un 4e agent.

### LOT 2 (T+75 -> ~T+150)
**Agent 2A « ANIM » - fichiers : `anim_scene.py`, `anim_hands.py`, `jacket_prop.py`, `anim_walk.py`**
Prompt : « Tu es 2A. (1) S3 repli nominal : S3a = Mila dos 3/4 a <= 12 cm du crochet, mains au col (a 1-2 cm, jamais dans le pull), plan se termine la, COUPE ; S3b = Mila en pull rouge + echarpe, veste-prop PENDUE par le col sur un crochet reel (distance < 5 mm, drape : inclinaison + squash, pas de forme plane rigide), mains le long du corps / vers le bar, AUCUNE main au front (cause : etat de fin de `build_after_rack` ; trouve-la, corrige). Patere dans `build_coat_rack` : 5 crochets, 70 cm de large, crochet a 1,55-1,65 m, meme direction que le mur. Proposition de camera rack = DEMANDE. (2) S2 porte : la main qui POUSSE le battant doit etre VISIBLE dans le champ camera 6+ frames (contact paume-battant 0-8 mm) ; cadrage lateral/interieur propose en DEMANDE au besoin ; Mila ne se tient plus a 30 cm. (3) Marche S1 24 img/s : cles sur TOUTES les frames (plus de cles paires seulement), cadence 100-120 pas/min, glissement semelle <= 1 mm/frame, pieds posés (ombre), pas de genoux plies exageres. Autres plans : inchange (12 img/s doubles). Preuve : planche 6 images 360x640 par plan (S1, S2, S3a, S3b) regardee, + mesures : distance veste-crochet, contact main. Stretch optionnel seulement si tout est vert : rien. »
**Agent 2B « INTEGRATEUR » - fichiers : `build_night.py`, `render_queue.py`, `assemble_video.py`, `voice_mix.py`**
Prompt : « Tu es 2B. (1) `render_queue.py` : option `--step 1|2` (2 = une frame sur 2 + manifest des doublons comme avant ; 1 = toutes les frames pour S1 24 img/s) ; `assemble_video.py` : cadences mixtes (S1 natif 24, autres doublees), maintien d'image figee N frames en fin de plan, crossfade optionnel 4 images, 1080x1920 Lanczos, H.264 yuv420p 24 fps, `--selftest`. (2) `build_night.py` : SHOTS = S0 (cam_bar_wide, Phil visible, 12 img, 720x1280, 14 spp, cheveux half), S1 (frames 0..29 @24 : 30 img, 12 spp half), S2 (16 img), S3a (6 img), S3b (10 img), S4 (hero 12 img, 1080x1920, 24 spp full), S5 (16 img, 720x1280, 16 spp full) ; `gaze_targets` presents dans le meta de TOUS les plans (jamais skipped) ; ORDER de rendu : S4, S5, S0, S1, S2, S3a, S3b ; `--all --draft` reconstruit tout ; cameras venant de 1C/2A (DEMANDE du journal) ; `--sheet` 4 images 360x640 par plan. (3) Verifie : `build_night.py --all` sans edition manuelle, 7/7 plans non-stub (lis build_night_status.json) ; check_it8 assoupli pour S1 (cles impaires admises). Hors perimetre : audio (lot 4). Preuve : sheets de 4 images par plan, regardees. »
**Agent 2C « DA + QA » - fichiers : `agents/iter_9/reviews/*.md`, nouveau `studio_spring/check_png.py`**
Prompt : « Tu es 2C, directeur artistique + QA, tu ne modifies aucun code autre que check_png.py. (1) `check_png.py <png...>` : par image : luminance moyenne ; % pixels a 255 ; zone-oeil : proportion de pixels sombres >= 8 % (argument `--eye x,y,r`) ; JSON + code retour. Valide sur out/spring/iter_8/final/S3b/0034.png (doit alerter yeux blancs) et S1/0002.png. (2) Regarde avec Read les images de test du lot 1 (out/spring/iter_9/test/*), compare AVANT (out/spring/iter_8/final/S1, S2/0040, S4/0016) / APRES sur les memes cadrages, remplis la checklist Gate I (yeux, mains, pieds, raccord lumiere, objets flottants, peau/cheveux, fond/decor, lisibilite 360x640) : OUI/NON + chemin image par case, note 0-5 par plan avant et apres, verdict GO/NOGO par brique (rue, decor, perso) dans `reviews/lot1.md`. Un seul NON bloquant = NOGO ; liste classee des defauts restants avec fichier proprietaire. Si les images de test n'existent pas, ecris `DEMANDE`. »

Sortie lot 2 : build 7/7, planches, reviews/lot1.md. Coordinateur : si NOGO rue/decor -> corrections lot 3 ; decor et perso geles des GO ; **lance les rendus finaux de S4 et S5 des que 1A+1C = GO** (§5) sans attendre la fin du lot 2.

### LOT 3 (T+150 -> ~T+225) : correctifs ciblees + tests HQ (max 3 agents, seulement ceux necessaires)
- **3A « FIX RUE+DECOR »** (fichiers 1B+1C : door_street.py, street_props.py, cafe_*.py) uniquement pour les defauts NOGO de `reviews/lot1.md` ; prompt = PREAMBLE + « corrige uniquement la liste classee de reviews/lot1.md assignee a la rue/au decor, 1 image de preuve par defaut corrige ; si 2 NOGO deja eu, GELE la meilleure version (git) et ne garde que les bugs (objet etrange, fond mosaique, vitrine, carton/planche) ».
- **3B « FIX ANIM/PERSO »** (fichiers 1A+2A) idem pour yeux/mains/veste/marche.
- **3C « DA »** : triptyques HQ (3 images debut/milieu/fin a la RESOLUTION/SPP FINALE, hero 1080x1920 24 spp, cheveux final) rendus par le coordinateur dans out/spring/iter_9/test/hq/<S>/ ; verdict GO/NOGO Gate I + `check_png.py` dans `reviews/lot3.md`.
Ordre des triptyques : S4, S1, S2, S3b, S5, S0 (S3a ensuite).

### LOT 4 (T+225 -> T+360) : rendus continus ; 1 a 2 agents maximum
- **4A « AUDIO/MONTAGE »** (2B ou nouvel agent ; fichiers assemble_video.py, voice_mix.py) : sons sans reseau (numpy/ffmpeg) : pas, pluie loop, porte, clochette, amb.wav existant, voix S5 ; ffprobe ; film brouillon des PNG deja rendus. Tourne en `nice -n 19`.
- **4B « DA final »** : planche 1 image/4 a 50 % rendues puis a 100 %, `reviews/FINAL.md` (12 captures Gate I). Un seul agent a la fois.
- Coordinateur : retouche ciblee d'images (re-rendu image par image), `MORNING.md`, credits, commit/push.

## 4. Budget de rendu (min machine, mesures it.8 : 0,98 min/img 720x1280 16 spp, 4,74 min/img hero ; x1,15 volumes/pluie ; x1,1 contention)
| Plan | Img | Res/spp/cheveux | min/img | Total |
|---|---|---|---|---|
| S4 hero | 12 | 1080x1920 / 24 / full | 4,74 | 57 |
| S5 voix | 16 | 720x1280 / 16 / full | 1,1 | 18 |
| S0 bar large | 12 | 720x1280 / 14 / half | 1,0 | 12 |
| S1 rue 24 img/s | 30 | 720x1280 / 12 / half | 0,95 | 29 |
| S2 porte | 16 | 720x1280 / 14 / half | 1,0 | 16 |
| S3a + S3b | 6 + 10 | 720x1280 / 14 / half | 1,0 | 16 |
Total nominal 148 min x1,15 = ~170 min de mur. Fenetre : de T+2h30 (S4/S5 des GO perso+decor) a T+5h30 = 180 min. Marge 10 min : serree => bascules.
**Bascules** (appliquer dans l'ordre, la premiere condition vraie) :
- T+4h00 : images finales < 45 % (< 67 min nu faits) -> S0 reduit a 8 img (-4) et S5 a 12 img (-4,4), S2 16->12 (-4).
- T+4h45 : < 70 % -> S4 reste a 12 img mais 1000x1778 (-18 %, -10 min) ; S1 repasse en 12 img/s (15 img, -14 min) ; spp 14->10 sur S0/S2/S3 (-20 %).
- T+5h15 : < 90 % -> S0 supprime (decor etabli dans fond S5) ; S4 a 10 img (-9) ; plans partiels = frames consecutives deja rendues seulement.
- Jamais < 720x1280. Re-rendus : 25 min de reserve a T+5h00..5h25 pour images defectueuses uniquement.
- Si un plan est NOGO a T+4h : plan nominal de repli (decor/rue du lot 1 gele, defauts supprimes plutot que corriges).

## 5. Commandes superviseur (coordinateur, sans agent)
Etat des .blend : `nice python studio_spring/build_night.py --status`. Reconstruction complete : `.venv/bin/python studio_spring/build_night.py --all`.
Rendu final d'un plan, une boucle seule (idempotente, saute les PNG existants, 1 process Blender par bloc, flock par bloc) :
```
cd /home/user/DevWeb/3d
cat > /tmp/run_final.sh <<'SH'
#!/bin/bash
cd /home/user/DevWeb/3d
Q=".venv/bin/python studio_spring/render_queue.py"
B=out/spring/iter_9/shots; F=out/spring/iter_9/final
$Q --blend $B/S4.blend  --shot S4  --frames 0:35 --step 2 --res 1080x1920 --spp 24 --out $F/S4  --block 2 --threads 3
$Q --blend $B/S5.blend  --shot S5  --frames 0:31 --step 2 --res 720x1280  --spp 16 --out $F/S5  --block 6 --threads 3
$Q --blend $B/S0.blend  --shot S0  --frames 0:23 --step 2 --res 720x1280  --spp 14 --out $F/S0  --block 6 --threads 3
$Q --blend $B/S1.blend  --shot S1  --frames 0:29 --step 1 --res 720x1280  --spp 12 --out $F/S1  --block 6 --threads 3
$Q --blend $B/S2.blend  --shot S2  --frames 0:31 --step 2 --res 720x1280  --spp 14 --out $F/S2  --block 6 --threads 3
$Q --blend $B/S3a.blend --shot S3a --frames 0:11 --step 2 --res 720x1280  --spp 14 --out $F/S3a --block 6 --threads 3
$Q --blend $B/S3b.blend --shot S3b --frames 0:19 --step 2 --res 720x1280  --spp 14 --out $F/S3b --block 6 --threads 3
SH
chmod +x /tmp/run_final.sh
pgrep -f run_final.sh || nohup setsid /tmp/run_final.sh > out/spring/iter_9/render.log 2>&1 &
```
(Les valeurs `--frames/--step` sont a ajuster aux plages reelles de SHOTS apres lot 2 ; la syntaxe exacte vient de `render_queue.py --help`.) Statut : `ls out/spring/iter_9/final/S*/ | grep -c png`, `tail -n 3 out/spring/iter_9/render.log`, `pgrep -fa blender`. Reprise apres redemarrage : relancer la meme commande (aucun danger). Stop de SON process : `pkill -f run_final.sh` (le worker en cours finit son bloc ou est tue par `kill <pid>` du PID listé par pgrep, jamais `pkill blender` en bloc). Un test d'agent s'intercale automatiquement entre deux blocs (flock) : blocs de 2 (hero) / 6 images donc attente <= 10 min.
Test A/B fluidite (coordinateur, 2 min CPU, apres des PNG S2 rendus) :
```
ffmpeg -y -framerate 12 -i out/spring/iter_9/final/S2/%04d.png -vf "minterpolate=fps=24:mi_mode=mci" -pix_fmt yuv420p /tmp/s2_mi.mp4
```
Regarder 2 frames intermediaires (extraire avec ffmpeg -vf select) : fantomes/mains deformees = refus, sinon adopter pour S2/S5 seulement.
Verifications finales : `ffprobe -v error -show_entries stream=codec_name,pix_fmt,width,height,r_frame_rate,duration out/spring/iter_9/film.mp4` (h264, yuv420p, 1080x1920, 24 fps, ~7-8 s) ; 0 PNG manquant par plan ; `check_png.py` sur 1 image sur 4.

## 6. Risques / gardes
- Limite de depense API : <= 3 agents, lot 4 = 1-2 agents ; au premier 429 : plus de nouveaux agents, coordinateur termine seul (retouches + assemblage + MORNING.md).
- Si 1A echoue : `git checkout` des fichiers perso ; seul le clamp des yeux est indispensable (bug bloquant) ; le coordinateur peut l'appliquer lui-meme (10 lignes).
- Si veste/patere echoue 2 fois : S3b sans veste visible (veste hors champ), jamais flottante.
- Si 3A NOGO deux fois : geler et livrer defauts supprimes uniquement.
- Memoire : jamais 2 rendus ni 2 builds + 1 rendu ; un test agent = `--threads 2`, `nice -n 10`.
