# 2d5 : personnages 2D découpés « cartons » dans un décor 3D, caméra de cinéma

Vidéo TikTok 1080x1920, 30 i/s, 37,57 s, du dialogue `videos/dialogues/amis-legumes-hb` (Michael, Onyx, Lewis). Les trois portraits IA sont **découpés** (fond retiré), leur visage reste **animé** (clignements, visèmes, sourcils, légère rotation de tête, respiration, issus de `anim.json`), puis ils sont posés comme des cartons assis à une longue table dans un décor three.js r149 (sans GPU, swiftshader) filmé par une caméra qui pousse, travelle, passe en contre-plongée / plongée et coupe franchement (champ / contre-champ).

## V3 (rythme lent, bouche, mains) : livrables `plage-2d5-v3-muet.mp4` (sans audio) et `plage-2d5-v3.mp4` (avec voix) + `couverture-plage-v3.png`
14 plans de 2,1 à 3,6 s (+ pause fixe 1,45 s, punch de Lewis 2,45 s, aura 3,5 s), 1 seule réaction (Onyx 21,6 s) ; on reste sur le locuteur, coupes aux changements de locuteur. Entrées : Onyx 2,85 s, Lewis 28,85 s (fondu + glissement 0,9 s, sans pop). Un seul zoom doux (k 1,08) et un seul coup léger (28,97 s). Poussées ~3 %, handheld 0,05-0,1. Durée 40,2 s (voix 37,57 s + aura, freeze_t0 39,6). `coupes.json` régénéré (`node coupes.js`).
Bouche : anim.json lissée (noyau causal 5 taps, `mouthClose` brut donc fermeture nette), ouverture x0,65, lèvre haute x0,4, contours internes lissés (plus de lobes), dents du haut seulement bouche assez ouverte, ombre sous la lèvre basse. Mains : masque doux (échelle +-1,5 %, rotation +-1 degré, glissement 2-4 px, manchettes/montre) piloté par l'ouverture de bouche (accents) ou la réaction de l'écouteur. Test phonèmes : `/tmp/w/phon.sh` (voir `--close M|O|L --dbg '{"_raw":1,...}'`).
Commande : `node rendre.js tout --decor plage --w 1080 --h 1920 --preset final --procs 3 --cpus 0,1,2 --dir /tmp/fr-plage3` puis `node assembler.js --dir /tmp/fr-plage3 --out plage-2d5-v3.mp4 --cover couverture-plage-v3.png`.

## v2 (rythme, corps vivant, intégration, plage) : à lire en premier
Vidéos v2 : `plage-2d5-v2.mp4` (priorité : bar de plage au coucher du soleil) et `plage-2d5-v2-muet.mp4` (sans piste audio, même timeline) ; option : `bureau-2d5-v2(.mp4|-muet.mp4)`. Durée **40,2 s** (voix d'origine 37,57 s, le reste = plan « aura » final + freeze, l'audio est complété par du silence). `coupes.json` = liste exacte des plans / coupes / impacts (généré par `node coupes.js` depuis `plans.js`, types `plan|reaction|punch|pause|impact|aura`).
- **Montage** (`plans.js`, 24 plans, 0,8 à 3,5 s ; **les personnages entrent un par un** : Michael seul au début, Onyx à sa 1re réplique (2,95 s), Lewis à la 9e (28,95 s, avec l'impact) : fondu + montée depuis le comptoir en 0,4 s + pop de contre-jour ; aucun plan à plusieurs avant l'entrée de Lewis ; instants dans `coupes.json`, type `entree`) : plans de réaction (écouteur : sourire, sourcil, regard vers le locuteur, haussement d'épaules), plans courts sur les répliques rapides, rythme qui accélère avant la chute, **pause en gros plan** d'Onyx (27,3 s) puis **punch-in sec + coup de caméra amorti** sur « I'm a farmer » (28,95), « Perfect… » (31,45), « Tell them… » (34,9), puis plan final **aura** (36,7 -> 40,2 : trois visages serrés, regard caméra, sourire moqueur + sourcil, poussée lente, freeze à partir de 39,6). **Caméra quasi frontale** : écart latéral <= ~8°, plongée <= ~8° (la chute monte de <= 5°), plus aucune orbite.
- **Corps** (`carton.js`, vertex shader, déterministe en t, ancré au bas du carton) : respiration (buste/épaules), sway lent, penché (le locuteur s'avance, l'écouteur se redresse / se penche à la chute), haussement d'épaules, micro-mouvements des mains (déformation douce de la zone des mains). Surcouche d'expressions des écouteurs dans `plans.js` (`reactions`, `gestes`).
- **Intégration** : reflet miroir flouté du carton sur le plateau (alpha, dégradé, coupé au bord de la table), ombres de contact + ombre portée douce (`decor.js: ombresPieds`), **light wrap** (le fond sans personnages est rendu dans une texture et déborde sur les contours intérieurs, alpha de bord adouci) à la place du liseré rose/bleu, noirs relevés vers l'ambiance, grain/étalonnage communs (post).
- **Plage** (`decor-plage.js`) : ciel peint dégradé + soleil bas + nuages, mer animée (shader : vagues, chemin de scintillement, écume), sable, comptoir en bois, palmiers qui se balancent, parasols, guirlandes lumineuses (bokeh), torches, silhouettes, voiliers.
- **Bouche / sourire** (`photohead.js`, `paintMouth`) : cavité sombre dégradée, rangée supérieure de dents individuelles blanc chaud (liseré d'ombre, ombre de la lèvre, gencive à peine visible, spéculaire), dents du bas seulement très ouvert, langue discrète, reflet sur la lèvre ; nouveaux paramètres `smileAsym` (sourire en coin), `cheekUp`, `browUpA` (un sourcil). Sourire « aura » : `plans.js` (`reactions`, champs `smile/jaw/upLip/cheek/asym/browA/squint`). Test d'un visage : `node rendre.js image --decor plage --t 39.5 --close L --preset final --out v.png` (`--dbg '{"jawOpen":0.3}'` surcharge des paramètres).
- Compression finale : x264 CRF 17 (maxrate 14 Mb/s). Temps mesurés (4 coeurs, 3 processus) : rendu 1206 images 1080x1920 `final` = 11,5 min (1,6 s/image/processus), assemblage 1,9 min.
- Non fait : `bureau-2d5-v2`, `tapis-2d5-v2` (le bureau fonctionne avec le même code : `--decor bureau`).
```
node coupes.js                                                                   # coupes.json
nohup node rendre.js tout --decor plage --w 1080 --h 1920 --preset final --procs 3 --cpus 0,1,2 --dir /tmp/fr-plage > /tmp/rendu-plage.log 2>&1 &
node assembler.js --dir /tmp/fr-plage --out plage-2d5-v2.mp4 --cover couverture-plage-2d5.png   # écrit aussi plage-2d5-v2-muet.mp4
# idem avec --decor bureau / --dir /tmp/fr-bureau2 / --out bureau-2d5-v2.mp4
```
Le texte « Résultats / Fichiers » ci-dessous décrit la v1 ; `plans.js` et `page.js` sont ceux de la v2 (v1 : voir `bureau-2d5.mp4`).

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
