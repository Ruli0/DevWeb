# Workflow – animer des personnages 3D (rendu de qualité maximale)

Principe : **un format d'échange unique (glTF/GLB)**, **Blender/Cycles en ligne de commande** pour le rendu final,
**Three.js** pour l'aperçu temps réel dans le navigateur. Tout est scripté : même entrée = même image.

```
 ┌────────────┐   ┌─────────────┐   ┌──────────────┐   ┌───────────────┐   ┌───────────┐
 │ 1 Personnage│ → │ 2 Animation │ → │ 3 Aperçu web │ → │ 4 Rendu Cycles│ → │ 5 QA + export│
 │  (.glb)    │   │ (mocap/clé) │   │  viewer/     │   │ render.py     │   │ qa.py, mp4/mov│
 └────────────┘   └─────────────┘   └──────────────┘   └───────────────┘   └───────────┘
```

## 0. Installation (une fois)

```bash
cd 3d && make setup        # crée .venv + installe bpy (Blender 5.x en module Python), numpy, Pillow
```
Prérequis : Python 3.13, `ffmpeg`. Un GPU (OptiX/CUDA/HIP/Metal) est détecté automatiquement ; sinon CPU
(le rendu final 4K est alors lent : prévoir un GPU ou un service de rendu).

## 1. Personnage – la qualité part d'ici

Le rendu ne peut pas être meilleur que le modèle. Sources, par ordre de qualité :

| Source | Usage | Remarques |
|---|---|---|
| Modèle sur mesure (Blender, ZBrush → retopo) | projet « parfait » | contrôle total, PBR 4K |
| Ready Player Me / VRoid / MetaHuman (export) | rapide, humanoïdes | vérifier licence ; rig standard |
| Mixamo (auto-rig) | personnage statique → rig + animations | rig « mixamorig:* » compatible avec ses animations |
| Sketchfab (CC0/CC-BY) | décors, props, créatures | vérifier licence |

**Checklist modèle** (à valider avant d'animer) : échelle en mètres, pieds à Z=0, ~15–60k triangles pour un humain,
textures PBR (BaseColor, Normal, Roughness/Metal, AO), normales correctes, **rig humanoïde** avec poids de peau propres
(plier coudes/genoux/épaules : pas d'écrasement), blendshapes visage si besoin.
Export : **GLB** (`Y+ up`, `+Apply Modifiers`, animations incluses) dans `assets/characters/`.

## 2. Animation

Choisir selon le besoin :

1. **Bibliothèque mocap** (Mixamo, Rokoko, Truebones) → `assets/animations/*.glb`. Le plus rapide et le plus naturel.
   `render.py --anim` applique l'action si les **noms d'os sont identiques** (sinon un avertissement s'affiche).
2. **Mocap maison** : vidéo → mocap (Move.ai, Rokoko Vision, DeepMotion, ou MediaPipe + retarget), ou combinaison de capteurs.
3. **Keyframes à la main** dans Blender (pose-to-pose, courbes dans le Graph Editor) : indispensable pour
   le jeu d'acteur, les poses fortes et les mouvements stylisés.
4. **Retarget** (rigs différents) : Blender + addon *Rokoko Studio Live* / *Auto-Rig Pro* / *Blender Animation Retargeting*.
   Sauvegarder le résultat dans le `.glb` du personnage, pas à la volée.

**Nettoyage obligatoire** avant rendu : pieds qui glissent (foot lock/IK), interpénétrations bras/corps,
boucles de cycle (première frame = dernière), jitter (filtre Euler / simplifier courbes), 24 fps (cinéma) ou 30/60 (web).

## 3. Aperçu temps réel (itération rapide)

```bash
cd 3d && make viewer       # puis http://localhost:8000/viewer/
```
Choisir personnage / clip, vitesse, squelette visible. Ajouter vos `.glb` à la liste `CHARACTERS` du fichier
`viewer/index.html`. Sert à valider **le mouvement**, pas le rendu final.

## 4. Rendu – 3 niveaux, mêmes réglages de scène

| Commande | Résolution | Échantillons | Quand |
|---|---|---|---|
| `make draft` | 960×540, 1 image | 32 | cadrage, lumière, pose |
| `make review` | 1280×720, anim. complète | 64 | timing / mouvement |
| `make final` | 3840×2160, anim. complète | 512 + denoise + motion blur | livraison |

```bash
make draft  CHAR=assets/characters/hero.glb NAME=hero
make review CHAR=assets/characters/hero.glb ANIM=assets/animations/run.glb NAME=hero_run
make final  CHAR=assets/characters/hero.glb ANIM=assets/animations/run.glb NAME=hero_run
```
Options de `pipeline/render.py` : `--hdri fichier.hdr` (éclairage image réel), `--lens 85` (portrait),
`--azimuth/--elevation` (angle), `--turntable` (tour à 360° pour vérifier modèle/shaders), `--res 1920x1080`,
`--save-blend` (ouvre le résultat dans Blender pour retoucher).

**Ce qui fait la qualité (déjà réglé dans le script)**
- **Cycles path tracing** + débruitage **OpenImageDenoise**, échantillonnage adaptatif, bruit *fixe* d'une image à l'autre (pas de scintillement).
- Éclairage **3 points** (key chaude / fill froide / rim) proportionné à la taille du sujet, ou **HDRI**.
- **Color management AgX** (hautes lumières douces, pas d'écrêtage), PNG 16 bits en final, filtre anti-aliasing 1.5 px.
- **Motion blur** et légère **profondeur de champ** (f/8) en final ; sol *shadow catcher* sur fond dégradé continu.
- Fireflies limités (clamp indirect, caustiques off).
- Export **H.264 CRF 14** + **master ProRes 422 HQ** (étalonnage/montage).

## 5. QA automatique (`pipeline/qa.py`, lancé par chaque `make`)

Échoue si : séquence discontinue, image noire, > 8 % de pixels brûlés, NaN, fireflies, saut visuel entre deux images.
Revue humaine en plus, sur la checklist : glissement des pieds, interpénétrations, yeux/regard, cheveux/vêtements,
bords de textures, cohérence de l'ombre, boucle d'animation.

## 6. Pour aller encore plus loin

- **Humains photoréalistes** : MetaHuman / Character Creator + shaders peau SSS, grooming cheveux (Blender hair curves).
- **Simulation** vêtements/cheveux (Blender cloth) *bakée* avant rendu.
- **Compositing** : passes (AO, Z, cryptomatte) + étalonnage DaVinci ; grain léger et halation pour le « filmique ».
- **Rendu distribué** : découper `--frames` par machine / service cloud (le script est déterministe).
- **Livraison web** : `gltf-transform optimize` (Draco/KTX2/meshopt) pour garder le temps réel léger.

## Arborescence

```
3d/
├─ assets/characters/   *.glb   (CesiumMan, Fox = exemples glTF-Sample-Assets Khronos, licences sur leur dépôt)
├─ assets/animations/   *.glb   (mocap / clips partagés)
├─ assets/hdri/         *.hdr
├─ pipeline/render.py   rendu Blender headless (presets draft/review/final)
├─ pipeline/qa.py       contrôles qualité
├─ viewer/index.html    aperçu Three.js
├─ out/                 (ignoré par git) images, mp4, master ProRes, meta.json
└─ Makefile
```
