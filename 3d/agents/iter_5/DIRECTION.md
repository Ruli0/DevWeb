# DIRECTION it.5 - Le café en soirée (assets Poly Haven CC0)

Lire avant : `CONTEXT.md` (Décor, PIVOT), `agents/CONTRACT.md` (1 rendu à la fois sous `flock /tmp/render.lock`, 15 Go RAM, 3 images max/agent).
**Périmètre it.5 = DÉCOR + LUMIÈRE + 3 PLANS FIXES de Mila `idle_stand`** (pas d'animation, pas de serveur, pas de saisie réelle de la tasse = it.7).
Mila = Spring (CC-BY, 1,37 m : une enfant, d'où échelle du mobilier à vérifier). Aucun autre personnage.

## 0. Preuves et mesures (faites par l'architecte, réseau OK)
- API : `curl -s -A asset-fetch https://api.polyhaven.com/assets?t=models` OK (**le User-Agent est obligatoire, sinon 403**). 522 modèles, 875 textures, 1002 HDRI. `dl.polyhaven.org` OK.
- **Licence : CC0 pour tout Poly Haven** (page https://polyhaven.com/license : « Our assets are all licensed as CC0 ... You do not need to give credit »).
  L'API `info` n'a pas de champ licence : la preuve est cette page + `agents/iter_5/polyhaven_manifest.json` (id, auteurs, URL de page, md5 de chaque fichier téléchargé).
  Crédit courtoisie dans `credits.txt` : « Décor : Poly Haven (CC0) polyhaven.com » (non obligatoire).
- **Échantillon téléchargé** (1k, 55 Mo, 10 assets) dans `3d/assets/polyhaven/{models,textures,hdris}/<id>/` (gitignoré ; md5 vérifiés). Import testé dans Blender 5.3.1 : OK.
- **Test de rendu** (flock, 640x360, 16 spp, Spring sans particules + 7 modèles + sol/bar/mur/fenêtre procéduraux, 114 k polygones) : **19 s, pic RSS 3,42 Go**. Image : `out/candidates/cafe_probe.png` (assets lisibles, textures OK ; Spring en T-pose, chauve car LOD particules coupé : normal).
  => estimation 1080p complet avec cheveux : Spring 6,5-7,8 Go + décor ~1 Go = **8-9 Go** (< 10 Go, marge faible : voir risque R1).
- Constat : les `.blend` Poly Haven référencent des HDRI de leur scène d'aperçu (`aerodynamics_workshop_4k.exr`, `yaris_interior_garage_4k.hdr`, `graffiti_shelter_1k.hdr`) **absents** : inoffensif si on n'append QUE `objects` + `materials` (pas la scène, pas `worlds`) puis purge des images orphelines (`size==(0,0)` ou fichier manquant).
- Les `.blend` de textures contiennent une sphère/plan de démo : n'appender que `materials` (`dark_wood`, `wool_boucle`...), jamais `objects`.
- Dimensions API en **mm** ; Blender en m (les .blend sont déjà à l'échelle 1 = 1 m : mesuré, ex. table 0,80x0,80x0,75).
- **Inexistant sur Poly Haven** (grep sur 522 modèles) : comptoir/bar, machine à espresso, tasse/mug seule, fenêtre, porte, verre. `CoffeeCart_01` = chariot de 2,17 m (27 k polys) : écarté. => comptoir, espresso, porte, fenêtre = **procéduraux** (boîtes/cylindres + matériaux PH) ; tasse = `tea_set_01` (tasses + soucoupes, théière victorienne).

## 1. Assets retenus (tous CC0, 1k, URL = `https://api.polyhaven.com/files/<id>` -> `blend.1k.blend.url` + `include`)
| id | usage | polys | poids 1k | dim. (m) | état |
|---|---|---|---|---|---|
| tea_set_01 | tasse+soucoupe (plan main-tasse), théière, sucrier | 40 296 (10 objets, ne garder que 2 tasses, 2 soucoupes, théière) | 3,6 Mo | 0,92x0,48x0,16 (set) | téléchargé |
| bar_chair_round_01 | tabourets du bar (x3) | 14 373 | 3,0 Mo | 0,48x0,49x0,75 | téléchargé |
| round_wooden_table_02 | tables rondes (x2) | 4 254 | 2,8 Mo | 0,80x0,80x0,75 | téléchargé |
| wooden_display_shelves_01 | étagère murale derrière le bar | 3 174 | 1,2 Mo | 1,08x0,37x1,56 | téléchargé |
| wine_bottles_01 | bouteilles sur étagère | 28 848 (4 objets) | 10,3 Mo | 0,08x0,08x0,32 | téléchargé |
| hanging_industrial_lamp | suspension au-dessus du bar (x2 instances liées) | 9 530 | 9,0 Mo | 0,55x0,55x1,36 | téléchargé |
| potted_plant_04 | plante (rebord fenêtre / comptoir) | 6 097 | 3,0 Mo | 0,17x0,19x0,27 | téléchargé |
| dark_wood (tex) | bois sombre : comptoir, lambris, cadres | - | 4,2 Mo | - | téléchargé |
| wool_boucle (tex) | **pull de Mila** (voir §3) | - | 16,6 Mo | tile 0,39 m | téléchargé |
| pond_bridge_night (HDRI 1k) | extérieur bleu nuit vu par la fenêtre | - | 1,6 Mo | - | téléchargé |
| *À télécharger par `cafe_assets.py`* | | | | | |
| plank_flooring_04 (tex) | sol parquet | - | 3,0 Mo | - | |
| walnut_veneer (tex) | plateau du comptoir | - | 4,9 Mo | - | |
| painted_plaster_wall (tex) ou brick_wall_07 | murs (plâtre) / pan de brique derrière bar | - | 5,0 / 5,7 Mo | - | |
| brown_leather (tex) | **bottes** (remplace fabrics/leather_*) | - | 5,5 Mo | - | |
| vintage_electric_kettle | bouilloire sur le comptoir (décor) | 14 838 | 3,6 Mo | 0,32x0,25x0,30 | |
| wooden_bookshelf_worn | 2e étagère (mur gauche) | 10 106 | 4,3 Mo | 1,37x0,58x2,06 | |
| carrot_cake | gâteau sous cloche/sur comptoir | 13 790 | 7,7 Mo | 0,23x0,23x0,10 | |
| ceramic_vase_01 / wooden_candlestick | décor table/comptoir | 2 548 / 3 328 | 0,6 / 3,8 Mo | - | |
Alternatives vues et écartées : HDRI `comfy_cafe`/`warm_bar`/`warm_restaurant_night` (intérieurs ; utiles seulement en référence), `courtyard_night`/`winter_evening`/`rooftop_night` (mesurés : horizon orange B/R 0,22-0,75, pas bleu nuit) ; `potted_plant_02` (70 k polys, 28 Mo) ; `vintage_cabinet_01` (61 k) ; `CoffeeCart_01`.
**Budget** : tous modèles ≤ 1k ; décor total ≤ **400 k polygones** rendus, ≤ **150 Mo** d'assets en `assets/polyhaven/` (réel : ~110 Mo au complet), instances liées (`bpy.data.objects.new(name, mesh)` partagé) pour tabourets/tables.
**Fix** : liste totale des assets utilisés + md5 dans `polyhaven_manifest.json` (régénérer si ajout).

## 2. Mise en scène (repère : +Y = fond de la salle, +X = droite de l'écran du plan large ; Mila regarde -Y, donc vers la caméra)
Salle 6,4 m (X -3,2..3,2) x 7,5 m (Y -3,5..4,0), plafond 2,9 m, fermée (murs/sol/plafond procéduraux ; la caméra est à l'intérieur, mur avant fictif ou absent côté caméra).
- **Mur du fond (Y = 4,0)** : **porte** à gauche (X -1,9..-1,0, h 2,1 ; ouverte sur noir chaud, Mila vient d'y entrer) ; **grande fenêtre** à droite de la porte (X -0,5..2,5 soit 3,0 m, appui 0,85, linteau 2,45 ; châssis `dark_wood`, 2 montants), ouverture donnant sur le HDRI `pond_bridge_night`. Plante `potted_plant_04` sur l'appui.
- **Mur droit (X = +3,2)** : **bar** : comptoir procédural (profondeur 0,65 m, longueur 3,2 m de Y 0,4 à 3,6, hauteur 1,05 m, plateau `walnut_veneer`, façade `dark_wood`) ; derrière lui, **étagères** (`wooden_display_shelves_01`, bouteilles, théière) ; **machine à espresso** procédurale sur le comptoir (corps 0,55x0,45x0,45 + 2 groupes cylindriques, métal brossé, ≤ 3 k polys) ; 3 tabourets `bar_chair_round_01` côté salle (X ~2,25) ; 2 `hanging_industrial_lamp` à Z 2,0 au-dessus du comptoir (ampoule = émission réelle, voir lumière).
- **Salle (gauche)** : 2 tables rondes `round_wooden_table_02` à (-1,9 ; 1,2) et (-2,2 ; -1,0) avec chaises/tabourets ; **table A** porte `tea_set_01` (tasse+soucoupe pour le plan main-tasse) ; étagère à livres sur le mur gauche (optionnel, si budget).
- **Mila** (`idle_stand`) à (-0,3 ; 0,9 ; 0), face -Y, juste entrée par la porte, bar à sa gauche (+X) et fenêtre bleue derrière/à gauche d'elle en contre-jour.
- **Échelle** : le comptoir à 1,05 m arrive à la poitrine de Mila (1,37 m) : c'est voulu (enfant au bar). Tabouret : hauteur d'assise mesurée par `cafe_layout` (doit être 0,50-0,70).
- **Plans** (caméras exposées par `cafe_lighting.setup_cameras`, noms `Cam_wide`, `Cam_face`, `Cam_cup`) :
  1. `wide` : 28 mm, (0,3 ; -3,2 ; 1,25), cible (0,3 ; 1,5 ; 1,0), f/5.6, 1920x1080 ; voit Mila en pied (>= 40 % de la hauteur d'image), bar à droite, fenêtre bleue au fond, porte à gauche.
  2. `face` : 85 mm f/2,8, visage de Mila (voir `lighting.py::_camera`), fond = fenêtre/bokeh bleu + 1 point chaud (lampe) ; cheveux en LOD `full`.
  3. `cup` : 85 mm f/4, sur la table A à hauteur de tasse (z ~0,9), tasse+soucoupe au premier plan net, main/avant-bras de Mila flou en arrière (la main ne saisit pas encore : it.7) ; bokeh du bar/lampes.
- **Budget rendu** : 1080p, 24 spp (final) / 640x360 16 spp (tests) ; LOD particules `half` pour `wide`, `full` pour `face` ; `off` pour les tests de décor.

## 3. Remplacement des textures non vérifiées sur Mila (`cafe_materials.py`)
Matériaux `MAT_spring.*` utilisant `fabrics/*`, `grunge/*` (mesuré) : **jacket** (le pull rouge visible : `fabric_solid_31-bump`, `fabric-green-color`, `grunge_rough_material-color`), **jacket_hair_fluff / jacket_hair_ends** (fuzz du pull), **pullover** (+`pullover_hair`, col marron : `fabric_wool_knitted_rough_{col,disp}`, `grunge_brown_dirt`), **pants** (`fabric_cloth_grey`, `fabric_solid_22`), **scarf / scarf_ends**, **hairband**, **stitches / stitches_button**, **boots / boots_hair** (`fabric_leather_*`, `grunge_rough_material`).
Remplacement CC0 :
- pull/col/écharpe (tissu tricoté) : **`wool_boucle`** (diff + nor_gl + rough, 1k) ; alternative plus rase : `knitted_fleece` (14,5 Mo). Garder la **teinte rouge-orangé** existante : on branche l'albédo PH dans le mix du nœud couleur du pull en multipliant par la couleur Spring d'origine (le pull reste « rouge Spring », la trame de laine devient CC0) ; échelle UV : une tuile = 0,39 m, régler le mapping pour ~4-6 mailles visibles sur la manche.
- pantalon : `wool_boucle` assombri (gris) ou `denim_fabric` ; bottes : **`brown_leather`** ; hairband/stitches : couleur unie (aucune image).
- `grunge/*` : remplacés par bruit procédural (`ShaderNodeTexNoise`) ou retirés ; `TEX_spring_*` (CC-BY Blender Studio) **conservés**.
- Méthode : dans chaque `Image Texture` dont `image.filepath` contient `fabrics|grunge`, **remplacer `node.image`** (ne pas toucher aux liens) ; `check_spring.forbidden_assets` doit retomber à **0** pour les matériaux des objets rendus. Particules `jacket_hair_*` : mêmes remplacements.
- Rejet : si le rendu 640x360 du pull est visiblement plus laid que l'it.4 (Read), garder `wool_boucle` mais ajuster teinte/échelle ; on n'accepte pas de retour aux `fabrics/*`.

## 4. Lumière du soir (`cafe_lighting.py`)
- **Monde** : `pond_bridge_night_1k.hdr` visible **seulement pour les rayons caméra** (Light Path `Is Camera Ray` : HDRI ; sinon noir ~0,002) => fond de fenêtre sans bruit de lumière indirecte ; teinte multipliée par (0,6 ; 0,8 ; 1,0) si besoin pour tenir B/R >= 1,3.
- **Lumière froide d'extérieur** : 1 area light bleue (R 0,35 G 0,5 B 1,0) derrière la baie, taille = baie, énergie réglée pour liseré froid sur épaules/cheveux de Mila (contre-jour).
- **Lumières chaudes** : 2 spots/points 2700-3000 K (1,0 ; 0,62 ; 0,30) dans/sous les suspensions (+ émission des ampoules) ; 1 area warm key latéral côté bar sur Mila ; 1 remplissage faible orangé au sol. Ratio chaud/froid sur visage mesuré >= 2:1 ; exposition AgX comme `lighting.py`.
- Sources visibles dans le cadre = lampes seulement ; pas de HDRI intérieur.
- Réutiliser `lighting.configure_cycles` ; 3 caméras (noms ci-dessus), propriété `cam['look_target']` conservée (regard de Mila vers la caméra via `pose.look_at`).
- Réduire le bruit : ampoules = lumières ponctuelles réelles + mesh émissif faible (pas de grosses émissives), `max_bounces` 6, clamp indirect 3-5.

## 5. Répartition des agents (un fichier chacun dans `3d/studio_spring/` ; ne pas toucher les autres)
Interface commune : tout `Cafe` = `SimpleNamespace(root: Collection 'CAFE', anchors: dict[str, Vector], objs: list)`. `anchors` obligatoires : `mila_spot`, `table_cup` (pose de la tasse), `window_center`, `bar_top_center`, `door_center`, `camera_wide`, `camera_cup`.
| Agent | Fichier | Tâche | Interface |
|---|---|---|---|
| assets | `cafe_assets.py` | Télécharge (urllib + User-Agent, md5 vérifié, reprise, 150 Mo max) ce qui manque du §1 dans `assets/polyhaven/` ; `load_model(id)` (append `objects`+`materials` uniquement, purge des images manquantes/orphelines, renvoie la liste d'objets, lie à une collection `CAFE_ASSETS`) ; `load_material(id)` ; maintient `polyhaven_manifest.json` | `ensure_assets(ids)->dict`, `load_model(id)->list[Object]`, `load_material(id)->Material`, `hdri_path(id)->str` |
| layout | `cafe_layout.py` | Salle (murs/sol/plafond/porte/fenêtre/comptoir/machine à espresso procéduraux), placement §2, instances liées, échelle vérifiée, aucune interpénétration ni objet flottant | `build_cafe(scene, assets, mats)->Cafe` |
| materials | `cafe_materials.py` | Matériaux PH du décor (bois, plâtre, métal, verre/ampoule) **et** remplacement tissu/cuir/grunge de Mila (§3) | `apply_cafe_materials(cafe)`, `replace_spring_fabrics(ns)->{replaced:int, remaining_forbidden:list}` |
| lighting | `cafe_lighting.py` | §4 : monde HDRI caméra-only, lumières, 3 caméras, `configure` | `setup(scene, cafe, mila_bounds)->{'wide','face','cup'}` |
| checker | `check_cafe.py` | Vérificateur sans rendu (< 40 s) + mesures PNG, sortie JSON, code 0/1, `--images dir` | `python studio_spring/check_cafe.py [--images out/spring/iter_5]` |
L'architecte écrit `build_cafe.py` (assemblage : `append_spring` -> pose -> `cafe_assets` -> `cafe_layout` -> `cafe_materials` -> `cafe_lighting` -> 3 rendus sous flock, 1920x1080 24 spp, jamais en parallèle). Ordre de dev : assets d'abord (fichier prêt dès que `load_model` marche), layout/materials/lighting en parallèle sur les ids déjà téléchargés, checker en dernier. Rapports : `agents/iter_5/reports/<agent>.md` (fait / imparfait / demandes). Max 3 images de test par agent (640x360, 16 spp, LOD `off`).

## 6. Critères MESURABLES (`check_cafe.py`)
1. Licence : 100 % des fichiers de `assets/polyhaven/` sont dans `polyhaven_manifest.json` avec md5 correct et licence CC0 ; taille totale <= 150 Mo ; résolution des images chargées <= 2048 px (pas de 4k/8k) ; **0 image manquante** après import (aucune `size==(0,0)` référencée par un matériau utilisé).
2. Mila : `replace_spring_fabrics` -> **0** entrée `fabrics|grunge|hdri|rocky_ridge` dans les matériaux des objets rendus (ou `forbidden_assets==0`) ; `TEX_spring_*` intacts ; hauteur Mila toujours 1,37 +- 0,05.
3. Polygones : décor <= 400 k (somme des `len(mesh.polygons)` x instances évaluées), scène totale <= 3 M ; nb de matériaux uniques du décor <= 40 ; images distinctes <= 60.
4. Échelle/placement : tabouret, assise 0,50-0,70 m ; table 0,70-0,78 m ; comptoir 1,00-1,10 m ; fenêtre largeur >= 2,5 m ; objets posés (écart plan d'appui <= 2 cm) ; aucune bbox de modèle interpénétrant une autre de > 5 cm (hors surfaces d'appui) ; Mila à 0 +- 1 cm du sol et >= 0,4 m de tout meuble.
5. Cadrage (par projection caméra sans rendu) : `wide` : Mila entière dans le cadre, bar dans le tiers droit, ouverture de fenêtre >= 15 % de la surface de l'image, porte visible ; `face` : tête entière, marge >= 5 % ; `cup` : tasse dans le tiers central et > 6 % de l'image.
6. Lumière (PNG) : luminance moyenne 0,08-0,30 ; **< 2 % de pixels saturés** (> 0,98) hors ampoules ; **< 5 % de noirs purs** (< 0,01) ; zone fenêtre : B/R >= 1,3 (bleu nuit) ; peau du visage : R > B et ratio chaud/froid >= 2 ; joue éclairée + liseré froid (luminance bord de tête côté fenêtre > fond).
7. Ressources : **pic RSS <= 10 Go** à 1920x1080 (mesuré `resource.getrusage` ou `/proc/self/status` VmHWM, rendu `wide` LOD `half` ; noté pour `face` LOD `full`) ; temps de rendu mesuré et reporté (cible <= 300 s/image à 24 spp, pas critère dur) ; un seul processus Blender sous flock.
8. Preuve visuelle : chaque agent `Read` ses images ; l'architecte regarde les 3 plans finaux (Mila lisible, café cohérent, pas de clipping, bleu nuit visible).

## 7. Risques
- **R1 RAM** : Spring avec particules 6,5-7,8 Go + décor : 8-9 Go estimés pour 1080p ; si > 10 Go : LOD `half`, décor en 1k, supprimer `wine_bottles_01` (28 k polys, 10 Mo de textures) ou n'en garder qu'une, purge des images inutilisées, `cy.use_auto_tile`/`tile_size` par défaut.
- **R2 Bruit** : intérieur éclairé par ouverture + bois sombre = bruit ; mitigé par HDRI caméra-only + area light de fenêtre ; sinon augmenter le denoise (OIDN, passes albédo/normal) plutôt que les spp.
- **R3 Temps** : mesuré 19 s à 640x360/16 spp (≈ 6x moins de pixels) ; extrapolation 1080p 24 spp ≈ 90-180 s/image : avec 180 images d'animation = 4,5-9 h, au-dessus du budget 3-5 h ; mitiger (plan wide en 960x540 upscalé, LOD particules, spp 16 + denoise, ou moins d'images) : décision it.7.
- **R4 Échelle** : Spring est une enfant de 1,37 m ; mobilier adulte 0,75 m : tabourets hauts illisibles pour elle ; garder comptoir comme « grand » et la table A pour le plan tasse.
- **R5 Fabrics** : `wool_boucle` peut perdre la lecture « pull rouge » (bords duveteux, dégradé) ; le fuzz particules du pull (`jacket_hair_*`) doit aussi migrer ; la dérive de teinte doit être validée à l'oeil.
- **R6 Pas de fenêtre/porte/comptoir/machine PH** : fabrications procédurales (low-poly mais propres : bords chanfreinés, matériaux PH) ; risque d'aspect « carton » : bois sombre, chanfrein 1-2 cm, petits objets (tasses, bouteilles) pour casser.
- **R7 Réseau** : `User-Agent` requis ; 403 sans lui ; téléchargements hors proxy interdits ; ne jamais décompresser/exécuter de contenu téléchargé (seuls .blend/.jpg/.exr/.hdr chargés par Blender).
- **R8 Licence** : CC0 ne couvre que Poly Haven ; Spring reste CC-BY (crédit obligatoire) ; ne rien télécharger ailleurs que polyhaven.org (aucun autre site « gratuit »).
