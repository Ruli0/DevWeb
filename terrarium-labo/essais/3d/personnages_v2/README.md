# Personnages 3D V2 : Michael, Onyx, Lewis (Rocketbox, plus charismatiques)

`michael.glb` (8,8 Mo), `onyx.glb` (8,3 Mo), `lewis.glb` (8,6 Mo). Mêmes noms que la V1 (`../personnages/`, non modifiée) : os `Bip01` (81), 175 morph targets (mêmes noms), clips `Assis` et `Repos`, mêmes axes/unités. Contrôle : `controle.html` (serveur `python3 -m http.server 8792` à la racine terrarium-labo ; vues `buste`, `34`, `visage`, `visage34`, `mains`). Rendus : `rendus/` (montages + `avant_apres_*.png`, V1 au-dessus, V2 dessous).

## Licence
Base Microsoft Rocketbox (Business_Male 01/03/05), MIT, (c) 2020 Microsoft : `LICENSE-Rocketbox-MIT.txt` conservé, mention dans `asset.copyright` de chaque GLB.

## Changements (par rapport à la V1)
1. **Carrure** (`src/geo.py`) : champ de déformation appliqué au maillage ET à tous les shape keys, et translation identique des os des bras (le skinning reste cohérent, poses inchangées) : épaules +5 cm de chaque côté, torse élargi (progressif jusqu'à la taille), poitrine plus épaisse, trapèzes remontés, cou +20 %, bras +17 %, avant-bras +10 %. Réglable : `shoulder`, `arm_k`, `neck_k`, `chest_depth`, `trap` (dict `DEFAULT` de geo.py, surcharge `GEO_JSON='{"shoulder":0.04}'`).
2. **Cheveux** (`src/hair.py`, atlas dans `textures.py: hair_atlas`) : les cartes Rocketbox sont remplacées par des mèches-rubans générées (lancer de rayons sur le crâne, flux par style, volume en arche) : Michael = couche de base + ressorts bouclés (blond), Onyx = cheveux bruns plus longs sur le dessus, relevés/coiffés en arrière, côtés rasés (dégradé), Lewis = argenté ondulé peigné vers le côté. Skinnés 100 % sur `Bip01 Head`, mêmes morph targets (delta nul), matériau `hair_cards` (alpha MASK).
3. **Visage** : regard dur « cuit » dans la forme de base (sourcils bas 1,0, plissement 0,8, bouche pressée 0,3 appliqués à la base : les morphs repartent de zéro, le défaut est donc déjà dur) ; mâchoire élargie, menton plus carré, arcades avancées (`geo.face`) ; texture : sourcils épais et sombres, orbites ombrées, narines/lèvres rougies (sous-surface factice), barbe de 3 jours d'Onyx plus dense et ombre de mâchoire.
4. **Vêtements** : rayures tracées par îlot UV perpendiculairement au gradient de hauteur (suivent les manches, fin des chevrons ; panneaux du buste restés verticaux) ; manchettes rentrées (plus de dents de scie) ; cravate élargie (Onyx x1,6, Michael x1,25, Lewis x1,3) ; montre déplacée sur le poignet au bord de la manche.
5. **Mains** : doigts croisés en X (conservé de la V1, mieux visible), pas d'entrelacement fin.

## Reproduire
```
python3 -m venv /tmp/venv-assets && /tmp/venv-assets/bin/pip install bpy numpy pillow
src/telecharger.sh     # FBX + TGA Rocketbox -> /tmp/w/rb2
src/construire.sh      # textures.py -> build.py (geo.py, hair.py) -> glb_patch.py ; textures dans /tmp/w2/pers
node outils/rendus.js  # rendus/ (Playwright, port 8792)
```

## Ce qui reste raté
- Cheveux : look « mèches en rubans », pas de vrai volume cinématique ; les boucles de Michael lisent comme des ressorts/pointes vus d'en haut, la base reste un casque lisse dessous ; Onyx : frange en bandes un peu raides, pas de mèche tombante ; Lewis : reflets trop blancs, peu de dégradé.
- Visages encore génériques (maillage Rocketbox) : mâchoire carrée seulement suggérée, yeux clairs de Michael/Lewis toujours grands malgré le plissement ; sourcils d'Onyx un peu lourds.
- Épaules larges au prix d'un maillage bas-poly : silhouette un peu « boxy », manches épaisses.
- Mains non entrelacées ; revers sans surpiqûres ; montre posée sur le bord de manche (anneau trop épais) ; peau sans vraie sous-diffusion (texture seule).
