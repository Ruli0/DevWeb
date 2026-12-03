# lowpoly2 : dialogue « amis-legumes » en « PS2 charismatique » (three.js seul, sans Blender)

Suite de `../lowpoly/` (PS1, intact). Réponse au « on peut l'améliorer avec plus de triangles ? » : oui, mais ce qui compte c'est la sculpture de la tête, les cheveux en volumes, des textures peintes 512 px et l'éclairage. Chaque perso passe de ~550 à **~9 000 triangles** (tête+cheveux ~5 500).

Livrables : `lowpoly2-plage-final.mp4` + `lowpoly2-plage-final-leger.mp4` (CRF 23), `planche-comparative-corps.png` (V3 -> V4, plans réels) et `planche-comparative-corps-gros-plans.png` (gros plans corps/tenues/mains) (1080x1920, 30 i/s, 40,2 s, voix + sous-titres jaunes + sound design ; non committé), `couverture-lowpoly2.png`, `planche-comparative-ps1-ps2.png` (avant/après), `controle-visages.png` (portrait cible / rendu PS2).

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
- **Corps (V5 « intermédiaire »)** : épaules ~3,1 têtes, torse un peu plus épais que V4 avec taille légèrement marquée, trapèzes doux ; tête réduite d'environ 9 % (HS 1,17) et cou +25 % (rayon 0,073-0,088, ancré dans le col : standing collar du costume, col côtelé du bomber, col ouvert de Lewis plus court). **Bras organiques** (tubes lofts à profil : haut du bras épais effilé vers le coude avec léger biceps, avant-bras musclé près du coude et poignet net, coude sphérique, plis de tissu peints près du coude) ; manche du costume avec manchette de chemise visible, bomber à manche épaisse et poignet en côtes resserré, lin retroussé de Lewis avec pli roulé en relief (2 tores) et avant-bras de peau ombré avec poils. Tenues inchangées (Michael costume rayé / Onyx bomber + t-shirt + chaîne / Lewis lin + gilet sable). Peau (mains, cou, torse de Lewis) désaturée et un peu moins claire que V4.
- **Bras V6 (plus musclés, collés au corps)** : biceps/triceps +~20 % de section (rayon max 0,0745), deltoïde sphérique (0,0685), avant-bras épais près du coude (0,0535) qui s'effile à un poignet net ; plis de tension peints sur les manches du costume et du bomber, veines et relief peints sur les avant-bras de Lewis. Épaules à x=±0,29, coudes pilotés vers le bas et les flancs (pôle d'IK quasi vertical) : bras supérieurs presque verticaux contre le torse (ouverture ~10°), l'avant-bras ramène la main vers le centre pour tenir l'accessoire ; torse un peu plus étroit sous la poitrine pour éviter toute interpénétration visible ; bras inactifs rangés derrière le comptoir.
- **Mains V5** : paume arrondie à talon avec plis peints, 4 doigts séparés à 3 phalanges chacun (cylindres effilés + articulations, ongles), pouce à 2 phalanges ; doigts qui s'enroulent autour du verre/de la bouteille/du pied du cocktail, pouce du côté opposé ; poignets propres (manchette + cylindre de peau). Seule la main active est détaillée.
- **Mains = autre chose** : poing refermé autour d'un accessoire (doigts groupés qui s'enroulent, pouce visible), l'autre bras caché sous le comptoir : whisky tumbler (verre translucide, liquide ambré, glaçons) pour Michael, bouteille de bière pour Onyx, cocktail à pied avec parasol et orange pour Lewis. Poses : hold (posé), lean, lift (levé), swirl (fait tourner), drink (au bord des lèvres, fin de la réplique 7), shrug, toast (trio final, trois verres levés). Support de la transparence ajouté au shader (`opa`). Comptoir surélevé conservé.
- **Look** : rendu interne 540x960 (MSAA x4), éclairage par sommet adouci (clé chaude, remplissage violet, contre-jour orange, reflet spéculaire sur cheveux/bois/métal), textures bilinéaires, vertex snapping 1 px, étalonnage + tramage Bayer doux + grain.
- **Décor** : ciel peint (nuages, soleil), mer avec chemin de soleil + ondulations animées, sable/écume, 5 palmiers sculptés (tronc annelé, palmes à folioles), parasols, poteaux, 3 guirlandes d'ampoules, étagères à bouteilles, comptoir bois en planches vernies (plus bas, reculé), accessoires. Cadrage resserré : le comptoir ne prend plus que ~25 % de l'image ; trio final plus grand (d=5,4 m) et non rogné.

## Honnêteté : ce qui reste raté
- **Triangles** : ~9 000 par perso (cible visée 3-6 k) ; le rendu reste très rapide, mais « PS2 » est large. La tête reste une feuille gonflée : de profil ou de 3/4 marqué, elle se verrait creuse (la caméra reste frontale, rotations de tête ≤ ~10°).
- Cheveux : volumes seulement par le relief du masque + peinture du portrait, pas de vraies mèches 3D ; léger liseré foncé du détourage sur les bords ; Michael garde un peu de gris sur les côtés.
- Corps V5 : la peau de Lewis reste claire/rosée sous l'éclairage ; plis du bomber peints (pas de vrais volumes) ; vu à ~30° la tête (feuille gonflée) paraît plate, les shots restent frontaux ; la silhouette d'Onyx est massive mais « lisse ».
- Mains : doigts séparés mais encore anguleux (cylindres à 7 pans), le pouce de Michael flotte au-dessus du verre ; l'objet est bien dans la main mais sans contact physique réel ; le geste « boire » arrive en bas de la réplique 7 et passe près de la joue/du menton (le verre ne couvre plus le nez).
- Bouche : texture peinte, pas de dents 3D ; les ouvertures larges ont un côté « dessin » ; les yeux ne regardent pas (regard figé du portrait), clignement seulement.
- Pas d'ombres portées dynamiques ; reflets du comptoir peints, pas calculés.
- Fichier final lourd (grain + 1080x1920) : recoder si besoin pour la publication.
