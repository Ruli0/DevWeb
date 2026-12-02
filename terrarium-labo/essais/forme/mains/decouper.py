# decoupe michael en couches (torse inpainte, avant-bras G/D, mains) -- usage: python decouper.py michael
import sys, json, numpy as np, cv2
N = sys.argv[1] if len(sys.argv) > 1 else 'michael'
P = json.load(open('points.json'))[N]
src = cv2.imread(f'../../2d5/decoupe2/{N}_rgba.png', cv2.IMREAD_UNCHANGED)   # BGRA 1080x1920
H, W = src.shape[:2]
bgr = src[..., :3]; a = src[..., 3]
hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
def poly(pts):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 255); return m
# --- mains : peau + montre dans la zone des mains
roi = poly(P['mains_roi'])
h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
skin = ((h >= 3) & (h <= 25) & (s >= 50) & (v >= 90)).astype(np.uint8) * 255
watch = ((s < 55) & (v > 120)).astype(np.uint8) * 255
wroi = poly(P['montre_roi'])
mh = (skin & roi) | (watch & wroi)
mh = cv2.morphologyEx(mh, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(mh)
keep = np.zeros_like(mh)
for i in range(1, n):
    if st[i, 4] > 300: keep[lab == i] = 255
# remplit les trous (interstices des doigts)
cnts, _ = cv2.findContours(keep, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
hands = np.zeros_like(keep); cv2.drawContours(hands, cnts, -1, 255, -1)
hands = cv2.dilate(hands, np.ones((3, 3), np.uint8))
hands = cv2.GaussianBlur(hands, (0, 0), 1.0)
# --- avant-bras (manche + manchette), sans les mains
fl = cv2.GaussianBlur(poly(P['avantbras_G']), (0, 0), 1.2); fr = cv2.GaussianBlur(poly(P['avantbras_D']), (0, 0), 1.2)
cv2.imwrite('couches/_hands_mask.png', hands)
def layer(mask, name):
    out = src.copy(); out[..., 3] = (a.astype(np.float32) * mask.astype(np.float32) / 255).astype(np.uint8)
    cv2.imwrite(f'couches/{N}_{name}.png', out)
hm = hands.astype(np.float32) / 255
# avant-bras : polygone complet ; la peau/montre des mains est remplacee (inpainting Telea) par la couleur de manchette voisine
hd = cv2.dilate((hands > 100).astype(np.uint8) * 255, np.ones((11, 11), np.uint8))
bgr_ip = cv2.inpaint(bgr, hd, 7, cv2.INPAINT_TELEA)
def layer2(mask, name):
    out = np.dstack([bgr_ip, (a.astype(np.float32) * mask.astype(np.float32) / 255).astype(np.uint8)]); cv2.imwrite(f'couches/{N}_{name}.png', out)
layer2(fl, 'avantbrasG'); layer2(fr, 'avantbrasD'); layer(hands, 'mains')
# --- torse : tout le reste ; zones masquees reconstruites
hole = np.clip(np.maximum(np.maximum(fl, fr), cv2.dilate(hands, np.ones((9, 9), np.uint8))).astype(np.float32) / 255, 0, 1)
hole_u8 = (hole > 0.02).astype(np.uint8) * 255
filled = bgr.copy()
# bande miroir centrale (chemise, cravate, vestes) : reflet vertical de la bande juste au-dessus des mains
cy0, cy1 = P['bande_centre']        # [y_haut_bande, y_bas_bande] ; le trou commence a cy1
cx0, cx1 = P['centre_x']
ybot = P['bas']                     # bas utile du torse
band = bgr[cy0:cy1, :]
for y in range(cy1, ybot):
    k = y - cy1
    # reflexion avec rebond
    p = (k % (2 * (cy1 - cy0)))
    sy = cy1 - 1 - (p if p < (cy1 - cy0) else 2 * (cy1 - cy0) - 1 - p)
    filled[y, cx0:cx1] = bgr[sy, cx0:cx1]
# hors chemise+cravate (x 462..622) : veste = lignes de la bande etirees verticalement (pas de revers miroir)
ref = cv2.GaussianBlur(np.median(bgr[cy1-14:cy1-2], axis=0).astype(np.uint8)[None], (0, 0), 2.0)[0] if False else np.median(bgr[cy1-14:cy1-2], axis=0)
for y in range(cy1, ybot):
    fade = min(1.0, (y - cy1) / 60.0)
    for (xa, xb) in ((cx0, P['chemise_x'][0]), (P['chemise_x'][1], cx1)):
        filled[y, xa:xb] = (filled[y, xa:xb] * (1 - fade) + ref[xa:xb] * fade * 0.9).astype(np.uint8)
# manches : on prolonge le bras (bande au dessus des avant-bras) vers le bas
for side in ('G', 'D'):
    x0, x1 = P['manche_x' + side]; sy0, sy1 = P['manche_bande' + side]   # bande source dans le haut du bras
    ys = P['manche_y']; 
    for y in range(ys[0], ys[1]):
        k = y - ys[0]; per = sy1 - sy0
        p = k % (2 * per); sy = sy0 + (p if p < per else 2 * per - 1 - p)
        filled[y, x0:x1] = bgr[sy, x0:x1]
# on ne remplace que dans le trou ; alpha torse = alpha d'origine en dehors, rempli dans le trou jusqu'au bas
tor_a = a.astype(np.float32).copy()
fillzone = poly(P['zone_remplie']).astype(np.float32) / 255
fillzone = cv2.GaussianBlur(fillzone, (0, 0), 2)
cz = np.zeros((H,W),np.float32); cz[:, P['centre_x'][0]:P['centre_x'][1]] = 1; cz = cv2.GaussianBlur(cz,(0,0),3)
alpha_t = np.maximum(tor_a, 255 * hole * fillzone * cz)
alpha_t = np.where(np.arange(H)[:, None] >= ybot, tor_a * 0, alpha_t)
# bas arrondi/adouci
alpha_t[ybot-6:ybot] *= np.linspace(1, 0, 6)[:, None]
out = bgr.copy()
hm3 = (hole_u8 > 0)[..., None]
sm = cv2.GaussianBlur(filled, (0, 0), 2.0)
armz = np.zeros((H, W), np.float32); armz[:, :P['centre_x'][0] + 20] = 1; armz[:, P['centre_x'][1] - 20:] = 1; armz = cv2.GaussianBlur(armz, (0, 0), 25)
shade = 1 - 0.5 * armz * cv2.GaussianBlur(hole, (0, 0), 14)       # ombre portee sous les bras releves
sm = (sm * shade[..., None]).astype(np.uint8)
out = np.where(hm3, sm, bgr)
# assombrir doucement vers le bas (ombre de la table)
dark = 1 - 0.25 * np.clip((np.arange(H) - (ybot - 140)) / 140, 0, 1)
out = (out * dark[:, None, None]).astype(np.uint8)
torso = np.dstack([out, np.clip(alpha_t, 0, 255).astype(np.uint8)])
cv2.imwrite(f'couches/{N}_torse.png', torso)
# composite de controle (repos) : torse + avantbras + mains
def comp(layers):
    cv = np.zeros((H, W, 3), np.float32) + np.array([255, 0, 255], np.float32)
    for L in layers:
        al = L[..., 3:4].astype(np.float32) / 255; cv = cv * (1 - al) + L[..., :3] * al
    return cv.astype(np.uint8)
Ls = [cv2.imread(f'couches/{N}_{k}.png', cv2.IMREAD_UNCHANGED) for k in ('torse', 'avantbrasG', 'avantbrasD', 'mains')]
cv2.imwrite('controle/%s_repos.png' % N, comp(Ls)[850:1800])
cv2.imwrite('controle/%s_torse_seul.png' % N, comp(Ls[:1])[850:1800])
# --- recadrage + meta.json (bbox en px du canevas 1080x1920, y vers le bas)
meta = {'canvas': [W, H], 'couches': {}}
for k in ('avantbrasG', 'avantbrasD', 'mains'):
    L = cv2.imread(f'couches/{N}_{k}.png', cv2.IMREAD_UNCHANGED)
    ys, xs = np.where(L[..., 3] > 4); x0, x1, y0, y1 = xs.min() - 2, xs.max() + 3, ys.min() - 2, ys.max() + 3
    x0 = max(x0, 0); x1 = min(x1, W); y0 = max(y0, 0); y1 = min(y1, H)
    cv2.imwrite(f'couches/{N}_{k}.png', L[y0:y1, x0:x1]); meta['couches'][k] = [int(x0), int(y0), int(x1), int(y1)]
meta['couches']['torse'] = [0, 0, W, H]
ys, xs = np.where(hands > 128)
meta['pts'] = {'mains_centre': [float(xs.mean()), float(ys.mean())], 'coudeG': P['coudeG'], 'poignetG': P['poignetG'], 'coudeD': P['coudeD'], 'poignetD': P['poignetD'], 'manchetteG': P['manchetteG'], 'manchetteD': P['manchetteD'], 'menton_y': P.get('menton_y', 960)}
json.dump(meta, open(f'couches/{N}_meta.json', 'w'), indent=1)
