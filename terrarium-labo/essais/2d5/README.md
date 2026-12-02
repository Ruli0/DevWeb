# 2d5 : personnages 2D découpés « cartons » dans un décor 3D, caméra de cinéma

Vidéo TikTok 1080x1920, 30 i/s, 37,57 s, du dialogue `videos/dialogues/amis-legumes-hb` (Michael, Onyx, Lewis). Les trois portraits IA sont **découpés** (fond retiré), leur visage reste **animé** (clignements, visèmes, sourcils, légère rotation de tête, respiration, issus de `anim.json`), puis ils sont posés comme des cartons assis à une longue table dans un décor three.js r149 (sans GPU, swiftshader) filmé par une caméra qui pousse, travelle, passe en contre-plongée / plongée et coupe franchement (champ / contre-champ).

## Résultats
- `bureau-2d5.mp4` (bureau vitré, skyline, lumière dorée) + `couverture-bureau-2d5.png`
- `tapis-2d5.mp4` (tapis rouge au crépuscule, couleurs recalées : peu de rose) + `couverture-tapis-2d5.png`
Les MP4 sont ignorés par git (`.gitignore`).

## Fichiers
| Fichier | Rôle |
|---|---|
| `nettoyer.py` | nettoie les découpes rembg (`decoupe/*_cut.png`) -> `decoupe2/{n}_rgba.png` (alpha érodé de 2 px et adouci, ciel des boucles de Michael retiré par seuillage, **couleurs de bord remplacées par le prolongement des couleurs intérieures** : aucune frange bleue, fondu latéral de 70 px) et `{n}_hd.png` (portrait 4x nettoyé), `meta2.json` (rectangle utile) |
| `photohead.js`, `animators.js` | copie du moteur `../3d/visage/` avec **un seul changement** : la couche « visage HD » ne touche pas au canal alpha, qui vient de la découpe et se déforme avec le maillage (la silhouette suit donc la rotation de la tête) |
| `carton.js` | `RENDU.Carton` : rend la tête animée dans une texture RGBA (résolution adaptée à la taille à l'écran, 0,375x à 1x), plan bombé de 5 cm (relief déduit de l'alpha), shader d'étalonnage : clé chaude à gauche / ombre froide à droite, **contre-jour rose (gauche) et bleu (droite) peint sur le contour par alpha érodé**, bas assombri, locuteur plus lumineux, alpha-to-coverage MSAA (bords lisses) |
| `decor.js` | décors : `RENDU2D5.bureau`, `RENDU2D5.tapis` (réutilise `../3d/rendu/decor-tapis-rouge.js`, ciel et contre-jours rééquilibrés) |
| `plans.js` | la réalisation : liste `[ligne, décalage, plan]` (14 plans) |
| `page.js`, `index.html` | page de rendu : `window.frame(t)` déterministe, `window.capture()` |
| `rendre.js` | runner Playwright : `image`, `planche`, `bench`, `seg`, `tout` (3 processus `taskset`, blocs de 30 images entrelacés, reprise possible) |
| `assembler.js` | JPEG + voix l1..l11 sur la timeline -> MP4 (loudnorm 2 passes -14 LUFS, H.264 High yuv420p CRF 21, AAC 44,1 kHz, faststart) + couverture |
| `poc.*`, `poc-rendre.js` | preuve de concept initiale (historique) |
Réutilisés sans modification : `../3d/rendu/{post,camera,outils,decor-tapis-rouge}.js`, `../3d/landmarks/*.json`.

