# Cartes de profondeur (Depth-Anything V2 small ONNX, CPU) pour michael/onyx/lewis.
# Sortie : cartes/{n}_depth.png (16 bits, 1 = proche) pleine page 1080x1920 (hors silhouette = 0), + cartes/{n}_raw.npy
import os, sys, json, time, numpy as np, cv2
os.environ.setdefault('OMP_NUM_THREADS','1')
import onnxruntime as ort
H = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(H, '..', '..')
so = ort.SessionOptions(); so.intra_op_num_threads = 1
sess = ort.InferenceSession(os.path.join(H, 'modeles', 'dav2_vits.onnx'), so, providers=['CPUExecutionProvider'])
MEAN = np.array([0.485,0.456,0.406],np.float32); STD = np.array([0.229,0.224,0.225],np.float32)
def infer(rgb):
    x = cv2.resize(rgb, (518,518), interpolation=cv2.INTER_CUBIC).astype(np.float32)/255
    x = ((x-MEAN)/STD).transpose(2,0,1)[None]
    d = sess.run(None, {'l_x_': x})[0][0]
    return d  # disparité relative (grand = proche)
def norm(d, m):
    v = d[m]; lo, hi = np.percentile(v, 2), np.percentile(v, 98)
    return np.clip((d-lo)/(hi-lo+1e-6), 0, 1)
os.makedirs(os.path.join(H,'cartes'), exist_ok=True)
for n in ['michael','onyx','lewis']:
    t0 = time.time()
    rgba = cv2.cvtColor(cv2.imread(os.path.join(E,'2d5','decoupe2',n+'_rgba.png'), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)
    meta = json.load(open(os.path.join(E,'2d5','decoupe2','meta2.json')))[n]; y0, y1 = meta['y0'], meta['y1']
    rgb = rgba[...,:3].copy(); a = rgba[...,3].astype(np.float32)/255
    # fond neutre derrière la découpe (le modèle voit une personne sur gris)
    comp = (rgb*a[...,None] + 128*(1-a[...,None])).astype(np.uint8)
    full = infer(comp); full = cv2.resize(full, (1080,1920), interpolation=cv2.INTER_CUBIC)
    # passe tête en haute résolution : crop carré autour de la tête (landmarks)
    lm = json.load(open(os.path.join(E,'3d','landmarks',n+'.json'))); P = np.array(lm['points']); 
    sz = lm['size']; 
    x0,x1,yy0,yy1 = P[:,0].min(),P[:,0].max(),P[:,1].min(),P[:,1].max()
    cx, cy, s = (x0+x1)/2, (yy0+yy1)/2, max(x1-x0,yy1-yy0)*1.9
    X0, Y0 = int(cx-s/2), int(cy-s/2); S = int(s)
    crop = comp[max(Y0,0):Y0+S, max(X0,0):X0+S]
    cd = infer(crop); cd = cv2.resize(cd, (crop.shape[1], crop.shape[0]), interpolation=cv2.INTER_CUBIC)
    m = a > 0.5
    # recaler la passe tête sur la passe globale (régression affine sur la zone commune, hors bords)
    reg = np.zeros_like(full); reg[:] = np.nan
    sub = full[max(Y0,0):Y0+S, max(X0,0):X0+S]; ms = m[max(Y0,0):Y0+S, max(X0,0):X0+S]
    A = np.stack([cd[ms], np.ones(ms.sum())],1); co = np.linalg.lstsq(A, sub[ms], rcond=None)[0]
    cdr = cd*co[0]+co[1]
    # fondu radial : la tête vient de la passe fine au centre, globale au bord
    yy, xx = np.mgrid[0:crop.shape[0], 0:crop.shape[1]]
    r = np.hypot((xx-(cx-max(X0,0)))/(s/2), (yy-(cy-max(Y0,0)))/(s/2))
    w = np.clip((1.0-r)/0.35, 0, 1)[...]
    mix = full.copy(); mix[max(Y0,0):Y0+S, max(X0,0):X0+S] = sub*(1-w)+cdr*w
    out = norm(mix, m)
    np.save(os.path.join(H,'cartes',n+'_raw.npy'), mix.astype(np.float32))
    cv2.imwrite(os.path.join(H,'cartes',n+'_depth_brut.png'), (out*65535).astype(np.uint16))
    print(n, 'ok', round(time.time()-t0,2),'s', 'tête', (X0,Y0,S), flush=True)
