# DIRECTION it.9 - nouveau workflow + plan d'execution (~6 h)
Demande utilisateur : « tout ameliorer ; l'agent critique doit VOIR les defauts ; rue, decor plus realistes et beaux ; refaire le workflow d'agents ». Pas de question a l'utilisateur. Critique de reference : `agents/iter_9/CRITIQUE_VISUELLE.md` (a lire par tous). En cas de conflit, ce fichier gagne sur iter_8/FINAL.md.

## 1. Diagnostic du workflow it.8 (ce qui a coute du temps)
1. **Personne ne regardait le film final.** Chaque agent regardait SON image de test ; la premiere critique sur images finales est arrivee APRES 8 h de rendu (objet brillant sur le trottoir, yeux blancs, veste dans le vide, mains au front : tous visibles des la planche de contact, aucun n'a ete vu). Le critique it.8 (`CRITIQUE.md`) a juge un plan sur texte/QA, pas sur pixels.
2. **QA numerique != qualite visuelle.** `qa_S3b.json` = 0 bloquant, alors que S3b 0034 a des yeux blancs ; `eyes: skipped` (pas de `gaze_targets` en meta => regard « non verifie » = vert). Un « skipped/non verifie » ne doit jamais valoir OK. Les criteres numeriques (distance main-battant, tiers central) ont ete atteints tout en ayant un cadrage S2 ou la main n'est pas vue et Mila derriere une vitre sombre.
3. **Cadrages jamais valides avant le rendu final** : cam_door_in / cam_rack / cam_street choisies en code, premiere image regardee = image finale. S3a : Mila a 30 cm de la patere (jamais de contact), S2 : main invisible.
4. **Rendu long fragile** : 1 seul process sous `/tmp/render.lock` avec `flock` ; il reste des verrous orphelins (`/tmp/mila_render_slot_0/1.lock`, `render.lock`, `test.lock`), redemarrages d'environnement/watchdog, lancements en double ; les correcteurs (fix_hands) n'ont pas pu rendre car le lock etait tenu par le rendu final. Plans entiers en 1 appel => une panne perd du temps ; aucune supervision/relance automatique, pas de heartbeat visible.
5. **Correctifs manuels non reproductibles** : cadrage de la porte modifie a la main dans les `.blend` (non reporte dans `build_night.py`) ; `.blend` remplaces a la main (fix_hands). Toute reconstruction ecrase le correctif.
6. **Plans juges trop tard** : S3a/S3b/S2 n'ont ete vus qu'apres rendu final ; l'ordre lots 0-1-2 (briques) -> integration tardive a fait decouvrir les incoherences (echelle patere, geste, veste) a H5h+.
7. **Perte de details connus** : une seule personne (C2) integrait tout ; `fix_hands` « non regarde sur image » ; S5 « corr. 0,77 » accepte. Resolution 12 img/s doublees laisse tout saccade.
8. **Cause probable des yeux blancs (S3b 0034, verifie par lecture de code)** : `anim_gaze.build_gaze` ne borne PAS l'angle des yeux : la tete est bornee (`HEAD_YAW_MAX`, suit a 50 %) mais `look_L/R` est place sur `c + _dir(a_yaw,a_pit)*dist` avec `a_yaw = _yaw(want)+saccade` ou `want` = direction vers la cible. Dans S3b la cible 2 est `PHIL_HEAD` a `f1-10` (= frame 36-38 ; 0034 est la derniere frame avant le saut) pendant que Mila s'eloigne du portemanteau, dos/profil par rapport a Phil : angle oeil/cible >> 50-60 deg, les globes tournent jusqu'a montrer la sclere. La boucle de calibration (`calibrate_iter=2`) renforce meme l'ecart. De plus la saccade s'ajoute sans borne. `check_it8` ne le voit pas (`gaze_targets` absent pour S3b => skipped). **Correctif** : clamp des yeux a +-28 deg yaw / +-18 deg pitch RELATIFS A LA TETE (os `head`), la tete suit jusqu'a `HEAD_YAW_MAX`, au-dela la cible est ignoree (regard devant soi) ; pas de cible Phil quand l'angle corps->Phil > 70 deg ; contrôle de rendu « iris visible » (voir gates).

## 2. Nouveau workflow
### 2.1 Principes
- **Voir avant d'avancer** : aucun lot ne se termine sans une planche d'images regardee par le critique visuel (Read d'image). Pas de rendu final d'un plan sans « rendu test haute qualite 3 images » regarde.
- **Un plan = un propriétaire** de bout en bout (cadrage -> animation -> rendu test). Les briques (decor, rue, perso) sont des services en lecture seule pour lui.
- **Tout reproductible** : un plan existe seulement s'il se reconstruit avec `python build_night.py --shot X`. Interdit de modifier un `.blend` a la main. Toute demande de modification = patch dans le fichier proprietaire.
- **Max 3 agents Claude simultanes** + le superviseur de rendu (process, pas un agent) + le coordinateur (moi).

### 2.2 Roles
| Role | Fichiers proprietaires | Tache |
|---|---|---|
| Coordinateur/Architecte (agent principal) | `agents/iter_9/JOURNAL.md` (append), `MORNING.md`, `render_supervisor.py` (lancement) | ordonne les lots, lit les journaux, decide go/no-go, lance les rendus |
| **Directeur artistique / critique visuel (DA)** | `agents/iter_9/reviews/*.md` seulement | A CHAQUE lot : ouvre les images (planches/pngs avec Read), remplit la checklist de defauts (§2.4), note chaque plan 0-5, rend un verdict GO/NOGO par plan avec captures citees (`chemin:image`). Ne modifie aucun code. Lance via un nouvel agent chaque fois (yeux neufs) |
| **Superviseur de rendu** (script, pas un LLM) | `studio_spring/render_supervisor.py`, `out/spring/iter_9/render_state.json`, `render.log` | file de blocs, relance auto, heartbeat (voir §2.5) |
| Look-dev **RUE** | `studio_spring/door_street.py` (+ nouveau `street_props.py` si besoin) | rue de nuit realiste et belle |
| Look-dev **DECOR interieur** | `cafe_decor.py`, `cafe_assets.py`, `cafe_materials.py`, `cafe_lighting.py`, `cafe_layout.py` | cafe cosy realiste, bar + Phil etabli |
| **Perso/peau/yeux** | `import_spring.py`, `anim_gaze.py`, `anim_smile.py`, `anim_speak.py`, `lighting.py` (look perso seulement) | yeux, peau, cheveux, sourire, regard |
| **Animation / chorégraphie** | `anim_scene.py`, `anim_walk.py`, `anim_hands.py`, `jacket_prop.py` | marche, porte, veste, gestes |
| QA numerique | `check_it8.py` -> `check_it9.py`, `agents/iter_9/reports/qa_*.md` | mesures + detecteurs d'images (voir gates) |
| **Integrateur** | `build_night.py`, `render_queue.py`, `assemble_video.py`, `voice_mix.py` | SHOTS, cadences, reconstruction, montage, audio |
Regle : un fichier = un role. Un besoin dans le fichier d'un autre = ligne « DEMANDE » dans `JOURNAL.md` (le coordinateur arbitre dans l'heure).

### 2.3 Cycle par plan (obligatoire, dans l'ordre)
1. **Look-dev** (decor/rue/perso concernes) : 1 image fixe 540x960, 8 spp, regardee par le proprietaire du plan.
2. **Blocking basse resolution** : `build_night.py --shot X --draft` ; planche de 6 images 360x640 6 spp (cheveux off) couvrant debut/milieu/fin + contact/cle ; **DA regarde** : cadrage, lisibilite du geste (main visible sur la poignee, veste sur le crochet), echelle perso/decor. GO ou refaire. Nombre max de passes : 3.
3. **Polish** : animation fine, lumiere, raccord, correctifs de la checklist.
4. **Rendu test haute qualite** : 3 images (debut, milieu, fin/cle) a la resolution/spp FINALES (720x1280 16 spp ou hero 1080x1920 24 spp), cheveux final ; **DA regarde** + QA numerique ; critere GO/NOGO signe dans `reviews/<plan>.md`.
5. **Rendu final** par le superviseur ; planche 1 image sur 4 regardee par le DA des que 50 % sont rendues (detecter un defaut systematique tot) puis a 100 %.
6. Image defectueuse = re-rendu cible de cette image uniquement.

### 2.4 Portes de qualite (gates)
**Gate N (numerique, `check_it9.py`, 0 rendu)** : tout ce qu'`check_it8` mesure, plus : (a) `skipped`/« non verifie » = ECHEC ; (b) **yeux** : pour chaque frame, angle oeil/os `head` <= 30 deg yaw, 20 pitch (iris visible) ; (c) paume-poignee/battant 0-8 mm sur >= 6 frames ET la main dans le champ camera (projeter les bouts de doigts dans l'image cam) ; (d) distance veste-crochet < 5 mm et prop pendue (pas de frame ou la veste est vue sans etre soit portee soit sur le crochet) ; (e) Mila dans le cadre (bbox ymin..ymax >= 40 % de la hauteur de l'image pour les plans de marche) ; (f) aucun objet « libre » non classe dans le champ camera a distance < 3 m (liste blanche d'objets du decor, tout nouvel objet doit etre declare) ; (g) clés paires/impaires selon la cadence du plan (24 img/s : toutes frames autorisees).
**Gate I (image, sur le rendu test 3 images, sans mesure possible : LU par le DA, checklist « defauts TikTok »)** - chaque case = OUI/NON + capture, 1 NON bloquant = NOGO :
1. Yeux : iris+pupille visibles sur toutes les images, taille symetrique, pas de louchement, reflet cornee present.
2. Mains : 5 doigts lisibles, aucun geste ambigu (salut, V devant le front), contact main/objet visible ; pas de doigt dans le pull.
3. Pieds : contact au sol visible (ombre), pas d'inversion/chevauchement de bottes, pas de pied qui flotte.
4. Raccord de lumiere : couleur/intensite de key identiques d'un plan au suivant (luminance moyenne visage ±25 %, cadran chaud/froid coherent), lumiere de la porte sur Mila a l'entree.
5. Objets flottants/incoherents : rien de non identifiable ; veste sur crochet reel ; cadres/etageres accroches ; pas de carton/planche ; pas de reflet metallique sans environnement.
6. Peau/cheveux : pas de cire uniforme, pas d'aureole bruitee, pas de meche qui traverse le foulard ; oreille/joue meme teinte.
7. Fond/decor : aucun pixel « mosaique », profondeur lisible (premier/second/arriere plan), >= 3 sources lumineuses visibles et variees (interieur), vie dans la rue (pluie visible, vapeur, passant/voiture).
8. Lisibilite en vignette 360x640 : on comprend l'action en 1 s.
**Gate M (mesures de rendu visuelles automatiques, ajoutees a `check_it9.py --png`)** : luminance moyenne visage Mila >= 0,15 sur S1 ; aucune frame >2 % de pixels a 255 (cramé) ni plan à luminance moyenne < 0,04 ; detection « yeux blancs » : sur le crop de l'oeil (projection du centre de l'oeil dans l'image, rayon ~10 px) la proportion de pixels sombres (iris/pupille) >= 8 % sinon alerte ; difference d'image entre frames consecutives (cadence 24 vs 12 verifiee).

