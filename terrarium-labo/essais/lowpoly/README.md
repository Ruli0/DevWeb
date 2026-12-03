# lowpoly : dialogue « amis-legumes » en style PS1 / low poly (three.js seul, sans Blender)

Livrable : `lowpoly-plage-final.mp4` (1080x1920, 30 i/s, 40,2 s, voix + sous-titres jaunes + sound design plage), `couverture-lowpoly.png`, `planche-comparative.png` (3 images). MP4 non committés.

## Commandes
```
node plan.js                                                     # plan.json (poses, caméras, bouche) + coupes.json
node rendre.js planche --ts 1,10,29.7,39.9 --out p.png           # planche de validation (x2)
node rendre.js tout --dir /tmp/lp/fr --procs 2 --cpus 0,1        # 1206 images 270x480 : 12 s (2 processus)
bash assembler.sh /tmp/lp/fr                                     # x4 nearest -> sous-titres -> sound-design -> final (~1 min)
```
Temps mesurés : rendu 12 s, assemblage 65 s. Options de look : `--opts '{"levels":[20,24,20],"dither":1,"grid":0.5,"aff":0.8,"gags":0}'` (palette par canal, amplitude du tramage, finesse de la grille de snapping, texture affine, accessoire de Lewis).

## Contenu
- `lowpoly.js` : moteur. Rendu interne 270x480, vertex snapping (grille écran), texture affine mélangée, éclairage par sommet par paliers, textures 64x64 nearest peintes au canvas (costume à rayures, revers, cravate à pois, visage), post : palette ~5 bits + tramage Bayer 8x8. Persos : 514 à 638 triangles (boîtes biseautées torse/tête, bras en 2 segments par cinématique inverse). Visage : 7 états de bouche pilotés par `anim.json` (jawOpen / mouthSmile / funnel / blink), sourcils selon l'émotion de la réplique, sourire dents blanches final.
- Poses (`POSES`) : rest, joined, explain, explain2, chin, shrug, crossed, lean, point, chest, proud ; une (ou deux) par réplique dans `CHOREO` de `plan.js`, transition en 3 paliers.
- Décor : ciel en bandes, soleil pixelisé, mer en 5 plans défilants + reflet, sable/écume, 4 palmiers en blocs, 3 parasols, guirlandes clignotantes, comptoir en bois.
- Montage : un plan par réplique, coupe 0,13 s avant la voix, entrées une par une (Onyx 2,95 s, Lewis 28,84 s : monte de derrière le comptoir par paliers), coup de caméra à 28,97 s, plan final trio à 36,7 s avec étincelles, image figée à 39,6 s.

## Changer
- Dialogue : `DIALOGUE=<id> node plan.js` (anim.json + JSON dans videos/dialogues), puis réécrire `CHOREO` (poses par réplique). Personnage : `SPEC` dans `lowpoly.js` (couleurs, cheveux dans `buildChar`). Décor : `buildDecor` (couleurs du ciel dans `skyTex`).
- Gag ajouté sans demander : brin de blé dans la bouche de Lewis (« I'm a farmer »). Retrait : `--opts '{"gags":0}'`.

## Honnêteté : ce qui reste faible
- Le charme PS1 est là (tramage, grille, visages carrés, rythme lent), mais les visages sont génériques : on reconnaît chacun par les cheveux/costume, pas par la ressemblance.
- Michael a un casque de blocs un peu « croûton ». Mains = boîtes (poses lisibles mais « mains jointes » est confus), bras croisés d'Onyx = tas sombre.
- Trio final : petit et rogné aux bords ; le comptoir occupe beaucoup de bas d'image (c'est la zone des sous-titres, mais c'est une grande surface orange plate).
- Bouche : sync correcte mais seulement 4 ouvertures, pas de langue/dents dynamiques sauf sourire. Sous-titres nets (1080) sur image pixelisée.
- Pas de listener : le locuteur seul est montré (voulu), donc pas de réactions.
