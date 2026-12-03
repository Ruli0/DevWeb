#!/usr/bin/env python3
"""Décimation : carte de profondeur + silhouette -> maillage low-poly (Delaunay sur points échantillonnés selon l'importance).
Usage : /tmp/venv-seg/bin/python construire.py [--tris 3600] [--tex 432] [noms...]
Écrit maillages/{nom}.json : positions (px du carton, x droite, y haut depuis le bas du carton), z (m), uv, indices (face avant), contour (arrière/épaisseur).
Repère : carton = 1080 x (y1-y0) px du portrait ; PX = 0,85/1080 m par pixel (comme 2d5/carton.js)."""
import json, sys, os, numpy as np, cv2
from PIL import Image
from scipy.spatial import Delaunay, cKDTree
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
args = sys.argv[1:]; TRIS = 3600; names = []
i = 0
while i < len(args):
    if args[i] == '--tris': TRIS = int(args[i+1]); i += 2
    else: names.append(args[i]); i += 1
names = names or ['michael', 'onyx', 'lewis']
meta = json.load(open(f'{R}/2d5/decoupe2/meta2.json'))
rng = np.random.default_rng(7)
for n in names:
    y0, y1 = meta[n]['y0'], meta[n]['y1']; Hp = y1 - y0
    cm = json.load(open(f'{R}/forme/profondeur/cartes/{n}_h.json'))
    hp = np.array(Image.open(f'{R}/forme/profondeur/cartes/{n}_h.png')).astype(np.float64)
    h = (hp[..., 0] * 256 + hp[..., 1]) / 65535.0     # 0..1 -> hauteur m = h*zmax*0.45
    hh, ww = h.shape                                   # demi-résolution
    rgba = np.array(Image.open(f'{R}/2d5/decoupe2/{n}_rgba.png'))[y0:y1]
    a = cv2.resize(rgba[..., 3], (ww, hh), interpolation=cv2.INTER_AREA)
    mask = (a > 100).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))   # retire les mèches fines (parois parasites)
    nl, lab, st, _ = cv2.connectedComponentsWithStats(mask)
    keep = np.zeros_like(mask)
    for k in range(1, nl):
        if st[k, 4] > 300: keep[lab == k] = 1
    mask = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))   # +1 px : couvre l'alpha de la tête animée
    # --- contour simplifié (points imposés) ---
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cs = [c for c in cs if len(c) > 30]
    bpts = []
    for c in cs:
        ap = cv2.approxPolyDP(c, 2.2, True)[:, 0, :].astype(float)
        for k in range(len(ap)):   # subdivision des longs côtés
            p, q = ap[k], ap[(k + 1) % len(ap)]; L = np.hypot(*(q - p)); m = max(1, int(np.ceil(L / 26)))
            for s in range(m): bpts.append(p + (q - p) * s / m)
    bpts = np.array(bpts)
    # --- densité : relief + visage ---
    hs = cv2.GaussianBlur(h, (0, 0), 1.6)
    gx = cv2.Sobel(hs, cv2.CV_64F, 1, 0, ksize=3); gy = cv2.Sobel(hs, cv2.CV_64F, 0, 1, ksize=3)
    lap = np.abs(cv2.Laplacian(cv2.GaussianBlur(h, (0, 0), 2.2), cv2.CV_64F))
    imp = np.hypot(gx, gy); imp = imp / (np.percentile(imp[mask > 0], 97) + 1e-9) + 0.6 * lap / (np.percentile(lap[mask > 0], 97) + 1e-9)
    imp = np.clip(imp, 0, 2.0)
    lm = json.load(open(f'{R}/3d/landmarks/{n}.json')); bx0, by0, bx1, by1 = lm['bbox']
    cx, cy = (bx0 + bx1) / 4, ((by0 + by1) / 2 - y0) / 2; rx, ry = (bx1 - bx0) / 2 * 0.62, (by1 - by0) / 2 * 0.80   # demi-res
    yy, xx = np.mgrid[0:hh, 0:ww]
    face = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) ** 1.5)            # 1 sur le visage
    dens = (0.25 + imp) * (1 + 2.4 * face)
    dens = cv2.GaussianBlur(dens, (0, 0), 2.0) * mask
    # --- points intérieurs : tirage selon la densité puis relaxation de Lloyd pondérée (rouge : points de contour fixes) ---
    inner_mask = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    dens_i = dens * inner_mask
    Nb = len(bpts)
    # estimation : triangles ~ 2*Ni + Nb  -> Ni = (TRIS - Nb) / 2
    Ni = max(50, (TRIS - Nb) // 2)
    flat = dens_i.ravel(); pr = flat / flat.sum()
    idx = rng.choice(flat.size, size=Ni, replace=False, p=pr)
    P = np.stack([idx % ww, idx // ww], 1).astype(float) + rng.random((Ni, 2)) - 0.5
    px_all = np.stack([xx.ravel(), yy.ravel()], 1).astype(float); w_all = dens_i.ravel() + 1e-9
    sel = w_all > 1e-6; px_s = px_all[sel]; w_s = w_all[sel]
    for it in range(14):
        tree = cKDTree(np.vstack([P, bpts])); _, owner = tree.query(px_s)
        ok = owner < Ni
        num = np.zeros((Ni, 2)); den = np.zeros(Ni)
        np.add.at(num, owner[ok], px_s[ok] * w_s[ok, None]); np.add.at(den, owner[ok], w_s[ok])
        m = den > 0; P[m] = num[m] / den[m, None]
    pts = np.vstack([bpts, P])
    # --- Delaunay, on retire ce qui sort du masque ---
    tri = Delaunay(pts).simplices
    cen = pts[tri].mean(1)
    ci = np.clip(np.round(cen).astype(int), 0, [ww - 1, hh - 1])
    inside = mask[ci[:, 1], ci[:, 0]] > 0
    # arêtes très longues entre points de contour (ponts sur des concavités)
    e = np.stack([np.hypot(*(pts[tri[:, i]] - pts[tri[:, (i + 1) % 3]]).T) for i in range(3)], 1)
    tri = tri[inside & (e.max(1) < 90)]
    # orientation (anti-horaire en y vers le haut) + retire dégénérés
    A = pts[tri]; ar = 0.5 * ((A[:, 1, 0] - A[:, 0, 0]) * (A[:, 2, 1] - A[:, 0, 1]) - (A[:, 2, 0] - A[:, 0, 0]) * (A[:, 1, 1] - A[:, 0, 1]))
    tri = tri[np.abs(ar) > 0.5]
    # sommets utilisés
    used = np.unique(tri); remap = -np.ones(len(pts), int); remap[used] = np.arange(len(used)); tri = remap[tri]; pts = pts[used]
    nb_used = int((remap[:Nb] >= 0).sum())
    # --- hauteur (m) au sommet : profondeur lissée, bord biseauté ---
    hz = cv2.GaussianBlur(h, (0, 0), 2.6)
    ix = np.clip(pts[:, 0], 0, ww - 1.001); iy = np.clip(pts[:, 1], 0, hh - 1.001); x0i = ix.astype(int); y0i = iy.astype(int); fx = ix - x0i; fy = iy - y0i
    hv = hz[y0i, x0i] * (1 - fx) * (1 - fy) + hz[y0i, x0i + 1] * fx * (1 - fy) + hz[y0i + 1, x0i] * (1 - fx) * fy + hz[y0i + 1, x0i + 1] * fx * fy
    dist = cv2.distanceTransform(keep, cv2.DIST_L2, 3)     # distance au bord réel
    dv = dist[np.clip(pts[:, 1].round().astype(int), 0, hh - 1), np.clip(pts[:, 0].round().astype(int), 0, ww - 1)]
    bevel = np.clip(dv / 9.0, 0, 1) ** 0.6 * 0.6 + 0.4          # recul du bord (biseau doux)
    z_m = hv * cm['zmax'] * 0.45 * bevel
    # contour ordonné de la face avant (pour l'épaisseur) : arêtes de bord = arêtes appartenant à un seul triangle
    from collections import Counter
    ec = Counter()
    for t in tri:
        for i in range(3):
            a_, b_ = int(t[i]), int(t[(i + 1) % 3]); ec[(a_, b_) if a_ < b_ else (b_, a_)] += 1
    bedges = [list(k) for k, v in ec.items() if v == 1]
    # dos : Delaunay des seuls sommets de contour, filtré par le masque (~150 triangles)
    bv = np.unique(np.array(bedges).ravel()); bp = pts[bv]
    bt = bv[Delaunay(bp).simplices]; bc = pts[bt].mean(1); bci = np.clip(np.round(bc).astype(int), 0, [ww - 1, hh - 1])
    ee = np.stack([np.hypot(*(pts[bt[:, i]] - pts[bt[:, (i + 1) % 3]]).T) for i in range(3)], 1)
    bt = bt[(mask[bci[:, 1], bci[:, 0]] > 0) & (ee.max(1) < 140)]
    # coordonnées carton (px pleine résolution, y vers le haut) ; uv
    X = pts[:, 0] * 2.0; Yd = pts[:, 1] * 2.0           # y vers le bas
    colimg = np.array(Image.open(f'{R}/2d5/decoupe2/{n}_rgba.png').convert('RGB'))[y0:y1]
    colimg = cv2.GaussianBlur(cv2.resize(colimg, (ww, hh), interpolation=cv2.INTER_AREA), (0, 0), 1.5)
    # couleur du sommet : prise 3 px vers l'intérieur (les parois du contour n'échantillonnent donc jamais le noir hors alpha)
    gyy, gxx = np.gradient(cv2.GaussianBlur(dist, (0, 0), 2.0)); inx = pts[:, 0] + 3.0 * np.sign(gxx[np.clip(pts[:, 1].round().astype(int), 0, hh - 1), np.clip(pts[:, 0].round().astype(int), 0, ww - 1)]); iny = pts[:, 1] + 3.0 * np.sign(gyy[np.clip(pts[:, 1].round().astype(int), 0, hh - 1), np.clip(pts[:, 0].round().astype(int), 0, ww - 1)])
    cc = colimg[np.clip(iny.round().astype(int), 0, hh - 1), np.clip(inx.round().astype(int), 0, ww - 1)]
    out = dict(name=n, w=1080, h=Hp, zmax=cm['zmax'], PX=0.85 / 1080,
               x=np.round(X, 2).tolist(), y=np.round(Hp - Yd, 2).tolist(), z=np.round(z_m, 5).tolist(),
               u=np.round(X / 1080, 5).tolist(), v=np.round(1 - Yd / Hp, 5).tolist(), tri=tri.reshape(-1).tolist(), bedges=bedges, ui=np.round(inx * 2.0 / 1080, 5).tolist(), vi=np.round(1 - iny * 2.0 / Hp, 5).tolist(), c=cc.reshape(-1).tolist(), btri=bt.reshape(-1).tolist())
    os.makedirs(os.path.join(os.path.dirname(__file__), 'maillages'), exist_ok=True)
    json.dump(out, open(os.path.join(os.path.dirname(__file__), 'maillages', f'{n}.json'), 'w'), separators=(',', ':'))
    print(n, 'sommets', len(pts), 'triangles face', len(tri), 'contour', len(bedges), 'dos', len(bt), 'z max (m)', round(float(z_m.max()), 3))
    # aperçu filaire
    vis = np.array(Image.open(f'{R}/2d5/decoupe2/{n}_rgba.png').convert('RGB'))[y0:y1]; vis = cv2.resize(vis, (ww, hh))
    for t in tri: cv2.polylines(vis, [np.round(pts[t]).astype(np.int32)], True, (255, 255, 0), 1)
    Image.fromarray(vis).save(f'/tmp/hy_fil_{n}.png')
