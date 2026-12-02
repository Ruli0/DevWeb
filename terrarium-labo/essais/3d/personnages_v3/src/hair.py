"""V3 : cheveux sculptés en gros volumes lisses (plus de rubans/cartes).
Principe : coque maillée (grille azimut x élévation) posée sur le crâne par lancer de rayons, épaisseur t(az,el) modelée par style :
 - Onyx : plaqué en arrière, volume sur le dessus, côtés rasés (dégradé), grosses mèches en blocs ;
 - Lewis : argenté peigné sur le côté, vagues larges ;
 - Michael : ondulé en gros blocs bouclés (lobes elliptiques fusionnés par p-norme, formes larges, sans pointes) ;
plus quelques grosses mèches nettes balayées (tubes aplatis effilés) dont la mèche frontale.
Skinné 100 % sur Bip01 Head, mêmes shape keys (delta nul), matériau 'hair' (opaque, brillant), couleur de sommet = occlusion peinte.
Repère monde Blender : X = gauche du perso, -Y devant, Z haut."""
import bpy,bmesh,math,random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

C=Vector((0.0,-0.02,1.70))

def S(x,a,b):
    t=np.clip((np.asarray(x,dtype=np.float64)-a)/(b-a),0,1);return t*t*(3-2*t)

class Scalp:
    def __init__(s,M):
        bm=bmesh.new();bm.from_mesh(M.data)
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index!=1],context='FACES')
        bm.transform(M.matrix_world);s.bvh=BVHTree.FromBMesh(bm);bm.free()
    def r(s,d):
        loc,nor,_,dist=s.bvh.ray_cast(C,d,0.5)
        ell=1.0/math.sqrt((d.x/0.088)**2+(d.y/0.120)**2+(d.z/0.130)**2)
        if loc is None: return ell
        if abs(d.x)>0.55: dist=min(dist,ell*1.01)       # oreilles : on reste sur l'ellipsoïde du crâne
        return dist
    def surf(s,az,el,off=0.0):
        a=math.radians(az);e=math.radians(el)
        d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
        return C+d*(s.r(d)+off)

def dirs(az,el):
    return np.stack([np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)],-1)

HAIRLINE=[(0,31),(35,30),(65,29),(80,28),(100,28),(115,20),(130,8),(160,-4),(180,-9)]
def el_min(az_deg,tab=HAIRLINE):
    a=np.abs(az_deg);return np.interp(a,[t[0] for t in tab],[t[1] for t in tab])

# ----------------------------------------------------------------- champs d'épaisseur
def ridge(c,lam,sharp=1.6):
    return (0.5+0.5*np.cos(2*np.pi*c/lam))**sharp

def th_onyx(a,e,X,Y,rnd):
    top=S(e,26,60);back=S(Y,0.0,0.10)
    side=0.0032+0.003*S(e,26,48)
    vol=0.0125*top+0.007*S(e,52,78)
    quiff=0.014*np.exp(-(a/34.0)**2)*S(e,34,58)*(1-S(e,72,90))
    cc=X+0.006*np.sin(Y*34+1.3)+0.004*np.sin(Y*71)
    R=ridge(cc,0.030,1.8)
    t=side+(vol+quiff)*(1-0.35*back)+0.0045*R*top**0.7
    return t,R*top

def th_lewis(a,e,X,Y,rnd):
    top=S(e,26,58)
    side=0.0075+0.004*S(e,26,48)
    vol=0.014*top+0.006*S(e,55,80)
    quiff=0.013*np.exp(-((a+22)/42.0)**2)*S(e,34,60)*(1-S(e,74,90))
    fx,fy=-0.62,0.78                                   # flux : vers la droite du perso (X<0) et vers l'arrière
    al=X*fx+Y*fy;cr=-X*fy+Y*fx
    cc=cr+0.010*np.sin(al*38+0.7)
    R=ridge(cc,0.034,1.5)
    W=0.5+0.5*np.sin(2*np.pi*al/0.072+2.0*np.sin(cr*20))
    t=side+vol+quiff+0.0042*R*top**0.7+0.0035*W*top
    return t,(0.7*R+0.3*W)*top

