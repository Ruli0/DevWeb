#!/usr/bin/env python3
"""brows.py — extrait les sourcils (sprite RGBA) et repeint la peau dessous.
Sorties dans data/ : <p>-brows.png (sprite, zone BR), <p>-base.png (base sans sourcils), <p>-hd.png (portrait4x sans sourcils), <p>-brows.json
Usage : /tmp/venv-seg/bin/python brows.py [michael onyx lewis]"""
import sys, json, os, numpy as np, cv2
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
OUT = os.path.join(os.path.dirname(__file__), 'data'); os.makedirs(OUT, exist_ok=True)
BROW = {'A': [70, 63, 105, 66, 107, 46, 53, 52, 65, 55], 'B': [300, 293, 334, 296, 336, 276, 283, 282, 295, 285]}
EYEUP = {'A': [33, 246, 161, 160, 159, 158, 157, 173, 133], 'B': [263, 466, 388, 387, 386, 385, 384, 398, 362]}
EYELO = {'A': [33, 7, 163, 144, 145, 153, 154, 155, 133], 'B': [263, 249, 390, 373, 374, 380, 381, 382, 362]}
# réglages par personnage : seuil de contraste (début, fin du fondu) en niveaux de luminance, marge ROI
CFG = {'michael': dict(t0=48, t1=88, hw=12, th=11, smin=2500, xo=19), 'onyx': dict(t0=40, t1=85, hw=12, th=14, smin=2500, xo=19), 'lewis': dict(t0=42, t1=75, hw=12, th=10, thlo=4, smin=800, xo=19)}
HD = (360, 300, 360, 930)   # zone portrait4x (x,y,w,h) en pixels 1080 ; échelle 4

def lum(im): return (0.299 * im[..., 2] + 0.587 * im[..., 1] + 0.114 * im[..., 0]).astype(np.float32)