## Commandes (depuis `essais/2d5`)
```
/tmp/venv-seg/bin/python nettoyer.py                                    # (une fois) découpes propres
node rendre.js image   --decor bureau --w 1080 --h 1920 --preset final --t 16.2 --out f.png
node rendre.js planche --decor tapis  --w 540 --h 960 --preset rapide --ts 1,4,16,29.8 --out p.png
node rendre.js bench   --decor bureau --w 1080 --h 1920 --preset final
nohup node rendre.js tout --decor bureau --w 1080 --h 1920 --preset final --procs 3 --cpus 0,1,2,3 --dir /tmp/fr-bureau > /tmp/rendu.log 2>&1 &
node assembler.js --dir /tmp/fr-bureau --out bureau-2d5.mp4 --cover couverture-bureau-2d5.png
```
Préréglages : `rapide` (bokeh 12 taps), `apercu`, `final` (suréchantillonnage 1,5x, bokeh 24 taps). Option `--gain` (défaut 1,6) = amplification des rotations de tête de `anim.json` (±4° -> ±6,4°).

## Temps réels (4 coeurs, 3 processus, machine peu chargée)
- 1080x1920 `final` : 0,8 s/image en `rapide`, ~1,45 s/image/processus en `final` (rendu natif 1080x1920, pas d'agrandissement).
- **Bureau : 1127 images en 9,6 min**, assemblage x264 slow 4,8 min. Tapis : 1127 images en 11,9 min (assemblage ~5 min).
- Aperçu d'une image 540x960 : 0,2 à 0,5 s.

## Changer de décor ou de dialogue
- Décor : `--decor bureau|tapis` ; en ajouter un = une fonction `RENDU2D5.nom = (renderer, o) => dec` dans `decor.js` qui renvoie `{scene, tableY, update(t), carton:{key,shade,rimL,rimR}, post:{...}}`. Cartons sur le plan z = 0, rangée x = -0,80 / 0 / +0,80, plateau de table à y = 0,75 (le bas du carton est caché par la table).
- Dialogue : `--dialogue <id>` (dossier `videos/dialogues/<id>` avec `anim.json` et `l1..lN.wav`, clés M/O/L). Les plans de `plans.js` sont indexés sur les numéros de répliques (« ligne 7 + 2,8 s ») : à adapter si le découpage change. Autres personnages : refaire les découpes (rembg) puis `nettoyer.py`, ajouter l'entrée dans `ID` de `page.js`.
- Plans : `P(qui, pos_début, pos_fin, {ty, fov, ouverture, handheld})` pour un plan sur un locuteur, `W(...)` pour un plan large ; angles latéraux limités à ~20° et plongée <= 19° pour ne pas révéler la planéité.

## Défauts restants (honnêtes)
- Le carton reste plat : l'éclairage est peint (pas de vraie lumière sur le visage), le relief de 5 cm ne donne qu'un léger parallaxe ; au-delà de ~20° de côté ou de plongée on le verrait.
- Contour : le contre-jour peint ressemble parfois à un liseré/autocollant fin (rose à gauche, bleu à droite) sur les gros plans ; les boucles de Michael perdent quelques mèches fines (érosion de 2 px).
- Le bas des cartons (manches) est en arc : la table coupe un peu les doigts, il y a un petit vide visible sous les manches en plongée ; pas de reflet des mains sur le plateau (seule une ombre de contact).
- Plans larges du trio : visages petits (~100 px), synchronisation labiale peu lisible ; les bords latéraux des cartons sont estompés (les bras se terminent en fondu), d'où trois bustes séparés plutôt qu'une rangée d'épaules jointes.
- Le moteur de visage a ses limites propres (README de `../3d/visage`) : dents génériques, sourcils limités, regard fixe, pas de relighting.
- Décor bureau simple (skyline plate pixelisée floue, mur sans détails) ; tapis : façade plate, palmiers anguleux, paparazzis mannequins (8) peu visibles ; le tapis garde une dominante rouge/or, le rose a été réduit mais pas supprimé du ciel d'environnement.
- Sonore : loudnorm à -14 LUFS visé, mesuré ~ -15,1 LUFS intégré (limite de crête vraie à -1,5 dBTP).
- Non vérifié en lecture TikTok réelle ; zone sûre vérifiée sur images extraites : visages entre y 300 et 1300, rien d'important sous y 1480 (table et sol) ni au-dessus de y 290 (décor).
