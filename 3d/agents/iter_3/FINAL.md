# FINAL – Itération 3 « Mila anime » (direction révisée, AUTONOME : lire ce fichier + `3d/CONTEXT.md`, rien d'autre)

Rappels : check `cd 3d && .venv/bin/python pipeline/build_character.py --iter 99 --check` ; preuve visuelle `--iter <8x> --stills --samples 12`
puis Read des PNG (full, three_quarter, face). **Max 2 rendus simultanés**, 640x360, jamais de clips ni de boucle de rendus. Les mesures « px » se font
par script PIL/numpy sur les PNG, **sur face.png uniquement pour tout détail du visage** (en full.png la tête fait ~45 px, l'oeil ~4 px : n'y consacre aucun effort).
Rapport court dans `agents/iter_3/reports/<role>.md` (changé / imparfait / demandes). Hors périmètre : doigts, café, serveur, animation finale.

## 1. Vision (fixée)
Mila, ~24 ans, anime 3D : **tête ronde** (largeur 0.23-0.235 m, hauteur 0.245-0.25 m, H/L géométrique 1.04-1.08), grands yeux, petit nez, menton court arrondi.
Regard posé mi-clos, sourire en coin discret, tête légèrement inclinée. Pas de halo ni particules.
Palette sRGB : peau #F2C4A8, cheveux #6B4228, blouson #D9A21B, jean #2A3A63, baskets #ECE8E0, contour #2A1A2E.
**Ombre = `mix(base × 0.70, SHADOW_VIOLET, 0.35)`** avec SHADOW_VIOLET linéaire (0.28, 0.14, 0.42) pour tissus ; peau : constante rose-violet (0.55, 0.30, 0.45) (visage jamais gris/mauve froid).

## 2. Constat it.2 (images vues)
Bons : cadrage face propre ; marche contralatérale lisible ; palette lisible. Mauvais : rendu plastique sans cel/contour ; visage long, yeux petits
écartés ; bouche = 2 lèvres floues rigides, expression figée (f_003 ≈ f_008) ; épaules en « pastilles » et bras collés/rigides ; bas de jean laiteux et
évasé, chaussures minuscules, jambe arrière croisée en three_quarter f12 ; cheveux = bonnet lisse brillant.

## 3. Priorités
1. Toon (cel + contour). 2. Visage rond/grands yeux/regard. 3. Vraie bouche qui s'ouvre. 4. Épaules/bras/jean/chaussures propres. 5. Marche vérifiée.

## 4. Décisions structurelles
- **`studio/toon.py` écrit par le chef de projet AVANT le lancement des agents** (squelette fonctionnel, testé), puis **possédé par materials-stage** qui l'affine.
  Propriété : **materials-stage = 3 fichiers `toon.py` + `materials_outfit.py` + `stage.py`** (CONTRACT à mettre à jour : exception explicite). materials-skin = `materials_skin.py`.
  Les autres agents n'écrivent jamais dans toon.py ; ils l'importent avec `try/except` et loguent `[TOON-FALLBACK] <module>` si indisponible (fallback visible).
