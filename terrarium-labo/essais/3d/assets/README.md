# Modèles 3D humains gratuits : évaluation (2 déc. 2026)

Rendus de contrôle 540x960 dans `renders/` (three.js r149, swiftshader). Outils : `outils/view.html` (page de rendu, à servir en http local), `outils/shot.js` (Playwright), `outils/fbx2glb_rocketbox.py` (bpy : FBX + textures TGA -> GLB, morph targets conservés).

## Recommandations
- **Meilleure piste réaliste : Microsoft Rocketbox « Business_Male_01 »** (MIT). Visage réaliste, costume cravate, 15 visèmes Oculus + 52 ARKit (+ 30 Vive) = 175 morph targets, squelette Bip01 (81 os), 3925 sommets (« hipoly »), mains et yeux. Rendu : niveau PS3/début PS4, nettement mieux qu'un buste procédural. Défauts : cheveux en cartes grossières (alpha de `opacity` non branché dans le GLB, à corriger), peau un peu plate, pas de costume rayé (textures 2048 à repeindre : la texture `m005_body_color` se retouche, UV propres), proportions un peu « mannequin » de face.
- **Meilleure piste stylisée : avatars Ready Player Me / VRoid** (look cartoon, très robustes) ; voir limites de licence ci-dessous. Aucun candidat stylisé n'a le rendu « cinématique ».
- Honnêtement : rien de libre n'atteint Yakuza/FF « charismatique anguleux » sans retouche artistique ; Rocketbox + retouche de texture/cheveux dans Blender est la seule base qui s'en approche.

## Classement
| Candidat | Visage | Rig | Visèmes/blendshapes | Animations | Licence / attribution | Intégration |
|---|---|---|---|---|---|---|
| Rocketbox Business_Male_01..07 (`models/Business_Male_01_rocketbox.glb`, 16 Mo) | bon, réaliste, homme adulte | Bip01 complet | 15 visèmes + 52 ARKit (noms `AA_VI_10_aa`, `AK_25_JawOpen`...) | 417 FBX dans le dépôt (chemin non trouvé par raw ; squelette Bip01, retarget nécessaire) ; sinon idle procédural (respiration, clignement via `AK_09/10`) | **MIT**, garder la notice Microsoft ; citer Gonzalez-Franco et al. 2020 par courtoisie | moyen : conversion bpy faite, renommer les morphs si voulu |
| MPFB / MakeHuman `mpfb.glb` (TalkingHead, 37 Mo, URL seule) | moyen, féminin par défaut, peau claire | oui | ARKit + visèmes (66) | aucune | **CC0** | bon si on régénère un homme avec MPFB dans bpy (add-on non testé) |
| Avaturn `avaturn.glb` (TalkingHead) | bon, peau photo (femme) | oui | 72 morphs | aucune | non précisée : à éviter en prod | facile mais licence floue |
| RPM `readyplayer.me.glb` (three.js, 1,8 Mo) : homme moustachu chapeau | cartoon | oui | 2 seulement (mouthOpen, mouthSmile) | aucune | RPM : CC BY-NC 4.0 (non commercial) | facile, pas réaliste |
| RPM complet (wass08/r3f-virtual-girlfriend-frontend, femme) | stylisé | oui | 67 (ARKit + visèmes) | aucune | RPM CC BY-NC | facile, NC = risqué monétisation |
| VRoid AvatarSample_B (madjin/vrm-samples, 15 Mo) | anime | oui | 56 (VRM) | aucune | conditions VRoid (usage libre sous conditions, pas CC) | MToon non géré en r149 sans three-vrm |
| three.js `facecap.glb` (0,3 Mo) | capture faciale réaliste (tête seule) | non | 52 ARKit + animation | oui (visage) | exemple three.js, licence d'asset non vérifiée | meshopt+KTX2 requis (non rendu ici) |
| `LeePerrySmith.glb` (0,4 Mo) | scan réaliste très détaillé, tête nue | non | aucun | non | CC BY 3.0 Lee Perry-Smith (attribution exigée) | utile en référence de modélisation seulement |
| Xbot / Michelle / Soldier (three.js) | corps seulement / mannequin | oui (Mixamo) | aucun | Xbot : idle, agree, headShake... | Mixamo/Adobe : pas CC, usage libre mais revente d'assets interdite | bon pour animations de test uniquement |

## Blender en module Python
Oui : `python3 -m venv /tmp/venv-assets && pip install bpy` installe **bpy 5.3.0** (roue cp313, ~430 Mo) ; testé : import FBX, matériaux, export GLB avec morph targets OK (`outils/fbx2glb_rocketbox.py`).

## Pistes suivantes
1. Chemin des animations Rocketbox (`Assets/Animations/...`) à retrouver (non listable via raw) ; sinon retarget Xbot->Bip01 ou animation procédurale.
2. Dans bpy : repeindre le costume rayé (texture body), brancher l'alpha des cheveux, durcir le modelé (normal map), éclairage 3 points avec rim.
3. Brancher les visèmes sur la piste audio (table phonème -> `AA_VI_*`).
