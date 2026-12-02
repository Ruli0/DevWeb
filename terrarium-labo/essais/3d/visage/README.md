# photohead : portraits IA animés (three.js r149, sans GPU)

Moteur « photo-tête animée » : un portrait 1080x1920 + ses landmarks MediaPipe deviennent une tête qui tourne avec volume (±12° validé), cligne, parle (visèmes), lève les sourcils, regarde, respire.

## Fichiers
- `photohead.js` : le module (`new PhotoHead({THREE, image, imageHD, landmarks, view, config})`, `.update(t, params)`, `.render(renderer, viewport)`).
- `animators.js` : `Anim.testParams(t, seed)` (animateur d'essai), `Anim.PRESETS` (poses fixes), `Anim.fromAnim(persoAnim, t, fps, {poseGain})` (adaptateur anim.json).
- `page.js` : page de démo (`setup`, `frame`, `grab`) ; `render.js` : runner Playwright.
- `rendus/` : PNG de contrôle (`controle-*`, `comparaison-ancien-nouveau.png`) et MP4.

## Architecture
1. **Relief** (carte 4 px) : dôme crânien (cheveux), cou, + relief des landmarks (plan moyen retiré) ; flou doux.
2. **Trois maillages** déformés chaque image sur CPU (~2 ms) : A = image entière 1x (cellule 10 px) ; B = zone visage x360-720 / y300-1230 avec `portrait4x.png` (cellule 4 px, alpha à bords doux 36 px, recouvre A) ; C = calque dynamique (canvas 2x : bouche + paupières, avec alpha prémultiplié).
3. **Expression** = somme de « bosses » gaussiennes aux landmarks (mâchoire, bande des lèvres, coins, joues, lèvre haute/basse avec masque haut/bas, sourcils, regard), poids épars précalculés ; masque de protection des yeux (la paupière ne bouge pas, l'iris glisse dans l'ouverture).
4. **Pose rigide** yaw/pitch/roll (degrés) autour du cou, pondérée (tête 1 → fond 0, anneau de 28 %) ; respiration (épaules, torse). Sondes : positions déformées des contours bouche/yeux, pour peindre l'overlay dans le même espace que le maillage.
5. **Overlay** : intérieur de bouche (cavité, langue, dents haut/bas selon l'ouverture, ombres, clip au contour interne des lèvres) ; paupière = peau échantillonnée + cil, ouverture continue 0..1.

## Paramètres de `update(t, p)`
`jawOpen mouthClose mouthFunnel mouthPucker mouthSmile mouthStretch lowerLipDown upperLipUp` (0..1) ; `browUp browDown browInnerUp` ; `blink` (ou `blinkL/blinkR`) ; `gazeX gazeY` (-1..1) ; `yaw pitch roll` (degrés, yaw>0 = visage vers la droite de l'image) ; `breath` (0..1, sinon périodique) ; `bob` (px).
`config` : `head:{top,rx,bottom,dz}`, `reliefScale`, `cellA`, `cellB`, `overlayScale`.

## Utilisation
```
node render.js stills --p michael --w 1080 --presets repos,aa,O,mm,blink1,blink2,yawP,yawM
node render.js clip --p michael --dur 8 --w 540                    # animateur d'essai
node render.js clip --p trio --t0 18.8 --dur 7 --w 1080 --anim ../../../videos/dialogues/amis-legumes-hb/anim.json --gain 2.5
```
`--p trio` = trois panneaux 360x960 côte à côte (canvas 1080x960, vue x≈366-715, y300-1230), à placer en haut comme dans `scripts/dialogue-haut-bas.js` (le décor 3D en bas reste à composer par la scène). `--ids M,O,L` choisit les clés de anim.json (défaut M/O/L ↔ michael/onyx/lewis).
**Brancher anim.json** : `Anim.fromAnim(anim.personnages.M, t, 30, {poseGain: 2.5})`. Alias gérés : `eyeBlink→blink`, `browOuterUp→browUp`, `respiration→breath`, `eyeSquint` (léger), `mouthFrown` (réduit le sourire). `tete.rx/ry/rz` sont en **degrés** (±4° seulement : `poseGain` 2.5 donne ±10°) ; `rx→pitch`, `ry→yaw`, `rz→roll` (signes via `yawSign/pitchSign/rollSign`). Canaux ignorés : `mouthRollLower`, `tongueOut`, `eyeWide`. Dans la page, `heads[i].update(t, params)` puis `render(renderer, viewport)` ; un seul `WebGLRenderer` suffit pour les trois.

## Temps (swiftshader, 4 coeurs partagés, ~1 coeur chromium)
- Mise à jour CPU : 1-3 ms / tête ; peinture overlay : <1 ms.
- Rendu + synchro GL : ≈290 ms/image à 1080x1920 (une tête), ≈560-640 ms/image pour le trio 1080x960 ; extraction JPEG+ffmpeg : +70-300 ms. Soit ~1 s/image pour le trio, 20-30 min pour une vidéo de 38 s. À 540x960 : ≈210 ms/image (coût surtout fixe : téléversement des textures 4x et sommets).

## Limites constatées
- Le fond (vitre, meneau) est étiré autour de la tête quand elle tourne (anneau de falloff) : visible à partir de ±8°, très net à ±15° ; une plaque de fond « nettoyée » résoudrait cela (non faite).
- Les sourcils sont décalés (landmarks) : `browUp` est limité (~5 px) car au-delà la texture du sourcil s'étire en traînée sombre.
- Intérieur de bouche : dents/langue génériques (même teinte pour les trois), contour plutôt « dessin » ; /O/ rond approximatif ; pas de dents inférieures nettes.
- Paupières : peau échantillonnée, correct à 3 niveaux ; le trait de cil est un simple tracé ; Lewis : montures de lunettes restent fixes sur la peau (elles bougent avec le maillage, pas de reflet).
- Pas de relighting : la tête tournée garde son éclairage frontal. Cheveux = dôme, pas de mèches indépendantes.
- Regard : ±4 px seulement (iris glissant dans l'ouverture) ; clignement des deux yeux synchronisé sauf `blinkL/blinkR`.