### 2.5 Rendu robuste (render_supervisor.py - integrateur)
- Un process : `flock -n /tmp/render_supervisor.lock` (echec = deja en cours, quitter ; **jamais deux superviseurs**). Au demarrage, purge des anciens verrous `/tmp/mila_render_slot_*.lock` et ne plus les utiliser ; le seul verrou est le sien. Les rendus de test des agents passent par `render_supervisor.py --test` qui met un job de **priorite haute** dans la meme file (les tests interrompent pas un bloc en cours, passent au prochain bloc) : fini « le lock est tenu par le rendu final ».
- File de **jobs = blocs courts** : <= 6 images 720x1280 (~7 min) ou <= 2 images hero (~10 min). Un process Blender par bloc, `-t 3`, saute les PNG existants (reprise gratuite), watchdog 10 min par bloc, 2 relances puis `failed` + journal, passe au bloc suivant. Etat dans `render_state.json` (bloc, statut, t_debut, VmHWM, images) ecrit atomiquement ; heartbeat toutes les 30 s dans `render.log`.
- Relance auto apres redemarrage : au demarrage lit `render_state.json` ; le coordinateur lance `nohup setsid python render_supervisor.py run &` et re-lance la meme commande apres tout redemarrage d'environnement (sans danger, idempotent). Commande `status` (images faites/total, ETA).
- Priorites : tests > ré-rendus cibles > rendu final dans l'ordre §3. Les agents n'attendent jamais un rendu : ils ecrivent `DEMANDE_RENDU` dans le journal ou appellent `--test` et lisent ensuite.
- Rendus de test des agents : 1 thread, `nice`, uniquement via `--test`. Pas de `flock` manuel.

