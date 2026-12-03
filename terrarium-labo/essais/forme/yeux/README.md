# forme/yeux : regard, reflets, sourcils, peau

Copie de photohead (essais/3d/visage) + modules : `yeux.js` (rendu), `vie.js` (contrôleur), `brows.py` / `spec.py` (préparation des images), `data/` (sorties + `*-calib.json` iris/paupière par œil, réglés à la main).
Modifs de `photohead.js` (copie) : crochets `this.vie`, `cx0`, sourcils-bosses coupés si sprite, `mouthSmileA/B` (sourire asymétrique). Chaque modif est marquée par `vie`.

## Ce qui est fait
- **Yeux** : iris reconstruit (profil radial des couleurs réelles de l'image, fibres, limbe) déplaçable (`gazeX/gazeY`, ±7,5 px / 3,4 px, raccourci en bord), sclère « guérie » (iris effacé), ombre de paupière, reflet de fenêtre + point + croissant (couleur/direction = `light`, glisse avec yaw/pitch), liseré humide + ménisque + caroncule, cils externes, paupière inférieure `squint`, paupière haute suit le regard bas, `eyeWide`, `pupil`. Clignement : paupière peinte (peau de joue), asymétrie D/G de 12 ms.
- **Sourcils** : `brows.py` détecte la crête (suivi colonne par colonne autour des landmarks), extrait un sprite RGBA 3x, repeint la peau dessous (convolution normalisée + ombre près de l'œil) dans `*-base.png` / `*-hd.png`. `yeux.js` déforme le sprite (maillage 3 px) : montée externe/interne, arcade, froncement + pincement, asymétrie (`browUpL/R`, `browDownL/R`), relèvement de repos `browLift` (moins « méchant »). Plage ≈ +14 px / -6 px sans traînée (avant : 5 px max).
- **Peau** : `spec.py` -> carte d'éclat (passe-haut de luminance + lobes front/nez/pommettes), ajoutée en additif, teintée par `light.color`, glisse avec yaw/pitch (`specGain` 0.13).
- **vie.js** : `Vie.build(anim)` (déterministe, 30 i/s) : saccades (70-100 ms) + micro-saccades, regard vers l'interlocuteur selon la position (M gauche, O centre, L droite), pensée en début de réplique, caméra sur punchline/surprise, clignements asymétriques (fermeture 70 ms / ouverture 160 ms, doubles, au changement de regard et en fin de réplique), micro-expressions par émotion (doute = sourcil G haut + D froncé + coin de bouche ; surprise ; sourire Duchenne asymétrique ; écoute attentive) avec transitions τ 0,28/0,5 s, réaction anticipée à la réplique suivante. `Vie.fromAnim(V, anim, 'M', t, {poseGain:2.5})` remplace `Anim.fromAnim`.

## Usage
`/tmp/venv-seg/bin/python brows.py && /tmp/venv-seg/bin/python spec.py` (une fois) ; `node planche.js` (planches `planches/yeux-<perso>.png`, haut=avant, bas=après) ; `node clip.js <perso> <t0> <dur> <out.mp4> new|old` ; `clips/` : 3 mini-clips 540x960 4 s (+ « old » pour comparaison, MP4 non committés). Paramètres : `cfg.yeux.params` (voir `DEF` dans yeux.js).
Intégration : charger `yeux.js` avant `photohead.js`, passer `yeux:{brows,spec,eyes,params}` au constructeur et les images `data/*-base|hd.png` à la place des originales (voir harness.js).

## Mesures (swiftshader, 540x960, 1 tête)
Rendu 118-127 ms/i (ancien 107-117) ; maj CPU 1,0 ms, overlay 0,5 ms (ancien 0,2) ; surcoût ≈ +10 ms/i.

## Ce qui reste raté (honnête)
- Les yeux sources sont des fentes de ~7 px : iris à moitié caché ; au repos mes yeux sont plus clairs/« vitreux » que l'original (sclère plus blanche, iris pâle sur Michael) et le regard est peu lisible à petite taille ; à re-régler par œil (`prof`, teintes).
- Sourcils : le bas du sourcil collé à la bande de cils reste dans l'image (coupe), d'où des sourcils un peu amincis/morcelés (Michael, Lewis) et un trait sombre résiduel ; bout externe fondu artificiellement ; sourcils gris de Lewis flous. La peau repeinte est lisse (pas de plis ; pas de rides de front en mouvement).
- Lewis : le haut de la monture est partiellement effacé près des sourcils ; la paupière de clignement est un aplat (couleur de joue), pas de pli.
- Éclat spéculaire : statique (pas de relighting réel), léger ; non évalué en plein décor. Reflets : pas de croix de fenêtre (trop petit).
- Sourire asymétrique : seulement via `mouthSmileA/B` du moteur actuel ; rictus et bouche = autre axe. Netteté sélective non faite.
- Calibration iris/paupière manuelle pour ce dialogue (3 personnages) ; pas validée à ±12° de yaw.
