# Voix plus naturelles (axe « voix »)

## Écouter et choisir
`echantillons/<michael|onyx|lewis>/<perso>-l<1|7|11>-<variante>.mp3` : mêmes 3 répliques (l1, l7, l11) dites par chaque voix.
- `0-actuel` : voix-en.py actuel (profil naturel + confiance)
- `1-doux` : voix-en2 : phrases découpées aux « ... » et virgules longues, débit/pauses selon l'émotion, EQ + compression + déssibilisation, sec (plage : pas de pièce)
- `2-presence` : 1 + proximité micro, doublage léger (retard 16 ms qui ondule), respiration discrète, densité douce  (**recommandée**)
- `3-expressif` : 2 + fin d'affirmation qui descend / question qui monte via vocodeur WORLD (formants conservés ; risque d'un léger grain de vocodeur : à écouter)
- `4-pocket` : autre moteur (Pocket-TTS, clonage de la prise `2-presence` de l1/l7) ; plus court, très peu de pauses : voir limites
`reactions/` : rires (ricane, court, moyen, long), soupir, hm, souffle de nez, respiration, synthétisés (source glottale + formants, rafales irrégulières).
`mesures.json` : mesures par fichier (F0 médiane/écart/plage, pauses, LUFS, LRA, crête).

## Régénérer tout le dialogue (meilleure config)
    /tmp/venv-voix/bin/python essais/forme/voix/scripts/voix-en2.py dialogue videos/dialogues/amis-legumes-hb.json --variante 2 --sortie /tmp/dialogue-v2
(l1.wav … l11.wav à 44,1 kHz mono -16 LUFS + ecoute.mp3 ; `--variante 3` pour l'expressif ; BREATH=0 coupe les respirations). Jetons utilisables dans le texte : [laugh] [chuckle] [sigh] [hm] [breath] [snort].
Environnement : venv `/tmp/venv-voix` (numpy>=2, kokoro-onnx, scipy, soundfile, pyloudnorm, pyworld + setuptools<81, piper-tts, sherpa-onnx), modèles Kokoro dans /tmp/voix-modeles. Rejouer les échantillons : `scripts/echantillons.py`.

## Mesures (moyenne sur 9 fichiers par variante)
| variante | F0 méd. Hz | écart st | plage st | LUFS | crête dB |
|---|---|---|---|---|---|
| 0 actuel | 115.8 | 3.96 | 12.0 | -18.4 | -2.0 |
| 1 doux | 115.8 | 3.95 | 12.0 | -16.0 | -1.0 |
| 2 presence | 115.2 | 3.86 | 12.1 | -15.5 | -1.5 |
| 3 expressif | 114.7 | 4.07 | 12.5 | -15.1 | -1.1 |
| 4 pocket | 115.0 | 3.25 | 10.4 | -15.5 | -1.1 |
La hauteur n'est plus jamais décalée par rééchantillonnage (F0 identique à Kokoro natif) ; niveaux homogènes à -16 LUFS. La variation de F0 reste celle de Kokoro (pas de gain mesuré) : le gain attendu vient du timbre (EQ/proximité/doublage), des pauses et de la respiration. Les mesures ne remplacent pas l'écoute.

## Autres moteurs testés
- Piper (voix des releases GitHub k2-fsa/sherpa-onnx `tts-models`, joués avec le paquet PyPI piper-tts ; sherpa-onnx 2.0.3 seul ne phonémise pas) : ryan-high (F0 125 Hz), hfc_male, joe, alan (GB), northern_english_male : fonctionnent, mais les « ... » ne produisent aucune pause et la prosodie est plus plate que Kokoro ; non retenus (fichiers dans /tmp/voix-moteurs/p_*.wav).
- Pocket-TTS (sherpa releases) : marche hors ligne mais exige un audio de référence ; ici cloné sur du Kokoro, il en hérite la platitude (plage 10 st). Variante 4 fournie pour comparaison seulement. Kitten-mini téléchargé, non évalué. HF, Silero (models.silero.ai) : inaccessibles.
- Rires réels : seul ESC-50 (raw GitHub) est joignable, licence CC BY-NC : non utilisé ; synthèse améliorée à la place.