- **Cycles, pas EEVEE, pas Freestyle** (testés par le critique : Freestyle trace l'horizon, clignote ; coque inversée retenue). Cel = `Emission` pilotée par
  Lambert (`dot(Geometry.Normal, L)`, smoothstep largeur 0.02) contre une direction FIXE. Bruit nul ; ~5 s/image à 12 échantillons. Le perso ne reçoit aucune
  lumière/ombre de la scène (assumé ; ombre de fenêtre éventuelle plus tard). Le `.glb` n'aura pas de contour (assumé).
- **Contenu obligatoire de toon.py (spec pour le chef de projet)** :
  - `LIGHT_DIR = normalize(-0.45,-0.55,0.70)` (corps) ; `FACE_LIGHT_DIR = normalize(-0.15,-0.80,0.55)` avec seuil plus bas pour les labels `skin`/`hair` de la TÊTE
    (ombre = croissant sous menton/nez seulement, jamais de terminateur au milieu du visage, jamais sur l'oeil).
  - `cel(nt, color_socket, *, light_dir=None, thr=0.10, shadow_color=SHADOW_VIOLET, shadow_mix=0.35, shadow_mul=0.70) -> shader_socket`. Pas de rim en it.3
    (supprimé : 3e niveau) ; `rim` réservé à it.8 et restreint à `rim * (1 - lit)`.
  - `outline_material()` : **Backfacing = 1 → Transparent ; Backfacing = 0 → Emission #2A1A2E** (câblage inverse = personnage noir). Solidify : `use_flip_normals`,
    épaisseur NÉGATIVE, offset 1, `use_rim=False`, `material_offset=1` (2e slot matériau) ; modificateur nommé `Outline`, placé après Armature/Subsurf. Jamais de `modifier_apply`.
  - **Épaisseur dépendante de la caméra** : handler `render_pre` + `frame_change_pre` (idempotent : retire l'ancien avant d'enregistrer) réglant
    `thickness = px × distance_caméra / focale_px` (px ≈ 1.6 en 640x360, ×(hauteur/360) en HD) sur tous les `Outline` ; caméra = `bpy.context.scene.camera`. Sourcils ×0.6.
  - `apply_outlines(ctx)` : coque sur tout mesh de `ctx.meshes` **sauf** noms `Lid_*`, `LidRim_*`, `Eye_*`, `Mouth_*`, `Teeth_*`, `Tongue` et labels `eye|teeth|tongue|mouth_in`
    (exclusion par préfixe de nom ET label, car `shoe_sole`, `cloth_*` etc. sont nombreux). Appelée en fin de `stage.setup`.
- `materials_outfit.py` : **`SKIN_LABELS` += `mouth_in`** ET règle de sécurité : tout label qui n'est pas `cloth*|shoe*|accent*` est IGNORÉ (plus de conversion en cloth). Supprimer trame/bump/sheen du blouson et du jean (inutiles en émission).
- `stage.py` : `view_transform = "Standard"`, pas de look ; **denoiser désactivé** pour les rendus de test (vérifier que `render.py` ne le réactive pas, sinon le noter) ; DOF de la face cam off ou f/16.

## 5. Tâches (critères mesurables, réalistes)

### A. materials-stage (`toon.py`, `materials_outfit.py`, `stage.py`)
Affiner toon.py du chef de projet ; cel sur cloth/cloth_pants/cloth_shirt/shoe/shoe_sole/accent (semelle blanche nette, plus de corail visible hors accents voulus) ; items du §4.
Critères : full.png – blouson : jaune lit ≈ #D9A21B (±12 % par canal) ; ≤ 3 clusters de couleur sur le blouson (k-means) et < 10 % de pixels en dégradé ;
teinte d'ombre décalée vers le violet : **B_ombre/B_lumière ≥ 1.5 (linéaire) ou Δ teinte ≥ 25°** ; contour sombre visible sur >= 85 % du pourtour de silhouette en full.png (pixel < lum 0.2 à <= 2 px) ;
face.png : contour 1-2 px autour de la tête, aucun trait dans l'oeil ni sur les paupières ; pas de silhouette noire (test câblage).

### B. materials-skin (`materials_skin.py`)
Peau/cheveux/yeux/bouche en cel via `toon.cel` (tête : `FACE_LIGHT_DIR`) ; peau : ombre rose-violet ; **cheveux : 2 valeurs** (base + ombre de mèche, pas de bonnet lisse brillant) ;
yeux plats : sclère, iris 2 tons, pupille, 2 catchlights, **iris r 0.017, pupille r 0.0075** (globe r 0.028) ; sclère visible aux coins (>= 8 % de la largeur de l'oeil de chaque côté de l'iris) ;
labels `teeth` (blanc ombré violet), `tongue` (rose #D9707A, aplat), `mouth_in` (#4A1820) ; ne plante pas si `Mouth_Slit` absent ; conserve la lecture de `lip_upper`/`lip_lower`/`lipmask`.
Critères (face.png) : 2 catchlights blancs par oeil ; iris visible, sclère aux coins ; fente de bouche : ligne sombre (lum < 0.2) >= 30 px de large ; aucun reflet spéculaire sur la peau ; le côté droit du visage n'est pas coupé par une ombre (lum moyenne moitié gauche/moitié droite du visage >= 0.85).

### C. shapes-head (`shapes_head.py`)
Crâne rond **largeur 0.23-0.235 m, hauteur 0.245-0.25 m** (revoir le profil `KEYS`), menton court, petit nez. **`EYE_R = 0.028`, centres yeux x ±0.047, z ~1.672** (écart interne ≈ 1 largeur d'oeil), orbites adaptées.
Publier dans `ctx.landmarks` : eye_L/R, brow_*, mouth_corner_L/R, mouth_center, lip_upper, lip_lower, chin, **jaw_pivot, `jaw_max_angle = 0.25` (rad)**. **Conserver** vertex groups `lip_upper`, `lip_lower` et l'attribut `lipmask`.
Bouche : objets rigides sur `head` `Mouth_Cavity` (label mouth_in, poche ouverte vers l'avant), `Teeth_Up`, `Teeth_Lo`, `Tongue` (labels teeth/tongue) + ouverture réelle dans Head (boucle de lèvres ouverte) **si faisable ; fallback accepté** : Head fermé avec fente creusée (inset) + cavité visible par la fente, dents visibles seulement quand jaw_open > 0.2. Vérifier de côté qu'on ne voit pas à travers. `Mouth_Slit` supprimé.
Critères (face.png) : H/L de la tête (géométrie, sans cheveux) 1.04-1.08 ; largeur d'un oeil visible >= 21 % de la largeur du visage ; écart interne des yeux = 0.8-1.2 × largeur d'oeil ; aucune pénétration visible dents/lèvres aux frames 1, 12, 30.

### D. face-expressions (`face_expressions.py`)
Shape keys sur Head : `jaw_open`, `smile`, `smirk` (L > R), `pucker`, `wide`. **`jaw_open` : poids ≈ 1 sous la lèvre inférieure (z <= 1.57), 0 au-dessus de la lèvre supérieure (z >= 1.595), lisse entre ; rotation autour de `jaw_pivot` d'angle `jaw_max_angle`** (≈ 10-12 mm d'ouverture à 1.0 — l'it.2 ouvrait de 3 mm).
**Pas de rotation d'objet, pas de drivers de rotation** : `Teeth_Lo` et `Tongue` (et `Mouth_Cavity` si elle suit) reçoivent une shape key `jaw_open` construite avec LA MÊME fonction ; sa `value` est pilotée par un driver SINGLE_PROP lisant `Head.data.shape_keys.key_blocks["jaw_open"].value`. `jaw_open.value` de Head reste l'entrée unique (it.7 la pilotera par le son) ; les keyframes restent sur Head.
Repos : smile 0.35 + smirk 0.4 ; `smile` déplace les coins >= 5 mm à 1.0 et remonte le bas des yeux ; micro-variations lentes (amplitudes visibles : jaw_open 0.05-0.30 sur le cycle).
Critères (face.png, frames 1/12/30 + un test jaw_open = 0.5 en script) : hauteur d'ouverture de la fente >= 12 px à jaw_open 0.5 ; dents/lèvre inférieures bougent ensemble (écart <= 2 px) ; coin gauche >= 3 px plus haut que le droit au repos ; bouche différente d'une frame à l'autre (> 2 px de variation sur 3 frames).

### E. face-eyes (`face_eyes.py`)
`LID_R` selon globe `EYE_R = 0.028` ; **regard mi-clos : paupière sup. couvre ~25-30 % de l'iris**, paupière inf. relevée ; trait de cils noir via `LidRim` sur le bord supérieur (c'est lui, pas la coque, qui dessine le contour de paupière) ; sourcils bas, relâchés, un peu asymétriques, plus proches de l'oeil ; clignement conservé ; regard vers la caméra face ±2°.
Critères (face.png) : hauteur d'oeil visible / largeur 0.50-0.65 ; trait de cils continu (lum < 0.2) >= 80 % de la largeur de l'oeil ; distance oeil-sourcil <= 0.8 × hauteur de l'oeil ; sheet : clignement visible sur >= 1 frame sur 6.

### F. shapes-body (`shapes_body.py`)
Manches plus fines (rayon <= 0.045 m), **jour bras/torse >= 0.04 m** en vue de face ; **épaules sans « pastille »** : deltoïde lisse arrondi (priorité avant les contours) ; cou fin raccord tête plus large ; bas de jean droit (rayon cheville <= 1.10 × genou, plus de reflet évasé) ; chaussures >= 0.27 m de long, bout arrondi, semelle distincte, languette corail supprimée ; ctx.landmarks du cou à jour pour la tête élargie.
Stress : **3 images de pose extrême** (bras levé 90° devant, 70° latéral, repos) via script jetable, inspection visuelle (pas de mesure de section). Critères : full.png bras visiblement séparé du torse sans bosse circulaire à l'épaule ; three_quarter.png chaussure >= 28 px de long ; jean droit.

### G. anim-secondary (`anim_secondary.py`)
Mouvement lent et assuré mais **sans rigidité** : bras légèrement fléchi et décollé du torse (garder l'abduction ~-8°/+8°, coude plié), amplitudes de balancier -10 % (pas -20 %), `shoulder` x <= 2°, main détendue ; tête : inclinaison constante z ≈ 4°, menton -2°. **Ne PAS toucher les coefficients de contrat** hips -6°, spine +7°, chest +7°, neck y -4.5°, head y -3.5° (annulation de torsion) sans prévenir locomotion.
Critères : calcul sur 24 poses : upperarm x dans [-30°, +30°] ; torsion monde de la tête |y| <= 0.5° ; sheet : bras visiblement différents entre les 6 phases ; 3 images (frames 1/12/36) sans épaule étrange.

### H. anim-locomotion (`anim_locomotion.py`)
Vérification chiffrée (script jetable, sans rendu), **3 mesures seulement** : vitesse xy du pied au sol <= 0.004 m/image en appui ; pénétration sol <= 0.005 m ; saut de boucle f48→f1 <= 1°. Corriger ce qui échoue. **Jambe arrière jamais croisée devant l'avant, testé sur 3 frames** (three_quarter f12 était croisée) ; talon-pointe adapté à la chaussure plus longue (shapes-body).
Critères : tableau des 3 mesures dans le rapport ; three_quarter.png frames 1/12/30 sans jambe croisée ni genou inversé.

## 6. Interfaces partagées
- `EYE_R = 0.028` ; yeux x ±0.047, z ~1.672 ; iris 0.017 / pupille 0.0075 ; tête 0.23-0.235 × 0.245-0.25.
- Noms : Head, Eye_L/R, Lid_L/R, LidRim_L/R, Brow_L/R, Mouth_Cavity, Teeth_Up, Teeth_Lo, Tongue. Shape keys Head : jaw_open, smile, smirk, pucker, wide. Labels : skin, hair, eye, teeth, tongue, mouth_in, cloth*, shoe*, accent*.
- `jaw_pivot`, `jaw_max_angle` dans `ctx.landmarks` (shapes-head → face-expressions). Ordre pipeline inchangé.
- Dépendances : toon.py livré par le chef de projet avant le lancement ; shapes-head publie landmarks + objets bouche tôt (face-expressions en dépend) ; fallbacks documentés dans les rapports.

## 7. Réponse au critique
- Câblage coque (Backfacing) : **retenu**, écrit noir sur blanc (§4) ; coque seule, Freestyle/Line Art/EEVEE **rejetés** (raisons du critique).
- Épaisseur dépendante de la caméra (handler render_pre) : **retenu**, idempotent.
- Ombre en multiplication impossible : **retenu** → mix vers constante violette ; critère B/R ≥ 0.9 **remplacé** par B_ombre/B_lumière ≥ 1.5 ou Δ teinte ≥ 25°.
- Terminateur dur sur le visage : **retenu** → `FACE_LIGHT_DIR` + seuil bas pour la tête ; peau en rose-violet.
- Freestyle écarté, denoiser et DOF face cam : **retenu** (denoise off en test, DOF off/f16).
- Exclusions Lid*/LidRim*/Mouth*/Teeth*/Eye* de la coque, sourcils ×0.6 : **retenu**, par préfixe de nom ET label.
- Bug `mouth_in` hors SKIN_LABELS : **retenu**, plus règle d'ignorance des labels non cloth/shoe/accent.
- Propriété de 3 fichiers : **retenu** (materials-stage), CONTRACT à amender par le chef de projet ; toon.py de base écrit AVANT le lancement : **retenu** (supprime la dépendance croisée).
- Fallback d'import visible `[TOON-FALLBACK]` : **retenu**.
- Pivot de mâchoire / drivers de rotation d'objet : **retenu** → shape keys `jaw_open` partagées + driver sur la valeur ; poids ≈ 1 sous la lèvre inférieure, `jaw_max_angle` publié ; ouverture réelle dans Head avec fallback inset+cavité : **retenu** ; conservation de `lip_upper/lip_lower/lipmask` : **retenu**.
- Chiffres incohérents (0.25 m / 0.205 / H/L / EYE_R / écart yeux) : **retenu** → largeur 0.23-0.235, hauteur 0.245-0.25, EYE_R 0.028, yeux ±0.047, sclère visible aux coins.
- Critères en px seulement sur face.png ; chaussure mesurée en three_quarter : **retenu**.
- Mesure « 2 plateaux » fragile : **retenu** → ≤ 3 clusters, < 10 % de dégradé ; trame/bump du tissu supprimés : **retenu**.
- Rim : **retenu** → supprimé en it.3 (restreint à l'ombre en it.8).
- Section d'aisselle chiffrée : **retenu** (remplacée par 3 images de pose). Tableau locomotion à 8 mesures : **retenu** → 3 mesures.
- Amplitudes -20 % risquent « robot » : **retenu** partiellement (-10 %, bras fléchi décollé) ; coefficients de contrat figés : **retenu**.
- Cheveux « bonnet » : **retenu** (2 valeurs, materials-skin). Épaules en pastilles, jambe croisée, jean laiteux : **retenus** (shapes-body, locomotion, gain du cel).
- Perfectionnisme (catchlights fins, langue, dents au millimètre) : **retenu** → effort limité à face.png, langue = aplat rose. Ombre portée du décor sur Mila et `.glb` sans contour : **acceptés**, reportés (it.5-8).
