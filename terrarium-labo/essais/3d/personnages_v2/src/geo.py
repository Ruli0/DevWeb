"""V2 : carrure (épaules, torse, cou, bras), visage (mâchoire, arcades, regard dur cuit dans la base), tout en repère monde Blender
(X = gauche du perso, -Y = devant, Z = haut, mètres).  Les déplacements sont appliqués à la base ET à tous les shape keys (deltas morph inchangés),
les os des bras sont translatés du même vecteur : le skinning reste cohérent."""
import bpy,math
import numpy as np
from mathutils import Vector,Matrix

def S(x,a,b):
    t=np.clip((np.asarray(x,dtype=np.float64)-a)/(b-a),0,1);return t*t*(3-2*t)

def world_coords(M,key=None):
    n=len(M.data.vertices);a=np.empty(n*3)
    (key.data if key else M.data.vertices).foreach_get('co',a)
    a=a.reshape(-1,3);W=np.array(M.matrix_world)
    return a@W[:3,:3].T+W[:3,3]

def vertex_weights(M):
    n=len(M.data.vertices);names={g.index:g.name for g in M.vertex_groups}
    W={nm:np.zeros(n) for nm in names.values()}
    for v in M.data.vertices:
        for g in v.groups: W[names[g.group]][v.index]=g.weight
    return W

DEFAULT=dict(
  shoulder=0.050,        # élargissement des épaules (m de chaque côté)
  arm_k=(1.17,1.10),     # épaisseur bras / avant-bras
  neck_k=1.20,           # épaisseur du cou
  chest_depth=0.10,      # épaisseur poitrine (fraction)
  trap=0.022,            # montée des trapèzes (m)
  jaw=0.045,             # largeur de mâchoire (fraction)
  brow=0.0045,           # arcade sourcilière avancée (m)
  chin=0.06,
  cuff_k=0.10,
  tie_k=1.3,           # largeur de la cravate             # menton plus carré
  expr={'AK_01_BrowDownLeft':1.0,'AK_02_BrowDownRight':1.0,'AK_19_EyeSquintLeft':0.8,'AK_20_EyeSquintRight':0.8,
        'AK_36_MouthPressLeft':0.3,'AK_37_MouthPressRight':0.3},
)

def field(P,W,p):
    """déplacement (n,3) de la carrure pour les points P (monde)"""
    x,y,z=P[:,0],P[:,1],P[:,2];ax=np.abs(x);sg=np.sign(x)
    D=np.zeros_like(P)
    arm=np.zeros(len(P))
    for nm,w in W.items():
        if ('UpperArm' in nm or 'Forearm' in nm or ' Hand' in nm or 'Finger' in nm) and (' L ' in nm or ' R ' in nm): arm+=w
    arm=np.clip(arm,0,1)
    sh=p['shoulder']
    wz=0.55*S(z,0.85,1.22)+0.45*S(z,1.22,1.42)               # 0 au bassin -> 1 aux épaules
    sx=S(ax,0.0,0.24)**0.85
    tors=sh*sx*wz
    D[:,0]=sg*(arm*sh+(1-arm)*tors)
    # épaisseur des bras : décalage radial autour de l'axe de l'os (axe d'après les têtes d'os en pose de repos)
    for s in 'LR':
        for bone,child,k in ((f'Bip01 {s} UpperArm',f'Bip01 {s} Forearm',p['arm_k'][0]),(f'Bip01 {s} Forearm',f'Bip01 {s} Hand',p['arm_k'][1])):
            h=p['_heads'][bone];t=p['_heads'][child];ax_=t-h;L=np.linalg.norm(ax_);ax_/=L
            q=P-h;along=q@ax_;perp=q-np.outer(along,ax_)
            w=W[bone]
            if bone.endswith('Forearm'): w=w*S(along,-0.03,0.04)*(1-S(along,L-0.04,L+0.02))
            else: w=w*(1-0.5*S(along,L*0.75,L))
            D+=np.outer(w*(k-1),np.ones(3))*perp*np.array([1,1,0.8])
    if p.get('shirt_mask') is not None:       # manchettes : on rentre légèrement les sommets de chemise des poignets (supprime les dents de scie)
        for s in 'LR':
            h=p['_heads'][f'Bip01 {s} Forearm'];t=p['_heads'][f'Bip01 {s} Hand'];ax_=t-h;ax_/=np.linalg.norm(ax_)
            cm=p['shirt_mask']*np.clip(W[f'Bip01 {s} Forearm']+W[f'Bip01 {s} Hand']-0.2,0,1)
            q=P-h;perp=q-np.outer(q@ax_,ax_);D+=-perp*(p['cuff_k'])*cm[:,None]
    # profondeur de poitrine
    wy=(1-arm)*S(z,1.10,1.28)*(1-S(z,1.50,1.60))
    D[:,1]+= (y-0.02)*p['chest_depth']*wy
    # trapèzes : montée entre cou et épaule
    bump=S(ax,0.04,0.10)*(1-S(ax,0.14,0.26))
    D[:,2]+= p['trap']*bump*S(z,1.36,1.46)*(1-S(z,1.50,1.58))*(1-arm)
    if p.get('tie_mask') is not None:
        tm=p['tie_mask']*(1-S(z,1.40,1.47));D[:,0]+=x*(p['tie_k']-1)*tm;D[:,1]-=0.004*tm
    # cou (et col) : échelle radiale autour de l'axe du cou
    nk=1+(p['neck_k']-1)*S(z,1.455,1.50)*(1-S(z,1.590,1.640))
    nw=np.clip(W['Bip01 Neck']*1.6,0,1)       # seulement les sommets pondérés cou (pas la mâchoire)
    D[:,0]+= (x-0.0)*(nk-1)*nw*(1-arm)
    D[:,1]+= (y-0.015)*(nk-1)*nw*(1-arm)*0.7
    return D

