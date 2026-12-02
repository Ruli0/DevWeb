#!/usr/bin/env python3
"""Nettoie les découpes (rembg) : alpha érodé + adouci, couleurs « décontaminées » (le fond est remplacé par le prolongement
des couleurs du bord intérieur), fondu latéral. Sorties dans decoupe2/ : {n}_rgba.png (1080x1920 RGBA), {n}_hd.png (portrait4x nettoyé),
meta2.json (rectangle englobant). Usage : /tmp/venv-seg/bin/python nettoyer.py
"""
import json, sys, numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
ICI = __import__('os').path.dirname(__import__('os').path.abspath(__file__))
IMG = ICI + '/../../videos/dialogues/images/'
def bleed(rgb, core):
    """remplace les pixels hors du noyau par la couleur du pixel du noyau le plus proche"""
    d, idx = ndi.distance_transform_edt(~core, return_indices=True)
    return rgb[idx[0], idx[1]]
def affiner(a0, er, sig, base=None, cle=False):
    core = a0 > 0.5
    if cle:   # supprime les trous de ciel (gris-bleu clair peu saturé) près du bord (cheveux bouclés)
        hsv = cv2.cvtColor(base, cv2.COLOR_RGB2HSV).astype(np.float32); sat, val = hsv[:, :, 1] / 255, hsv[:, :, 2] / 255
        dist = ndi.distance_transform_edt(core)
        sky = (sat < 0.30) & (val > 0.50) & (dist < 34) & (np.arange(1920)[:, None] < 1100)
        core = core & ~sky; core = cv2.morphologyEx(core.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    lab, n = ndi.label(core); sz = ndi.sum(core, lab, range(1, n + 1))
    keep = np.isin(lab, [i + 1 for i, s in enumerate(sz) if s > 3000]); holes = ndi.binary_fill_holes(keep) & ~keep; hl, hn = ndi.label(holes); hs = ndi.sum(holes, hl, range(1, hn + 1))
    core = keep | np.isin(hl, [i + 1 for i, q in enumerate(hs) if q < 80])
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * er + 1, 2 * er + 1))
    e = cv2.erode(core.astype(np.uint8), k).astype(np.float32)
    return cv2.GaussianBlur(e, (0, 0), sig), core
meta = {}
for n in ['michael', 'onyx', 'lewis']:
    cut = np.array(Image.open(f'{ICI}/decoupe/{n}_cut.png').convert('RGBA')); base = np.array(Image.open(f'{IMG}{n}/base.png').convert('RGB'))
    a0 = cut[:, :, 3].astype(np.float32) / 254.0
    a, core = affiner(a0, 2, 1.0, base, n == 'michael')
    # fondu latéral (les bras sortent du cadre du portrait) : 70 px
    x = np.arange(1080, dtype=np.float32); f = np.minimum(x, 1079 - x) / 70.0; f = np.clip(f, 0, 1); f = f * f * (3 - 2 * f); a *= f[None, :]
    inner = cv2.erode(core.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(bool)   # noyau sûr : 4 px à l'intérieur
    rgb = bleed(base, inner)
    # à l'intérieur, on garde l'original ; sur la bande de bord (4 px) on prend la couleur prolongée
    w = np.clip(cv2.GaussianBlur(inner.astype(np.float32), (0, 0), 1.5), 0, 1)[:, :, None]
    out = (base * w + rgb * (1 - w)).astype(np.uint8)
    Image.fromarray(np.dstack([out, (a * 255 + 0.5).astype(np.uint8)])).save(f'{ICI}/decoupe2/{n}_rgba.png')
    ys, xs = np.where(a > 0.02); y0, y1 = int(ys.min()), int(ys.max())
    # version HD (zone du visage x360-720 y300-1230 en 4x)
    hd = np.array(Image.open(f'{IMG}{n}/portrait4x.png').convert('RGB')); hh, hw = hd.shape[:2]
    big = cv2.resize(inner.astype(np.uint8)[300:1230, 360:720], (hw, hh), interpolation=cv2.INTER_NEAREST).astype(bool)
    big = cv2.erode(big.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(bool)
    hrgb = bleed(hd, big); wh = np.clip(cv2.GaussianBlur(big.astype(np.float32), (0, 0), 3), 0, 1)[:, :, None]
    Image.fromarray((hd * wh + hrgb * (1 - wh)).astype(np.uint8)).save(f'{ICI}/decoupe2/{n}_hd.png')
    meta[n] = {'y0': y0 - 4, 'y1': y1 + 4}; print(n, meta[n])
json.dump(meta, open(ICI + '/decoupe2/meta2.json', 'w'))
