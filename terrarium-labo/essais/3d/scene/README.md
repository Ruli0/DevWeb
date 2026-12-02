# Scène 3D « amis-legumes-hb » : haut/bas et cinéma (three.js r149, swiftshader, sans GPU)

Deux vidéos 38 s (1127 images, 30 i/s) du dialogue `videos/dialogues/amis-legumes-hb` avec Michael, Onyx et Lewis (Rocketbox, `../personnages/*.glb`) animés par `../animation/rig-animator.js` (`anim.json`, `gestes.json`).

## Fichiers
| Fichier | Rôle |
|---|---|
| `index.html`, `page.js` | page de rendu : `window.frame(t)` (déterministe), `window.capture()`. `?layout=hb|cine` |
| `studio.js` | bureau vitré (baie + skyline pixelisée floue, bois, lampe, étagère), un bureau par personnage, éclairage cinéma (clé chaude, contre-jours rose/bleu, le rose prend la couleur du locuteur) |
| `supermarche.js` | décor de supermarché porté de `scripts/dialogue-haut-bas-page.js` (caisse, tapis, légumes, portique laser, rayons, légumes flottants, lumières à la couleur du locuteur) |
| `rendre.js` | runner Playwright : `image`, `planche`, `bench`, `seg`, `tout` (3 processus `taskset`, blocs de 30 images entrelacés, reprise possible) |
| `assembler.js` | JPEG + voix l1..l11 sur la timeline -> MP4 (loudnorm -14 LUFS, H.264 high yuv420p, AAC 44,1 kHz, faststart), couverture |
| `tout.sh` | enchaîne rendu hb, assemblage, rendu cine, assemblage |
Réutilise sans les modifier `../rendu/{post,camera,outils}.js` et `../animation/*`.

## Mises en page
- **hb** : en haut trois panneaux 1/3 de largeur x 1/2 de hauteur (un `RENDU.Post` par panneau : bokeh, bloom, halation, aberration, étalonnage, grain ; une caméra par personnage, séparateurs noirs de 4 px) ; le locuteur est plus éclairé (clé 0,6 -> 1,0, contre-jour teinté). En bas le supermarché (second `Post` léger, MSAA 4, bloom). Une seule scène/canvas.
- **cine** : un plan par réplique (coupe 0,15 s avant la voix), caméra 3/4 qui pousse lentement + handheld léger (`RENDU.Cine`), profondeur de champ sur le visage ; la réplique 7 (5,4 s) coupe sur Onyx bras croisés (réaction) puis revient. Les trois personnages sont placés en arc autour du bureau (Michael et Lewis tournés vers Onyx), le personnage hors champ n'est pas rendu.
- Regard « sûr de lui » : sourcils bas (`AK_BrowDown*`) et plissement (`AK_EyeSquint*`) ajoutés après la pose (Onyx 0,30/0,24, Michael 0,22/0,16, Lewis 0,14/0,10 ; `?dur=0` les enlève).

## Commandes
```
cd essais/3d
node scene/rendre.js image  --layout hb   --w 720 --h 1280 --t 6.4 --out f.png
node scene/rendre.js planche --layout cine --w 540 --h 960 --ts 2,9,21 --out p.png
node scene/rendre.js bench  --layout hb --w 720 --h 1280
W=720 H=1280 nohup bash scene/tout.sh > /tmp/scene-tout.log 2>&1 &      # les deux vidéos
node scene/rendre.js tout --layout cine --w 720 --h 1280 --procs 3 --cpus 0,1,2 --dir /tmp/fr-cine
node scene/assembler.js --dir /tmp/fr-cine --out scene/cinema-3d.mp4 --cover scene/couverture-cinema-3d.png
```
Les images (JPEG 0,95) sont mises dans `/tmp/fr-<layout>` ; une image existante n'est pas re-rendue.

## Performances mesurées (swiftshader, 1 coeur, machine libre, préréglage `rapide`)
| Mise en page | 720x1280 | 1080x1920 |
|---|---|---|
| hb | 2,5 s/image | 5,2 s/image |
| cine | 2,7 s/image | ~6 s/image |
`rapide` = `apercu` avec bokeh 12 taps, ss 1, MSAA 4, ombres 1024. Le rendu 720x1280 est suréchantillonné en 1080x1920 (Lanczos + netteté légère) : perte de finesse faible (comparé à 1080 natif : cheveux et grain un peu plus doux). Le `final` de `rendu/` (ss 1,5, 28 taps) a été écarté (x2,3).
Rendu réel : voir la section « Résultats » ci-dessous.

## Résultats (mesurés)
Rendu final : 720x1280, préréglage `rapide`, 3 processus Chromium sur 4 coeurs (`CPUS=0-3`, taskset sur les 4 coeurs : épingler 0,1,2 a été 3x plus lent car un autre agent occupait ces coeurs), machine partagée (charge 12 à 13).
| Vidéo | Images | Rendu | Assemblage x264 slow (1080x1920) | Fichier |
|---|---|---|---|---|
| haut-bas-3d.mp4 | 1127 | ~16 min effectifs (3 processus, 1,3 à 1,5 image/s) | ~5 min | 43 Mo |
| cinema-3d.mp4 | 1127 | 15,2 min | ~5 min | 44 Mo |
Total de calcul hors tâtonnements : ~42 min. Sortie : 1080x1920, 30 i/s, 37,57 s, H.264 High yuv420p CRF 21 (max 9 Mbit/s), AAC 44,1 kHz, faststart ; loudnorm 2 passes visant -14 LUFS (ebur128 mesure ~ -15,1 LUFS intégré).
Couvertures : `couverture-haut-bas-3d.png`, `couverture-cinema-3d.png` (première réplique, locuteur éclairé). Les MP4 ne sont pas à committer.

## Ce qui reste « jeu amateur »
- **Cheveux de Michael** : cartes alpha, plaque sombre « en feuille » visible dès que la tête tourne (plans cinéma 3/4 : angle réduit à 0,3 rad pour limiter) ; reflets plastiques ; coupe d'Onyx très courte.
- **Mains** : jointes par superposition (doigts en V, non entrelacés) ; geste « explique » : main un peu raide ; pas de contact réel avec le bureau.
- **Bouche** : dents en bloc (« crocs ») sur certains visèmes, pas de langue crédible ; lèvres synchro correctes mais pas fines.
- **Peau** : peau sans sous-diffusion, parfois cramée sous la clé chaude (haut-bas, côté éclairé) ; carrure plus fine que les portraits.
- **Rayures** du costume : un peu de scintillement en mouvement (non filtré), chevrons aux coudes.
- **Décor** : bureau simple (dalle sombre sans reflet, pas de plis, chaises supprimées car illisibles), skyline plate ; le supermarché reste en couleurs primaires de cubes (identique à la version 2D) et son éclairage passe par l'ACES du post, un peu plus lavé que l'original.
- **Cinéma** : trois personnages en arc mais regards seulement approximatifs vers l'interlocuteur (l'`anim.json` ne connaît pas la géométrie) ; pas de plan large (le 9:16 ne tient pas trois personnages).
- **Rendu** : 720x1280 suréchantillonné (grain/bruit un peu mou) ; grain JPEG 0,95 + x264.
- Pas de vérification en lecture TikTok réelle ; zone sûre respectée côté haut/bas par construction du plan haut-bas mais non mesurée pixel par pixel sur le cinéma.