def face(P,p,head_mask):
    """mâchoire carrée, menton, arcades : déplacements locaux (monde) pour les points de tête"""
    x,y,z=P[:,0],P[:,1],P[:,2];ax=np.abs(x);D=np.zeros_like(P)
    m=head_mask.astype(float)
    jw=S(ax,0.03,0.07)*S(-y,-0.02,0.04)*S(z,1.53,1.56)*(1-S(z,1.60,1.64))
    D[:,0]+=np.sign(x)*ax*p['jaw']*jw*m*1.4
    D[:,2]+=-0.004*jw*m*S(ax,0.05,0.08)
    ch=S(-y,0.09,0.125)*(1-S(z,1.575,1.62))*S(z,1.50,1.54)
    D[:,0]+=x*p['chin']*ch*m
    D[:,2]+=-0.003*ch*m
    br=(1-S(ax,0.04,0.075))*S(z,1.688,1.700)*(1-S(z,1.718,1.735))*S(-y,0.10,0.12)
    D[:,1]-=p['brow']*br*m
    ck=S(ax,0.03,0.06)*(1-S(ax,0.075,0.10))*S(z,1.62,1.65)*(1-S(z,1.68,1.70))*S(-y,0.06,0.10)
    D[:,0]+=np.sign(x)*0.0025*ck*m
    return D

def apply(A,M,p=None):
    p=dict(DEFAULT,**(p or {}))
    me=M.data;kb=me.shape_keys.key_blocks
    P0=world_coords(M,kb[0])
    W=vertex_weights(M)
    p['_heads']={b.name:np.array(A.matrix_world@b.head_local) for b in A.data.bones}
    E=np.zeros_like(P0)           # 1. regard dur cuit dans la base
    for nm,c in p['expr'].items():
        if nm in kb: E+=c*(world_coords(M,kb[nm])-P0)
    P1=P0+E
    D=field(P1,W,p)               # 2. carrure
    hm=(P1[:,2]>1.50)&((W['Bip01 Head']+W['Bip01 MJaw'])>0.5)
    D+=face(P1+D,p,hm)            # 3. visage
    T=E+D
    Rinv=np.linalg.inv(np.array(M.matrix_world)[:3,:3]);dloc=T@Rinv.T
    n=len(me.vertices)
    for k in kb:
        a=np.empty(n*3);k.data.foreach_get('co',a);k.data.foreach_set('co',(a.reshape(-1,3)+dloc).ravel())
    a=np.empty(n*3);me.vertices.foreach_get('co',a);me.vertices.foreach_set('co',(a.reshape(-1,3)+dloc).ravel());me.update()
    sh=p['shoulder']              # 4. os des bras
    bpy.context.view_layer.objects.active=A
    bpy.ops.object.mode_set(mode='EDIT')
    Ai=np.array(A.matrix_world.inverted())[:3,:3]
    for s,sgn in (('L',1),('R',-1)):
        dv=Vector(Ai@np.array([sgn*sh,0,0]))
        for b in A.data.bones:
            if f' {s} ' in b.name and any(k in b.name for k in ('UpperArm','Forearm','Hand','Finger')):
                eb=A.data.edit_bones[b.name];eb.head+=dv;eb.tail+=dv
    bpy.ops.object.mode_set(mode='OBJECT')
    return p
