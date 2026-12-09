# FINAL it.5 - réponse à CRITIQUE.md (retenu / rejeté) + consignes par agent

Remplace DIRECTION.md là où il y a conflit (DIRECTION reste la référence pour les faits : assets, coordonnées, preuves CC0).
**Un seul rendu à la fois sous `flock /tmp/render.lock`, 3 images max par agent, tests 640x360.** Le checker reste sans rendu.

## 1. Décisions imposées (coordinateur)
- Rendu final **1280x720** (ou 960x540 upscalé en 1080p au montage, ffmpeg lanczos), **16 spp + OIDN (albédo/normal) + adaptive** (`adaptive_threshold` 0,03-0,05, `min_samples` 8), **rebonds 4-6**, clamp indirect 3, caustiques off, light tree on. **90 images uniques doublées à 24 fps** (gestes lents seulement).
- Cheveux : LOD `half` en plan large, `full` en plan visage. **Jamais `off`** hors tests de décor. **Pas de spp < 8.**
- **VmHWM mesuré sur le plan `face` (LOD `full`)** ; pic > 10 Go => `half` partout.
- Décor procédural minimal : boîtes + 1 chanfrein ; fenêtre = plan émissif bleu à 2 montants, **pas de verre réfractif** ; porte = cadre + noir chaud ; espresso = 1 boîte métal + 2 cylindres, flou en fond. Roughness >= 0,6, textures désaturées (mix 20-30 % de couleur unie), pas de reflet net au sol.
- Coupes : bibliothèque, bouilloire, gâteau, 2e table et chaises, vase, chandelier, 2e suspension, bouteilles superflues (1-2 max, ou aucune si RAM). Pas de rajout avant validation des 3 plans.
- **Objectif prioritaire** : `forbidden_assets` Spring 46 -> **0** (wool_boucle pull, brown_leather bottes) ET Mila avec cheveux visible en plan large et plan visage dans le café.
- Ordre : licences/tissus -> test pull+cheveux -> layout minimal -> lumière -> 3 plans mesurés.

## 2. Point par point
| # | Point de la critique | Verdict | Réponse |
|---|---|---|---|
| 1a | Coût : 120-200 s/image à 1080p, 180 images hors budget ; les 19 s du probe non extrapolables | RETENU | 90 images x ~60-80 s à 720p/16 spp/`half` ; DIRECTION R3 (« 90-180 s ») corrigé ; mesurer 1 image réelle par plan avant de figer |
| 1b | Rendre 960x540/1280x720 puis upscaler | RETENU | 1280x720 par défaut ; conteneur final 1080p |
| 1c | 90 images uniques doublées | RETENU | imposé ; pas sur les gestes rapides |
| 1d | 12-16 spp + OIDN + adaptive, LOD half/full, bounces 4-6, light tree | RETENU | 16 spp ; `configure_cycles` mis à jour par `cafe_lighting` |
| 1e | Rejeter LOD off sur face ; rejeter < 8 spp | RETENU | cheveux = signature de Spring |
| 2a | RAM jamais mesurée à 1080p/dans le décor ; textures float en mémoire | RETENU | critère 7 : VmHWM sur `face` full, mesuré à 1280x720 (1080p non utilisé) ; images PH en 1k seulement, EXR de roughness/normal : préférer jpg 1k s'il existe |
| 2b | OOM = rendu long perdu | RETENU | `half` partout si pic > 10 Go ; checker sans rendu, sous flock s'il charge Spring |
| 2c | Purger les orphelins après `libraries.load` | RETENU | `bpy.data.orphans_purge(do_recursive=True)` avant rendu, dans `cafe_assets` |
| 3 | Procédural minimal, pas de photoréalisme | RETENU en entier | boîtes + 1 chanfrein, fenêtre émissive 2 montants, espresso flou ; DIRECTION §2 « chanfrein 1-2 cm » et « vitrage » retirés ; bokeh f/2,8-4 sur face/cup |
| 4a | Cohérence de style : roughness >= 0,6, désaturé, éclairer Mila d'abord | RETENU | critère mesurable (§3 materials) ; décor légèrement sous-exposé |
| 4b | Test pull seul 640x360 avant tout, Read obligatoire | RETENU | étape 2 de l'ordre ; si le pull perd sa lecture : ajuster teinte/échelle, jamais retour à `fabrics/*` |
| 4c | Test cheveux `full` 1 image | RETENU | l'image de l'étape 2 est en LOD `full` |
| 5 | Licences : `forbidden_assets` = LE bloquant ; CC0 PH acceptable ; rien hors polyhaven.org | RETENU | critère 1 ; manifest cité tel quel (preuve = polyhaven.com/license) ; ligne de courtoisie gardée |
| 6 | Couper : bibliothèque, bouilloire, gâteau, vase, chandelier, 2e table, 2e suspension, bouteilles ; couper critère PNG B/R de peau | RETENU | critère 6 DIRECTION (B/R peau, ratio chaud/froid) retiré ; reste B/R fenêtre (simple, robuste) ; checker réduit à licences/échelle/RAM/saturation |
| 6b | Ordre sûr de l'itération | RETENU | = ordre imposé §1 |
| - | Garder `wide/face/cup` (3 plans) | RETENU | `cup` en 3e priorité : seulement si `wide` + `face` validés |