### 2.6 Journal partage
`agents/iter_9/JOURNAL.md`, append-only, 1 ligne par evenement : `HH:MM | role | plan | fait/mesure | chemin_image | DEMANDE|BLOQUE|OK`. Chaque agent lit les 30 dernieres lignes au debut et ecrit en fin de chaque etape. Le DA ecrit `GO/NOGO plan`. Le coordinateur consolide en fin de lot.

### 2.7 Regles de fichiers et git
Un agent ne modifie que ses fichiers (tableau ci-dessus). Commits explicites par fichier, `git pull --rebase` puis push (3 essais), jamais `git add -A`. Les `.blend` ne sont pas commits ; la reproduction = `build_night.py`. Mila rig jamais deplacee (os `master`), jamais `rotation_mode`, jamais actions `zrig_*`. Pas de lecture brute de `spring.blend`.

## 3. Plan d'execution (6 h) - lots, agents, budget
### 3.1 Budget de rendu (mesure : 720x1280 16 spp cheveux half = 0,98 min/img ; +10 % full = ~1,08 ; hero 1080x1920 24 spp full = 4,74 min/img ; volume +6,5 %)
Rendu continu disponible : de H1h45 a H5h30 (~225 min), en contention CPU avec les agents (applique x1,2 pour rendu final) -> **budget effectif ~190 min de « temps machine nu ».** Reserve ré-rendus 25 min, tests (3 images x 6 plans + hero) ~30 min deja hors file (priorite haute).
**Decision cadence/resolution/montage cible : film 11,5 s.**
| Plan | Contenu | Duree | Cadence | Images | Res / spp / cheveux | min/img | Total |
|---|---|---|---|---|---|---|---|
| S0 | **Etablissement interieur** : large cafe (bar, Phil derriere, etageres, ampoules), camera lente, Mila hors champ/porte au fond qui s'ouvre (clochette) | 1,5 s | 12 | 18 | 720x1280 / 14 / half | 1,0 | 18 |
| S1 | Rue de nuit, pluie visible, Mila marche vers la porte | 1,6 s | **24** | 38 | 720x1280 / 12 / half | 0,9 | 34 |
| S2 | Porte : main sur la poignee (plan interieur/lateral), entree | 1,6 s | **24** | 38 | 720x1280 / 14 / half | 0,95 | 36 |
| S3 | Veste : un seul plan (3/4) : bras->epaule->crochet, veste pendue (S3a+S3b fusionnes), pas de raccord faux | 2,2 s | 12 (24 sur les 0,8 s de retrait) | 26+10 | 720x1280 / 14 / half | 1,0 | 36 |
| S4 | Hero visage, micro-sourire, clignement | 1,5 s | 12 | 18 | **1080x1920** / 24 / full | 4,7 | 85 |
| S5 | « Un cafe, s'il vous plait » levres + Phil flou | 1,5 s | **24** (levres) | 36 | 720x1280 / 16 / full | 1,1 | 40 |
Total = 249 min nu : **trop**. Coupes automatiques par ordre : (1) S4 passe a 12 images uniques (1 s a 12/s) ou 1000x1778 (-18 %) => 56-70 min ; (2) S5 passe a 12 img/s (-20 min) ; (3) S0 supprime (decor etabli dans le fond de S2/S5). Seuil : a H4h30, si images finales < 60 % : appliquer (1) puis (2) puis (3). Decision de depart : **S4 = 14 images (66 min), S5 a 12 img/s (18 images, 20 min)** soit ~208 min ; si le temps manque, S0 saute. Le DA decide a H3h si la saccade des plans 24 img/s vaut son cout (comparer 2 images consecutives ; la marche et la porte sont les seuls ou 24 est justifie).
Alternative economique (rendre sans changer les cadences) : interpolation `ffmpeg minterpolate` sur S2/S3/S5 seulement si le test A/B est acceptable (verdict de la critique) ; ne pas l'utiliser sur la marche.
Resolutions : tout reste 9:16 natif ; assemblage 1080x1920 (Lanczos x1,5) ; **jamais** rendre un plan < 720x1280.

