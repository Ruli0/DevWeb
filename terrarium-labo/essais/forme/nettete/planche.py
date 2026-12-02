import cv2,numpy as np,sys
# planche: edsr (portrait4x recadré) vs sorties ; args: out.png label=file ...
im=[];
for a in sys.argv[2:]:
    l,f=a.split('=');p=cv2.imread(f);p=cv2.resize(p,(480,480),interpolation=cv2.INTER_CUBIC);cv2.putText(p,l,(8,24),0,.7,(0,0,255),2);im.append(p)
cv2.imwrite(sys.argv[1],np.hstack(im))