## 3. Agents (un fichier chacun dans `3d/studio_spring/`)

### Étape 0 (architecte, déjà faite)
10 assets 1k téléchargés + `polyhaven_manifest.json` ; import testé ; probe 19 s / 3,42 Go. À télécharger en plus par `cafe_assets` : `brown_leather` (bottes), `plank_flooring_04` (sol). Tout le reste du §1 DIRECTION marqué « à télécharger » (walnut_veneer, plâtre/brique, kettle, bookshelf, cake, vase, candlestick) est **annulé**.

### 1. `cafe_assets.py` (ordre : 1er)
- **Tâche** : `ensure_assets` (urllib + User-Agent `asset-fetch`, md5 vérifié, reprise, <= 150 Mo) pour `brown_leather`, `plank_flooring_04` et vérification des 10 déjà là ; `load_model` (append `objects` + `materials` uniquement, jamais `worlds`/scènes/objets de démo des textures), purge images manquantes `size==(0,0)` et orphelins ; mise à jour du manifest (CC0 + md5).
- **Signatures** : `ensure_assets(ids: list[str]) -> dict[str, pathlib.Path]` ; `load_model(asset_id: str, collection: bpy.types.Collection | None = None) -> list[bpy.types.Object]` ; `load_material(asset_id: str) -> bpy.types.Material` ; `hdri_path(asset_id: str) -> str` ; `purge_orphans() -> int`.
- **Critères** : 12 assets présents, md5 = manifest ; total `assets/polyhaven/` <= 150 Mo ; 0 image manquante référencée par un matériau chargé ; 0 objet de démo (`Sphere`, `Plane`, `Rim*`, caméra, lumière) importé via `load_material` ; seul host contacté = `api.polyhaven.com` / `dl.polyhaven.org` (test : liste des URL du manifest) ; `load_model('tea_set_01')` en < 3 s.

### 2. `cafe_materials.py` (ordre : 2e, PRIORITAIRE, parallèle à assets une fois `load_material` prêt)
- **Tâche** : (a) `replace_spring_fabrics` : dans chaque `Image Texture` dont le chemin contient `fabrics|grunge`, remplacer `node.image` (liens inchangés) ; pull/col/écharpe/fuzz `jacket*`, `pullover*`, `scarf*` -> `wool_boucle` (diff/rough/nor_gl) multiplié par la couleur rouge-orangé Spring d'origine ; pantalon -> `wool_boucle` assombri gris ; bottes (`boots`, `boots_hair`) -> `brown_leather` ; `hairband`/`stitches*` -> couleur unie ; `grunge/*` -> bruit procédural ou retirés ; `TEX_spring_*` intacts. (b) matériaux du décor (bois dark_wood, parquet plank_flooring_04, plâtre uni, métal espresso) désaturés, roughness >= 0,6.
- **Signatures** : `replace_spring_fabrics(ns) -> dict` (`{'replaced': int, 'remaining_forbidden': list[str]}`) ; `apply_cafe_materials(cafe) -> dict` (`{'materials': int, 'min_roughness': float}`).
- **Critères** : `remaining_forbidden == []` et recomptage par `import_spring.append_spring(...).forbidden_assets` : **46 -> 0** ; 0 `fabrics|grunge|hdri` dans les chemins d'images des matériaux des objets rendus ; hauteur Spring 1,37 +- 0,05 ; matériaux décor : roughness de base >= 0,6 (sauf ampoules/métal espresso >= 0,45), saturation moyenne des albédos <= 0,5 ; **1 image 640x360 LOD `full` du pull+cheveux (Read) : le pull reste lisible rouge-orangé**, comparé à `out/spring/iter_4/full.png`.

