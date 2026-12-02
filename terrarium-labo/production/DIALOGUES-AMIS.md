# Dialogues « trois amis » (labo, 2 déc. 2026)

Copie de travail `terrarium-labo/` (le dossier `terrarium/` d'origine n'est pas touché). Une vidéo = un scénario (JSON) + trois portraits.

## Recette « nouvelle vidéo » (chaîne 2D validée, gratuite, sans GPU)
1. Écrire `videos/dialogues/<id>.json` (modèle : `amis-legumes-hb.json` : personnages M/O/L avec `voix`, `profil`, `vitesse`, `confiance` ; lignes `{qui, texte, pause}` ; champ `publication` avec la mention IA).
2. Portraits : `videos/dialogues/images/<perso>/base.png` (1080×1920, générés avec un outil d'images IA ; non versionnés), puis `python3 scripts/portrait-hd.py …/base.png` (super-résolution ×4, OpenCV 4.9 + modèle EDSR dans /tmp/sr).
3. Voix : `PROFIL=naturel python3 scripts/voix-en.py dialogue videos/dialogues/<id>.json am_michael` (Kokoro hors ligne, modèles dans /tmp/voix-modeles ; voix retenues : Michael = am_michael 70 % + bm_fable 30 %, Onyx = am_onyx 60 % + am_adam 40 %, Lewis = bm_fable ; `confiance` = ton assuré/moqueur).
4. Rendu : `node scripts/dialogue-haut-bas.js videos/dialogues/<id>.json` → MP4 1080×1920, H.264/AAC, −14 LUFS, + `couverture.png` + `publication.txt` (activer « Contenu généré par IA » dans TikTok ; musique : ajoutée par l'auteur dans TikTok).
Mise en page validée par l'auteur : trois bustes en haut (le locuteur éclairé), décor 3D de supermarché animé en bas.

## Décisions
- 2 déc. : abandon de la 3D « maison » (essais/3d/) comme voie principale : modèles Rocketbox repeints + animation procédurale = rendu « jeu récent » correct mais loin du style PS2/PS3 des références ; coût de rendu élevé. Gardé en archive.
- 2 déc. : pour un rendu « cinématique » avec mouvement du corps, il faut un modèle vidéo IA (Veo 3 testé avec succès par l'auteur ; payant). Pistes gratuites à surveiller : LTX-2, LongCat-Video-Avatar, Wan 2.x sur GPU gratuit (Kaggle/Colab), crédits gratuits des sites. Non testé ici (pas de GPU, Hugging Face bloqué).
- Règle : toute vidéo à voix générée est signalée « contenu généré par IA » (légende + réglage TikTok).

## Limites connues de la chaîne 2D
Visages animés par maillage (rotation ≤ ±12°, bouche « dessin », sourcils limités), pas de mouvement du corps ni des mains, fond qui s'étire un peu autour de la tête.
