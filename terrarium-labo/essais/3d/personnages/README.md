# Personnages 3D jouables : Michael, Onyx, Lewis (Rocketbox)

GLB prêts à animer : `michael.glb` (8,6 Mo), `onyx.glb` (7,2 Mo), `lewis.glb` (8,7 Mo). Page de contrôle : `controle.html`. Rendus 540x960 et montages : `rendus/`.

## Licence et attribution (à conserver)
Base : avatars **Microsoft Rocketbox** (Business_Male_01, _03, _05), licence **MIT**, (c) 2020 Microsoft ; texte dans `LICENSE-Rocketbox-MIT.txt`. Citation de courtoisie : Gonzalez-Franco et al., « The Rocketbox Library and the Utility of Freely Available Rigged Avatars », 2020. La mention est aussi dans `asset.copyright` de chaque GLB. Textures repeintes, accessoires et poses : ce dépôt.

## Choix des bases (les 7 Business_Male examinés)
| Perso | Base | Raison |
|---|---|---|
| Michael | BM01 (m005) | cheveux mi-longs ondulés, volume : repeints en blond |
| Onyx | BM05 (m016) | peau mate, cheveux bruns courts, bouc déjà peint (barbe de 3 jours ajoutée) |
| Lewis | BM03 (m020) | peau claire, yeux clairs, cheveux plaqués : repeints en blanc argenté |
Écartés : BM02 (asiatique), BM04 et BM07 (chauves, BM07 âgé), BM06 (cheveux courts, chemise blanche).

## Contenu des GLB
- Squelette `Bip01` (81 os, noms Rocketbox inchangés), **175 morph targets Rocketbox** (`AA_VI_00..14`, `AK_01..52`, `AU_*`, `SR_*`, `_Neutral`), portés par chaque primitive du maillage (corps/tête, yeux, cartes de cheveux ; 3 ou 4 primitives : mettre les influences sur tous les `Mesh` skinnés, comme dans `controle.html`).
- Matériaux PBR : `body` (costume rayé, chemise, cravate, mains), `head` (peau repeinte, rougeur des joues, pores en normale, barbe pour Onyx), `eye` (cornée brillante : rugosité 0,06 + clearcoat), `hair_cards` (alpha MASK, seuil 0,38, double face), cartes de rugosité (G) par zone.
- Accessoires skinnés : montre au poignet gauche (os `Bip01 L Forearm`), pochette (`Bip01 Spine2`), lunettes fines + verres (Lewis, os `Bip01 Head`).
- Animations (une pose, 2 images) : **`Assis`** (derrière un bureau, bureau à placer à y=0,735 m, bord à z=-0,12 ; avant-bras vers l'avant, mains croisées au centre) et **`Repos`** (debout, bras le long du corps). Pose de repos du squelette dans le fichier : bras en A.
- Lecture : `mixer.clipAction(gltf.animations.find(a=>a.name==='Assis')).play()`. Axes : Y haut, face vers +Z. Unité : mètre, hauteur de tête assis ≈ 1,16 m.

## Reproduire
```
python3 -m venv /tmp/venv-assets && /tmp/venv-assets/bin/pip install bpy numpy pillow
src/telecharger.sh        # FBX + TGA Rocketbox -> /tmp/w/rb2 (raw.githubusercontent.com)
src/construire.sh         # textures.py -> build.py (bpy) -> glb_patch.py ; sortie : ./{michael,onyx,lewis}.glb
cd ../../..   # racine terrarium-labo
python3 -m http.server 8791 & node essais/3d/personnages/outils/rendus.js   # rendus/ (Playwright, swiftshader)
```
- `src/textures.py` : repeint numpy/PIL (rayures, cravates à pois/twill, chemise, gilet de Lewis, cheveux, peau, barbe, iris, normales). `src/islands/*.json` : îlots UV (générés par `src/islands_dump.py`, bpy) qui servent de masques.
- `src/build.py` : matériaux, yeux, accessoires, poses (`src/pose.py`, cinématique par directions de segments + IK deux os). Poses réglables par JSON : variable `POSE_JSON` (`{"seated":{"wrist_y":-0.3,...}}`).
- `src/glb_patch.py` : alpha des cheveux, double face, licence.
- `outils/view.html` + `outils/shot.js` : visionneuse de débogage (caméra libre).
- three.js r149 : le chargeur glTF n'existe qu'en ES module (`examples/jsm`) ; pas de build global.

## Limites franches (ce qui reste raté)
- **Cheveux** : cartes + volume peint, Michael n'est pas bouclé (ondulé, un peu « casque ») ; Onyx a une coupe très courte, pas la coiffure volumineuse du portrait ; reflets de cheveux plastiques.
- **Visages** : réalistes mais « génériques » ; pas l'expression dure des portraits (arcades, regard noir) : à obtenir avec `AK_01/02` (sourcils bas) + `AK_19/20` (plissement). Yeux un peu écarquillés au neutre.
- **Carrure** : les Rocketbox sont plus fins que les portraits « musclés » ; pas d'élargissement des épaules.
- **Costume** : rayures plaquées par l'UV, en chevrons au coude et sur les manches ; revers sans surpiqûres ; plis de tissu hérités de la texture d'origine ; manchettes de Lewis en dents de scie.
- **Mains** : jointes par superposition rigide (doigts en V, pas entrelacés).
- **Peau** : pas de vraie sous-diffusion (rougeur peinte seulement) ; rendu « jeu PS3 tardif » plutôt que « cinématique ».
- Cravate étroite pour Onyx (géométrie d'origine) ; la montre est posée sur la manche, pas sur la manchette.
- Poids : le gros du fichier = les 175 morph targets (≈ 5 Mo) ; textures 2048 (couleur/normales), 1024 (rugosité, cartes de cheveux).