### 3.2 Lots
**LOT 0 (H0 -> H1h00) - outillage + defauts bloquants (3 agents)**
- **A « superviseur de rendu » (integrateur)** : `render_supervisor.py` (§2.5) + migration de `render_queue.py` (watchdog 10 min, blocs 6 / 2) ; `assemble_video.py` : cadences mixtes (24 img/s natif, 12 doublees), audio ; supprime les verrous orphelins ; `--selftest`. Critere : lance 2 blocs de 2 images 360x640, tue le worker en cours (kill) -> reprise auto, 2e lancement refuse, `status` correct. Budget 60 min.
- **B « yeux + peau » (perso)** : (1) `anim_gaze.py` : clamp des yeux relatif a la tete (+-28/18 deg), pas de calibration au-dela, cible ignoree si angle corps/cible > 70 deg, saccade bornee dans la limite ; test : sur S3b et S4 toutes les frames (0..47) angle iris/tete mesure <= 30 deg ET image 540x960 de 3 frames dont 0034 regardees (iris visible). (2) Materiau oeil/peau/cheveux : iris moins sature (verifier `import_spring.py` : pupille moins dilatee, reflet cornee), SSS par canal, bump pores, oreille = teinte joue, cheveux sans meches parasites sur S4 ; comparaison avant/apres S4 (2 images 540x960). Critere : peau non cire, iris naturel, 0 meche traversant l'echarpe. Budget 70 min.
- **C « QA + critique outillee » (QA)** : `check_it9.py` (§2.4 gates N et M ; detecteur yeux blancs sur PNG ; projections camera) + valide sur les anciens PNG `out/spring/iter_8/final/S3b/0034.png` (doit lever l'alerte « yeux blancs ») et `S1/0002.png` (objet brillant : detecter pic de luminance anormal bas droite, au moins signaler 'objet non identifie' par comparaison avec liste blanche). Aussi : creer `agents/iter_9/reviews/` + modele de checklist. Budget 50 min.
- Coordinateur : purge des anciens verrous, ouvre `JOURNAL.md`, lance le DA (« DA0 ») sur les PNG it.8 existants pour calibrer le niveau de detail attendu.

**LOT 1 (H1h00 -> H2h30) - look-dev decor et rue + cadrages (3 agents)**
- **D « RUE » (look-dev rue)** : `door_street.py` (+ `street_props.py`). Taches, ordre de priorite : (1) supprimer l'objet brillant et auditer tous les props de trottoir (liste white : poubelle, bouche d'incendie, velo ; chaque prop avec materiau correct et ombre) ; (2) **fond sans HDRI pixelise** : retirer le ciel photo ; vraie geometrie lointaine (2 rangs d'immeubles silhouettes avec fenetres emissives variees, plus brume volumetrique legere dans une boite verticale ou plan de brume graduee devant le fond ; ciel = gradient sombre + halo orange diffus) ; (3) facades : briques bump + enduit + 6 materiaux (pierre de taille soubassement, brique, enduit crepi, volets bois, gouttieres zinc, ferronnerie), affiches/numeros, rideaux dans fenetres, profondeur d'embrasure ; (4) **pluie visible** : traits de pluie (plans/particules instanciees d'un « streak » emissif leger) cadre en contre-jour des lampadaires + anneaux dans flaques (texture animee ou petits anneaux emissifs animes, 24 img/s) ; (5) vapeur de bouche d'egout (volume leger) + 1 voiture floue/passant lointain flou (silhouettes) ; (6) pavage irregulier (offsets, usure, petites flaques) ; (7) **vitrine du cafe** : interieur visible (comptoir, ampoules chaudes, Phil flou) au lieu d'un rectangle blanc ; (8) key chaud sur Mila : lampadaire/fenetre en rim, `cafe_lighting`->DEMANDE si besoin. Criteres visuels : image 540x960 de `cam_street` montre >= 6 materiaux distincts sur facade, profondeur (3 plans), halos volumetriques de lampadaire, aucun pixel en bloc ; luminance visage Mila >= 0,15. Budget 85 min. Rendus de test via `--test` (<= 6 images).
- **E « DECOR interieur » (look-dev cafe)** : fichiers decor. Taches : (1) **comptoir/bar etabli** (zinc ou bois patine, machine a espresso, moulin, tasses empilees, bocaux, tabourets, etageres bouteilles/livres/plantes, ardoise menu, ampoules Edison suspendues, guirlande) ; (2) Phil en place derriere le bar dans `cam_bar_wide` (plan S0/S5 fond) : pose idle, taille coherente, eclaire ; (3) materiaux PBR Poly Haven (bois, briques, carrelage, zinc) deja en cache ou liste d'assets a telecharger (hosts autorises : polyhaven.com via le manifest) ; (4) desordre naturel (journal, livres, tasse oubliée, plante suspendue) ; (5) lumiere : 3+ poches chaudes (applique, ampoules, lampe de bar), un fill froid tres faible venant de la rue, brume/volumetrie legere dans le fond, reflets sur le comptoir ; (6) **raccord rue/interieur** : lumiere de porte sur le sol (spot froid-bleu a travers la porte ouverte), mur d'entree sans « planches raye » / carton / planche ; paillasson ; (7) patere : plus grande, 5 crochets, a hauteur coherente (crochet a 1,55-1,65 m ; patere 70 cm de large), meme direction du mur. Criteres : >= 15 objets distincts visibles dans `cam_bar_wide` et >= 8 dans `cam_door_in`, 3+ sources visibles, luminance moyenne 0,06-0,18, 0 pixel cramé > 2 %. Budget 90 min. **Fichiers proprietaires : cafe_*.py seulement ; ne touche ni build_night ni lighting.py.**
- **F « cadrages et blocking » (animation)** : `anim_scene.py`, `anim_hands.py`, `jacket_prop.py`, `anim_walk.py`. Taches : (1) **S2** : cadrer a l'interieur/lateral pour qu'on VOIE la paume pousser le battant (ou la main sur la poignee laiton : si prise de poignee est trop risquee garder la poussee mais main visible) ; contact 0-8 mm >= 6 frames dans le champ camera ; (2) **S3 fusionne** : veste retiree : sequence 4 etats cles (mains au col -> epaules degagees -> veste a bout de bras -> crochet) ; la veste (prop) apparait des que le bras la tient, en main (position des mains = col de la veste, 2 mains), puis accrochee par le col sur un crochet reel (distance < 5 mm), drape (squash + inclinaison) ; Mila garde pull rouge et ecarpe ; sans main au front ; mains a 1-2 cm du col (jamais dans le pull) ; (3) Mila a < 12 cm du crochet au contact (pas 30 cm) ; (4) marche 24 img/s : `anim_walk` cadence 100-120 pas/min, glissement <= 1 mm/frame sur toutes les frames (plus de cles paires) ; (5) cles toutes frames pour S1/S2/S5 (24 img/s). Fournit `cam_*` candidates (positions) a l'integrateur via demande. Livrable : planche 6 images 360x640 par plan, **regardee par le DA** (voir cycle). Budget 90 min. **Demande bloquante a l'integrateur** : `build_night.py` SHOTS (cadence, nouveaux plans, S3 fusionne).
- **DA (critique) apres chaque agent** : un agent DA neuf lit les planches et ecrit `reviews/lot1_*.md` + verdict GO/NOGO par plan.

**LOT 2 (H2h30 -> H3h30) - integration + brouillon complet (agents : G integrateur, DA, H)**
- **G integrateur** : `build_night.py` : nouveaux plans S0..S5 (cadence, cles, prop, `it8_meta`+gaze_targets pour TOUS les plans), reproduit tous correctifs ; `--draft` : planche de 6 images 360x640 6 spp ; ordre de reconstruction automatique : `python build_night.py --all --draft`. Criteres : 6/6 plans reconstruits sans edition manuelle ; `check_it9.py` Gate N = 0 bloquant ; tests via `--test`. Budget 60 min.
- **DA** : relecture des planches S0..S5 + film brouillon 360x640 (`assemble`) vu image par image (1 sur 4) ; checklist Gate I ; liste classee des defauts restants.
- **H « raccord + montage + son »** (integrateur/audio) en meme temps : `assemble_video.py` : crossfade rue->interieur de 4 images, bruit de pas, pluie (loop), clochette de porte, ambiance `amb.wav`, voix S5 (voice_mix) ; test ffprobe ; montage du brouillon.

**LOT 3 (H3h30 -> H4h30) - rendus tests haute qualite + premiers rendus finaux**
- 3 images HQ par plan (ordre : S4, S2, S1, S3, S5, S0) via `--test` ; **DA regarde chaque triptyque** (Gate I) ; verdict GO -> job final dans la file des qu'il est GO (pas d'attente du lot).
- 2 correcteurs max en parallele (proprietaires), uniquement pour NOGO du DA ; leur re-test passe par `--test`.
- Le coordinateur lance les rendus finaux : `nohup setsid python studio_spring/render_supervisor.py run`.

**LOT 4 (H4h30 -> H5h30) - rendu continu + corrections ciblees ; gel decor/lumiere**
- Rendu final ; DA sur planche 1/4 a 50 % ; correcteurs ciblés (ré-rendus d'images).

**LOT 5 (H5h30 -> H6h00)** : encodage, mixage audio, ffprobe (H.264 yuv420p 24 fps, 1080x1920, duree ~11 s, 0 image noire), image fixe 1920x1080 du hero, `credits.txt`, `MORNING.md` (ce qui marche/limites + cout reel), commit/push. DA : passage final film complet (checklist Gate I sur 12 captures) -> `reviews/FINAL.md`.

### 3.3 Criteres visuels precis par priorite de la critique
| # critique | Critere de reussite (verifie par DA en image + gate) |
|---|---|
| Yeux blancs S3b | iris visible sur 100 % des frames des 6 plans (mesure angle <= 30 deg + detecteur PNG) |
| Geste de veste | 4 etats cles visibles en 12 images ; veste sur crochet reel < 5 mm ; pas de main au front ; planche regardee |
| Rue | 6+ materiaux facade, fond sans mosaique, pluie/vapeur/halo visibles, vitrine avec interieur, aucun objet non identifie, luminance visage >= 0,15 |
| Decor | bar+Phil dans 1 plan large (S0 ou fond S5), >= 15 objets, 3+ sources chaudes, volumetrie legere, textures PBR |
| Raccord | lumiere de rue sur Mila a l'entree (S2), key/teinte coherents S3->S5, vignette 360x640 comprise |
| Mouvement | 24 img/s sur S1/S2/S5 ou minterpolate valide ; marche : glissement <= 1 mm/frame |
| Peau/cheveux/sourire | comparaison avant/apres S4 par DA ; sourire avec plissement joue + commissures (anim_smile intensite 0,5, bouche entrouverte permise) ; yeux symetriques |

## 4. Risques et replis
| Risque | Declencheur | Repli |
|---|---|---|
| Rue trop longue a rendre (volume pluie/brume) | image > 1,5 min a 720x1280 | pluie en cartes emissives instanciees, brume = plan degrade, pas de volume monde |
| Decor/rue ne sont pas « plus beaux » apres 90 min | DA NOGO deux fois | geler la version la meilleure, ne garder que les correctifs de defauts (objet brillant, fond mosaique, vitrine) |
| Veste/portemanteau ne passe toujours pas | 3 passes blocking NOGO | veste cachee (hors champ) : plan S3 = Mila ouvre/entre, dos, bras montent, coupe sur Mila en pull (sans veste) ; jamais de veste flottante |
| Saccade a 24 img/s trop chere | a H4h30 < 60 % images | revenir a 12 img/s doublees sauf S2 ; `minterpolate` sur S5 |
| Main/poignee : prise impossible | contact > 8 mm ou doigts traversent | main a plat sur battant (poussee) cadree depuis l'interieur, main visible a moitie |
| Rendu en panne (redemarrage) | heartbeat > 2 min muet | relance idempotente de `render_supervisor.py run` ; blocs courts = <= 10 min perdues |
| Budget rendu | a H5h30 plans manquants | ordre de sacrifice : S0 -> S5 24->12 img/s -> S1 24->12 -> S4 14->12 images ; jamais livrer 360x640 |
| Regression perso (peau) | S4 degrade | `import_spring.py` revient a la version it.8 (git) ; garder le gain gaze seul |
| Api/limit 429 | 1 erreur | 1 agent a la fois, couper correcteurs, DA reste prioritaire |
| Lock orphelin/double rendu | 2 PID blender | `pkill -f render_supervisor` du process a soi seulement, purge locks, relance ; seul le superviseur lance Blender de rendu |

## 5. Prompts types (a coller)
PREAMBLE : « Projet /home/user/DevWeb/3d, venv `.venv/bin/python`. Lis `CONTEXT.md` (PIVOT), `agents/iter_9/DIRECTION.md` §2 et ta fiche §3.2, `agents/iter_9/CRITIQUE_VISUELLE.md`, 30 dernieres lignes de `agents/iter_9/JOURNAL.md`. Tu ne modifies que tes fichiers. Rendus uniquement via `render_supervisor.py --test`, puis REGARDE les images avec Read et ecris dans le journal ce que tu vois. Fin : rapport <= 25 lignes `agents/iter_9/reports/<nom>.md`, commit de tes fichiers explicites, push. Ajoute les lignes d'attribution demandees par la session. »
