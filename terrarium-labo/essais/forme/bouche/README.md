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
- **Résultat (Michael, 3 s de l7, mesuré)** : 21 min 29 s sur 1 coeur (16 min de rendu, 13 s/image), `sadtalker/michael-sadtalker-256.mp4` + `planche-sadtalker-michael.png`. Le visage est détecté et l'identité conservée, mais : **256x256 flou** (x4 pour un gros plan = bouillie), **la bouche bouge à peine** (lèvres qui se déforment de quelques pixels, jamais d'ouverture ni de dents : le modèle, entraîné sur des visages réels, n'invente pas d'intérieur de bouche pour un visage illustré), tête légèrement mobile, fond et cheveux un peu déformés, perte de la netteté du trait. Onyx et Lewis non lancés (même verdict attendu, 21 min chacun).

## Verdict
**Piste B (notre moteur amélioré) l'emporte nettement.** SadTalker : 21 min CPU pour 3 s, 256 px, bouche quasi immobile sur nos portraits stylisés : inutilisable (A abandonnée ; hybride sans intérêt, SadTalker ne fournit pas la bouche que nous voulons). Moteur amélioré : coût inchangé (~115 ms/image de scène, +<1 ms de peinture), lèvres avec volume et couleur (fini le trou noir dans une peau lisse), fermeture nette sur p/b/m, ouverture plafonnée, repos détendu inchangé. Limites honnêtes qui restent : dents et langue génériques (même teinte pour les trois), pas de dents f/v dédiées (le visème f/v n'existe pas : approché par `mouthClose` + `lowerLipDown`), lèvres peintes un peu « vectorielles » avec liseré, pas de relighting. Pour passer de « correct » à « excellent » il faut les poses de bouche fournies par l'utilisateur (ci-dessous).
**Intégration** : copier `moteur/photohead.js` (méthode `paintLips`) et le bloc « post-traitement bouche » de `moteur/animators.js` dans `essais/2d5/` ; recalibrer au besoin `0.72`/`0.75` (ouverture). Les anciens gros plans flous restent limités par la résolution du portrait (portrait4x).

## Ce qui exigerait des images de l'utilisateur
- 4 à 5 poses de bouche par personnage, générées par son outil à partir du même portrait (même cadrage, même éclairage) : fermée (repos léger), mi-ouverte (e/a), ouverte (aa), « oh/ou » arrondie, « ee » étirée avec dents, f/v (dents hautes sur lèvre basse). Elles remplaceraient l'overlay peint (dents et langue réels du style, lèvres au bon trait) et se mélangeraient par morphing/fondu piloté par les mêmes canaux.
- Un portrait avec la bouche légèrement entrouverte et dents visibles (pour des dents propres à chaque personnage : aujourd'hui génériques).
