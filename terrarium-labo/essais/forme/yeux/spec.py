#!/usr/bin/env python3
"""spec.py — carte d'éclat spéculaire de la peau (front, arête du nez, pommettes) : data/<p>-spec.png (canal R) + -spec.json (rect).
Basée sur les détails clairs de l'image (passe-haut de luminance) restreints à la peau (ovale du visage - yeux - sourcils - lèvres - cheveux), + 3 lobes doux."""
import sys, json, os, numpy as np, cv2
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')); OUT = os.path.join(os.path.dirname(__file__), 'data')
def run(k):
    img = cv2.imread(f'{OUT}/{k}-base.png'); H, W = img.shape[:2]; lm = json.load(open(f'{R}/essais/3d/landmarks/{k}.json')); P = np.array(lm['points'])[:, :2]
    ov = P[lm['indices']['face_oval']].astype(np.int32); face = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(face, cv2.convexHull(ov), 1)
    face = cv2.erode(face, np.ones((25, 25), np.uint8)).astype(np.float32); face = cv2.GaussianBlur(face, (0, 0), 7)
    L = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32); hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    ref = np.median(L[face > 0.9]); skin = ((L > 0.55 * ref) & (L < 1.25 * ref)).astype(np.float32)   # exclut cheveux sombres / sourcils / bouche sombre
    ex = np.ones((H, W), np.float32)
    def hole(idx, d, sg):
        m = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(m, cv2.convexHull(P[idx].astype(np.int32)), 1); m = cv2.dilate(m, np.ones((d, d), np.uint8)); return 1 - cv2.GaussianBlur(m.astype(np.float32), (0, 0), sg)
    E = [33, 7, 163, 144, 145, 153, 154, 155, 133, 246, 161, 160, 159, 158, 157, 173]; E2 = [263, 249, 390, 373, 374, 380, 381, 382, 362, 466, 388, 387, 386, 385, 384, 398]
    mouth = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 146, 91, 181, 84, 17, 314, 405, 321, 375]
    ex *= hole(E, 25, 4) * hole(E2, 25, 4) * hole(mouth, 17, 4)
    # sourcils : zone au-dessus des yeux (y entre arcade et paupière) exclue ; lunettes (lewis) : bande sombre/grise exclue par le critère de luminance
    bj = json.load(open(f'{OUT}/{k}-brows.json'))['rect']; bm = np.zeros((H, W), np.float32); bm[bj[1] - 2:bj[3] + 4, bj[0]:bj[2]] = 1; ex *= 1 - cv2.GaussianBlur(bm, (0, 0), 4) * 0.0
    hp = L - cv2.GaussianBlur(L, (0, 0), 14); hp = np.clip(hp / 16.0, 0, 1) ** 1.2
    # lobes doux : front (au-dessus des sourcils), arête du nez, pommettes
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); g = lambda cx, cy, sx, sy: np.exp(-0.5 * (((xx - cx) / sx) ** 2 + ((yy - cy) / sy) ** 2))
    n1, n2, fh = P[168], P[2], P[10]; Wf = P[454][0] - P[234][0]
    lobes = 0.55 * g(fh[0] - 0.05 * Wf, (fh[1] + P[168][1]) / 2 + 8, 0.2 * Wf, 0.06 * Wf) + 0.7 * g(n1[0], (n1[1] + n2[1]) / 2 + 5, 0.045 * Wf, 0.13 * Wf) + 0.45 * g(P[50][0] - 0.02 * Wf, P[50][1] - 0.03 * Wf, 0.09 * Wf, 0.05 * Wf) + 0.45 * g(P[280][0] + 0.02 * Wf, P[280][1] - 0.03 * Wf, 0.09 * Wf, 0.05 * Wf)
    spec = np.clip(0.55 * hp + 0.75 * lobes, 0, 1) * face * skin * ex; spec = cv2.GaussianBlur(spec, (0, 0), 1.6)
    x0, y0, x1, y1 = int(P[234][0] - 30), int(P[10][1] - 25), int(P[454][0] + 30), int(P[152][1] + 25)
    sub = (spec[y0:y1, x0:x1] * 255).astype(np.uint8); out = np.dstack([sub, sub, sub])
    cv2.imwrite(f'{OUT}/{k}-spec.png', out); json.dump({'rect': [x0, y0, x1, y1]}, open(f'{OUT}/{k}-spec.json', 'w')); print(k, x1 - x0, y1 - y0, float(sub.mean()))
for k in (sys.argv[1:] or ['michael', 'onyx', 'lewis']): run(k)
