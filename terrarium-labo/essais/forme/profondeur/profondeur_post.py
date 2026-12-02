# Post-traitement : carte brute -> hauteur finale (0..1, 1 = proche) dans le repère du carton (x 0..1080, y y0..y1), demi-résolution.
#  1) remplissage hors silhouette (plus proche voisin) 2) filtre guidé par l'image (bords nets sur les contours du dessin)
#  3) relief du visage : z des landmarks MediaPipe rastérisé sur le triangulé, ajouté au niveau de tête lissé
#  4) pente limitée (évite les « rideaux » aux discontinuités) 5) paquet RG 16 bits dans cartes/{n}_h.png
import os, json, sys, numpy as np, cv2
H = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(H,'..','..')
REF = 0.45          # plage de hauteur (m) pour laquelle le relief du visage est calibré
PX = 0.85/1080
BEVEL = 0.07
KNEE, KCOMP = 0.42, 0.35
def box(x,r): return cv2.blur(x,(2*r+1,2*r+1),borderType=cv2.BORDER_REPLICATE)
def guided(I,p,r,eps):
    mI,mp = box(I,r),box(p,r); cov = box(I*p,r)-mI*mp; var = box(I*I,r)-mI*mI
    a = cov/(var+eps); b = mp-a*mI; return box(a,r)*I+box(b,r)
def run(n, slope=0.012):
    meta = json.load(open(os.path.join(E,'2d5','decoupe2','meta2.json')))[n]; y0,y1 = meta['y0'],meta['y1']
    r = cv2.imread(os.path.join(E,'2d5','decoupe2',n+'_rgba.png'),-1)
    raw = np.load(os.path.join(H,'cartes',n+'_raw.npy'))
    a = (r[...,3]/255.).astype(np.float32); m = a>0.5
    v = raw[m]; lo,hi = np.percentile(v,2),np.percentile(v,98); h = np.clip((raw-lo)/(hi-lo),0,1.1).astype(np.float32)
    # 1) remplissage hors silhouette
    z = cv2.distanceTransformWithLabels((~m).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    mm = np.nonzero(m); labm = z[1][mm]; lut = np.zeros(z[1].max()+1,np.int64); lut[labm] = mm[0]*1080+mm[1]
    hf = h.reshape(-1)[lut[z[1]]]
    # 2) filtre guidé (guide = luminance de l'albédo, bords du dessin)
    g = cv2.cvtColor(r[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    hg = guided(g,hf,10,2e-3); hg = 0.6*hg+0.4*cv2.GaussianBlur(hf,(0,0),2)
    # 2b) compression douce des grandes hauteurs (avant-bras/mains très en avant : sinon traînées aux discontinuités)
    hg = np.where(hg<KNEE, hg, KNEE+(hg-KNEE)*KCOMP)
    # 3) visage
    lm = json.load(open(os.path.join(E,'3d','landmarks',n+'.json'))); P = np.array(lm['points'],np.float32)
    fz = np.zeros(hg.shape,np.float32); fw = np.zeros(hg.shape,np.float32)
    oval = np.array(lm['indices']['face_oval']); 
    for (i,j,k) in lm['triangles']:
        T = P[[i,j,k]]; x0,x1 = int(T[:,0].min()),int(T[:,0].max())+1; y0b,y1b = int(T[:,1].min()),int(T[:,1].max())+1
        xx,yy = np.meshgrid(np.arange(x0,x1),np.arange(y0b,y1b)); d = (T[1,1]-T[2,1])*(T[0,0]-T[2,0])+(T[2,0]-T[1,0])*(T[0,1]-T[2,1])
        if abs(d)<1e-6: continue
        l1 = ((T[1,1]-T[2,1])*(xx-T[2,0])+(T[2,0]-T[1,0])*(yy-T[2,1]))/d; l2 = ((T[2,1]-T[0,1])*(xx-T[2,0])+(T[0,0]-T[2,0])*(yy-T[2,1]))/d; l3 = 1-l1-l2
        ok = (l1>=0)&(l2>=0)&(l3>=0); zz = l1*T[0,2]+l2*T[1,2]+l3*T[2,2]
        sl = (slice(y0b,y1b),slice(x0,x1)); fz[sl][ok] = zz[ok]; fw[sl][ok] = 1
    hull = cv2.GaussianBlur(fw,(0,0),18); hull = np.clip((hull-0.2)/0.6,0,1)
    ref = -fz[fw>0.5]; zc = np.median(ref)
    delta = np.where(fw>0.5, -fz-zc, 0).astype(np.float32)*PX/REF*1.15     # m -> unités normalisées
    # convolution normalisée : le relief s'éteint doucement au bord du triangulé
    dn = cv2.GaussianBlur(delta*fw,(0,0),5)/np.maximum(cv2.GaussianBlur(fw,(0,0),5),1e-3)
    hh = hg + dn*hull
    # 4) pente limitée : coupe les discontinuités en rampes (en unités / pixel)
    for _ in range(40):
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            s = np.roll(hh,(dy,dx),(0,1)); hh = np.clip(hh,s-slope,s+slope)
    hh = np.clip(hh,0,1.2)
    # 5) biseau : le bord de la silhouette s'arrondit (B unités, sur W px) ; hors silhouette la hauteur retombe à 0 en 12 px
    B,W = BEVEL,38.0
    di = cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5); do = cv2.distanceTransform((~m).astype(np.uint8),cv2.DIST_L2,5)
    hb = hh - B*(1-np.sqrt(np.clip(di/W,0,1)))
    hh = np.where(m, hb, np.maximum(hb,0)*np.clip(1-do/12,0,1)); hh = np.clip(hh,0,1.2)/1.2
    # recadrage + demi-résolution
    c = hh[y0:y1]; c = cv2.resize(c,(540,(y1-y0)//2),interpolation=cv2.INTER_AREA)
    q = np.clip(c*65535,0,65535).astype(np.uint16)
    img = np.dstack([np.zeros_like(q), q&255, q>>8]).astype(np.uint8)  # cv2 = BGR -> R=hi, G=lo
    cv2.imwrite(os.path.join(H,'cartes',n+'_h.png'),img)
    cv2.imwrite(os.path.join(H,'cartes',n+'_h_vis.png'),cv2.applyColorMap((c*255/1.0).astype(np.uint8),cv2.COLORMAP_TURBO))
    json.dump({'zmax':1.2,'ref':REF,'y0':y0,'y1':y1},open(os.path.join(H,'cartes',n+'_h.json'),'w'))
    return c
if __name__=='__main__':
    for n in (sys.argv[1:] or ['michael','onyx','lewis']): run(n); print(n,'ok')
