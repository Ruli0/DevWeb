# Mains et gestes par couches (« marionnette »)

Torse+tête / avant-bras G / avant-bras D / mains, en RGBA, animés en three.js (maillages déformés CPU, déterministes en t).

- `decouper.py <michael|onyx|lewis>` + `points.json` : découpe (peau+montre par couleur, polygones d'avant-bras posés à la main), inpainting Telea des manchettes sous les mains, reconstruction du bas du torse (bandes miroir + ombre), écrit `couches/<nom>_{torse,avantbrasG,avantbrasD,mains}.png` et `<nom>_meta.json`. Lancer avec `/tmp/venv-seg/bin/python`.
- `gestes.js` : `RENDU.Gestes` ; `await G.ready; scene.add(G.group); G.play('menton', 3.2); G.update(t)`. Gestes : `explique`, `menton`, `haussement`, `frotte`. Ressorts amortis en forme fermée (réponses indicielles 2e ordre, pas d'état -> compatible rendu par blocs entrelacés). `G.setTorsoMap(tex)` pour la texture PhotoHead (canevas 1080x1920), `opts.material(tex, couche)` pour le shader de carton.js. Repère : groupe centré sur le portrait, S m/px.
- `test.html`, `rendre-test.js`, `planche.py` : banc d'essai (`node rendre-test.js michael "explique@1,menton@4.5" 0 14 420 /tmp/seq 540`).
- `controle/` : planches (explique, menton, haussement, frotte, onyx_lewis) et `michael_gestes.mp4` (14,5 s, non versionné).
