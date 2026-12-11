#!/usr/bin/env python3
"""Contrôle qualité d'un dossier de rendu : exposition, écrêtage, scintillement, trous dans la séquence."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def luminance(path):
    a = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255
    return a, 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def main(folder):
    frames = sorted(Path(folder).glob("frame_*.png"))
    if not frames:
        sys.exit(f"FAIL: aucune frame dans {folder}")
    problems, prev, diffs = [], None, []
    nums = [int(p.stem.split("_")[1]) for p in frames]
    if nums != list(range(nums[0], nums[0] + len(nums))):
        problems.append("séquence discontinue (frames manquantes)")
    for p in frames:
        rgb, y = luminance(p)
        mean, clip_hi, clip_lo = y.mean(), (y > 0.98).mean(), (y < 0.02).mean()
        if mean < 0.05:
            problems.append(f"{p.name}: image quasi noire ({mean:.3f})")
        if clip_hi > 0.08:
            problems.append(f"{p.name}: {clip_hi:.1%} de pixels brûlés")
        if np.isnan(rgb).any():
            problems.append(f"{p.name}: NaN")
        # fireflies : pixels isolés très brillants par rapport au voisinage
        med = (np.roll(y, 1, 0) + np.roll(y, -1, 0) + np.roll(y, 1, 1) + np.roll(y, -1, 1)) / 4
        fire = ((y - med) > 0.5).sum()
        if fire > 5:
            problems.append(f"{p.name}: {fire} fireflies")
        if prev is not None:
            diffs.append(np.abs(y - prev).mean())
        prev = y
    if diffs:
        d = np.array(diffs)
        spikes = np.where(d > max(d.mean() * 4, 0.02))[0]
        for i in spikes:
            problems.append(f"saut visuel entre {frames[i].name} et {frames[i + 1].name} (Δ={d[i]:.3f})")
    print(f"{len(frames)} frame(s) | luminance moy. dernière frame {mean:.2f} | brûlé {clip_hi:.1%} | écrasé {clip_lo:.1%}")
    if problems:
        print("QA: ÉCHEC")
        for pr in problems[:20]:
            print(" -", pr)
        sys.exit(1)
    print("QA: OK")


if __name__ == "__main__":
    main(sys.argv[1])
