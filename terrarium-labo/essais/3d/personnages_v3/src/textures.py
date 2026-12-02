"""Repeint des textures Rocketbox (numpy/PIL) : costumes, chemises, cravates, cheveux, peau, barbe, yeux, rugosité.
usage : python textures.py michael|onyx|lewis|all   (sources TGA dans /tmp/w/rb2/t{1,3,5}/, sortie /tmp/w2/pers/<perso>/)"""
import sys,os,json,math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
HERE=os.path.dirname(os.path.abspath(__file__))
RB=os.environ.get('RB_DIR','/tmp/w/rb2')
OUT=os.environ.get('PERS_TEX','/tmp/w2/pers')
S=2048
rng=np.random.default_rng(7)

CHARS={
 'michael':dict(n=1,pre='m005',
   cls=dict(hands=[0,1],trousers=[3,4],shoes=[7,8,16,17],shirt=[11,12,13,14,19,20,23,24],tie=[15,18,27,28]),
   suit=dict(base=(14,14,17),stripe=(120,112,104),stripe_a=0.42,period=23,w=1.5),
   shirt=(150,184,224),tie=dict(kind='dots',base=(104,14,24),dot=(60,34,32)),
   skin=(1.0,0.95,0.88),sat=1.0,blush=0.12,brow=(86,58,26),
   hair=dict(dark=(112,72,20),light=(246,206,112),gamma=0.7,thr=120),
   eyes=dict(dark=(30,46,66),light=(150,178,205)),beard=0,rough_skin=0.5),
 'onyx':dict(n=5,pre='m016',
   cls=dict(hands=[0,1],trousers=[3,4],shoes=[7,8,16,17],shirt=[11,12,13,20,21],tie=[14,15,22]),
   suit=dict(base=(13,13,15),stripe=None,period=0,w=0),
   shirt=(30,31,40),tie=dict(kind='twill',base=(92,14,42)),
   skin=(1.03,0.97,0.92),sat=1.0,blush=0.06,brow=(22,15,12),brow_grow=9,
   hair=dict(dark=(14,11,10),light=(70,56,46),gamma=1.0,thr=0,keep=True),
   eyes=None,beard=1,rough_skin=0.52),
 'lewis':dict(n=3,pre='m020',
   cls=dict(hands=[0,1],trousers=[3,4],shoes=[7,8,17,18],shirt=[12,13,14,15,19,23,24],tie=[11,16,22]),
   suit=dict(base=(14,20,44),stripe=(150,160,200),stripe_a=0.40,period=22,w=1.5),
   shirt=(226,229,236),tie=dict(kind='twill',base=(26,46,168)),
   skin=(0.98,0.95,0.93),sat=0.95,blush=0.08,brow=(112,112,118),
   hair=dict(dark=(84,86,92),light=(244,246,250),gamma=0.7,thr=120),
   eyes=dict(dark=(60,92,128),light=(170,205,235)),beard=0,rough_skin=0.5,vest=True),
}
CLS_ID=dict(jacket=1,trousers=2,shirt=3,tie=4,shoes=5,hands=6)

def load(f): return np.asarray(Image.open(f).convert('RGB'),dtype=np.float32)/255
def blur(a,r):
    if a.ndim==2:
        return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)),dtype=np.float32)/255
    return np.stack([blur(a[...,i],r) for i in range(a.shape[-1])],-1)
def lum(a): return a[...,0]*0.2126+a[...,1]*0.7152+a[...,2]*0.0722
def save(a,f,q=90):
    im=Image.fromarray((np.clip(a,0,1)*255+0.5).astype(np.uint8))
    im.save(f,quality=q) if f.endswith('.jpg') else im.save(f)
def smooth(x,a,b):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)

def grow(lab,it=14):
    lab=lab.copy()
    for _ in range(it):
        z=lab==0
        if not z.any(): break
        acc=np.zeros_like(lab)
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                if dx or dy: acc=np.maximum(acc,np.roll(np.roll(lab,dy,0),dx,1))
        lab[z]=acc[z]
    return lab

def body_labels(cfg):
    d=[x for x in json.load(open(f'{HERE}/islands/d{cfg["n"]}.json')) if x['mat']==0]
    ids={}
    for c,l in cfg['cls'].items():
        for k in l: ids[k]=CLS_ID[c]
    img=Image.new('L',(S,S),0);dr=ImageDraw.Draw(img)
    for k,isl in enumerate(d):
        cid=ids.get(k,1)
        for p in isl['polys']:
            dr.polygon([(u*S,(1-v)*S) for u,v,*_ in p],fill=cid)
    lab=np.asarray(img).copy()
    return lab,d

