# CRITIQUE it.5 - café du soir (Poly Haven CC0 + Spring)

Faits vérifiés : manifest = 10 assets, tous `license: CC0`, md5 présents ; machine = 4 coeurs, 15 Go, pas de GPU ;
`out/spring/iter_4/report.json` = 1280x720, 32 spp, LOD full : 34 s (full), 45,6 s (three_quarter), 64,7 s (face) ;
`cafe_probe.png` (640x360, 16 spp, 19 s) lu à l'oeil.

## 1. Coût de rendu (R3) : ne pas laisser « décision it.7 »
- Extrapolation honnête : iter_4 face 64,7 s à 720p/32 spp -> x2,25 pixels, x0,75 spp = ~110 s/image à 1080p/24 spp, seulement pour Spring. Le décor (6 lampes, bois sombre, fenêtre, illumination indirecte) ajoute du bruit et du temps de BVH : **120-200 s est plus réaliste que 90-180 s**. 180 images x 150 s = 7,5 h : hors budget.
- Les 19 s du probe ne sont PAS extrapolables : Spring y était sans particules (62 % du coût fixe) et la scène sans cheveux.
- Leviers, avec ce qu'il faut garder :
  - **GARDER** : rendre à 960x540 (ou 1280x720) puis upscaler en 1080p au montage (ffmpeg lanczos) : x2,25 / x1,44 de gain. Spring et le décor sont doux/peint, donc l'upscale 2x passe ; 1280x720 = compromis sûr. Le CONTEXT dit « 1080p max » : le conteneur final reste 1080p.
  - **GARDER** : 90 images uniques (12 fps rendus, doublées à 24 fps) = x2 de gain, cohérent avec une animation lente « cool ». Ne pas le faire sur les gestes rapides.
  - **GARDER** : 12-16 spp + OIDN avec passes albédo/normal (le CONTEXT impose déjà denoise). Adaptive sampling `adaptive_threshold` 0,03-0,05, `min_samples` 8.
  - **GARDER** : LOD particules `half` sur wide, `full` seulement sur face (déjà prévu). Le fuzz du pull à distance wide est invisible.
  - **GARDER** : `max_bounces` 4-6, clamp indirect 3, `caustics` off, `light_tree` on (6+ lampes), `use_persistent_data`/pas de re-chargement de scène entre images.
  - **REJETER** : baisser la LOD à `off` sur face (cheveux = signature de Spring) ; descendre sous 8 spp (taches OIDN sur le bois sombre).
- Conclusion : 90 images x ~60-80 s (960x540 ou 720p, 16 spp, `half`) = 1,5-2 h. Tient dans 3-5 h avec marge. Mesurer 1 image réelle wide/face/cup en 1280x720 avant de figer.

## 2. RAM (R1)
- 8-9 Go estimés pour un pic <= 10 Go : l'estimation vient d'une somme (Spring 6,5-7,8 Go dans le CONTRACT + 1 Go), jamais mesurée à 1080p dans le décor. Le décor 400 k polys + BVH + 55-110 Mo de textures 1k décompressées (~4 octets/pixel, EXR roughness/normal en float) pèse plus que 1 Go. Les images 1k doublées en mémoire par Blender sont à ne pas oublier.
- 15 Go total sans swap : un OOM tue le rendu long entier. Exiger : mesure VmHWM réelle sur `face` LOD `full` ; pic > 10 Go => `half` partout. Ne jamais lancer le checker avec Blender chargé en même temps qu'un rendu (le checker doit rester sans rendu et sous flock s'il ouvre Spring : 3 Go).
- Piège : `bpy.data.libraries.load` de `spring.blend` (426 Mo) ne purge pas les datablocks non utilisés ; purger orphelins avant de rendre.

## 3. Procédural (comptoir, espresso, porte, fenêtre) : ne PAS viser le photoréalisme
- Le probe montre un mur de bois sans chanfrein, une fenêtre = rectangle bleu plat sans montants, et Spring qui rend bien mieux que le décor : le risque est l'aspect « carton » déjà prévu en R6.
- Interdire : chanfreins fins, tuyauterie de l'espresso, vitrages à réfraction (verre = bruit énorme en Cycles à 16 spp), poignée de porte détaillée.
- Demander : boîtes + 1 chanfrein, la fenêtre = plan émissif bleu (HDRI caméra-only suffit) avec 2 montants ; la porte = cadre + noir chaud ; la machine à espresso = 1 boîte métal + 2 cylindres, vue seulement en fond flou. Le bokeh f/2,8-f/4 du plan face/cup cache le reste : y investir.
- Les 7 modèles PH réels (tabouret, table, lampe, théière) font le travail ; ne pas rajouter d'objets (gâteau, bouilloire, bibliothèque) tant que wide/face/cup ne sont pas validés.

## 4. Cohérence de style
- Le probe : décor photoréaliste PBR dur (parquet rouge brillant, bois très contrasté) face à Spring à tête chauve et en T-pose ; en iter_4 Spring est « peinte douce ». Assets PH + lumière chaude à contraste fort = le personnage paraîtra collé.
- À exiger : tout le décor en roughness haute (>= 0,6), textures désaturées/adoucies (mix 20-30 % de couleur unie), pas de reflets nets au sol, spéculaire du parquet réduit ; même exposition AgX ; éclairage de Mila en priorité (key chaude + rim bleu) ; décor un peu sous-exposé donc.
- `wool_boucle` sur le pull : risque réel de perdre la lecture « pull rouge » (iter_4 montre un duvet orange déjà fort). Test pull seul 640x360 AVANT tout le reste, Read obligatoire.
- Le fait que le probe ait les cheveux coupés est normal, mais ne pas juger la cohérence sans un test cheveux `full` (1 image).

## 5. Licences vérifiées
- Les 10 entrées du manifest sont marquées `CC0` (champ écrit à la main par l'architecte, l'API n'a pas de champ licence : preuve = page polyhaven.com/license). Acceptable, à citer tel quel. Aucune obligation de crédit ; garder la ligne de courtoisie.
- Restent obligatoires : crédit Spring CC-BY (credits.txt iter_4 correct) ; `forbidden_assets` = **46** dans iter_4 : le remplacement `fabrics|grunge` est donc LE vrai bloquant de licence, pas Poly Haven. Ne pas livrer sans passer à 0.
- Ne rien télécharger hors polyhaven.org ; User-Agent requis ; les `.blend` PH référencent des HDRI absents (appender seulement objects + materials).

## 6. À couper / ordre sûr pour UNE itération
Couper : bibliothèque, bouilloire, gâteau, vase, chandelier, 2e table + chaises, 2e suspension, bouteilles (garder 1-2 seulement), HDRI de test multiples, tout critère de mesure PNG sur B/R de peau (trop fragile), le checker en gros (garder licences/échelle/RAM/saturation).
Ordre : (1) assets + licences + remplacement tissus Spring -> forbidden_assets = 0 (le seul vrai risque contractuel) ; (2) test pull/cheveux 1 image ; (3) layout minimal : sol, mur du fond, fenêtre, comptoir, 3 tabourets, 1 table + tea_set ; (4) lumière bleu/chaud ; (5) 3 plans à 1280x720 avec VmHWM et temps mesurés ; (6) seulement si OK : décor supplémentaire. Un seul rendu à la fois sous `flock /tmp/render.lock`, 3 images/agent.
