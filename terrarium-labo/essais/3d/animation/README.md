# Moteur d'animation 3D des personnages (Rocketbox, three.js r149)

Fait jouer des avatars Microsoft Rocketbox « Business_Male » (GLB, squelette `Bip01`, 175 morph targets) à partir de `videos/dialogues/<id>/anim.json` (visage, tête, regard, générés par `scripts/anim-voix.py`) et d'une bibliothèque de gestes procéduraux. Rendu CPU (chromium + swiftshader), déterministe : la pose à l'instant `t` ne dépend que de `t`.

## Fichiers
| Fichier | Rôle |
|---|---|
| `rig-animator.js` | Module (script classique, global `RigAnimator`) : charge le GLB, mappe les canaux, FK/IK, gestes. |
| `gestes.json` | Bibliothèque de gestes (`gestes`) + planning par réplique (`planning`). Éditable à la main. |
| `demo.html` / `demo.js` | Page de démonstration : décor sommaire (bureau, mur dégradé, 3 lumières) ; modes `solo`, `cote`, `cc`. |
| `rendre.js` | Runner Node/Playwright (serveur http local intégré, ffmpeg pour l'audio). |
| `construire-gltfloader.js` → `vendor/GLTFLoader.classic.js` | Convertit le `GLTFLoader` (jsm) de three r149 en script classique, pour cohabiter avec `three.min.js` et le global `THREE` des modules de `../rendu/`. |
| `controle/` | Rendus de contrôle (PNG, MP4). |

## Utilisation
```
cd essais/3d/animation          (toujours : taskset -c 0,1 pour rester à 2 coeurs)
node rendre.js image   --mode solo --perso M --t 6.4 --out f.png
node rendre.js geste   --geste explique [--miroir] --out g.png        # 4 étapes d'un geste (--fr 0,0.3,0.6,0.95)
node rendre.js planche --mode solo --perso M --camera visage --ts 0.4,14.13 --out p.png
node rendre.js clip    --mode solo --perso M --ligne 7 --out clip.mp4  # 540x960 par défaut ; --w 1080 --h 1920 pour la finale
node rendre.js clip    --mode cc|cote --t0 11.3 --duree 7.4 --out trio.mp4
node rendre.js bench   --w 1080 --h 1920
```
Options : `--dialogue <id>` (défaut `amis-legumes-hb`), `--audio tout|perso|non`, `--camera portrait|visage|plan|profil`, `--glbM/--glbO/--glbL chemin`, `--bande px` (hauteur des trois panneaux du mode `cote`).
Modes : `solo` = un personnage plein cadre ; `cote` = trois panneaux côte à côte (le locuteur est éclairé, les autres assombris) dans la bande du haut, comme `scripts/dialogue-haut-bas.js` (le reste de l'image est laissé à un décor) ; `cc` = champ/contre-champ : un plan sur le locuteur, coupe à chaque réplique, léger travelling avant, caméra de 3/4.
Les GLB sont cherchés dans `essais/3d/personnages/{michael,onyx,lewis}.glb`, sinon `assets/models/Business_Male_01_rocketbox.glb` (c'est le cas tant que les trois GLB finaux n'existent pas : les trois personnages sont alors identiques).

## API du module
```js
const rig = await RigAnimator.charger(url, { graine: 1 });   // options : voir RigAnimator.DEFAUTS
rig.definirGestes(gestesJson).regler(anim.personnages.M, anim.fps);
rig.planifier([{ t: 3.4, geste: 'explique', k: 1, dur: 2, miroir: false }]);   // t sur la timeline de anim.json
scene.add(rig.groupe);      // repère : y haut, regarde +z ; assis, bassin à 0,50 m, bureau à y = 0,75
rig.poser(t);               // à appeler avant chaque rendu
```
`rig.groupe.position/rotation.y` placent le personnage ; ne pas le mettre à l'échelle non uniformément.

## Canaux anim.json -> morph targets
Les morphs sont repérés par nom sans numéro (`AK_JawOpen`, `AA_aa`…) : le renommage/renumérotation des GLB finaux ne casse rien tant que les préfixes et noms sont gardés. Table `RigAnimator.MAP_MORPHS` ; gains entre parenthèses.

| Canal | Morphs |
|---|---|
| jawOpen | AK_JawOpen (1), AA_aa (0,22) ; atténué de 60 % de mouthClose |
| mouthClose | AK_MouthClose (1), AK_MouthPress L/R (0,3) |
| mouthFunnel / mouthPucker | AK_MouthFunnel (1) + AA_O (0,2) / AK_MouthPucker (1) + AA_U (0,25) |
| mouthSmile | AK_MouthSmile L/R (1), AK_CheekSquint L/R (0,35) |
| mouthStretch | AK_MouthStretch L/R (1), AA_I (0,15) |
| lowerLipDown / upperLipUp | AK_MouthLowerDown L/R / AK_MouthUpperUp L/R |
| mouthRollLower, tongueOut (0,5), mouthFrown | AK_MouthRollLower, AK_TongueOut, AK_MouthFrown L/R |
| browInnerUp / browOuterUp / browDown | AK_BrowInnerUp / AK_BrowOuterUp L/R / AK_BrowDown L/R |
| eyeBlink / eyeSquint / eyeWide | AK_EyeBlink / EyeSquint / EyeWide L/R |
| tete {rx,ry,rz} | 65 % os `Head`, 35 % os `Neck` (rx>0 vers le bas, ry>0 vers la droite de l'écran, rz>0 roulis horaire) |
| regard {x,y} | os `Eye` L/R : ±24° en lacet, ±14° en tangage (option `regardMorph` pour les morphs `AK_EyeLook*`, désactivée) |
| respiration | amplitude de la respiration thoracique (omoplates + torse) |

Contrôle de profil (`controle/profil.png`) : avant-bras et poignets au-dessus du plan du bureau, sans pénétration visible.

Les 30 « Vive », `SR_*`, `HB_*` et `AU_*` ne sont pas utilisés.

## Corps
Tout est recalculé à chaque image depuis le repos : (1) pose assise en FK (cuisses horizontales, mollets verticaux ; le modèle est descendu de 0,395 m) ; (2) FK des canaux (dos, buste, torse, cou, tête, épaules, yeux), chacun filtré par un **ressort critique amorti** (raideur 9 à 18 rad/s ; les yeux 70) ; l'état des ressorts est reconstruit depuis `t - 1,3 s` quand on saute dans le temps, donc un rendu image seule est identique à un rendu séquentiel ; (3) **IK analytique à deux os** pour chaque bras (poignet cible = « mains jointes » + décalages des gestes, pôle du coude réglable, coude relevé s'il passerait sous le plan du bureau, plan à `tableY`) ; orientation de la main en FK ; (4) doigts : courbure autour de l'axe local z. Les rotations FK sont exprimées dans le repère du personnage et conjuguées par le repos de l'os parent, donc indépendantes des axes bizarres de Bip01.
Au repos : respiration (4,4 s, épaules, torse), balancement lent du dos, micro-mouvements de tête et des mains (bruit déterministe, graine par personnage), plus la tête/le regard de `anim.json`.

## Gestes
`gestes.json` → `gestes` : `{ "nom": { "dur": s, "pistes": { canal: [[t, v...], ...] } } }`. Interpolation lissée (smoothstep) entre clés ; avant/après, la valeur est tenue (finir sur zéro) ; `t` négatif = compté depuis la fin (permet d'étirer un geste tenu avec `dur` dans le planning). Canaux de piste (angles en degrés, repère personnage : +x = vers l'avant, +y = tourne à sa gauche, +z = roule vers sa gauche ; distances en m : x = sa gauche, y = haut, z = devant) :
- FK 3 valeurs : `dos` `buste` `torse` `cou` `tete` `epauleG` `epauleD` (G = gauche du personnage = droite de l'écran) ;
- IK 3 valeurs : `mainG` `mainD` (décalage du poignet depuis la position « mains jointes » : G (0,03 ; 0,80 ; 0,30), D (-0,03 ; 0,79 ; 0,31)), `coudeG` `coudeD` (décalage du pôle du coude, ×4), `poignetG` `poignetD` (rotation de la main) ;
- scalaires : `doigtsG/D`, `pouceG/D` (courbure), `sourire`, `sourcilsH`, `sourcilsB` ; `regard` [x,y].
Bibliothèque : `hochement`, `hochement_lent`, `haussement` (épaules + paumes + sourcils), `explique` (main qui explique, 2 temps), `manchette` (la main droite rajuste le poignet gauche, regard baissé), `menton`, `penche` (se pencher en avant, tenu), `redresse`, `croise_bras` (tenu, décroise à la fin), `poitrine` (main sur la poitrine), `incline` (tête penchée, doute), `sourire`. Tous acceptent `"miroir": true` (échange G/D).

**Ajouter un geste** : copier un geste voisin dans `gestes`, changer les pistes, puis tester : `node rendre.js geste --geste mon_geste --out g.png` (4 étapes) ; l'ajouter au `planning`.
**Planning** : `planning["<id dialogue>"]["<n° réplique>"]["M|O|L"] = [{ "geste": "explique", "at": 0.9, "k": 1, "dur": 2, "miroir": false }]` ; `at` en secondes depuis le début de la réplique (ou `atPct` 0..1 de sa durée). Les gestes d'un personnage qui n'est pas le locuteur sont des réactions d'écoute. Un geste de main qui chevauche un autre geste de la même main s'additionne : les éviter.

## Temps par image (2 coeurs, swiftshader, anti-crénelage MSAA du navigateur + 1 ombre portée 1024)
| Cas | Animation | Rendu | + capture PNG |
|---|---|---|---|
| solo 540x960 | 1 ms | ~750 ms | ~40 ms |
| solo 1080x1920 | 1,4 ms | ~1 340 ms | ~76 ms |
| cote 1080x1920 (3 panneaux dans la moitié haute) | 20-50 ms | ~3 600 ms | idem |
Soit pour 1 min de vidéo (1 800 images) : environ 40 min en solo 1080x1920, 1 h 50 min en `cote`. Le coût est entièrement dans le rendu logiciel (le moteur d'animation est négligeable).

## Contrôles effectués
Voir `controle/` : `visage-1.png` (repos / bouche ouverte sur « aa » / fermée sur « mm » / clignement / sourcils), `g-*.png` (gestes en 4 étapes), `planche-clip-M-l7.png`, `cote-1080.png`, `cc.png`, MP4.

## Limites et défauts connus (honnêtement)
- Le décor est volontairement sommaire (non branché sur `../rendu/` : leur bureau vitré a des mannequins debout et son propre placement ; il faudra poser `rig.groupe` à la place des mannequins, assis à 0,50 m, et appeler `rig.poser(t)` dans leur `dec.update`, `RigAnimator` n'ayant besoin que du global `THREE` et de `THREE.GLTFLoader`).
- Les trois personnages sont le même modèle tant que `personnages/*.glb` n'existent pas. Cheveux : cartes grossières, alpha non branché (défaut du GLB source).
- Mains « jointes » : les mains sont rapprochées, doigts légèrement repliés, mais **pas entrelacées** : les doigts ne sont pas posés en IK, ils se chevauchent seulement. Pas de contact réel mains-bureau (le poignet est à 4-5 cm au-dessus du plan, pas de test de collision sur les doigts).
- IK sans torsion : l'avant-bras garde la torsion du repos, d'où un léger « papier de bonbon » au poignet sur les gestes où la main tourne beaucoup (`menton`, `poitrine`). Pas de collision bras/torse : `croise_bras` est réglé à l'œil pour ne pas traverser la veste, et les avant-bras se croisent sans se coller.
- Les amplitudes de gestes (surtout épaules, penché) sont subtiles : les vêtements du modèle se déforment peu.
- Regard : les paupières ne suivent pas le regard vers le bas (pas de `LidDroop` automatique).
- Les gestes ne tiennent pas compte de la prosodie (seulement du planning écrit à la main, par réplique).
- Le mode `cote` laisse la moitié basse vide (à remplir par un décor).
