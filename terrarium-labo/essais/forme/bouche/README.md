# Visage parlant : qualité de la bouche (axe « bouche »)

## Contenu
- `moteur/` : copie du moteur photo-tête de `essais/2d5` avec **deux changements** (rien d'existant modifié) :
  - `photohead.js` : nouvelle méthode `paintLips` (lèvres peintes dans l'overlay : bande de lèvre entre contour externe et interne, couleur échantillonnée sur le portrait puis légèrement rosée, lèvre haute plus sombre, reflet sur la lèvre basse, liseré fin ; fondu avec l'ouverture donc le repos et `mm` restent le visage d'origine) ; dents du bas plus sombres (suppression du liseré blanc).
  - `animators.js` (`fromAnim`) : post-traitement visèmes : `jawOpen` plafonné à 0,72 et x0,75 (plus de bouche béante), **fermeture nette sur p/b/m** (`mouthClose` > 0,45 : lèvres jointes, mâchoire ≤ 0,04), sourire x0,85. Désactivable : `opts.viseme=false`.
  - `render.js` : `ROOT` corrigé pour ce dossier. `moteur_avant/` = moteur d'origine, même runner.
- `planche-avant.png` / `planche-apres.png` : 6 visèmes (repos, aa, oh, mm, ee, sourire) x 3 persos, gros plan (rendu 540x960 d'un cadre 270x480 px du portrait). `planche-clips-apres.png` : 5 images du clip de 3 s par perso.
- `clips/` : `apres-<perso>.mp4` (540x960, 3 s, voix l7 « They spend their whole lives… », animation de Michael appliquée aux trois visages), `comparaison-<perso>-avant-apres.mp4` (avant | après). MP4 non committés.
- `vis.sh <dossier>` : rend les 6 visèmes + planche ; `planche.py`.
- `sadtalker/` : traces de la piste A (voir ci-dessous).

## Piste A : SadTalker sur CPU
- **Poids récupérables** (releases GitHub, HTTP 200) : `SadTalker_V0.0.2_256.safetensors` (725 Mo), 512 idem, `mapping_00109/00229`, `auido2exp`, `auido2pose`, `epoch_20.pth`, `BFM_Fitting.zip`, `shape_predictor`, `hub.zip` (s3fd + 2DFAN4), `wav2lip.pth` (436 Mo), `facevid2vid` (2,1 Go). Le code vient de `raw.githubusercontent.com` (aucun clone : script de moisson d'imports). Wav2Lip : repo/releases listés en 403 (pas testé plus loin), MuseTalk/Hallo/LivePortrait non tentés (poids sur huggingface, bloqué).
- **Exécutable** : torch 2.15 CPU (wheel PyPI, Python 3.13) + correctifs (np.float, gfpgan optionnel). Un seul thread : **~11 à 18 s par image 256x256**, soit ~14 à 22 min pour 3 s de clip (75 images), après 1 min de pré-traitement. Sortie 256x256 (à agrandir x4 pour un gros plan 1080 : flou certain).
- Résultat sur nos portraits : voir « Verdict ».

## Verdict
Voir la fin de ce fichier (complété après le test SadTalker).

## Ce qui exigerait des images de l'utilisateur
- 4 à 5 poses de bouche par personnage, générées par son outil à partir du même portrait (même cadrage, même éclairage) : fermée (repos léger), mi-ouverte (e/a), ouverte (aa), « oh/ou » arrondie, « ee » étirée avec dents, f/v (dents hautes sur lèvre basse). Elles remplaceraient l'overlay peint (dents et langue réels du style, lèvres au bon trait) et se mélangeraient par morphing/fondu piloté par les mêmes canaux.
- Un portrait avec la bouche légèrement entrouverte et dents visibles (pour des dents propres à chaque personnage : aujourd'hui génériques).
