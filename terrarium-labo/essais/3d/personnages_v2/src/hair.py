"""V2 : cheveux en rubans (cartes) générés par script, posés sur le crâne (lancer de rayons BVH), remplaçant les cartes Rocketbox.
Chaque mèche = ruban de K segments suivant le crâne puis l'écartant (volume), éventuellement en hélice (boucles) ou ondulé.
Repère monde Blender (X gauche du perso, -Y devant, Z haut). Ajouté au maillage principal (mêmes shape keys, delta nul),
pondéré 100 % sur Bip01 Head, matériau 'hair_cards' (emplacement 2), UV dans un atlas de 4 mèches (hair_cards.png)."""
import bpy,bmesh,math,random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

C=Vector((0.0,-0.02,1.69))          # centre du crâne

def interp(tab,x):
    xs=[t[0] for t in tab];ys=[t[1] for t in tab]
    return float(np.interp(x,xs,ys))

def sm(x,a,b):
    t=min(max((x-a)/(b-a),0.0),1.0);return t*t*(3-2*t)

class Scalp:
    def __init__(s,M):
        bm=bmesh.new();bm.from_mesh(M.data)
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index!=1],context='FACES')
        bm.transform(M.matrix_world);s.bvh=BVHTree.FromBMesh(bm);bm.free()
    def hit(s,d,clamp_side=True):
        loc,nor,_,dist=s.bvh.ray_cast(C,d,0.5)
        if loc is None: return None
        r=dist
        if clamp_side:                       # oreilles : on reste sur l'ellipsoïde du crâne
            ell=1.0/math.sqrt((d.x/0.086)**2+(d.y/0.118)**2+(d.z/0.125)**2)
            if abs(d.x)>0.55: r=min(r,ell*1.01)
        return C+d*r,r

def tang(d,v):
    """v projeté sur le plan tangent en d (unitaire)"""
    t=v-d*v.dot(d);return t.normalized() if t.length>1e-6 else Vector((0,0,0))

def build_hair(M,sty,seed=3):
    rnd=random.Random(seed);me=M.data
    scalp=Scalp(M)
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==2],context='FACES')
    uv=bm.loops.layers.uv.active;dl=bm.verts.layers.deform.verify()
    gi=M.vertex_groups['Bip01 Head'].index
    shapes=list(bm.verts.layers.shape.values())
    Mi=M.matrix_world.inverted()
    K=sty.get('K',9);nloc=0
    def addv(p):
        v=bm.verts.new(Mi@p)
        for l in shapes: v[l]=Mi@p
        v[dl][gi]=1.0;return v
    for n_,region in enumerate(sty['regions']):
        for i in range(region['n']):
            # tirage de la racine
            for _try in range(40):
                az=math.radians(rnd.uniform(*region['az']))*rnd.choice((-1,1)) if region.get('sym',True) else math.radians(rnd.uniform(*region['az']))
                el=math.radians(rnd.uniform(*region['el']))
                if abs(az)>math.pi: continue
                d=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))
                if math.degrees(el)<interp(sty['hairline'],abs(math.degrees(az))): continue
                break
            else: continue
            h=scalp.hit(d)
            if h is None: continue
            K=region.get('K',sty.get('K',9))
            L=region['len'][0]+(region['len'][1]-region['len'][0])*rnd.random()
            L*=sty.get('lenf',lambda az,el:1.0)(math.degrees(az),math.degrees(el))
            lift0=region['lift'][0]+(region['lift'][1]-region['lift'][0])*rnd.random()
            w0=region['w'][0]+(region['w'][1]-region['w'][0])*rnd.random()
            cell=rnd.randrange(4)
            curl=region.get('curl');wav=region.get('wave')
            ph=rnd.uniform(0,6.28)
            rows=[];dcur=d;arc=0.0
            for k in range(K+1):
                s=k/K
                hh=scalp.hit(dcur)
                if hh is None: break
                P,r=hh
                nrm=dcur
                # écart au crâne : profil en arche (volume) puis retombée
                off=region.get('base',0.0015)+lift0*(math.sin(math.pi*min(s*region.get('arc',0.9),1.0))**region.get('pw',0.8))
                Q=P+nrm*off
                rows.append([Q,nrm,s])
                # avance sur la sphère selon le flux
                wt=sm(math.degrees(math.asin(max(-1,min(1,dcur.z)))),sty['top_el'][0],sty['top_el'][1])*(1-sty.get('side_dn',0.75)*sm(abs(math.degrees(math.atan2(dcur.x,-dcur.y))),60,110))
                ft=Vector(region.get('flow_top',sty['flow_top']));fs=Vector(region.get('flow_side',sty['flow_side']))
                f=tang(dcur,ft*wt+fs*(1-wt))
                # petite dérive aléatoire (mèches non parallèles)
                f=(f+tang(dcur,Vector((rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(-1,1))))*region.get('jit',0.25)).normalized()
                dcur=(dcur+f*(L/K)/max(r,0.05)).normalized()
            if len(rows)<3: continue
            # cadre du ruban
            pts=[];ws=[]
            for k,(Q,nrm,s) in enumerate(rows):
                a=rows[max(k-1,0)][0];b=rows[min(k+1,len(rows)-1)][0]
                t=(b-a).normalized();bb=nrm.cross(t).normalized()
                if curl:
                    phi=ph+2*math.pi*curl['turns']*s;rc=curl['r']*(1-0.35*s)*min(1,s*6+0.15)
                    nn=nrm;off_dir=nn*math.cos(phi)+bb*math.sin(phi)
                    Q=Q+off_dir*rc+nn*rc*0.9
                    wd=t if curl.get('spring') else t.cross(off_dir).normalized()
                    pts.append((Q,wd,off_dir))
                else:
                    if wav: Q=Q+bb*wav['a']*math.sin(2*math.pi*wav['n']*s+ph)*min(1,s*4)
                    pts.append((Q,bb,nrm))
                ws.append(w0*(1-0.45*s*s))
            vs=[]
            for (Q,wd,nn),w in zip(pts,ws):
                a=addv(Q-wd*w*0.5-nn*w*0.12);b=addv(Q+wd*w*0.5-nn*w*0.12);vs.append((a,b))
            for k in range(len(vs)-1):
                try: f=bm.faces.new((vs[k][0],vs[k][1],vs[k+1][1],vs[k+1][0]))
                except ValueError: continue
                f.material_index=2;f.smooth=True
                for l,(vi,ui) in zip(f.loops,((0,0),(0,1),(1,1),(1,0))):
                    u=(cell+ (0 if ui==0 else 1))/4.0 if False else (cell+ui)/4.0
                    vv=(k+vi)/K
                    l[uv].uv=(u,1.0-vv)       # v=1 (haut de l'image) à la racine
            nloc+=1
    bm.to_mesh(me);bm.free();me.update()
    print('cheveux: mèches',nloc)
    return nloc

