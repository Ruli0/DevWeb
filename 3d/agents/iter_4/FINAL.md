# FINAL it.4 - réponse à CRITIQUE.md (retenu / rejeté) + consignes par agent

## 1. Décisions imposées (coordinateur)
it.4 = import + pose statique `idle_stand` + éclairage de soirée + 3 caméras + check. `face_speak` = `apply_pose` seul (visèmes/audio = it.7).
Jamais écrire `rotation_mode`, positions monde, IK=0.0 / FK=1.0. Critères « RAM ≤ 6 Go » et « pupille décentrée » retirés. Ni HDRI `rocky_ridge`
ni `fabrics/*`/`grunge/*` (TEX_spring_* OK). Serveur : **Phil par défaut**, décision it.6. Aucun téléchargement en it.4. Budget rendu final 3-5 h, 1080p/24 spp, pas de 4K.

## 2. Point par point
| # | Point de la critique | Verdict | Réponse |
|---|---|---|---|
| F1 | 15 Go RAM, 2 rendus = OOM | RETENU | CONTRACT : 1 rendu à la fois, `flock /tmp/render.lock` ; `build_character.py` (créneaux = 2) n'est plus utilisé |
| F2 | Test sel-et-poivre, fond noir, pas de cornée | RETENU | rendu it.4 : monde + lumières, 32 spp + denoise ; reflet cornée vérifié à l'oeil (Read) |
| F3 | Licences : pas de fichier dans le zip, fabrics/grunge/HDRI non vérifiables | RETENU | interdits d'usage ; `credits.txt` copie la mention de la page ; matériaux concernés listés par `import_spring` |
| 1 | Trop de modules | RETENU | 5 modules gardés mais périmètre réduit (ci-dessous) ; `face_speak` = `apply_pose` ; plus de `render_views` dans lighting |
| 1b | Critère 3 RAM ≤ 6 Go | RETENU (retiré) | remplacé par temps ≤ 70 s/vue à 1280x720/32 spp, RAM mesurée et notée (pas critère) |
| 1c | Critère 5 pupille | RETENU (retiré) | remplacé par Read visuel : regard vers la caméra |
| 1d | Critère 6 luminance | RETENU | mesuré sur PNG par `check_spring` |
| 1e | Critère 7 visèmes | RETENU (reporté it.7) | |
| 1f | Max 3 images/agent/cycle | RETENU | CONTRACT règle 3 |
| 2 | Ordre sûr d'animation | RETENU | action retirée, `ROT_MODE` lu, pose statique, `pb.matrix` mesurée ; marche = it.7 (2 poses clés contact/passing puis interpolation) ; pas de bras levés/assise |
| 3 | Coût rendu final, pas de 4K | RETENU | 180 images « sur deux » 24 spp ≈ 1,2 h (≈0,9 h avec LOD) ; budget 3-5 h ; 4K interdit |
| 4 | Générique/serveur | RETENU | Phil par défaut (14 Mo) ; Einar non téléchargé ici (déjà téléchargé hors repo pendant l'exploration : non utilisé, non committé) |
| 5 | Corrections CONTRACT | RETENU | CONTRACT réécrit |
| 6 | À couper : bokeh, garde-fous pénétration, audio, 8 visèmes, 64 spp, rig serveur, hand_on_chin/three_quarter_lean, render_views | RETENU en entier | il reste `idle_stand` + 1 seule variante au besoin |

## 3. Ordre de build (architecte exécute `studio_spring/build_spring.py`)
`import_spring.append_spring` → `pose.apply("idle_stand")` → `face_speak.apply_pose("Relaxed")` → `lighting.setup` (+3 caméras) → rendu des 3 vues
(par `build_spring.py`, sous flock, 1280x720, 32 spp) → `check_spring` sur la scène et les PNG. Les agents travaillent en parallèle sur leur fichier
avec l'interface ci-dessous ; `check_spring` n'attend que ces signatures.

## 4. Agents

### import_spring.py (`studio_spring/import_spring.py`)
- **Tâche** : append `CH-spring` dans la scène courante ; retirer `RIG-SpringAction` ; fps 24 ; garantir hide_render (hair_proxy, rig.*) ; LOD particules ; lister les matériaux utilisant fabrics/grunge/hdri.
- **Interface** : `append_spring(scene) -> SimpleNamespace(rig, geo_objs, hair_objs, height, unresolved_drivers:list, forbidden_assets:list)` ; `set_particle_lod(ns, level: 'full'|'half'|'off')`.
- **Critères** : append ≤ 5 s ; 0 image manquante ; `unresolved_drivers` = exactement 3 ; hauteur évaluée 1,37 ± 0,05 m ; aucun objet hair_proxy/rig.* avec hide_render=False ; `animation_data.action is None`.
- **Ordre** : 1er.

### pose.py (`studio_spring/pose.py`)
- **Tâche** : helper `set_bone_world(rig, bone_name, matrix_world)` (convertit en espace local, n'écrit jamais `rotation_mode`) ; `apply(rig, 'idle_stand')` : bras relâchés le long du corps (`hand_ik_ctrl_L/R` en monde), pieds au sol (`foot_ik_ctrl_*`), léger contrapposto via `master`/`torso_fk_ctrl`, tête vers la caméra (`head_fk`/`look`), `hand_close_*` détendu ; IK/FK aux valeurs par défaut (0.0/1.0).
- **Interface** : `set_bone_world`, `apply(rig, name)`, `POSES={'idle_stand':...}`, `look_at(rig, world_point)`.
- **Critères** : `hand_def_L/R` éloignées d'au moins 10 cm de leur position T-pose ; z des pieds 0 ± 1 cm ; mains ni dans le pull ni au-dessus de la taille (mesure `pb.matrix`) ; aucune écriture de `rotation_mode` (test : valeur avant = après) ; 1 pose seulement (une 2e variante si le temps le permet).
- **Ordre** : après import_spring.

### lighting.py (`studio_spring/lighting.py`)
- **Tâche** : éclairage de soirée : clé chaude ~3000 K latérale, rim froid, remplissage faible, monde sombre bleuté UNIFORME (pas de HDRI), AgX ; 3 caméras (plein pied, 3/4, visage 85 mm) avec la logique de `pipeline/render.py::add_camera`. Ne rend rien.
- **Interface** : `setup(scene, bounds) -> {'full': cam, 'three_quarter': cam, 'face': cam}` ; `configure_cycles(scene, spp=32, res=(1280,720))` (denoise, CPU, adaptive).
- **Critères** : luminance moyenne du PNG 0,10-0,30 ; clé/remplissage ≥ 3:1 ; joue éclairée R > B ; < 5 % de pixels noirs purs sur la peau du visage ; cadrage : personnage entier dans le cadre en `full`, pas de découpe en `face` ; aucun fichier HDRI chargé.
- **Ordre** : indépendant, avant le rendu.

### face_speak.py (`studio_spring/face_speak.py`)
- **Tâche** (réduit) : `FACE_POSES` lues dans l'action `Spring.facials_spread` (27 marqueurs → valeurs d'os) ; `apply_pose(rig, name, weight=1.0)` ; `rest()` = Relaxed. Pas de visème, pas d'audio.
- **Interface** : `list_poses() -> list[str]`, `apply_pose(rig, name, weight=1.0)`, `rest(rig)`.
- **Critères** : 27 noms de marqueurs retrouvés ; `Smile 2` déplace `mouth_corner_L` ≥ 5 mm vs `Relaxed` ; `Blink` fait descendre `eyelid_up_ctrl_L` ≥ 5 mm ; ne touche à aucune action `zrig_*` ; 2 images max (Relaxed, Smile 2 en gros plan).
- **Ordre** : après import_spring.

### check_spring.py (`studio_spring/check_spring.py`)
- **Tâche** : vérificateur sans rendu (< 30 s) + mesure des PNG ; sortie JSON + code retour 0/1.
- **Interface** : `python studio_spring/check_spring.py [--images out_dir]`.
- **Critères vérifiés** : critères de import_spring, pose et face_speak (ci-dessus) ; `rotation_mode` inchangé ; luminance PNG ; présence des 3 PNG et de `credits.txt` avec la mention CC-BY ; assets interdits non utilisés par les matériaux visibles OU listés.
- **Ordre** : dernier (utilise les trois autres).