def blobs(rnd,n,el_lo,el_hi,r0,r1,h0,h1,az_lim=180):
    out=[]
    tries=0
    while len(out)<n and tries<4000:
        tries+=1
        az=math.radians(rnd.uniform(-az_lim,az_lim));el=math.radians(math.degrees(math.asin(rnd.uniform(math.sin(math.radians(el_lo)),math.sin(math.radians(el_hi))))))
        d=np.array([math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)])
        # distance minimale entre lobes (répartition de Poisson)
        if any(np.linalg.norm(d-o[0])<0.55*min(o[1],r0)*8.3 for o in out): continue
        rr=rnd.uniform(r0,r1);hh=rnd.uniform(h0,h1)
        up=np.array([0,0,1.0]);tg=np.cross(up,d);tg/=np.linalg.norm(tg)+1e-9
        ang=rnd.uniform(-0.9,0.9);bt=np.cross(d,tg);e1=tg*math.cos(ang)+bt*math.sin(ang)
        out.append((d,rr,hh,e1,rnd.uniform(1.3,1.9)))
    return out

def th_michael_factory(rnd):
    B=blobs(rnd,95,14,90,0.020,0.028,0.012,0.020)
    def f(a,e,X,Y,rnd_):
        ar=np.radians(a);er=np.radians(e);D=dirs(ar,er)
        top=S(e,22,50)
        base=0.011+0.006*S(e,40,70)+0.012*np.exp(-(a/40.0)**2)*S(e,30,55)
        acc=np.zeros_like(a)
        for (d,rr,hh,e1,st) in B:
            q=(D-d)*0.118
            al=(q@e1)/(rr*st);cr=np.sqrt(np.maximum((q*q).sum(-1)-(q@e1)**2,0))/rr
            g=np.exp(-(al*al+cr*cr)*1.35)
            acc=acc+(hh*g)**3
        bl=acc**(1/3)
        t=base+bl*(0.5+0.5*S(e,15,40))
        return t,np.clip(bl/0.016,0,1)
    return f

def pole_hairline_tab(sty): return sty.get('hairline',HAIRLINE)

# ----------------------------------------------------------------- mèches balayées
def catmull(pts,n):
    P=[pts[0]]+pts+[pts[-1]];out=[]
    for i in range(1,len(P)-2):
        for k in range(n):
            t=k/n;p0,p1,p2,p3=P[i-1],P[i],P[i+1],P[i+2]
            out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    out.append(pts[-1]);return out

def lock_mesh(path,w0,th,w_end=0.0,ns=10,ring=9,twist=0.0):
    """tube aplati effilé le long d'un chemin (liste de Vector) ; retourne (verts, faces, ao)"""
    K=len(path);V=[];F=[];AO=[]
    for k,P in enumerate(path):
        s=k/(K-1)
        T=(path[min(k+1,K-1)]-path[max(k-1,0)]).normalized()
        N=(P-C).normalized();B=T.cross(N).normalized();N2=B.cross(T).normalized()
        taper=(1-s**2.2)*(1-0.25*s)
        w=(w0*(1-0.0*s)*taper+w_end*s)*(0.6+0.4*min(1,s*5+0.0))*1.0;h=th*taper
        w=max(w,0.0004);h=max(h,0.0004)
        for i in range(ring):
            ph=2*math.pi*i/ring
            V.append(P+B*math.cos(ph)*w*0.5+N2*math.sin(ph)*h*0.5)
            AO.append(0.78+0.22*(0.5+0.5*math.sin(ph)))
    for k in range(K-1):
        for i in range(ring):
            j=(i+1)%ring
            F.append((k*ring+i,k*ring+j,(k+1)*ring+j,(k+1)*ring+i))
    # fermeture de la racine (sous la mèche, invisible) : éventail
    return V,F,AO

# ----------------------------------------------------------------- styles
def locks_for(name,sc,rnd):
    """liste de chemins (Vector) pour les grosses mèches"""
    L=[]
    def lockpath(az0,e_root,e_end,reach,fall,drift=0.0,off=0.011):
        pts=[sc.surf(az0,e_root,off),sc.surf(az0*0.92,(e_root+e_end)*0.5+10,off+reach),sc.surf(az0*0.85+drift,e_end+6,off+reach*0.8),
             sc.surf(az0*0.80+drift,e_end,0.011+fall*0.3)]
        return pts
    if name=='onyx':
        for (az0,er,ee,w,th) in ((-13,64,14,0.028,0.010),(2,62,20,0.024,0.009),(-28,60,24,0.022,0.009)):
            P=lockpath(az0,er,ee,0.016,0.012,drift=-3)
            L.append((catmull(P,5),w,th))
    if name=='lewis':
        for (az0,er,ee,w,th) in ((-20,62,22,0.030,0.011),(-34,58,28,0.026,0.010)):
            P=lockpath(az0,er,ee,0.014,0.010,drift=-8)
            L.append((catmull(P,5),w,th))
    if name=='michael':
        for (az0,er,ee,w,th) in ((-10,62,22,0.030,0.014),(10,60,26,0.028,0.014),(-24,56,28,0.026,0.013)):
            P=lockpath(az0,er,ee,0.016,0.012,drift=2)
            L.append((catmull(P,5),w,th))
    return L