### 3. `cafe_layout.py` (ordre : 3e, après étape pull/cheveux validée)
- **Tâche** : salle minimale (sol, mur du fond, mur droit, plafond ; mur avant absent), fenêtre (ouverture + 2 montants + plan émissif bleu), porte (cadre + noir chaud), comptoir (boîtes + 1 chanfrein), espresso (boîte + 2 cylindres), 3 tabourets `bar_chair_round_01` (instances liées), **1** table `round_wooden_table_02` + `tea_set_01` (1 tasse + 1 soucoupe + théière), 1 suspension `hanging_industrial_lamp`, `potted_plant_04`, 1 étagère `wooden_display_shelves_01` (+ 1-2 bouteilles max). Coordonnées DIRECTION §2.
- **Signature** : `build_cafe(scene: bpy.types.Scene, assets_loader=cafe_assets) -> types.SimpleNamespace` avec `root` (Collection 'CAFE'), `objs: list`, `anchors: dict[str, Vector]` (clés `mila_spot`, `table_cup`, `window_center`, `bar_top_center`, `door_center`, `camera_wide`, `camera_cup`) ; `poly_count(cafe) -> int`.
- **Critères** : décor <= 150 k polygones (minimal) ; tabouret assise 0,50-0,70 m, table 0,70-0,78 m, comptoir 1,00-1,10 m ; fenêtre largeur >= 2,5 m avec exactement 2 montants ; objets posés (écart d'appui <= 2 cm) ; aucun interpénétrant > 5 cm hors appui ; `mila_spot` >= 0,4 m de tout meuble ; build en < 5 s.

### 4. `cafe_lighting.py` (ordre : 4e)
- **Tâche** : monde HDRI `pond_bridge_night` visible par rayons caméra seulement (`Is Camera Ray`), sinon noir ~0,002 ; area light bleue derrière la baie ; 2 sources chaudes 2700-3000 K (suspension + key latérale bar) + remplissage faible ; Mila éclairée en priorité (key chaude + rim bleu) ; décor un peu sous-exposé ; AgX ; `configure_cycles` : 16 spp, OIDN, adaptive 0,03-0,05, min_samples 8, bounces 4-6, clamp indirect 3, caustiques off, light tree ; 3 caméras `Cam_wide` 28 mm, `Cam_face` 85 mm f/2,8, `Cam_cup` 85 mm f/4 ; `cam['look_target']` conservé.
- **Signatures** : `setup(scene, cafe, mila_bounds) -> dict[str, bpy.types.Object]` (clés `wide`, `face`, `cup`) ; `configure_cycles(scene, spp: int = 16, res: tuple[int, int] = (1280, 720)) -> None` ; `set_hair_lod_for(view: str) -> str` (`wide`->`half`, `face`->`full`, `cup`->`half`).
- **Critères** : luminance moyenne PNG 0,08-0,30 ; < 2 % de pixels saturés (> 0,98) hors ampoules ; < 5 % de noirs purs ; zone fenêtre B/R >= 1,3 ; aucun HDRI intérieur chargé ; `spp >= 8` et `<= 24` ; `wide` : Mila entière dans le cadre, bar dans le tiers droit, fenêtre visible ; `face` : tête entière, marge >= 5 %.

### 5. `check_cafe.py` (ordre : dernier ; sans rendu, < 40 s)
- **Tâche réduite** : licences (manifest, md5, CC0, <= 150 Mo, aucune image > 2048 px), `forbidden_assets == 0`, échelle (assise/table/comptoir), polygones, saturation PNG, B/R fenêtre, VmHWM, présence des PNG et du `credits.txt` (Spring CC-BY + ligne Poly Haven courtoisie). Plus de critère B/R ni ratio chaud/froid sur la peau.
- **Signatures** : `check(images_dir: str | None = None) -> dict` ; CLI `python studio_spring/check_cafe.py [--images out/spring/iter_5] [--report path.json]`, code retour 0/1, sortie JSON. Le checker n'ouvre Spring (3 Go) que sous `flock /tmp/render.lock` ; la RAM VmHWM est lue dans `out/spring/iter_5/report.json` écrit par `build_cafe.py`.
- **Critères** : voir ci-dessus ; **VmHWM face (LOD full) <= 10 Go** (sinon FAIL) ; temps/image par plan rapporté (cible 60-80 s à 1280x720, non bloquant) ; 3 PNG présents.

### Architecte : `build_cafe.py`
`append_spring` -> pose -> `replace_spring_fabrics` -> (si layout prêt) `build_cafe` + `apply_cafe_materials` -> `cafe_lighting.setup` -> rendu `wide` (LOD half), `face` (LOD full), `cup` (LOD half) sous flock, 1280x720, 16 spp ; écrit `report.json` (temps, VmHWM par plan, `forbidden_assets`, polys). Aucun rendu en parallèle.

## 4. Ordre de build et jalons
1. `cafe_assets` + `cafe_materials.replace_spring_fabrics` -> `forbidden_assets == 0` (jalon contractuel).
2. 1 image 640x360 pull + cheveux LOD `full` (Read) ; ajuster teinte/échelle de `wool_boucle`.
3. `cafe_layout` minimal ; 4. `cafe_lighting` ; 5. `build_cafe` : 3 plans 1280x720 avec VmHWM et temps mesurés ; 6. `check_cafe` ; 7. décor supplémentaire seulement si 1-6 OK.
Rapports : `agents/iter_5/reports/<agent>.md` (fait / imparfait / demandes).