def stripes(shape,period,w):
    x=np.arange(shape[1],dtype=np.float32)
    ph=(x%period)
    d=np.minimum(ph,period-ph)           # distance au centre de ligne
    line=np.clip(1-(d-w*0.5)/1.2,0,1)
    # légère irrégularité de teinte
    line=line*(0.85+0.15*np.sin(x*0.013))
    return np.broadcast_to(line[None,:],shape)


def stripes_islands(isl,cfg):
    """rayures tracées perpendiculairement au gradient de hauteur (z) de chaque îlot UV : elles suivent la verticale du costume / l'axe des manches
    au lieu de rester verticales dans l'espace de la texture (fin des chevrons aux coudes)."""
    su=cfg['suit'];period,w=su['period'],su['w']
    nonj={k for l in cfg['cls'].values() for k in l}
    out=np.zeros((S,S),np.float32);done=np.zeros((S,S),bool)
    items=[]
    for k,i_ in enumerate(isl):
        if k in nonj: continue
        pts=np.array([[u*S,(1-v)*S,z] for p in i_['polys'] for u,v,x,y,z in p])
        A=np.c_[pts[:,0],pts[:,1],np.ones(len(pts))]
        co=np.linalg.lstsq(A,pts[:,2],rcond=None)[0];g=np.hypot(co[0],co[1])
        gx,gy=(co[0]/g,co[1]/g) if g>2e-4 else (0.0,-1.0)
        if abs(gx)<0.55: gx,gy=0.0,(-1.0 if gy<0 else 1.0)       # panneaux du buste : rayures verticales (le gradient n'est fiable que sur les manches)
        tmp=Image.new('L',(S,S),0);dd=ImageDraw.Draw(tmp)
        for p in i_['polys']: dd.polygon([(u*S,(1-v)*S) for u,v,*_ in p],fill=255)
        items.append((tmp,gx,gy))
    for pas in (0,1):
        for tmp,gx,gy in items:
            m=np.asarray(tmp if pas==0 else tmp.filter(ImageFilter.MaxFilter(13)))>0
            m&=~done
            ys,xs=np.nonzero(m)
            if len(xs)==0: continue
            ph=(xs*(-gy)+ys*gx)%period
            d=np.minimum(ph,period-ph)
            line=np.clip(1-(d-w*0.5)/1.2,0,1)*(0.85+0.15*np.sin(ys*0.013+xs*0.007))
            out[ys,xs]=line;done[ys,xs]=True
    return out

