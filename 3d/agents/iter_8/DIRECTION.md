# DIRECTION it.8-10 (nuit, ~8 h, sans validation utilisateur)

Base : it.7 (marche `anim_walk`, parole `anim_speak`, tasse `anim_cup`, café `cafe_*`, Phil). Contrat `agents/CONTRACT.md` toujours valable
(un agent = un fichier, `flock /tmp/render.lock`, 3 images max par agent et par cycle, positions MONDE, jamais `rotation_mode`, jamais actions `zrig_*`).
Règle de la nuit : **cohérence > ambition**. Tout ce qui n'est pas vérifié à l'image est coupé, caché ou cadré (jamais livré douteux).

## 0. Faits vérifiés dans spring.blend (inspection bpy, sans rendu)
- La veste est un **mesh séparé** : `GEO-spring_jacket` (4135 v, mat `MAT_spring.jacket` + 2 mats de fuzz, 2 systèmes de particules `jacket_particle_fluff/ends`)
  + `GEO_spring_jacket_stitches` (11 656 v, couture). Sous elle : `GEO-spring_pullover` (2039 v, modif MASK, 2 systèmes de particules) = le pull rouge ;
  + `GEO_spring_scarf` (1951 v, armature + particules de coutures) = l'écharpe olive. Collection `spring.geo.clothes`, pantalon/bottes séparés aussi.
- Déformation : **pas de skinning direct** : MeshDeform sur cages `BlenRig_mdef_cage_jacket/sweater/scarf` (cages elles-mêmes skinnées + lattices manches
  `LATTICE_SLEEVE_L/R`), + SMOOTH/CORRECTIVE_SMOOTH. Les vertex groups du mesh ne sont donc PAS des poids d'os utilisables ; **ne pas re-skinner** la veste.
