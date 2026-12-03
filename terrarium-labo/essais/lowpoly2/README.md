# lowpoly2 : dialogue « amis-legumes » en « PS2 charismatique » (three.js seul, sans Blender)

Suite de `../lowpoly/` (PS1, intact). Réponse au « on peut l'améliorer avec plus de triangles ? » : oui, mais ce qui compte c'est la sculpture de la tête, les cheveux en volumes, des textures peintes 512 px et l'éclairage. Chaque perso passe de ~550 à **~9 000 triangles** (tête+cheveux ~5 500).

Livrables : `lowpoly2-plage-final.mp4` + `lowpoly2-plage-final-leger.mp4` (CRF 23), `planche-comparative-corps.png` (V2 -> V3 en plan réel) et `planche-comparative-corps-gros-plans.png` (gros plans épaules/bras/mains) (1080x1920, 30 i/s, 40,2 s, voix + sous-titres jaunes + sound design ; non committé), `couverture-lowpoly2.png`, `planche-comparative-ps1-ps2.png` (avant/après), `controle-visages.png` (portrait cible / rendu PS2).

## Commandes
```
/tmp/venv-lm312/bin/python prep.py     # textures de tête (512x640) + maillages -> tex/*.png, tex/head_*.json  (GrabCut + landmarks MediaPipe)
python3 pack.py                        # tex/assets.js (data URI)
node plan.js                           # plan.json + coupes.json (inchangés par rapport à v1, caméras réglées dans lp2-main.js)
node rendre.js image --t 36 --ov '{"who":"M","pose":"rest","cam":[0,0.62,1.5,0,0.6,0,28],"state":{"mouth":5,"smile":0.9,"jaw":0.4}}' --out f.png   # still de contrôle
node rendre.js planche --ts 1,10,30 --out p.png
node rendre.js tout --dir /tmp/lp2/fr --procs 2 --cpus 0,1   # 1206 images 540x960 : 1,3 min (2 processus)
bash assembler.sh /tmp/lp2/fr          # x2 lanczos -> sous-titres -> sound design -> final (~4 min)
```
Options de look : `--opts '{"dither":0.7,"grain":0.035,"levels":[56,60,56],"grid":1,"msaa":4,"dk":0.77}'`.

## Méthode
- **Têtes** (`prep.py`, `lp2-char.js`) : le portrait est détouré (GrabCut), recalé sur les landmarks (yeux au centre, échelle = écart interpupillaire) et projeté de face dans une texture RGBA 512x640. Le maillage est une grille de ~2 900 sommets sur le masque : gonflement par la distance au bord + relief des landmarks MediaPipe (x1,25) + bosses sculptées (arcades, orbites, pommettes, arête du nez, menton, angle de mâchoire, lèvres). Cheveux = même feuille (reliefs baked dans la peinture du portrait), arrière du crâne en demi-ellipsoïde. D'où la ressemblance : c'est le portrait.
- **Expressions** : variantes de texture par inpainting (sans lèvres, yeux fermés avec cils) ; bouche peinte au canvas (cavité, dents, langue, lèvres de la couleur du portrait) pour 7 états ; morph de mâchoire, sourcils (montée + inclinaison), commissures (sourire) et lèvres (« o ») par poids gaussiens sur le maillage. Plan final : sourire dents blanches, aura chaude + étincelles, image figée.
- **Lewis** : montures peintes retirées de la texture (inpainting) et remplacées par une vraie géométrie fine extrudée qui épouse le relief du visage, pont et branches.
- **Corps (V3 « simple et beau »)** : un seul torse lofté lisse (carré adouci, exposant 3,4), ligne d'épaules large inclinée vers le cou (trapèzes doux), épaule = sphère de la même étoffe que la manche (aucune pièce rapportée) ; chaque bras = tube effilé (haut du bras, coude sphérique de même rayon, avant-bras) en 14 pans lisses, manchette de chemise ronde + poignet de peau (plus de trou), montre ; col de veste dressé et plat ouvert devant, col de chemise droit, revers pointus, cravate plate, pochette ; cou évasé de la teinte du visage. Mains : paume biseautée + 4 doigts groupés en 3 volumes ellipsoïdaux + pouce séparé, peau alignée sur le visage. Poses conservées (les autres sont des alias) : mains jointes superposées (rest/lean/crossed/proud), explique à UNE main ouverte (explain/point), menton, haussement léger, mains cachées sous le comptoir (hidden/rest/chest). Bras croisés supprimés. Comptoir surélevé (plateau à y=0,12) : bas des avant-bras et gestes ratés masqués ; cadrage 0,86 / trio d=5,8 m non rogné.
- **Look** : rendu interne 540x960 (MSAA x4), éclairage par sommet adouci (clé chaude, remplissage violet, contre-jour orange, reflet spéculaire sur cheveux/bois/métal), textures bilinéaires, vertex snapping 1 px, étalonnage + tramage Bayer doux + grain.
- **Décor** : ciel peint (nuages, soleil), mer avec chemin de soleil + ondulations animées, sable/écume, 5 palmiers sculptés (tronc annelé, palmes à folioles), parasols, poteaux, 3 guirlandes d'ampoules, étagères à bouteilles, comptoir bois en planches vernies (plus bas, reculé), accessoires. Cadrage resserré : le comptoir ne prend plus que ~25 % de l'image ; trio final plus grand (d=5,4 m) et non rogné.

## Honnêteté : ce qui reste raté
- **Triangles** : ~9 000 par perso (cible visée 3-6 k) ; le rendu reste très rapide, mais « PS2 » est large. La tête reste une feuille gonflée : de profil ou de 3/4 marqué, elle se verrait creuse (la caméra reste frontale, rotations de tête ≤ ~10°).
- Cheveux : volumes seulement par le relief du masque + peinture du portrait, pas de vraies mèches 3D ; léger liseré foncé du détourage sur les bords ; Michael garde un peu de gris sur les côtés.
- Corps V3 : épaules lisses mais « moulées » (pas de plis ni de rembourrage) ; sur Onyx (costume noir) les volumes se lisent peu ; le cou reste un cylindre ; les revers (texture) sont peu contrastés.
- Mains : propres de loin, mais vues de très près les doigts sont des ellipsoïdes lisses sans phalanges ; « mains jointes » = deux mains superposées, pas de doigts entrelacés ; le geste « explique » reste raide (main ouverte plate).
- Bouche : texture peinte, pas de dents 3D ; les ouvertures larges ont un côté « dessin » ; les yeux ne regardent pas (regard figé du portrait), clignement seulement.
- Pas d'ombres portées dynamiques ; reflets du comptoir peints, pas calculés.
- Fichier final lourd (grain + 1080x1920) : recoder si besoin pour la publication.