def run(k):
    img = cv2.imread(f'{R}/videos/dialogues/images/{k}/base.png'); H, W = img.shape[:2]
    P = np.array(json.load(open(f'{R}/essais/3d/landmarks/{k}.json'))['points'])[:, :2]
    c = CFG[k]; L = lum(img); lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    res = {}
    mask_all = np.zeros((H, W), np.float32); lidz_all = np.zeros((H, W), np.float32)
    for s in 'AB':
        br = P[BROW[s]]; eu = P[EYEUP[s]]
        x0, x1 = int(br[:, 0].min() - 16), int(br[:, 0].max() + 16); y0, y1 = int(br[:, 1].min() - 22), int(min(br[:, 1].max() + 16, eu[:, 1].min() + 3))
        roi = np.zeros((H, W), np.uint8); cv2.rectangle(roi, (x0, y0), (x1, y1), 1, -1)
        # exclusion : œil (polygone paupière + 1 px) -> on ne touche pas aux paupières
        eye = np.zeros((H, W), np.uint8); poly = np.vstack([P[EYEUP[s]], P[EYELO[s]][::-1]]).astype(np.int32); cv2.fillPoly(eye, [poly], 1); eye = cv2.dilate(eye, np.ones((3, 3), np.uint8))
        # peau de référence : médiane des pixels clairs de la ROI (au-dessus du sourcil) ; carte locale lissée
        ref = np.median(L[y0:y1, x0:x1][L[y0:y1, x0:x1] > np.percentile(L[y0:y1, x0:x1], 60)])
        # protection de la bande de cils : tout ce qui est sous (contour supérieur de l'œil - 3 px) n'est pas du sourcil
        cal = json.load(open(f'{OUT}/{k}-calib.json'))['eyes'][s]; shift = cal['top'] - eu[4][1]
        lidz = np.zeros((H, W), np.float32); eus = eu[np.argsort(eu[:, 0])]
        for xx in range(int(eus[0][0]) - 3, int(eus[-1][0]) + 4):
            yy = np.interp(xx, eus[:, 0], eus[:, 1]); lidz[int(round(yy + shift - c.get('band', 3.5))):, xx] = 1
        lidz_all = np.maximum(lidz_all, lidz)
        a = np.clip((ref - L - c['t0']) / (c['t1'] - c['t0']), 0, 1) * roi * (1 - eye) * (1 - lidz)
        a = a.astype(np.float32)
        # suivi de l'arête : par colonne x, centre sombre dans une fenêtre autour du tracé des landmarks (+-HW), puis bande +-TH autour
        ls = br[np.argsort(br[:, 0])]; xs_ = np.arange(x0, x1 + 1); ylm = np.interp(xs_, ls[:, 0], ls[:, 1])
        Ls = cv2.GaussianBlur(L, (0, 0), 1.2); yc = np.zeros(len(xs_)); strength = np.zeros(len(xs_))
        for i, x in enumerate(xs_):
            lo, hi = int(ylm[i] - c['hw']), int(ylm[i] + c['hw']); col = Ls[lo:hi + 1, x]; w = np.clip(ref - col - c['t0'], 0, None) ** 2
            strength[i] = w.sum(); yc[i] = (w * np.arange(lo, hi + 1)).sum() / w.sum() if w.sum() > 0 else ylm[i]
        oc = P[33][0] if s == 'A' else P[263][0]; ok = (strength > c['smin']) & ((xs_ >= oc - c['xo']) if s == 'A' else (xs_ <= oc + c['xo'])); yc = np.where(ok, yc, np.nan)
        # lissage + interpolation des trous
        idx = np.where(ok)[0]; yc = np.interp(np.arange(len(xs_)), idx, yc[idx]) if len(idx) > 3 else ylm
        yc = cv2.GaussianBlur(yc.astype(np.float32).reshape(1, -1), (0, 0), 2.0).ravel()
        band = np.zeros((H, W), np.float32); yy = np.arange(H, dtype=np.float32)[:, None]
        okx = np.where(ok)[0]
        for i in okx:
            x = xs_[i]; thlo = c.get('thlo', c['th']); v = np.clip(c['th'] + 0.5 - (yc[i] - yy[:, 0]), 0, 1) * np.clip(thlo + 0.5 - (yy[:, 0] - yc[i]), 0, 1); band[:, x] = v
        band = cv2.GaussianBlur(band, (0, 0), 1.0)
        fade = np.clip((xs_ - (oc - c['xo'])) / 9.0, 0, 1) if s == 'A' else np.clip(((oc + c['xo']) - xs_) / 9.0, 0, 1)
        band[:, xs_] *= (fade * fade * (3 - 2 * fade))[None, :]
        keep = band
        a = a * keep
        bw = (a > 0.2).astype(np.uint8); n_, lb_, st_, _ = cv2.connectedComponentsWithStats(bw, 8)
        if n_ > 1:
            big = 1 + int(np.argmax(st_[1:, cv2.CC_STAT_AREA])); kp = np.isin(lb_, [i for i in range(1, n_) if st_[i, cv2.CC_STAT_AREA] > 0.15 * st_[big, cv2.CC_STAT_AREA]]).astype(np.float32)
            a = a * cv2.GaussianBlur(cv2.dilate(kp, np.ones((5, 5), np.uint8)), (0, 0), 1.0)
        a = np.clip((a - 0.06) / 0.94, 0, 1) ** 1.25; a = cv2.GaussianBlur(a, (0, 0), 0.6); mask_all = np.maximum(mask_all, a)
        res[s] = dict(ref=float(ref), bbox=[x0, y0, x1, y1])
    # sprite : zone commune
    ys, xs = np.where(mask_all > 0.02); bx0, bx1, by0, by1 = xs.min() - 6, xs.max() + 7, ys.min() - 6, ys.max() + 7
    S = 3
    # peau reconstruite : convolution normalisée (moyenne des pixels de peau valides alentour), pas d'inpainting (évite de ramener le sombre)
    core = (mask_all > 0.02).astype(np.uint8); rm = cv2.dilate(core, np.ones((9, 9), np.uint8))
    eyes = np.zeros((H, W), np.uint8)
    for s_ in 'AB': cv2.fillPoly(eyes, [np.vstack([P[EYEUP[s_]], P[EYELO[s_]][::-1]]).astype(np.int32)], 1)
    eyes = cv2.dilate(eyes, np.ones((11, 11), np.uint8))
    refL = np.mean([res['A']['ref'], res['B']['ref']])
    valid = ((rm == 0) & (eyes == 0) & (L > c.get('lmin', 0.5) * refL)).astype(np.float32)
    imgf = img.astype(np.float32); fill = np.zeros_like(imgf); wsum = np.zeros((H, W), np.float32)
    for sg in (4, 9, 20):
        num = cv2.GaussianBlur(imgf * valid[..., None], (0, 0), sg); den = cv2.GaussianBlur(valid, (0, 0), sg)[..., None]
        f = num / np.maximum(den, 1e-4); w = np.clip(den / 0.25, 0, 1) ; fill = np.where(wsum[..., None] < 0.99, fill + (1 - wsum[..., None]) * w * f, fill); wsum = np.clip(wsum + (1 - wsum) * w[..., 0], 0, 1)
    mf = cv2.GaussianBlur(rm.astype(np.float32), (0, 0), 1.6)[..., None]; mf = np.clip(mf * 1.25, 0, 1) * (1 - cv2.GaussianBlur(lidz_all, (0, 0), 0.7))[..., None]
    # ombre de la paupière : on assombrit la peau reconstruite près de l'œil (le fond rempli est plus clair que l'original)
    dist = cv2.distanceTransform((1 - (eyes > 0)).astype(np.uint8), cv2.DIST_L2, 3); shade = 1 - 0.12 * np.exp(-np.maximum(dist - 4, 0) / 6.0)
    fill = fill * shade[..., None]
    clean = (imgf * (1 - mf) + fill * mf).astype(np.uint8)
    cv2.imwrite(f'{OUT}/{k}-base.png', clean)
    hd = cv2.imread(f'{R}/videos/dialogues/images/{k}/portrait4x.png'); hx, hy, hw, hh = HD
    X0, Y0, X1, Y1 = bx0 - 30, by0 - 30, bx1 + 30, by1 + 30
    up = lambda a_: cv2.resize(a_[Y0:Y1, X0:X1], None, fx=4, fy=4 * 1.0, interpolation=cv2.INTER_CUBIC)
    fh = up(fill); mh = up(mf); hdc = hd.copy().astype(np.float32)
    gx0, gy0 = int((X0 - hx) * 4), int((Y0 - hy) * hd.shape[0] / hh)
    # position exacte : l'échelle verticale de portrait4x vaut hd.shape[0]/hh
    sy = hd.shape[0] / hh; fh = cv2.resize(fill[Y0:Y1, X0:X1], (int((X1 - X0) * 4), int((Y1 - Y0) * sy)), interpolation=cv2.INTER_CUBIC); mh = cv2.resize(mf[Y0:Y1, X0:X1, 0], (fh.shape[1], fh.shape[0]), interpolation=cv2.INTER_CUBIC)[..., None]
    reg = hdc[gy0:gy0 + fh.shape[0], gx0:gx0 + fh.shape[1]]; fh = fh[:reg.shape[0], :reg.shape[1]]; mh = mh[:reg.shape[0], :reg.shape[1]]
    hdc[gy0:gy0 + reg.shape[0], gx0:gx0 + reg.shape[1]] = reg * (1 - mh) + fh * mh
    cv2.imwrite(f'{OUT}/{k}-hd.png', np.clip(hdc, 0, 255).astype(np.uint8))
    # sprite RGBA (S x) : couleur décontaminée de la peau, alpha = masque
    sub = img[by0:by1, bx0:bx1].astype(np.float32); al = mask_all[by0:by1, bx0:bx1]; cl = clean[by0:by1, bx0:bx1].astype(np.float32)
    core_ = (al > 0.55).astype(np.float32)[..., None]; num = cv2.GaussianBlur(sub * core_, (0, 0), 2.0); den = cv2.GaussianBlur(core_, (0, 0), 2.0)[..., None]
    ext = num / np.maximum(den, 1e-3); rgb = np.where(al[..., None] > 0.55, sub, np.where(den > 0.02, ext, sub)); rgb = np.clip(rgb, 0, 255); rgb[..., 0] = np.minimum(rgb[..., 0], rgb[..., 2] * 0.9)   # BGR : borne le bleu parasite des franges
    rgb = cv2.resize(rgb, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC); al = cv2.resize(al, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC)
    # ancrage de la couleur dans les zones transparentes (évite le liseré) : remplace rgb là où alpha ~ 0 par rgb dilaté
    rgba = np.dstack([rgb.astype(np.uint8), (np.clip(al, 0, 1) * 255).astype(np.uint8)])
    cv2.imwrite(f'{OUT}/{k}-brows.png', rgba)
    res.update(rect=[int(bx0), int(by0), int(bx1), int(by1)], scale=S)
    json.dump(res, open(f'{OUT}/{k}-brows.json', 'w'))
    # contrôle visuel
    chk = img.copy(); chk[mask_all > 0.3] = (0, 0, 255)
    cv2.imwrite(f'{os.path.dirname(__file__)}/work/brows-mask-{k}.png', cv2.resize(np.hstack([img, clean])[by0 - 20:by1 + 20, :], None, fx=1, fy=1)) if False else None
    crop = lambda im: cv2.resize(im[by0 - 10:by1 + 10, bx0 - 10:bx1 + 10], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(f'{os.path.dirname(__file__)}/work/brows-{k}.png', np.vstack([crop(img), crop(clean), crop(chk)]))
    print(k, res)

for k in (sys.argv[1:] or ['michael', 'onyx', 'lewis']): run(k)