STYLES={
 'onyx':dict(th=th_onyx,hairline=[(0,31),(35,30),(65,29),(80,28),(100,28),(115,18),(130,6),(160,-5),(180,-10)],uv=(1,0)),
 'lewis':dict(th=th_lewis,hairline=[(0,30),(35,29),(65,28),(80,26),(100,26),(115,17),(130,6),(160,-4),(180,-9)],uv=(-0.62,0.78)),
 'michael':dict(th=None,hairline=[(0,30),(35,29),(65,24),(80,18),(100,18),(115,10),(130,0),(160,-8),(180,-12)],uv=(1,0)),
}

def build_hair(M,name,seed=5):
    rnd=random.Random(seed);me=M.data;sty=STYLES[name]
    sc=Scalp(M)
    f_th=sty['th'] or th_michael_factory(rnd)
    N=168;Mr=64
    azs=np.linspace(-math.pi,math.pi,N,endpoint=False)
    azd=np.degrees(azs)
    emin=el_min(azd,sty['hairline'])
    jj=np.linspace(0,1,Mr+1)
    E=emin[:,None]+(90-emin[:,None])*(jj[None,:]**1.0)            # (N,Mr+1)
    A=np.broadcast_to(azd[:,None],E.shape)
    D=dirs(np.radians(A),np.radians(E))
    R=np.empty(E.shape)
    for i in range(N):
        for j in range(Mr+1):
            R[i,j]=sc.r(Vector(D[i,j]))
    # lissage de r (le maillage du crâne est peu dense)
    for _ in range(2):
        R=(R+np.roll(R,1,0)+np.roll(R,-1,0))/3
    X=D[...,0]*R;Y=D[...,1]*R
    t,aoF=f_th(A,E,X,Y,rnd)
    ramp=0.001+0.999*S(E-emin[:,None],0,9)**0.8                   # fine racine au bord du cuir chevelu
    ramp=np.where(E>=89.9,1.0,ramp)
    T=t*ramp
    POS=C+0  # placeholder
    Pw=np.array([C.x,C.y,C.z])+D*(R+T)[...,None]
    # ---- maillage
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==2],context='FACES')
    uv=bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
    dl=bm.verts.layers.deform.verify();gi=M.vertex_groups['Bip01 Head'].index
    shapes=list(bm.verts.layers.shape.values())
    col=bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
    Mi=M.matrix_world.inverted()
    def addv(p):
        v=bm.verts.new(Mi@Vector(p))
        for l in shapes: v[l]=Mi@Vector(p)
        v[dl][gi]=1.0;return v
    ux,uy=sty['uv'];nrm=math.hypot(ux,uy);ux/=nrm;uy/=nrm
    def uvof(p):
        x=p[0]-C.x;y=p[1]-C.y
        al=x*ux+y*uy;cr=-x*uy+y*ux
        return (0.5+cr/0.20,0.5+al/0.20)
    verts=[[addv(Pw[i,j]) for j in range(Mr)] for i in range(N)]
    pole=addv(Pw[:,Mr].mean(0))
    def mk(vs,ps,aos):
        try:f=bm.faces.new(vs)
        except ValueError: return
        f.material_index=2;f.smooth=True
        for l,p,a in zip(f.loops,ps,aos):
            l[uv].uv=uvof(p);l[col]=(a,a,a,1.0)
    for i in range(N):
        i2=(i+1)%N
        for j in range(Mr-1):
            mk((verts[i][j],verts[i2][j],verts[i2][j+1],verts[i][j+1]),(Pw[i,j],Pw[i2,j],Pw[i2,j+1],Pw[i,j+1]),(aoF[i,j],aoF[i2,j],aoF[i2,j+1],aoF[i,j+1]))
        mk((verts[i][Mr-1],verts[i2][Mr-1],pole),(Pw[i,Mr-1],Pw[i2,Mr-1],Pw[i,Mr]),(aoF[i,Mr-1],aoF[i2,Mr-1],aoF[i,Mr]))
    # ---- grosses mèches
    nl=0
    for path,w,th in locks_for(name,sc,rnd):
        V,F,AO=lock_mesh(path,w,th)
        vs=[addv(p) for p in V]
        for fc in F:
            mk([vs[k] for k in fc],[V[k] for k in fc],[AO[k] for k in fc]);
        # fond de racine
        nl+=1
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm,faces=[f for f in bm.faces if f.material_index==2])
    bm.to_mesh(me);bm.free();me.update()
    print('cheveux V3 : coque',N,'x',Mr,'+ mèches',nl)
