#!/usr/bin/env python3
"""Prépare, pour chaque personnage, la tête « reliefée » : texture RGBA 512x640 (projection frontale du portrait, calée sur les
landmarks MediaPipe : yeux au centre, échelle = écart interpupillaire), variantes sans lèvres / yeux fermés (inpainting), et un maillage
de grille (heightfield : gonflement du masque + relief des landmarks + bosses sculptées) exporté en JSON.
  /tmp/venv-lm312/bin/python prep.py [michael onyx lewis]"""
import json, sys, numpy as np, cv2
from scipy import ndimage as ndi
from scipy.interpolate import LinearNDInterpolator
R = '../../videos/dialogues/images/'
KEYS = {'michael': 'M', 'onyx': 'O', 'lewis': 'L'}
XW, YMIN, YMAX = 0.14, -0.17, 0.18          # rectangle texture en espace tête (m) : X in [-XW,XW], Y in [YMIN,YMAX]
TW, TH = 512, 640
H = 0.0046                                   # pas de grille (m)

def seg(im, P, d):
    x0, y0, x1, y1 = 330, 480, 770, 1000
    roi = im[y0:y1, x0:x1].copy(); mask = np.full(roi.shape[:2], cv2.GC_PR_BGD, np.uint8)
    cv2.ellipse(mask, (210, 250), (150, 215), 0, 0, 360, cv2.GC_PR_FGD, -1); cv2.ellipse(mask, (210, 270), (100, 160), 0, 0, 360, cv2.GC_FGD, -1)
    oval = (P[d['indices']['face_oval'], :2] - [x0, y0]).astype(np.int32); cv2.fillConvexPoly(mask, cv2.convexHull(oval), cv2.GC_FGD)
    cv2.rectangle(mask, (0, 0), (439, 12), cv2.GC_BGD, -1); cv2.rectangle(mask, (0, 0), (12, 519), cv2.GC_BGD, -1); cv2.rectangle(mask, (427, 0), (439, 519), cv2.GC_BGD, -1)
    cv2.grabCut(roi, mask, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    full = np.zeros(im.shape[:2], np.uint8); full[y0:y1, x0:x1] = ((mask == 1) | (mask == 3)) * 255
    return full

def run(n):
    d = json.load(open(f'../3d/landmarks/{n}.json')); P = np.array(d['points']); I = d['indices']
    im = cv2.imread(R + n + '/base.png'); ir, il = P[468, :2], P[473, :2]; iod = np.linalg.norm(ir - il); k = 0.075 / iod
    ang = np.arctan2(il[1] - ir[1], il[0] - ir[0]); o = (ir + il) / 2; ca, sa = np.cos(ang), np.sin(ang)
    person = seg(im, P, d)
    # coupe sous la bouche : on garde le masque complet au-dessus, l'ovale du visage (dilaté) en dessous
    chin = P[152, 1]; ycut = o[1] + 0.62 * (chin - o[1]); hull = np.zeros_like(person); cv2.fillConvexPoly(hull, cv2.convexHull(P[I['face_oval'], :2].astype(np.int32)), 255)
    hull = cv2.dilate(hull, np.ones((9, 9), np.uint8)); rows = np.arange(im.shape[0])[:, None] > ycut
    person = np.where(rows, person & hull, person).astype(np.uint8)
    # px par texel
    s = (XW * 2 / TW) / k
    # dst texel (i,j) -> head (X,Y) -> src px
    # src = o + [ca*(X/k) - sa*(-Y/k)... ] (rotation d'angle ang)
    A = np.array([[ca * s, -sa * s], [sa * s, ca * s]]); # src_x = ox + ca*dx - sa*dy ; dx=(i+.5-TW/2)*s ; dy=(j+.5-jc)*s  (dy positive downward)
    jc = (YMAX / (YMAX - YMIN)) * TH      # ligne de Y=0
    b = o - A @ np.array([TW / 2 - 0.0, jc]) + A @ np.array([0.0, 0.0])
    M = np.hstack([A, b[:, None]]).astype(np.float64)
    warp = lambda img, flag=cv2.INTER_LANCZOS4: cv2.warpAffine(img, M, (TW, TH), flags=flag | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    col = warp(im); m = warp(person, cv2.INTER_LINEAR)
    # lissage du masque + érosion 1 px pour éviter les liserés de fond
    m = cv2.GaussianBlur(m, (0, 0), 1.0); mb = (m > 150).astype(np.uint8); mb = cv2.erode(mb, np.ones((3, 3), np.uint8))
    # étalement des couleurs hors masque (plus proche pixel valide)
    idx = ndi.distance_transform_edt(mb == 0, return_distances=False, return_indices=True); sm = col[idx[0], idx[1]]
    if n == 'lewis':   # retire les montures peintes (remplacées par une vraie géométrie fine)
        LENS = [(130, 323), (142, 316), (210, 314), (232, 320), (239, 334), (236, 352), (224, 378), (205, 389), (165, 388), (142, 372), (129, 345)]
        band = np.zeros((TH, TW), np.uint8)
        for poly in (LENS, [(511 - x, y) for x, y in LENS]): cv2.polylines(band, [np.array(poly, np.int32)], True, 255, 11)
        cv2.line(band, (232, 330), (280, 330), 255, 11); cv2.line(band, (96, 326), (132, 326), 255, 12); cv2.line(band, (380, 326), (415, 326), 255, 12)
        dd = np.abs(sm.astype(int) - cv2.medianBlur(sm, 13).astype(int)).sum(2); gm = ((dd > 18) & (band > 0)).astype(np.uint8) * 255
        gm = cv2.dilate(gm, np.ones((3, 3), np.uint8)); sm = cv2.inpaint(sm, gm, 4, cv2.INPAINT_TELEA)
    alpha = cv2.GaussianBlur((mb * 255).astype(np.uint8), (0, 0), 0.8)
    # landmarks -> texels / espace tête
    def toX(p):  # px portrait -> (X,Y) tête
        q = (np.array(p[:2]) - o) * k; return [float(ca * q[0] + sa * q[1]), float(-(-sa * q[0] + ca * q[1]))]
    def toT(p):  # -> texel
        X, Y = toX(p); return [(X + XW) / (2 * XW) * TW, (YMAX - Y) / (YMAX - YMIN) * TH]
    # vérification du calage : points yeux
    LP = np.array([toT(p) for p in P]); 
    out = {}
    base = np.dstack([sm, alpha]); cv2.imwrite(f'tex/{n}_head.png', base)
    # lèvres : polygone enveloppe, inpainting
    lipm = np.zeros((TH, TW), np.uint8); cv2.fillConvexPoly(lipm, cv2.convexHull(LP[I['lips']].astype(np.int32)), 255); lipm = cv2.dilate(lipm, np.ones((11, 15), np.uint8))
    nolips = cv2.inpaint(sm, lipm, 7, cv2.INPAINT_TELEA)
    # yeux : polygone des contours, inpainting + cils dessinés
    eyem = np.zeros((TH, TW), np.uint8); eyes = []
    for key in ('left_eye', 'right_eye'):
        pts = LP[I[key]]; hull_e = cv2.convexHull(pts.astype(np.int32)); cv2.fillConvexPoly(eyem, hull_e, 255); eyes.append(pts)
    eyem = cv2.dilate(eyem, np.ones((3, 3), np.uint8)); noeyes = cv2.inpaint(sm, eyem, 6, cv2.INPAINT_TELEA)
    both = cv2.inpaint(nolips, eyem, 6, cv2.INPAINT_TELEA)
    # cils : ligne sombre le long de la paupière supérieure (courbe moyenne des points du contour)
    def lash(img):
        img = img.copy()
        for key in ('left_eye', 'right_eye'):
            pts = LP[I[key]]; xs = pts[:, 0]; cx = xs.mean(); ordr = np.argsort(xs); pts = pts[ordr]
            xmin, xmax = xs.min(), xs.max(); ymean = pts[:, 1].mean()
            # courbe : milieu de l'oeil, légèrement arquée vers le bas
            line = np.array([[xmin - 1, ymean + 0.8], [cx, ymean + 2.2], [xmax + 1, ymean + 0.8]])
            xx = np.linspace(xmin - 1, xmax + 1, 20); yy = np.interp(xx, line[:, 0], line[:, 1]); yy = ymean + 0.6 + (1 - ((xx - cx) / ((xmax - xmin) / 2)) ** 2) * 1.8
            c = np.array([[x, y] for x, y in zip(xx, yy)], np.float32).reshape(-1, 1, 2)
            cv2.polylines(img, [np.round(c * 8).astype(np.int32)], False, (22, 16, 18), 2, cv2.LINE_AA, 3)
        return img
    noeyes = lash(noeyes); both = lash(both)
    cv2.imwrite(f'tex/{n}_nolips.png', nolips); cv2.imwrite(f'tex/{n}_noeyes.png', noeyes); cv2.imwrite(f'tex/{n}_both.png', both)
    # --- couleurs ---
    bgr = lambda v: [int(v[2]), int(v[1]), int(v[0])]
    def med(mask): return bgr(np.median(sm[mask > 0], axis=0))
    cheek = np.zeros((TH, TW), np.uint8)
    for li in (50, 280): cv2.circle(cheek, tuple(np.round(LP[li]).astype(int)), 9, 255, -1)
    skin = med(cheek); lipcol = med(cv2.erode(lipm, np.ones((9, 9), np.uint8))) if cv2.erode(lipm, np.ones((9, 9), np.uint8)).any() else skin
    yy, xx = np.mgrid[0:TH, 0:TW]; Yh = YMAX - yy / TH * (YMAX - YMIN)
    hairpix = (mb > 0) & (Yh > 0.085); hc = sm[hairpix]
    hair = bgr(np.median(hc, axis=0)); lum = hc.sum(1); hair2 = bgr(np.percentile(hc[lum <= np.percentile(lum, 20)], 50, axis=0)); hair3 = bgr(np.percentile(hc[lum >= np.percentile(lum, 85)], 50, axis=0))
    # --- relief ---
    gx = np.arange(-XW, XW + 1e-9, H); gy = np.arange(YMIN, YMAX + 1e-9, H); GX, GY = np.meshgrid(gx, gy)
    tx = (GX + XW) / (2 * XW) * TW - 0.5; ty = (YMAX - GY) / (YMAX - YMIN) * TH - 0.5
    mg = ndi.map_coordinates((mb * 255.0), [ty, tx], order=1) > 127; mg = ndi.binary_fill_holes(mg)
    D = ndi.distance_transform_edt(mg) * H
    Dr = 0.085; q = np.clip(D / Dr, 0, 1); infl = np.sqrt(1 - (1 - q) ** 2)
    Zmax = 0.075; z = infl * Zmax
    # relief MediaPipe
    Pk = np.array([toX(p) for p in P[:468]]); zr = -(P[:468, 2]) * k; zr -= np.mean(zr[I['face_oval']] if False else zr)
    ov = [i for i in I['face_oval'] if i < 468]
    f = LinearNDInterpolator(Pk, zr, fill_value=np.nan); zz = f(GX, GY); inside = ~np.isnan(zz); zz = np.nan_to_num(zz)
    zz = cv2.GaussianBlur(zz.astype(np.float32), (0, 0), 1.3); wf = cv2.GaussianBlur(inside.astype(np.float32), (0, 0), 2.0)
    zz = (zz - zz[inside].min()) if inside.any() else zz
    z = z + 1.25 * zz * wf * (infl > 0.15)
    # bosses sculptées (espace tête)
    def G(cx, cy, sx, sy, a): return a * np.exp(-(((GX - cx) / sx) ** 2 + ((GY - cy) / sy) ** 2))
    t = lambda i: toX(P[i]); eL, eR = toX(P[468]), toX(P[473]); mc = toX(P[13]); ch = toX(P[152]); nt = toX(P[4])
    brR = np.mean([toX(P[i]) for i in I['right_eyebrow']], 0); brL = np.mean([toX(P[i]) for i in I['left_eyebrow']], 0)
    z += G(0, ch[1] + 0.012, 0.030, 0.014, 0.010)                    # menton proéminent
    z += G(0, nt[1] + 0.018, 0.011, 0.040, 0.008)                    # arête du nez
    for e, br in ((eL, brL), (eR, brR)):
        z += G(br[0], br[1] + 0.002, 0.026, 0.008, 0.009)           # arcade sourcilière
        z += G(e[0], e[1] - 0.002, 0.014, 0.008, -0.008)            # orbite creusée
        z += G(e[0] * 1.18, e[1] - 0.034, 0.024, 0.016, 0.009)      # pommette
    z += G(0, mc[1], 0.026, 0.008, 0.006)                            # lèvres
    z += G(0, mc[1] - 0.026, 0.024, 0.009, -0.005)                   # creux sous la lèvre
    for sg in (-1, 1): z += G(sg * 0.062, ch[1] + 0.045, 0.014, 0.028, 0.005)   # angle de mâchoire
    z = ndi.gaussian_filter(z, 0.8)
    # sommets : cellules dont un coin est dans le masque dilaté
    md = ndi.binary_dilation(mg, iterations=2); ny, nx = GX.shape
    cell = md[:-1, :-1] | md[1:, :-1] | md[:-1, 1:] | md[1:, 1:]
    used = np.zeros((ny, nx), bool); used[:-1, :-1] |= cell; used[1:, :-1] |= cell; used[:-1, 1:] |= cell; used[1:, 1:] |= cell
    vid = -np.ones((ny, nx), int); vid[used] = np.arange(used.sum())
    V = np.stack([GX[used], GY[used], z[used]], 1)
    tris = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            if not cell[j, i]: continue
            a, b2, c, d2 = vid[j, i], vid[j, i + 1], vid[j + 1, i], vid[j + 1, i + 1]   # j croissant = Y croissant
            tris += [a, b2, d2, a, d2, c]
    out = dict(key=KEYS[n], nv=int(len(V)), nt=len(tris) // 3, pos=np.round(V, 5).flatten().tolist(), idx=[int(v) for v in tris], XW=XW, YMIN=YMIN, YMAX=YMAX, TW=TW, TH=TH, k=k,
               skin=skin, lip=lipcol, hair=hair, hair2=hair2, hair3=hair3,
               eyeL=eL, eyeR=eR, browL=brL, browR=brR, mouthC=mc, mouthCorners=[toX(P[61]), toX(P[291])], upper=toX(P[0]), lower=toX(P[17]), chin=ch, nose=nt,
               oval=[toX(P[i]) for i in I['face_oval']], lipTex=[toT(P[61]), toT(P[291]), toT(P[0]), toT(P[17]), toT(P[13]), toT(P[14])],
               eyeTexL=np.round(LP[I['left_eye']], 1).tolist(), eyeTexR=np.round(LP[I['right_eye']], 1).tolist())
    json.dump(out, default=lambda o: o.tolist(), fp=open(f'tex/head_{KEYS[n]}.json', 'w'), separators=(',', ':'))
    print(n, 'verts', out['nv'], 'tris', out['nt'], 'skin', out['skin'], 'hair', out['hair'], 'iod', round(iod, 1))
    # contrôle visuel
    chk = np.dstack([sm, np.full((TH, TW), 255, np.uint8)])[:, :, :3].copy(); ov2 = cv2.cvtColor(alpha, cv2.COLOR_GRAY2BGR)
    cv2.imwrite(f'/tmp/lp2/chk_{n}.png', np.hstack([cv2.addWeighted(sm, 1, np.zeros_like(sm), 0, 0), ov2, nolips, both]))
for n in (sys.argv[1:] or KEYS): run(n)
