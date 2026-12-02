#!/usr/bin/env python3
"""Super-résolution CPU via spandrel. usage: sr.py <modele> <in.png> <out.png> [x0 y0 x1 y1]
modèles: poids dans $POIDS (/tmp/nettete-w). 1 thread."""
import sys, os, time, torch, numpy as np, cv2
torch.set_num_threads(int(os.environ.get('THREADS','1')))
from spandrel import ModelLoader
W=os.environ.get('POIDS','/tmp/nettete-w')
FICH={'x4plus':'RealESRGAN_x4plus.pth','anime6b':'RealESRGAN_x4plus_anime_6B.pth','animevideo':'realesr-animevideov3.pth','general':'realesr-general-x4v3.pth','swinir':'003_realSR_BSRGAN_DFO_s64w8_SwinIR-M_x4_GAN.pth'}
_cache={}
def charger(nom):
    if nom not in _cache:
        _cache[nom]=ModelLoader().load_from_file(os.path.join(W,FICH[nom])).eval()
    return _cache[nom]
def tuiles(nom, im, tile=192, pad=16):
    m=charger(nom); s=m.scale; h,w=im.shape[:2]
    x=torch.from_numpy(cv2.cvtColor(im,cv2.COLOR_BGR2RGB)).permute(2,0,1)[None].float()/255
    out=torch.zeros(1,3,h*s,w*s)
    with torch.no_grad():
        for y in range(0,h,tile):
            for xx in range(0,w,tile):
                y0,x0=max(0,y-pad),max(0,xx-pad); y1,x1=min(h,y+tile+pad),min(w,xx+tile+pad)
                o=m(x[:,:,y0:y1,x0:x1])
                ya,xa=(y-y0)*s,(xx-x0)*s; hh,ww=min(tile,h-y)*s,min(tile,w-xx)*s
                out[:,:,y*s:y*s+hh,xx*s:xx*s+ww]=o[:,:,ya:ya+hh,xa:xa+ww]
    r=(out.clamp(0,1)[0].permute(1,2,0).numpy()*255+.5).astype(np.uint8)
    return cv2.cvtColor(r,cv2.COLOR_RGB2BGR)
if __name__=='__main__':
    nom,i,o=sys.argv[1:4]; im=cv2.imread(i)
    if len(sys.argv)>4: x0,y0,x1,y1=map(int,sys.argv[4:8]); im=im[y0:y1,x0:x1]
    t=time.time(); r=tuiles(nom,im); cv2.imwrite(o,r); print(nom,im.shape,'->',r.shape,'%.1fs'%(time.time()-t))