HL=[(0,30),(30,29),(55,23),(75,12),(100,5),(130,-2),(180,-8)]
def cap(n=300,w=(0.03,0.04),L=(0.05,0.08),jit=0.15):
    return dict(n=n,az=(0,180),el=(-8,90),len=L,lift=(0.002,0.007),w=w,jit=jit,base=0.0012)
STYLES={
 'michael':dict(hairline=[(0,31),(30,30),(55,24),(75,16),(100,8),(130,0),(180,-8)],top_el=(6,28),flow_top=(0,1,0.25),flow_side=(0,0.2,-1),K=14,regions=[
   cap(300),
   dict(n=110,az=(0,75),el=(40,88),len=(0.08,0.11),lift=(0.010,0.028),w=(0.020,0.026),K=40,curl=dict(r=0.011,turns=4.0,spring=1),jit=0.10,pw=0.6),
   dict(n=40,az=(0,40),el=(37,60),len=(0.06,0.09),lift=(0.020,0.036),w=(0.020,0.026),K=36,flow_top=(0,0.25,0.9),curl=dict(r=0.010,turns=3.5,spring=1),jit=0.10,pw=0.6),
   dict(n=70,az=(75,115),el=(12,50),len=(0.05,0.075),lift=(0.012,0.028),w=(0.020,0.026),K=34,curl=dict(r=0.009,turns=3.5,spring=1),jit=0.10,pw=0.6),
   dict(n=70,az=(115,180),el=(-6,45),len=(0.06,0.09),lift=(0.012,0.030),w=(0.020,0.026),K=36,curl=dict(r=0.010,turns=3.5,spring=1),jit=0.10,pw=0.6)]),
 'onyx':dict(hairline=[(0,29),(30,28),(55,22),(75,12),(100,5),(130,-2),(180,-8)],top_el=(6,28),flow_top=(0,1,0.3),flow_side=(0,0.2,-1),K=7,regions=[
   cap(260,w=(0.016,0.022),L=(0.03,0.05)),
   dict(n=260,az=(0,75),el=(34,90),len=(0.05,0.07),lift=(0.004,0.014),w=(0.009,0.013)),
   dict(n=90,az=(0,40),el=(30,58),len=(0.045,0.065),lift=(0.018,0.030),w=(0.009,0.013),flow_top=(0.15,0.9,0.5)),
   dict(n=90,az=(70,115),el=(8,40),len=(0.012,0.02),lift=(0.001,0.003),w=(0.008,0.010)),
   dict(n=80,az=(120,180),el=(-4,35),len=(0.015,0.03),lift=(0.001,0.004),w=(0.008,0.010))]),
 'lewis':dict(hairline=HL,top_el=(6,28),flow_top=(0.7,0.5,0.1),flow_side=(0,0.3,-1),K=10,regions=[
   cap(260,w=(0.022,0.03),L=(0.05,0.08)),
   dict(n=220,az=(0,80),el=(34,90),len=(0.07,0.10),lift=(0.010,0.026),w=(0.012,0.017),wave=dict(a=0.005,n=1.5)),
   dict(n=80,az=(0,40),el=(30,55),len=(0.06,0.09),lift=(0.022,0.036),w=(0.012,0.017),flow_top=(0.8,0.2,0.3),wave=dict(a=0.004,n=1.2)),
   dict(n=90,az=(65,115),el=(5,42),len=(0.025,0.04),lift=(0.003,0.01),w=(0.010,0.013)),
   dict(n=80,az=(120,180),el=(-4,35),len=(0.03,0.05),lift=(0.003,0.01),w=(0.010,0.013))]),
}
