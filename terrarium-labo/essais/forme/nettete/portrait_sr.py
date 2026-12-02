#!/usr/bin/env python3
"""Portraits x4 (Real-ESRGAN x4plus, CPU 1 thread) -> out/<perso>/portrait4x.png (zone x360-720,y300-1230, 1440x3720, même format que l'EDSR)
 + portrait4x_rgba.png : alpha de ../../2d5/decoupe2/<perso>_rgba.png sur-échantillonné proprement (bords nets, contamination du fond réduite).
usage: OMP_NUM_THREADS=1 python portrait_sr.py [michael onyx lewis]   (poids: /tmp/nettete-w, voir LISEZMOI)"""
import sys, os, time, cv2, numpy as np
from sr import tuiles
I='/home/user/DevWeb/terrarium-labo/videos/dialogues/images'; D=os.path.dirname(os.path.abspath(__file__))
X0,Y0,X1,Y1=360,300,720,1230
for p in sys.argv[1:] or ['michael','onyx','lewis']:
    t=time.time(); im=cv2.imread(f'{I}/{p}/base.png')[Y0:Y1,X0:X1]
    up=tuiles(os.environ.get('MODELE','x4plus'),im)
    # voile de netteté léger pour compenser l'adoucissement du x4plus
    fl=cv2.GaussianBlur(up,(0,0),1.4); up=np.clip(up.astype(np.float32)*1.25-fl*0.25,0,255).astype(np.uint8)
    os.makedirs(f'{D}/out/{p}',exist_ok=True); cv2.imwrite(f'{D}/out/{p}/portrait4x.png',up)
    a=cv2.imread(f'{D}/../../2d5/decoupe2/{p}_rgba.png',-1)[Y0:Y1,X0:X1,3]
    A=cv2.resize(a,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC).astype(np.float32)/255
    A=cv2.GaussianBlur(A,(0,0),1.0); A=np.clip((A-0.5)*2.2+0.5,0,1)   # recontraste le bord (alpha net, pas d'escalier)
    A=cv2.erode((A*255).astype(np.uint8),np.ones((3,3),np.uint8))     # -1px: retire le liseré de fond
    cv2.imwrite(f'{D}/out/{p}/portrait4x_rgba.png',np.dstack([up,A]))
    print(p,up.shape,'%.0fs'%(time.time()-t),flush=True)
