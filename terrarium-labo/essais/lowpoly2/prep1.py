import json,numpy as np,cv2,sys
R='../../videos/dialogues/images/'
for n in ['michael','onyx','lewis']:
    d=json.load(open(f'../3d/landmarks/{n}.json')); P=np.array(d['points'])
    im=cv2.imread(R+n+'/base.png'); 
    x0,y0,x1,y1=330,480,770,1000
    roi=im[y0:y1,x0:x1].copy()
    mask=np.full(roi.shape[:2],cv2.GC_PR_BGD,np.uint8)
    # prob fg ellipse
    cv2.ellipse(mask,(210,250),(150,215),0,0,360,cv2.GC_PR_FGD,-1)
    cv2.ellipse(mask,(210,270),(100,160),0,0,360,cv2.GC_FGD,-1)  # sure fg inside
    oval=(P[d['indices']['face_oval'],:2]-[x0,y0]).astype(np.int32)
    hull=cv2.convexHull(oval); cv2.fillConvexPoly(mask,hull,cv2.GC_FGD)
    cv2.rectangle(mask,(0,0),(439,12),cv2.GC_BGD,-1); cv2.rectangle(mask,(0,0),(12,519),cv2.GC_BGD,-1); cv2.rectangle(mask,(427,0),(439,519),cv2.GC_BGD,-1)
    bg=np.zeros((1,65));fg=np.zeros((1,65))
    cv2.grabCut(roi,mask,None,bg,fg,6,cv2.GC_INIT_WITH_MASK)
    m=((mask==1)|(mask==3)).astype(np.uint8)*255
    out=roi.copy(); out[m==0]=(out[m==0]*0.25+np.array([0,0,160])*0.75).astype(np.uint8)
    cv2.imwrite(f'/tmp/lp2/seg_{n}.png',np.hstack([roi,out]))
    cv2.imwrite(f'/tmp/lp2/mask_{n}.png',m)