def tie_pattern(shape,kind,base,dot=None):
    base=np.array(base,np.float32)/255
    h,w=shape
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
    col=np.broadcast_to(base,(h,w,3)).copy()
    # tissage fin
    tw=0.5+0.5*np.sin((xx+yy)*0.9)
    col*=0.86+0.22*tw[...,None]
    if kind=='dots':
        P=22.0
        r=np.hypot(((xx%P)-P/2),((yy+ (xx//P%2)*P/2)%P)-P/2)
        m=smooth(-r,-5.2,-3.6)
        col=col*(1-m[...,None]*0.85)+np.array(dot,np.float32)/255*m[...,None]*0.85
    return col


CARDS={'michael':dict(dark=(92,58,16),light=(226,178,80),curly=True),
       'onyx':dict(dark=(14,10,9),light=(78,58,46),curly=False),
       'lewis':dict(dark=(104,106,114),light=(214,218,228),curly=False)}
def hair_atlas(name,od):
    c=CARDS[name];W,H=256,1024
    r=np.random.default_rng({'michael':1,'onyx':2,'lewis':3}[name])
    dk=np.array(c['dark'],np.float32)/255;lt=np.array(c['light'],np.float32)/255
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32);u=xx/W;v=yy/H      # v=0 racine
    atlas=np.zeros((H,W*4,4),np.float32)
    for cell in range(4):
        al=np.zeros((H,W),np.float32);sh=np.zeros((H,W),np.float32)
        ns=9
        for k in range(ns):
            uc=r.uniform(0.12,0.88);wi=r.uniform(0.06,0.11);ln=r.uniform(0.72,1.0)
            amp=r.uniform(0.0,0.05);fr=r.uniform(0.5,2.0);ph=r.uniform(0,6.28)
            cu=uc+amp*np.sin(2*np.pi*fr*v+ph)+0.06*(v**2)*r.uniform(-1,1)
            wv=wi*(1-0.75*smooth(v,ln-0.35,ln))
            line=np.exp(-((u-cu)/np.maximum(wv,1e-3))**2*1.4)*(v<ln)
            tone=r.uniform(0.75,1.15)
            sh=np.where(line>al,tone,sh);al=np.maximum(al,line)
        # enveloppe de la mèche : large à la racine, effilée en pointe
        env=np.clip(1-((u-0.5)/(0.5*(1-0.55*smooth(v,0.55,1.0))))**2,0,1)
        a=np.clip(al*1.6,0,1)*env
        a=np.where(v<0.05,np.maximum(a,env*0.9),a)             # racine pleine
        grad=0.55+0.55*smooth(v,0.0,0.6)                       # racines plus sombres
        t=np.clip(sh*grad*(0.85+0.3*r.random((1,1))),0,1)
        col=dk+(lt-dk)*np.clip(t[...,None]*1.15-0.05,0,1)
        atlas[:,cell*W:(cell+1)*W,:3]=col;atlas[:,cell*W:(cell+1)*W,3]=a
    atlas=np.asarray(Image.fromarray((atlas*255+0.5).astype(np.uint8),'RGBA').resize((1024,1024),Image.LANCZOS),dtype=np.float32)/255
    Image.fromarray((atlas*255+0.5).astype(np.uint8),'RGBA').save(f'{od}/hair_cards.png',optimize=True)
    print(name,'atlas cheveux ok')

def process(name):
    cfg=CHARS[name];n=cfg['n'];pre=cfg['pre'];src=f'{RB}/t{n}'
    od=f'{OUT}/{name}';os.makedirs(od,exist_ok=True)
    # ---------------- corps
    body=load(f'{src}/{pre}_body_color.tga')
    lab,isl=body_labels(cfg)
    lab=grow(lab,14)
    lab[lab==0]=1
    L=lum(body)
    shade=np.clip(blur(L,2.5)/np.maximum(blur(L,45),0.02),0.75,1.5)[...,None]
    out=body.copy()
    su=cfg['suit']
    sb=np.array(su['base'],np.float32)/255
    cloth=sb*shade**1.15
    if su['stripe']:
        st=stripes_islands(isl,cfg)[...,None]*su['stripe_a']
        cloth=cloth*(1-st)+np.array(su['stripe'],np.float32)/255*st*shade**0.6
    # trame fine du tissu
    noise=0.94+0.12*blur(rng.random((S,S),dtype=np.float32),0.8)
    cloth=cloth*noise[...,None]
    for c in (1,2): out=np.where((lab==c)[...,None],cloth,out)
    # chemise
    sh=np.array(cfg['shirt'],np.float32)/255
    shirt=sh*np.clip(shade,0.7,1.25)**1.1
    out=np.where((lab==3)[...,None],shirt,out)
    # cravate
    t=cfg['tie'];tp=tie_pattern((S,S),t['kind'],t['base'],t.get('dot'))
    tshade=np.clip(shade,0.7,1.3)
    out=np.where((lab==4)[...,None],tp*tshade,out)
    # gilet (Lewis) : partie basse du plastron V
    if cfg.get('vest'):
        vm=np.zeros((S,S),np.float32)
        # îlot plastron = shirt ; on peint en gilet sous z<138cm (régression u,v -> z)
        for k,isl_ in enumerate(isl):
            if k in cfg['cls']['shirt'] and isl_['p1'][2]-isl_['p0'][2]>20:
                pts=np.array([[u,v,z] for p in isl_['polys'] for u,v,x,y,z in p])
                A=np.c_[pts[:,0],pts[:,1],np.ones(len(pts))]
                co=np.linalg.lstsq(A,pts[:,2],rcond=None)[0]
                tmp=Image.new('L',(S,S),0);dd=ImageDraw.Draw(tmp)
                for p in isl_['polys']: dd.polygon([(u*S,(1-v)*S) for u,v,*_ in p],fill=255)
                m=np.asarray(tmp)>0
                m=np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(25)))>0
                vv,uu=np.mgrid[0:S,0:S].astype(np.float32)/S
                z=co[0]*uu+co[1]*(1-vv)+co[2]
                vm=np.maximum(vm,(m&(z<135)).astype(np.float32))
        vm=blur(vm,1.2)[...,None]
        vest=cloth*0.95
        # boutons
        out=out*(1-vm)+vest*vm
    # mains : teinte peau (avec la tête)
    skin=np.array(cfg['skin'],np.float32)
    def tint(a):
        g=lum(a)[...,None]
        a=g+(a-g)*cfg['sat']
        return a*skin
    handsrc=tint(body)
    # rugosité/métal (ORM : R=1, G=rugosité, B=métal)
    rough=np.full((S,S),0.8,np.float32)
    rough[lab==3]=0.72;rough[lab==4]=0.42;rough[lab==5]=0.28;rough[lab==6]=cfg['rough_skin']+0.08
    rough=blur(rough,1.5)
    orm=np.stack([np.ones((S,S),np.float32),rough,np.zeros((S,S),np.float32)],-1)
    save(np.asarray(Image.fromarray((orm*255).astype(np.uint8)).resize((1024,1024),Image.LANCZOS),dtype=np.float32)/255,f'{od}/body_orm.jpg',92)
    # normale corps : on reprend l'originale (JPG)
    save(load(f'{src}/{pre}_body_normal.tga'),f'{od}/body_normal.jpg',92)
    # ---------------- tête
    head=load(f'{src}/{pre}_head_color.tga')
    yy,xx=np.mgrid[0:S,0:S].astype(np.float32)/S
    Lh=lum(head)
    prot=(xx>0.33)&(xx<0.67)&(yy>0.27)&(yy<0.62)
    face_zone=(yy<0.66)
    hc=cfg['hair']
    if hc.get('keep'): hm=np.zeros((S,S),np.float32)
    else:
        hm=smooth(-Lh,-hc['thr']/255*0.55,-hc['thr']/255*0.30)  # sombre => cheveu
        hm=np.where(face_zone,hm,0)
        brow=(xx>0.34)&(xx<0.66)&(yy>0.235)&(yy<0.275)
        hm=np.where(prot&~brow,0,hm)
        hm=blur(hm,1.2)
    skinm=np.where(face_zone&((xx<0.28)|(yy>0.0)),1.0,0.0).astype(np.float32)
    noeye=~((xx<0.30)&(yy>0.58))
    g=lum(head)[...,None]
    hs=g+(head-g)*cfg['sat']
    hs=hs*skin
    # rougeur des joues / nez / oreilles (SSS factice)
    def blob(cx,cy,rx,ry): return np.exp(-(((xx-cx)/rx)**2+((yy-cy)/ry)**2))
    bl=(blob(0.385,0.36,0.05,0.045)+blob(0.615,0.36,0.05,0.045))*cfg['blush']*2.0
    nose=blob(0.5,0.345,0.020,0.03)*0.12+(blob(0.474,0.352,0.012,0.012)+blob(0.526,0.352,0.012,0.012))*0.16+blob(0.5,0.403,0.045,0.010)*0.12
    red=np.array([1.0,0.80,0.76],np.float32)
    amt=(bl+nose)[...,None]
    hs=hs*(1-amt)+hs*red*amt+hs*0.0
    hs=np.where(noeye[...,None]&(yy<0.66)[...,None],hs,head)
    # sous-diffusion factice : orbites ombrées/rougies, sourcils épais et sombres
    sock=(blob(0.43,0.283,0.052,0.024)+blob(0.571,0.283,0.052,0.024))
    hs=np.where((yy<0.62)[...,None],hs*(1-0.20*np.clip(sock,0,1)[...,None]*np.array([0.5,0.8,0.85],np.float32)),hs)
    bc=np.array(cfg.get('brow',(60,40,22)),np.float32)/255
    by0,by1,bx0,bx1=int(.225*S),int(.272*S),int(.36*S),int(.64*S)
    reg=hs[by0:by1,bx0:bx1];Lr=lum(reg);ref=np.median(lum(hs[int(.30*S):int(.33*S),bx0:bx1]))
    bmk=smooth(-Lr,-ref*0.70,-ref*0.52)
    bimg=Image.fromarray((bmk*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(cfg.get('brow_grow',9)))
    bmk=np.roll(np.asarray(bimg,dtype=np.float32)/255,3,0);bmk=blur(bmk,1.3)[...,None]
    hs[by0:by1,bx0:bx1]=reg*(1-bmk*0.85)+bc*bmk*0.85
    # barbe de 3 jours (Onyx)
    if cfg['beard']:
        beard=blob(0.5,0.46,0.16,0.07)*0.9+blob(0.5,0.395,0.08,0.02)*0.6   # joues basses+menton+moustache
        cheek=blob(0.5,0.40,0.2,0.1)
        mouth=blob(0.5,0.405,0.05,0.012)
        bm=np.clip(beard*0.8+cheek*0.12,0,1)*(1-0.95*mouth)
        bm=np.where(yy>0.34,bm,0);bm=np.where(yy<0.56,bm,0)
        bm=blur(bm,3)
        dots=(rng.random((S,S),dtype=np.float32)<0.62*bm).astype(np.float32)
        dots=blur(dots,0.9)*2.3
        dots=np.clip(dots,0,1)
        shadow=bm*0.24
        hs=hs*(1-shadow[...,None]*np.array([0.55,0.6,0.5],np.float32))
        hs=hs*(1-0.55*dots[...,None])+np.array([0.07,0.055,0.05],np.float32)*dots[...,None]*0.55
    # recoloration des cheveux
    if not hc.get('keep'):
        t=np.clip(Lh/(hc['thr']/255*1.05),0,1)**hc['gamma']
        dk=np.array(hc['dark'],np.float32)/255;lt=np.array(hc['light'],np.float32)/255
        hair=dk+(lt-dk)*t[...,None]
        res=hs*(1-hm[...,None])+hair*hm[...,None]
    else:
        res=hs*(1-hm[...,None])
        res=res
    # cheveux Onyx : légèrement plus sombres et brillants
    if hc.get('keep'):
        dm=np.where((yy<0.30)&((xx<0.31)|(xx>0.69)|(yy<0.17)),1.0,0.0).astype(np.float32);dm=blur(dm,6)
        res=res*(1-dm[...,None]*0.35)
    # iris
    ec=cfg['eyes']
    if ec:
        cy,cx=None,None
        # centre de l'iris repéré sur la zone œil : max de saturation/brillance autour de (0.264,0.934)
        ey,ex=0.934,0.264
        r=np.hypot((xx-ex)*S,(yy-ey)*S)
        ring=(r<60)&(r>12)
        sat=(head.max(-1)-head.min(-1))
        im=ring&(Lh>0.08)&(Lh<0.75)&(sat>0.05)
        t=np.clip((Lh-0.1)/0.5,0,1)[...,None]
        col=np.array(ec['dark'],np.float32)/255+(np.array(ec['light'],np.float32)-np.array(ec['dark'],np.float32))/255*t
        mm=blur(im.astype(np.float32),1.0)[...,None]
        res=res*(1-mm)+col*mm
    save(res,f'{od}/head_color.jpg',92)
    fm=res[int(.29*S):int(.34*S),int(.42*S):int(.58*S)].reshape(-1,3).mean(0)+res[int(.40*S):int(.52*S),int(.40*S):int(.45*S)].reshape(-1,3).mean(0)*0
    hmk=(lab==6)&(lum(body)>0.25)
    hmn=handsrc[hmk].mean(0)
    k=np.clip(fm/np.maximum(hmn,1e-3),0.6,1.2)
    out=np.where((lab==6)[...,None],np.clip(handsrc*k*np.array([1.0,0.99,0.98],np.float32),0,1),out)
    save(out,f'{od}/body_color.jpg',90)
    # normale de la tête + pores
    hn=load(f'{src}/{pre}_head_normal.tga')
    nz=blur(rng.random((S,S),dtype=np.float32),0.9)-0.5
    nz2=blur(rng.random((S,S),dtype=np.float32),2.2)-0.5
    nx=blur(rng.random((S,S),dtype=np.float32),0.9)-0.5
    pm=((yy<0.62)&(xx>0.2)&(xx<0.8)&(~((xx>0.33)&(xx<0.67)&(yy>0.25)&(yy<0.30)))).astype(np.float32)
    pm=blur(pm,8)
    hn2=hn.copy()
    hn2[...,0]+=nz*2.0*0.10*pm+nz2*0.5*0.3*pm
    hn2[...,1]+=nx*2.0*0.10*pm+nz2*0.4*0.3*pm
    save(hn2,f'{od}/head_normal.jpg',92)
    # ORM tête : peau lisse sur le visage, cheveux plus mats
    hr=np.full((S,S),cfg['rough_skin'],np.float32)
    hr=hr*(1-hm)+0.68*hm
    hr=hr+0.06*blur(rng.random((S,S),dtype=np.float32),6)*pm
    save(np.asarray(Image.fromarray((np.stack([np.ones((S,S),np.float32),blur(hr,1),np.zeros((S,S),np.float32)],-1)*255).astype(np.uint8)).resize((1024,1024),Image.LANCZOS),dtype=np.float32)/255,f'{od}/head_orm.jpg',92)
    # ---------------- atlas de mèches (alpha) : 4 mèches de 256 px, racine en haut
    hair_atlas(name,od)
    print(name,'textures ->',od)

if __name__=='__main__':
    a=sys.argv[1:] or ['all']
    for nme in (CHARS if a[0]=='all' else a): process(nme)
