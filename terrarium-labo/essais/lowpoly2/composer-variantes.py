#!/usr/bin/env python3
"""Compose variantes/variante-NN.png (3 persos côte à côte, numéro en grand), planche-10-variantes.png (grille 2x5) et variantes.md à partir de /tmp/lp2/var/ (rendre-variantes.sh)."""
import cv2, numpy as np, re
from PIL import Image, ImageDraw, ImageFont
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 66); FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 19)
src = open('lp2-variantes.js').read()
noms = {int(n): t for n, t in re.findall(r"n: (\d+), nom: '([^']*)'", src)}
cells = []
for N in range(1, 11):
    row = np.hstack([cv2.imread(f'/tmp/lp2/var/v{N}_{w}.png')[150:800] for w in 'MOL'])
    pil = Image.new('RGB', (row.shape[1], 90), (0, 0, 0)); d = ImageDraw.Draw(pil); d.text((18, 6), str(N), font=FB, fill=(255, 220, 80))
    t = noms[N]; cut = t.rfind(' ', 0, 98) if len(t) > 98 else len(t); d.text((170, 14), t[:cut], font=FS, fill=(255, 255, 255)); d.text((170, 48), t[cut:].strip(), font=FS, fill=(255, 255, 255))
    im = np.vstack([cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR), row]); cv2.imwrite(f'variantes/variante-{N:02d}.png', im); cells.append(cv2.resize(im, (810, 370)))
cv2.imwrite('variantes/planche-10-variantes.png', np.vstack([np.hstack(cells[i:i + 2]) for i in range(0, 10, 2)]))
open('variantes/variantes.md', 'w').write("# 10 variantes de bustes + bras (Michael / Onyx / Lewis)\n\nRendre la variante choisie en vidéo : `node rendre.js tout --dir /tmp/lp2/fr-vNN --procs 2 --cpus 0,1 --variante NN && bash assembler.sh /tmp/lp2/fr-vNN -vNN` (sortie `lowpoly2-vNN-plage-final.mp4`). Sans `--variante` : V6.\n\n" + "\n".join(f"- **{n}** : {noms[n]}" for n in sorted(noms)) + "\n")
