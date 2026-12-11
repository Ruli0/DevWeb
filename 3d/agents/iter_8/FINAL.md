# FINAL it.8-10 - plan définitif exécutable (corrige DIRECTION.md ; en cas de conflit FINAL.md gagne)

## 0. Décisions qui remplacent la direction
1. **Format natif 9:16** : 720x1280 (plans normaux), **1080x1920 pour le hero** (même nombre de pixels que 1280x720 / 1920x1080 => même coût). Plus de recadrage, plus d'export 16:9. En plus : 1 image fixe 1920x1080 du keyframe hero (démo « 1080p », ~3 min).
2. **Mila ne saisit jamais de poignée** : la porte se POUSSE paume à plat. **La veste n'est jamais vue quittant les épaules** : S3a (geste vers les épaules, fin de plan) -> COUPE -> S3b (pull rouge, veste-prop pendue). **L'écharpe reste portée.** Tasse = prise pleine main (jamais l'anse), déjà en main au début de S5.
3. **Film cible 8-10 s** (96-120 images uniques, « on twos » 12 img/s), durée finale décidée par la formule §5. Un film « v0 brouillon » complet existe à H5h30.
4. **Max 3 agents simultanés**, 1 cycle chacun, prompts ci-dessous. Rendus longs lancés par le **coordinateur** en `nohup` (aucun agent n'attend un rendu).
5. Cessions de fichiers (valent pour ce plan) : `cafe_lighting.py` -> agent A2 ; `anim_speak.py` et `anim_cup.py` -> agent B3 ; `anim_walk.py` -> B2. `build_night.py` -> C2. Aucun autre croisement.
6. `look` (os) appartient à `anim_gaze` seul ; ordre d'application dans `build_night` : walk -> speak -> smile -> hands/scene -> **gaze en dernier**.

## 1. Plans (tous verticaux ; images uniques ; priorité de rendu = ordre de la colonne P)
| P | Plan | Contenu | Img uniques | Rés / spp | Cheveux |
|---|---|---|---|---|---|
| 1 | S4 hero | visage 3/4, micro-sourire, 1 clignement, saccade, DOF f/2, bokeh | 18 | 1080x1920 / 24 | full |
| 2 | S2 porte | Mila de dos/3/4 devant la porte entrouverte, paume à plat pousse, entre (extérieur->encadrement) | 18 | 720x1280 / 16 | half |
| 3 | S1 rue | nuit, trottoir mouillé, Mila marche ~2 m et s'arrête devant la porte | 18 | 720x1280 / 14 | half |
| 4 | S3a | intérieur, Mila au portemanteau (dos 3/4), mains montent au col/épaules ; coupe | 12 | 720x1280 / 16 | half |
| 5 | S3b | Mila en pull, prop pendue, la main s'écarte du col, elle part vers le bar | 12 | 720x1280 / 16 | half |
| 6 | S5 bar | « Un café », regard vers Phil, tasse pleine main (optionnel, premier sacrifié) | 18 | 720x1280 / 16 | half |
Total 96 images (8 s). Rendus : S4 en 2 blocs de 9, autres en blocs de 6 images, un process Blender par bloc, `flock /tmp/render.lock`, `-t 3`, saute les PNG existants. Montage dans l'ordre narratif S1, S2, S3a, S3b, S4, S5 (coupes franches, crossfade 4 images seulement S1->S2 si fond identique).

## 2. Ordonnancement en lots (coordinateur : lancer le lot suivant quand les 3 agents du lot ont fini ; si un agent échoue, ne pas le relancer plus d'une fois)
**PREAMBLE** (à coller en tête de CHAQUE prompt) :
> Projet /home/user/DevWeb/3d, branche claude/busy-newton-adcoav, Python `cd /home/user/DevWeb/3d && .venv/bin/python`. Lis `CONTEXT.md` (section PIVOT), `agents/CONTRACT.md`, `agents/iter_8/DIRECTION.md` §0 et « Pièges connus », puis `agents/iter_8/FINAL.md` §0-1. Format vidéo = VERTICAL 9:16 (720x1280, hero 1080x1920). Tu ne modifies que TES fichiers listés ; besoin ailleurs = section « Demandes » du rapport. Tests bpy qui chargent spring.blend : `flock /tmp/test.lock nice -n 10 ...` avec threads=1 (RAM : 2 Blender de test max). Rendus de vérification : max 3 images 360x640, 6 spp, cheveux off, sous `flock /tmp/render.lock`, puis REGARDE-les avec Read. Jamais `rotation_mode`, jamais actions `zrig_*`, Mila (objet rig) jamais déplacée (os `master`). Pas de boucle de rendu, pas de lecture brute de spring.blend. Un seul cycle : si > 70 min ou bloqué, livre ce qui marche + rapport honnête. Fin : rapport <= 25 lignes `agents/iter_8/reports/<nom>.md` (fait mesuré / imparfait / demandes), puis commit de TES fichiers explicites seulement : `git add <fichiers> && git commit <fichiers> -m "..." && git pull --rebase origin claude/busy-newton-adcoav && git push origin claude/busy-newton-adcoav` (3 essais si lock/rebase ; jamais `git add -A`). Termine le message de commit par les lignes d'attribution demandées par la session.

### LOT 0 (H0 -> ~H1h15) : outillage, décor, porte/extérieur - 3 agents indépendants
**A1 « rendu »** - fichiers : `studio_spring/render_queue.py`, `studio_spring/assemble_video.py`, `out/spring/iter_8/timing.json`.
- `render_queue.py` : CLI `python render_queue.py --blend X.blend --shot S --frames a:b --res WxH --spp N --out dir [--block 6] [--threads 3]` ; un process Blender par bloc (nouveau process = pas de fuite), `fcntl.flock` bloquant sur /tmp/render.lock **par bloc**, saute les PNG existants, rend uniquement les frames PAIRES et marque les impaires dans `dir/manifest.json` (copie à l'encodage), watchdog 20 min par bloc, 2 relances, journalise VmHWM par bloc ; API Python `render_shot(...)`. Le rendu ne fait que `frame_set` (le .blend du plan est préparé et sauvé ailleurs).
- `assemble_video.py` : `assemble(shots:list[dict], out_mp4, audio=None)` ffmpeg (/usr/bin/ffmpeg) : H.264 yuv420p 24 fps, 1080x1920 ; plans 720x1280 upscalés en Lanczos x1,5 ; frames impaires dupliquées ; coupes franches, crossfade optionnel 4 images ; piste silencieuse si pas d'audio ; plan partiel => seulement les frames présentes consécutives, sinon plan supprimé (jamais d'image brouillon étirée) ; `credits.txt` ; test `--selftest` sur images synthétiques (ffprobe : durée, 24 fps, yuv420p).
- **Mesure** (sur le café it.7 existant, `cafe_lighting` actuel, Mila `anim_walk` statique, caméra verticale improvisée) : `timing.json` = temps/image (médiane de 3 images après chauffe) pour 360x640 6 spp cheveux off ; 720x1280 16 spp denoise OIDN cheveux half ; 720x1280 cheveux full ; 1080x1920 24 spp cheveux full ; avec/sans volume_scatter simple (cube autour d'une lampe) ; VmHWM de chaque. Budget : 8 images de rendu au total (c'est la seule exception aux 3 images ; lock obligatoire). Test `ffmpeg minterpolate` sur 2 images consécutives 360x640 (une marche it.7 si disponible) : verdict « acceptable/inacceptable » dans le rapport.
- Critères : `timing.json` valide (clés res/spp/hair/volume/sec/vmhwm_gb) ; selftest assemble OK ; rapport contient le coût C (min/img 720x1280 standard) et Ch (hero).

**A2 « décor + lumière + caméras »** - fichiers : `studio_spring/cafe_decor.py` (neuf), `studio_spring/cafe_lighting.py` (cession ; ne touche pas `cafe_layout.py`).
- API : `add_decor(cafe, scene) -> ns` : plantes Poly Haven au fond, étagères/bouteilles, guirlande/lampes chaudes (<= 8 sources émissives par plan), cadres, textures ; UNIQUEMENT assets déjà dans `assets/polyhaven` (via `cafe_assets`, aucun téléchargement) ; `light_rig(scene, shot)` ; `set_shot_lighting(shot)` ; `make_camera(scene, name, loc, target, lens, res=(720,1280), dof=None)` ; caméras verticales `cam_door_in` (intérieur vers vitrine/porte), `cam_rack` (portemanteau, dos 3/4), `cam_hero` (visage 3/4, 85 mm, f/2, DOF focus sur l'œil), `cam_bar` (bar, Phil + Mila de profil), `cam_street` (extérieur, fournie par l'agent A3 : fournir seulement les constantes).
- Éclairage sombre, chaud, cosy ; volumétrie LIMITÉE à un cube/cône près de la vitrine (pas de volume monde) ; sample_clamp_indirect 4, caustiques off ; preset `hero` (DOF, bokeh lampes, reflets comptoir). Reflets sur chaussée gérés par A3.
- Critères : 3 rendus 360x640 (cam_hero avec cheveux off, cam_rack, cam_bar) sans zone cramée/noire, personnage dans le tiers central, 0 objet traversant un autre ; `python -c "import cafe_decor"` OK sans fenêtre. Pièges : n'ajouter AUCUN objet dans le chemin de Mila (x -2..1,5 ; y 0..3) ni sur l'encadrement de porte ; HDRI `rocky_ridge` et textures `fabrics/grunge` interdits ; GEL du décor à la fin du lot 1 (plus de changement de lumière ensuite).

**A3 « porte + extérieur »** - fichier : `studio_spring/door_street.py` (neuf).
- Avant tout : imprimer `cafe_layout` (DOOR_X0/X1/DOOR_H, mur Y1, côté extérieur, orientation) et conclure par écrit où est la rue.
- API : `build_exterior(scene)->ns` : trottoir, chaussée mouillée (rugosité >= 0,15, reflets), UNE façade d'en face plate, lampadaire (1 lumière chaude), 3-4 sphères émissives bokeh, ciel via HDRI `pond_bridge_night` ; `build_door(scene)->ns` : battant (boîte biseautée + vitre + poignée barre) pivot sur gond, s'ouvre vers l'INTÉRIEUR ; `animate_door(ns, f0, f1, open_deg=70)` clés sur frames PAIRES, interpolation constante, sans rebond ; `door_targets(ns)->{'push_world':Vector, 'push_normal':Vector, 'handle_world':Vector, 'clear_corridor':(x0,x1)}` (point de poussée sur le battant à ~0,95 m de haut, normale, couloir libre >= 0,8 m) ; `cam_street` (vertical).
- Critères : battant 0 -> 70 deg en 24 images, aucun sommet de porte dans le couloir de passage à 70 deg, 1 rendu 360x640 « vue rue » + 1 « vue encadrement » sans artefact, coût mémoire du ns mesuré (nombre d'objets/triangles <= 200 k).

### LOT 1 (~H1h15 -> ~H2h45) : briques d'animation indépendantes
**B1 « veste-prop »** - fichier : `studio_spring/jacket_prop.py` (neuf).
- API : `make_prop(ns_mila, frame)->obj` (mesh évalué de `GEO-spring_jacket` + `GEO_spring_jacket_stitches` fusionnés, `evaluated_get`, matériau `MAT_spring.jacket` copié, **sans particules**, pivot au col) ; `build_coat_rack(scene, loc)->ns` (patère murale simple à crochets OU portemanteau sur pied, `hook_world`) ; `hang(prop, rack)` ; `set_jacket_state(ns_mila, prop, state)` : `'worn'` (veste+stitches+leurs particules `hide_render=False`, prop cachée) | `'off'` (veste+stitches+particules veste `hide_render=True`, prop visible, **écharpe INCHANGÉE**) ; `jacket_off_frame_required` : fonction qui renvoie True si le basculement tombe sur une coupe.
- Choisir le frame source où le tronc/bras sont le plus pendants ; squash Z 5-8 % ; accrochée par le col, manches pendantes sans traverser le mur/crochet (> 5 mm).
- Critères : 1 rendu 360x640 « Mila pull rouge sans veste, écharpe portée » : pull complet (pas de trou épaules/dos/manches), écharpe sans interpénétration visible ; 1 rendu prop sur le portemanteau ; état `off` = 0 mesh veste visible ; RAM VmHWM <= 7,5 Go. Si le pull a un trou => écrire « repli : veste portée, pas de geste » dans le rapport et fournir quand même `build_coat_rack`.

**B2 « marche + regard »** - fichiers : `studio_spring/anim_walk.py` (existant), `studio_spring/anim_gaze.py` (neuf).
- `build_walk(...)` v2 : même API ; `step_len` 0,26-0,30 (crouch 4-6 cm), cadence 100-125 pas/min, vitesse <= 0,65 m/s, démarrage ET arrêt doux (accel/décel sur 2 pas), **pas de démarrage nécessaire si le plan commence en marche** (paramètre `already_walking=True`), roulis `sole_ctrl` <= 8 deg seulement si glissement <= 1 mm/frame sinon pied plat, `end` quelconque (distance <= 2,2 m par plan). Garde : animer `sole_ctrl_L/R`, pas seulement `foot_ik_ctrl`.
- `anim_gaze.build_gaze(ns, f0, f1, targets=[(frame, world_pt)...], blink=True, saccades=True, head_follow=0.5, seed=0)` : unique propriétaire de `look` ; clés CONSTANTES sur frames paires ; saccades 0,6-2 s, amplitude yeux <= 12 deg ; clignements via pose « Blink » de `face_speak.apply_pose` (5-7 frames, 3 uniques), >= 1 par plan hero ; tête suit la cible à 50 % (yaw <= 45 deg, 0 pic d'accélération > 3 sigma) ; **recalibrer `GAZE_BIAS`** (angle oeil->cible mesuré < 3 deg, sinon repli : look fixe + saccades <= 3 deg).
- Critères mesurés (`check_walk.py` étendu dans ton rapport, sans nouveau fichier : mesures en ligne de commande) : glissement semelle en appui <= 1 mm/frame, aucun pied sous z=-5 mm, cadence/vitesse ci-dessus, 0 clé impaire ; 1 planche 360x640 de 4 frames + 1 image visage regard->caméra, regardées.
- Piège : `build_walk` ~90 s ; ne jamais le rejouer au rendu ; prévoir `bake_to_file(path)` qui sauve le .blend animé du plan (sans particules cachées) pour render_queue.

**B3 « visage + mains »** - fichiers : `studio_spring/anim_smile.py` (neuf), `studio_spring/anim_hands.py` (neuf), `studio_spring/anim_speak.py` et `studio_spring/anim_cup.py` (cessions).
- `anim_smile.build_smile(ns, f0, f1, peak, intensity=0.35)` : mélange des poses `Spring.facials_spread` (lister avec `face_speak.list_poses`) + `mouth_corner_*` + joues + `lid_low` léger ; micro-sourire fermé (pas de dents) ; coins relevés >= 6 mm à intensité 0,35 (>= 8 mm à 0,6 pour mesure) ; retour neutre fluide 10-14 frames, clés sur frames paires ; 1 rendu 360x640 visage regardé.
- `anim_speak.build_speech(..., animate_look=False)` : ajouter le paramètre, par défaut False (ne plus écrire `look`).
- `anim_hands.grip_pose(ns, side, kind in {'push_flat','cup_full','cloth','open'}, amount)` : poses de doigts par `hand_close_*` ou os de doigts mesurés, **5 doigts comptés**, flip `hand_def_*` vérifié par mesure d'angle (0 frame > 45 deg d'inclinaison) ; `place_palm(ns, side, point_world, normal_world, f0, f1)` : amène la paume au point/normale, distance paume-plan 0-8 mm (mesure analytique) ; `contact_check(ns, obj, side)->dict(distance_mm, penetration_mm_est)` (BVH sur obj statique seulement, sinon distance plan).
- `anim_cup` : prise pleine main `cup_full` (doigts couverts, anse pas saisie), tasse DÉJÀ en main à f0, pénétration <= 3 mm, 1 rendu 360x640 profil regardé.
- Pièges : `hand_def_R` se retourne > 45 deg ; fermeture = échelle Y de `hand_close_*` (1,0 -> 0,5) ; Phil via `phil_pose` non modifié.

### LOT 2 (~H2h45 -> ~H4h) : chorégraphie, intégration, QA numérique
**C1 « chorégraphie »** - fichier : `studio_spring/anim_scene.py` (neuf).
- `build_push_door(ns, door_ns, f0, f1)` : marche -> paume `push_flat` au `push_world` (distance 0-8 mm), poussée avec la porte (battant 0->70 deg synchro), passage dans `clear_corridor` (marge >= 12 cm), arrêt d'entrée ; `build_rack_approach(ns, rack_ns, f0, f1)` (S3a) : marche vers le crochet, dos 3/4, **les deux mains montent vers le col/épaules** (mains ne traversent pas le corps ; coude pôle `IK-POLE-Arm.*`), fin sur geste ouvert ; `build_after_rack(ns, rack_ns, f0, f1)` (S3b) : main droite proche du col de la prop (distance >= 3 cm sans contact), puis elle s'écarte et marche vers le bar ; `hold_cup(ns, cup, f0, f1)` (S5) via `anim_hands`.
- Positions MONDE ; `master` yaw +90 = regarde +X ; Mila ne s'approche jamais à < 25 cm des meubles (collision corps).
- Critères : 1 planche 360x640 de 4 frames par plan (regardée) ; distance mains-corps >= 5 cm ; 0 flip de main ; 0 clé impaire ; paume-battant 0-8 mm sur les clés de contact.
- Si une fonction échoue : écrire dans le rapport quel repli de §4 s'applique ; ne PAS livrer un geste douteux.

**C2 « intégration »** - fichier : `studio_spring/build_night.py` (neuf).
- `SHOTS` dict (nom, caméra, frames, res, spp, cheveux, `crop_x` inutile) pour les 6 plans §1 ; `build_shot(name, save_to)->path` : charge Mila/Phil/café/décor/extérieur/porte/prop, applique dans l'ordre walk -> speak -> smile -> scene -> gaze, `set_jacket_state` correct par plan (`worn` S1, S2, S3a ; `off` S3b, S4, S5), pose la caméra, `set_particle_lod`, sauve `out/spring/iter_8/shots/<name>.blend` ; `python build_night.py --sheet` : rend (via render_queue, sous lock) 1 planche 360x640 de 4 frames par plan (6 spp, cheveux off) - lancé par le coordinateur, pas par l'agent.
- Imports tolérants : si un module du lot 1/2 manque, stub documenté (le plan correspondant est marqué `blocked`).
- Critères : `build_shot` réussit pour >= 5/6 plans ; chaque .blend sauvé ouvre et rend la frame 0 ; Mila `rig.location==0` ; pas de rendu > 3 images par l'agent.

**C3 « QA numérique »** - fichier : `studio_spring/check_it8.py` (neuf) ; rapport `agents/iter_8/reports/qa.md`.
- `check(shot_blend)->dict` + CLI code retour 0/1, mesures uniquement, 0 rendu : glissement des pieds (appui <= 1 mm/frame), pied z < -5 mm, vitesse/cadence, mains : distance paume-battant, 0 flip `hand_def_*`, mains/corps >= 5 cm, pénétration prop/mur/crochet (BVH, > 5 mm), exclusion veste/prop (jamais les deux visibles ; basculement seulement entre deux plans), yeux : angle oeil->cible < 3 deg, accélération tête (|d2| sans pic > 3 sigma), clignements 5-7 frames, clés impaires = 0, personnage dans le cadre caméra (bbox tiers central), RAM.
- Écrit le même format JSON `out/spring/iter_8/qa_<shot>.json` pour chaque plan ; défaut « bloquant » = n'importe lequel des critères ci-dessus violé sur 1 image.
- Se développe sur le .blend du café it.7 + stubs jusqu'à ce que C2 ait des plans ; le coordinateur le relance après C2.

### LOT 3 (~H4h -> ~H5h30) : brouillon complet, QA, premières images finales (coordinateur + <= 3 agents correcteurs)
1. Coordinateur : lance `build_night.py --sheet` (planches) et `check_it8.py` sur chaque plan. Lit `qa_*.json` + planches (Read).
2. Brouillon v0 : `render_queue` 360x640 6 spp cheveux off pour TOUS les plans (96 images x ~8 s = ~13 min) -> `assemble_video.py` -> `out/final/mila_cafe_draft.mp4` (copie de sécurité dès H5h).
3. Pour chaque défaut bloquant : appliquer le repli §4 de ce plan (pas de relance du même agent plus d'une fois). Agents correcteurs (<= 3 en parallèle, prompt = défaut + fichier propriétaire + critère de QA correspondant ; PREAMBLE inchangé).
4. **Dès que S4 passe QA (sourire, regard, clignement, DOF) : 1 image test 1080x1920 24 spp (3-4 min) regardée, puis lancer le rendu final de S4** (nohup, coordinateur). Décor/lumière gelés.
5. Enchaîner S2, S1, S3a, S3b, S5 dès que chaque plan passe QA (un plan validé entre dans la file ; la file ne s'arrête pas).

### LOT 4 (~H5h30 -> H7h) : rendu continu + corrections ciblées
- File de rendu = 1 process à la fois, `-t 3` ; agents de test : 1 thread, `nice`. Jamais plus de 2 correcteurs simultanés pendant le rendu.
- Correcteurs : uniquement pour défauts bloquants vus sur images rendues ; ils ne changent ni lumière ni décor ; re-rendu de leurs images par la file.
- Checkpoints §5.

### LOT 5 (H7h -> H8h) : finition (aucun changement de scène)
- H7h : file arrêtée sauf ré-rendus ciblés ; `assemble_video.py` -> `out/final/mila_cafe_tiktok.mp4` (1080x1920) ; image fixe 1920x1080 du hero (1 rendu, `out/final/hero_1080p_still.png`) ; ffprobe : H.264 yuv420p 24 fps, durée 7-10 s, 0 image noire, hashes consécutifs = paires identiques ; `credits.txt` (Spring CC-BY, Phil CC-BY modifié, Poly Haven CC0) ; `MORNING.md` (ce qui marche, limites : veste = ellipse de montage, porte poussée, écharpe gardée, tasse pleine main, 9:16 natif et hero 1080x1920 + still 1920x1080, temps réels) par le coordinateur (ou 1 agent court). Commit/push du code et rapports ; `out/` est gitignoré : indiquer les chemins des MP4.

## 3. Ordre des rendus finaux
S4 (2 blocs de 9) -> S2 -> S1 -> S3a -> S3b -> S5 (un plan n'entre dans la file qu'après QA = 0 défaut bloquant). Reprise automatique sur PNG existants. Après le dernier plan : ré-rendus des images défectueuses signalées par QA/Read sur une planche 3 colonnes par plan.

## 4. Replis (déclencheurs numériques)
| Risque | Déclencheur | Repli |
|---|---|---|
| Pull avec trou sans veste (B1) | image « pull sans veste » montre un trou, ou écharpe traverse | veste PORTÉE partout, S3 = Mila s'arrête au portemanteau (geste main vers le col), pas de prop ; ou S3b supprimé |
| Prop veste laide/instable | squash/portemanteau : pénétration > 5 mm ou manches traversent | prop vue de loin (plan moyen cam_door_in), ou S3b cadré sans la prop (hors champ) |
| Paume-porte > 8 mm / traverse | QA contact_check | porte déjà ouverte à 70 deg, Mila passe sans toucher (mains le long du corps) |
| Marche : glissement > 1 mm/frame ou cadence hors 100-125 | QA | plan de profil large, S1 limité au haut du corps depuis la taille (pas de plan sur les pieds), ou `already_walking` sur 1,5 m |
| Regard louche (angle > 3 deg) | QA | look fixe vers la caméra, saccades <= 3 deg, gaze seulement sur le hero |
| Sourire peu crédible | image hero regardée | intensité 0,25, bouche fermée ; sinon neutre + clignement |
| Tasse : pénétration > 3 mm | QA | tasse hors champ (gros plan visage + son « café » plus tard), S5 supprimé |
| Temps | voir §5 | voir §5 |
| RAM > 7 Go | VmHWM log | cheveux `off` sauf visage ; blocs de 4 images |
| Limite API (429/dépense) | 1 erreur | pause, 1 agent à la fois, couper S5 puis ne plus lancer de correcteurs |

## 5. Mesures et bascules de budget
- **H1h15** : lire `timing.json`. C = min/img 720x1280 16 spp ; Ch = min/img hero. Budget de rendu B = 170 min (H4h -> H7h20 avec contention). Images disponibles hors hero = (B - 18*Ch) / C.
  - C <= 1,2 : film complet 96 images (8 s), éventuellement +12 images pour S1/S2.
  - 1,2 < C <= 1,8 : retirer S5 (-18), S3a/S3b 10 images chacune ; spp 14.
  - C > 1,8 : spp 12 partout hors hero, S1+S2 en un plan (24 images), S5 supprimé, hero 14 images.
  - Volume : s'il ajoute > 40 % au coût mesuré -> remplacer par cartes émissives (A2 le sait avant le gel).
- **H3h** : si C1 n'a pas livré porte+rack testés -> repli du tableau §4 pour S2/S3 et réduire le film de ces plans.
- **H4h30** : aucun plan validé QA => film de repli = brouillon 360x640 amélioré à 12 spp ? NON : on ne livre pas 360x640 comme final ; on rend en 720x1280 les plans validés et on supprime les autres.
- **H5h30** : brouillon v0 copié dans `out/final/` ; pointage = images finales déjà rendues / 96 ; si < 40 % : S5 supprimé, spp -2, S1 en `on threes` (8 img/s) si marche douce.
- **H6h40** : si reste > 50 min de file : supprimer le dernier plan non rendu (ordre S5, S3b, S1) ; garder la dernière heure pour ré-rendus + encodage.
- **H7h** : gel, aucune modification de scène.
- Rendu d'une image > 8 min (hero) ou > 3 min (plan normal) : annuler, baisser spp de 25 % pour ce plan, relancer.
