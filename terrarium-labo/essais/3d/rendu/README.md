# Direction de rendu « cinématique PS3 » (three.js r149, swiftshader)

Modules réutilisables (scripts classiques, global `THREE`, espace de noms `RENDU`) :

| Fichier | Rôle |
|---|---|
| `post.js` | `RENDU.Post` : post-traitement maison (pas d'EffectComposer : seul `examples/jsm` existe en r149, en modules ES) et préréglages `RENDU.PRESETS.{final,apercu,minimal}` |
| `camera.js` | `RENDU.Cine` : caméra déterministe `sequence(plans).at(t)` (travelling, orbite, plongée / contre-plongée, handheld, champ/contre-champ, rack focus) |
| `decor-bureau.js` | `RENDU.decorBureau.construire(renderer, opts)` : bureau vitré, skyline pixelisée floue, 2 personnages |
| `decor-tapis-rouge.js` | `RENDU.decorTapisRouge.construire(...)` : tapis rouge au crépuscule, façade dorée, 12 palmiers, cordons, 16 paparazzis à flashs |
| `outils.js` | mannequin en costume (substitut de personnage), reflet de sol planaire, ciel/environnement PMREM, textures canvas |
| `demo.html` / `demo.js` / `rendu.js` | page de démo + runner Playwright (`controle`, `bench`, `image`, `video`) |

Usage : `taskset -c 0,1 node rendu.js controle` (PNG 540x960 dans `controle/`, liste dans `controle.json`),
`node rendu.js bench`, `node rendu.js image tapis 1 travelling final 1080 1920 out.png`,
`node rendu.js video bureau out.mp4 apercu 4 540 960 contrePlongee`.
Boucle type : `dec.update(t, {A:{bras:'geste', parle:1}}); st = Cine.sequence(plans).at(t); Cine.appliquer(cam, st); dec.reflet.render(renderer, cam); post.render(dec.scene, cam, t, st.dof);`
Tout est fonction de `t` seul (grain compris, flashs par hachage entier) : rendu reproductible, images indépendantes.

## Pipeline (post.js)
Scène en HalfFloat linéaire, MSAA x4 + supersampling (final 1,5x) -> demi-résolution avec CoC lu dans la profondeur ->
bokeh en spirale dorée (28 taps final / 14 aperçu, pondéré par le CoC, hautes lumières accentuées) -> bloom pyramidal
(filtre 13 taps descendant, tente montante) + halation rouge-orangé large -> composite : aberration chromatique radiale,
netteté (masque flou), ACES, teinte chaude, ombres froides / hautes lumières orangées, saturation/contraste, vignettage,
grain argentique, sRGB + dither. Éclairage des décors : clé chaude (spot / soleil rasant avec ombres douces PCF 2048),
contre-jours rose et bleu, hémisphère d'ambiance, lumières d'appoint, reflets de sol planaires floutés (demi-résolution).

## Temps mesurés (swiftshader, 2 coeurs via taskset, médiane de 3 images, lecture GPU comprise)
| Décor | Résolution | minimal | aperçu | final |
|---|---|---|---|---|
| bureau | 720x1280 | 1,5 s | 2,0 s | 5,0 s |
| bureau | 1080x1920 | 3,1 s | 4,2 s | 11,7 s |
| tapis rouge | 720x1280 | 4,2 s | 3,8 s | 5,2 s |
| tapis rouge | 1080x1920 | 8,0 s | 12,2 s | 19,0 s |

(bench.json ; les mesures du tapis sont bruitées, d'autres agents partageaient la machine.)
Une vidéo de 30 s = 900 images : bureau final 1080x1920 ~ 3 h, aperçu ~ 1 h ; tapis final ~ 4,7 h. À 540x960 en aperçu : 1 à 2 s/image.
Préréglages : **final** = ss 1,5, MSAA 4, bokeh 28 taps, tout activé. **aperçu** = ss 1, bokeh 14 taps (3x plus rapide). **minimal** = sans bloom/bokeh/MSAA.
Pistes de gain si besoin : rendre en 720x1280 « final » puis mettre à l'échelle 1,5x (x2,3 plus rapide), `ombres: 1024`, `reflet: false` (-25 %), `paparazzis: 8`.

## Caméra
Plans : `{d, de:{pos,cible,fov}, vers:{...}, ease, handheld 0..1, focusSur|focus, ouverture, rack:{de,vers,t0,t1}}` ou `orbite`.
Helpers : `Cine.travelling`, `plongee`, `contrePlongee`, `champContrechamp(posA, posB)`. Plans de démo dans `dec.plans`.
Le handheld est une somme de sinus incommensurables (déterministe, ~1 cm et ~0,25 degré à amplitude 1). Coupes franches entre plans.

## Verdict honnête
- Le décor, la lumière et le post-traitement donnent un vrai air de cinématique (bokeh, contre-jours, flashs, grain, halation) ; le bureau est le plus convaincant.
- **Le personnage reste « jeu amateur »** : mannequin en primitives, visage de poupée, épaules en boules, bras en cylindres, pas de plis de tissu, pas de mains détaillées, cheveux en calotte. Pour un résultat « PS3 » il faut un vrai modèle (glTF : le GLTFLoader n'existe qu'en ES module, à servir en http) ; Soldier.glb n'a pas été essayé (pas de costume de ville de toute façon).
- Le tapis rouge est dominé par le rose/magenta (contre-jour rose + soleil orangé sur tapis sombre) : à rééquilibrer (tapis plus saturé, rose moins fort). La façade reste plate, les palmiers (alpha-test) sont corrects en flou, anguleux au premier plan.
- Pas d'ombres sur les palmes, pas d'occlusion ambiante ni d'éclairage global : les zones d'ombre sont plates. Les flashs éclairent peu le héros.
- Le champ/contre-champ du bureau montre des murs peu détaillés (côté opposé à la baie). Le « rack focus » ne fonctionne que s'il y a un écart de profondeur net.
- Le DOF est une approximation (disque unique, fuite de premier plan limitée) ; un halo peut apparaître autour d'un sujet net devant un fond flou très lumineux.
- Anti-crénelage : MSAA + 1,5x ; les rayures du costume scintillent un peu en mouvement (mipmaps), à vérifier en vidéo.