- Le pull est complet sous la veste (manches, torse) : veste retirée = pull rouge visible, pas de trou (à confirmer à l'image par l'agent veste, 1 rendu 640x360).
- `hide_render` sur la veste/stitches/écharpe + leurs particules = masquage propre (les particules suivent l'objet).
- Conclusion : **détacher/skinner la veste à un os de main = NON** (cages + lattices + particules : trop risqué). **Repli retenu comme plan A** : « veste-prop ».

## 1. Planning (3 itérations, rendus finaux en continu dès it. 9)
Convention : H = heure depuis le début. Chaque itération = build → QA (agent 8) → rendu planches → critique courte → corrections. Commit+push à chaque fin.

### It. 8 (H0 -> H2h40) : « socle cohérent » - décor, entrée, veste-prop, caméras, mesures
Livré : (a) `build_night.py` (assemblage) qui rend 6 planches 640x360 ; (b) extérieur nuit (trottoir/rue, lampadaire, mur, vitrine) vu par la vitre ET en plan d'entrée ;
(c) porte animée (battant + poignée + gonds), main de Mila sur la poignée sans interpénétration ; (d) portemanteau + « veste-prop » posée dessus (statique) ;
(e) cadences mesurées : temps/image réels à 640x360, 1280x720, 1920x1080 sur le plan `wide` (écrit dans `out/spring/iter_8/timing.json`).
Critères mesurables : porte ouvre 0->~75° en 24 images (12 uniques), poignée : distance paume-poignée <= 2 cm sur les clés de contact, pénétration doigts/poignée <= 3 mm ;
portemanteau : veste-prop sans sommet à l'intérieur du mur/portemanteau (> 5 mm), RAM VmHWM <= 7,5 Go sur `wide` ; `timing.json` présent ; 6 planches sans artefact (Read) ;
Mila jamais déplacée (rig.location=0), `check_*` tous 0.
Repli fin d'it.8 : si la porte/poignée n'est pas propre -> porte ouverte hors champ : Mila entre déjà par l'encadrement (cut), main non visible.

### It. 9 (H2h40 -> H5h20) : « vie » - marche, yeux, tête, expressions, mains, veste ôtée ; rendu continu démarre
Livré : marche v2 (plus lente, talon-pointe léger), regard/saccades/clignements/tête continus sur TOUT le film, sourire, veste ôtée (cut masqué) et posée,
tasse prise par l'anse (ou main pleine couverte), animatique complet 640x360 (<= 6 spp, cheveux off) de tout le film + QA contact-sheet.
Dès que le plan est validé (QA OK) il entre dans la file de rendu final (voir §3).
Critères : glissement semelle en appui <= 1 mm/frame (monde), aucun pied sous z=-5 mm ; cadence 100-120 pas/min (vitesse <= 0,7 m/s) ;
clignements : 12-20/min, durée 5-7 frames (3 uniques) ; saccades : 0,6-2 s entre deux, amplitude <= 15 deg yeux ; yaw tête <= 45 deg, accélération tête sans à-coup (|d²| <= seuil, 0 pic > 3 sigma) ;
sourire : coins de bouche relevés >= 8 mm mesurés sur `mouth_corner_*`, retour neutre fluide en 10-14 frames ; veste : 0 frame où veste mesh ET veste-prop visibles ensemble, 0 « pop » visible
(change de visibilité uniquement sur coupe de plan ou masquée par le corps/cadre) ; 0 frame mains en poing/retournées (`hand_def_*` flip) vérifié par mesure d'angle ; tasse : pénétration <= 3 mm.

### It. 10 (H5h20 -> H8h) : « finition » - rendu final, assemblage, MORNING.md
Livré : `out/final/mila_cafe_tiktok.mp4` (1080x1920 ? voir §6, sinon 16:9) + `mila_cafe_16x9.mp4` (backup), `credits.txt` complet, `MORNING.md`.
Dernière heure (H7h) : plus aucun changement de scène ; seulement ré-rendus ciblés d'images défectueuses + encodage + QA finale.
Critères : MP4 H.264 yuv420p 24 fps, durée 14-18 s, 0 image noire/NaN, hash des images consécutives uniques = 12/s (on twos), audio muxé si fourni (sinon piste silencieuse),
au moins 1 plan en 1920x1080 haute qualité, tous les autres >= 1280x720 ; QA cohérence (agent 8) = 0 défaut bloquant ; VmHWM <= 7 Go sur chaque rendu.

## 2. Agents (un fichier propriétaire chacun ; nouveaux fichiers dans `3d/studio_spring/`)
Tous lisent CONTEXT.md + CONTRACT.md + ce fichier ; rapport `agents/iter_N/reports/<agent>.md` (fait / imparfait / demandes). Lundi matin: l'architecte fusionne.

| # | Agent | Fichier(s) propriétaire(s) | API | Dépend de |
|---|---|---|---|---|
| 1 | Décor & éclairage | `cafe_decor.py` (neuf) ; **modifie** `cafe_lighting.py` (cédé par l'architecte) ; ne touche pas `cafe_layout.py` | `add_decor(cafe, scene)->ns` (plantes Poly Haven fond, étagères, bouteilles, guirlande/lampes chaudes, cadres) ; `light_rig(scene, shot)` (key chaude, spots, rim, volumétrie légère `volume_scatter`) ; `set_shot_lighting(shot)` | layout (constantes COUNTER_TOP, X/Y) |
| 2 | Porte + extérieur | `door_street.py` (neuf) | `build_exterior(scene)->ns` (trottoir, rue mouillée réfléchissante, lampadaire, fond urbain plat flou, bokeh) ; `build_door(scene)->ns` (battant+poignée, pivot sur gond) ; `animate_door(ns, f0, f1, open_deg=75)` ; `hand_targets(ns)->{'handle_world':Vector,'push_pos':Vector}` | layout (DOOR_X0/X1/DOOR_H, mur `Y1`) ; agent 5 (cibles main) |
| 3 | Veste-prop & portemanteau | `jacket_prop.py` (neuf) | `make_prop(ns_mila, frame)->obj` (mesh évalué de `GEO-spring_jacket`+stitches au frame donné, `evaluated_get`, joint, matériau copié, SANS particules sauf fluff réduit) ; `build_coat_rack(scene, loc)->ns` ; `hang(prop, rack)` ; `set_jacket_state(ns_mila, prop, state)` : `'worn'`\|`'off'` (cache `GEO-spring_jacket`, `jacket_stitches`, écharpe ; montre la prop) | agent 5 (chorégraphie), layout |
| 4 | Marche + yeux + tête | `anim_walk.py` (existant, propriétaire) ; `anim_gaze.py` (neuf) | `build_walk(...)` + `step_rate` ; `anim_gaze.build_gaze(ns, f0, f1, targets=[(f,world_pt)...], blink=True, saccades=True, head_follow=0.5, seed)` : saccades (clés CONSTANTES sur frames paires), clignements (pose « Blink » de `face_speak.apply_pose`), tête qui suit/hoche, `look` en monde | `face_speak.py` (lecture seule) ; anim_speak (agent 6 fusionne via layers : les clés de `look` y sont déjà : gaze remplace ces clés sur les plages hors parole) |
| 5 | Chorégraphie Mila (porte, veste, assise/pose) | `anim_scene.py` (neuf) | `build_enter(ns, door_ns, f0, f1)` (marche -> main sur poignée -> poussée -> passage) ; `build_take_off_jacket(ns, prop_ns, rack_ns, f0, f1)` (bras en arrière, épaules, geste de pose, main sur la veste) ; place les mains en positions MONDE | agents 2, 3, 4 ; utilise `anim_cup.place_hand/calibrate_hand` (lecture seule) |
| 6 | Expressions & sourire | `anim_speak.py` (existant) + `anim_smile.py` (neuf) | `build_smile(ns, f0, f1, peak, intensity=0.6)` : mélange poses `facials_spread` (« Smile », « Smile Closed » etc., lister avec `face_speak.list_poses`) + `mouth_corner_*`, joues, plissement léger des yeux (`lid_low`), sourcils en demi-surprise ; `build_speech` conservé | `face_speak` |
| 7 | Mains / prise d'objets | `anim_hands.py` (neuf) | `grip_pose(ns, side, kind: 'handle'|'cup_handle'|'cup_full'|'cloth'|'open', amount)` : jeu fixe de poses de doigts (échelle `hand_close_*` ou os de doigts mesurés, **5 doigts vérifiés**), `contact_check(ns, obj, side)->dict{penetration_mm, fingertips_near}` ; recalcule la prise d'anse de `anim_cup` sans éditer ce fichier (demande) | `anim_cup.py` (existant, propriétaire) |
| 8 | QA cohérence (critique) | `check_it8.py` (neuf) ; `agents/iter_N/reports/qa.md` | `check(all) -> dict` : par frame (échantillon 1/2) : glissement pieds, pénétrations (BVH) main/poignée/veste/tasse/comptoir, visibilité veste/prop (exclusion mutuelle), coupe mains (flip), regard (angle yeux/cible), tête (accélérations), plan caméra contient personnage ; **contact-sheets** (6×4 frames/plan, 640x360) ; code retour 0/1 | tous (lecture seule) |
| 9 | Rendu & vidéo | `render_queue.py` + `assemble_video.py` (neufs) | `render_shot(shot, frames, res, spp, out_dir)` sous `flock`, reprise (saute les PNG existants), un Blender par plan (RAM), `on twos` (rend frames paires, copie à l'encodage) ; `assemble(shots, audio=None, out)` via ffmpeg (concat, crossfade 4 images max, titre/générique, mux audio) ; `timing.json`, `report.json` | tous |
| A | Architecte (moi) | `build_night.py` (neuf, remplace build_cafe pour la nuit), `DIRECTION.md`, FINAL | planche des plans, `SHOTS` dict | - |

### Pièges connus (à lire par TOUS) - issus des rapports it.6/7
- **Marche** : animer `sole_ctrl_L/R` (racine du roulis), PAS `foot_ik_ctrl_*` seul (la semelle glisse 50 mm/frame, s'enfonce de 3 cm). Jambe IK max 0,557 m : crouch 4 cm + pas <= 0,26 m. Pied plat en appui (pas de talon-pointe) : le roulis éventuel se fait en animant `sole_ctrl` (rotation X), ne pas dépasser 12 deg. `build_walk` ~90 s (depsgraph par os), le rendu doit faire `frame_set` seul, jamais rejouer `build_walk` à chaque image.
- **Mains** : `hand_def_R` (Damped Track) se **retourne** si les doigts s'inclinent > 45 deg du vertical -> poing parasite ; remesurer le repère de main à la pose de saisie, slerp depuis le repos. Fermeture des doigts = échelle Y de `hand_close_R/L` (1.0 relâché, 0.5 serré), pas de rotation d'os de doigts devinée. La prise tasse actuelle est « poing par-dessus », anse non saisie.
- **Rig** : ne JAMAIS écrire `rotation_mode` ; actions `zrig_*` intouchables ; rig objet jamais déplacé : Mila bouge via os `master` (position MONDE ; attention au yaw : `master` yaw +90 = regarde +X). IK/FK : 0.0 = IK, 1.0 = FK. Les bras sont en IK : cibles = `hand_ik_ctrl_*`, pôles `IK-POLE-Arm.*`.
- **Regard** : `look` (os) déplacé en monde ; `GAZE_BIAS` dans le look biaise le regard de côté (observé sur speak_sheet) : l'agent 4 le **recalibre** (mesure angle œil -> cible < 3 deg) ; yeux seuls au-delà de 45 deg de tête.
- **Visage** : les 27 poses `Spring.facials_spread` sont des expressions, pas des visèmes ; pas de dents inférieures sur « ou » ; clignement = pose « Blink » (3 images uniques max, ne pas rester > 0,25 s).
- **Veste** : les cages MeshDeform/lattices rendent le mesh non re-skinnable ; la veste-prop est un **mesh évalué figé** (pas de déformation, pas de sim) : poser sur portemanteau avec une forme figée « pendante » (frame choisi bras le long du corps, + un squash Z de 5-8 %). Matériau cuir/tissu `MAT_spring.jacket` copié.
- **Particules** : cheveux/fuzz = ~62 % du coût ; LOD par plan (`set_particle_lod`) ; sur les plans larges `half`, gros plans `full` ; la prop n'embarque que `jacket_particle_ends` si besoin (sinon matériau bump).
- **Assets interdits** : HDRI `rocky_ridge`, `maps/fabrics/*`, `maps/grunge/*`. Poly Haven seulement (CC0, dans `assets/polyhaven`, manifeste `cafe_assets`). Ajouts réseau : seulement via `cafe_assets.ensure_assets` (plantes, rue).
- **Environnement** : 4 coeurs, 15 Go, pas de GPU, `flock /tmp/render.lock`. Max 2 agents en tests sans rendu en parallèle. Les agents ne lancent PAS de rendu de plus de 3 images.

## 3. Ordre de rendu et budget temps
Hypothèses à **mesurer en It.8 (`timing.json`)** : 1280x720 16 spp denoise cheveux half ~ 1,0-1,5 min/image ; 1920x1080 24 spp cheveux full ~ 2-4 min ; brouillon 640x360 6 spp cheveux off ~ 8 s.
Film cible **~15 s = 180 images uniques** (12/s, chacune montrée 2 fois).

| Plan | Contenu | Durée | Images uniques | Rés. / spp | Min/image | Total |
|---|---|---|---|---|---|---|
| S1 | Rue de nuit : Mila marche, s'arrête devant la porte | 3 s | 36 | 1280x720 / 16 | 1,2 | 43 min |
| S2 | Porte : main sur la poignée, poussée, entrée (gros plan main/porte) | 2 s | 24 | 1280x720 / 16 | 1,3 | 31 min |
| S3 | Intérieur : marche vers la patère, enlève la veste, la pose | 4 s | 48 | 1280x720 / 16 | 1,3 | 62 min |
| S4 | Plan visage 3/4, sourire (hero, 1920x1080, cheveux full) | 3 s | 36 | 1920x1080 / 24 | 3,0 | 108 min |
| S5 | Bar : « Un café... », regard sur Phil, tasse prise par l'anse | 3 s | 36 | 1280x720 / 20 | 1,5 | 54 min |
Total ≈ 300 min = 5 h de rendu : **pas tenable en série dans It.10 seule**. Donc :
1. **File de rendu continue** (`render_queue.py`, un seul Blender à la fois, reprise sur PNG existants) : commence dès qu'un plan est validé par QA (≈ H3h30 pour S4 statique, S1/S2 ≈ H4h) ; It.8/It.9 n'utilisent la file que pour les planches 640x360 et les rendus brouillon (priorité haute, <= 15 min par rafale) ; les rendus finaux sont préemptibles (le script rend une image à la fois, `flock` par image, donc les tests des agents s'intercalent, jamais plus de 1 min d'attente).
2. Ordre : **S4 (hero) d'abord** (tout dépend peu de l'animation, il est le plus long ; validé après la 1re image), puis S5, S3, S2, S1 (le plus tard, dépend de la marche v2).
3. **Plan de réduction automatique** si le chrono dépasse (point de contrôle H5h20 et H6h40) : (a) S1-S3-S5 à 960x540 puis upscale ? NON (exigence >= 720p) -> plutôt (b) 12 -> 8 images uniques/s sur S1 (marche lointaine, « on threes »), (c) spp 16->12, (d) retirer S2 ou le fusionner avec S1 (porte seule en plan large), (e) couper la durée à 12 s. Ordre de sacrifice : durée S1, spp, S2 fusionné, jamais S4.
4. Budget : rendu final de H3h30 à H7h15 (3 h 45 = 225 min) ; les ~75 min restants = brouillons/tests des agents. Donc **cible réaliste = 12-13 s (~150 images)**, 15 s seulement si timing.json montre <= 1,0 min/img à 720p. Dernière heure : seulement ré-rendus ciblés + encodage (ffmpeg < 2 min).
5. Un plan = un répertoire `out/final/frames/<shot>/%04d.png` ; `assemble_video.py` accepte un plan partiel (fallback = image 640x360 brouillon étirée interdit -> dans ce cas le plan est supprimé du montage).

## 4. Risques et replis
| Risque | Plan A | Repli (dans l'ordre) |
|---|---|---|
| Veste cousue au corps : déshabillage animé impossible proprement | **veste-prop** : un mesh évalué figé posé sur le portemanteau, + `GEO-spring_jacket`/stitches/écharpe cachés sur l'image 0 d'un plan qui suit | (1) **Enlever seulement l'écharpe** (objet séparé `GEO_spring_scarf`) en la tenant : prop écharpe figée posée sur le portemanteau, geste net, veste gardée ; (2) la coupe : Mila arrive au portemanteau, coupe de caméra (dos / gros plan visage / blur de mouvement porte), après la coupe veste cachée + prop accrochée ; (3) supprimer le geste et laisser la veste portée, cachant ou non l'accroche (plan qui ne montre pas le portemanteau). Aucun fondu enchaîné sur la veste. |
| Mains (poignée, veste, tasse) incohérentes | calibrations + `contact_check` ≤ 3 mm | cadrer : poignée vue de 3/4 arrière (main partiellement cachée par le battant/la manche) ; pour la veste : mains hors-champ (plan dos/plan visage pendant que le bras « pose ») ; tasse : prise pleine main (doigts couverts par la tasse), plan serré jamais sur l'anse si > 3 mm de pénétration |
| Marche : glissement, allure rapide | `sole_ctrl` + allongement f1 (vitesse <= 0,7 m/s) | raccourcir trajet / plan sur le haut du corps ; plan de profil large où le défaut se voit moins ; jamais de plan tenu sur les pieds si glissement > 1 mm/frame |
| Porte : charnière/poignée, animation sans physique | pivot sur gond, rotation 0->75 deg, main suit poignée | porte déjà entrouverte dans le plan (cut), ou porte ouverte par la main hors cadre (plan large de la rue vers la salle) |
| Temps de rendu | file continue (§3) | réductions §3.3 |
| Regard parasite (GAZE_BIAS) / yeux qui louchent | recalibrage mesuré | `look` fixe devant la caméra + saccades très petites (<= 3 deg) ; gaze seulement sur plan visage |
| Sourire peu crédible | mélange poses + corners mesurés | intensité <= 0,35, micro-sourire fermé, plan 3/4 flatteur ; pas de dents |
| Poly Haven (réseau) | `cafe_assets.ensure_assets` | décor déjà présent (7 modèles, 4 textures, HDRI `pond_bridge_night`) ; ne plus télécharger après H3h |
| RAM > 7 Go | LOD particules `half`/`off` hors gros plans | rendre le plan par blocs de 24 images, un nouveau process Blender par bloc (fuite mémoire) |
| Crash/blocage nocturne | `render_queue` idempotent (saute PNG existants) ; commit/push toutes les 45 min ; watchdog 15 min par image | relance automatique 2 fois, puis on marque l'image « à refaire » et on poursuit |

## 5. Gouvernance des itérations (sans utilisateur)
- Fin d'itération : architecte lit `reports/*.md` + `qa.md`, écrit `iter_N+1/FINAL.md` (retenu/rejeté), relance les agents concernés. Pas d'attente humaine.
- Un défaut « bloquant » = visible sur une seule image du montage : pénétration main/objet, pied qui glisse, pop de la veste, iris qui louche, pic de pose de doigt. Il force le repli du §4 pour ce plan.
- Rapport matin `MORNING.md` (agent 9 + architecte) : ce qui marche, limites honnêtes, crédits (Spring CC-BY, Phil CC-BY modifié, Poly Haven CC0), temps de rendu réels.

## 6. Format vidéo
Mission : TikTok. Mila marche/porte en 16:9 : on **rend en 16:9 (1280x720 / 1920x1080)** puis `assemble_video.py` produit 16:9 (master) + un export 9:16 1080x1920 par recadrage centré sur le personnage (dans la mesure où le plan le permet ; sinon 16:9 avec bandes floues). Décision de cadrage par plan dans `SHOTS` (`crop_x` pour le 9:16). Ne jamais rendre en 9:16 natif (budget).
