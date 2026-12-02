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
  shoulder=0.072,        # élargissement des épaules (m de chaque côté)
  arm_k=(1.22,1.12),     # épaisseur bras / avant-bras
  neck_k=1.32,           # épaisseur du cou
  chest_depth=0.10,      # épaisseur poitrine (fraction)
  trap=0.034,            # montée des trapèzes (m)
  len_low=0.17,len_up=0.016,chin_fwd=0.016,chin_w=0.20,jaw_w=0.013,cheek=0.006,brow=0.010,socket=0.004,
  nose_fwd=0.006,nose_len=0.008,nose_thin=0.12,bridge=0.004,skull_n=0.05,ear_in=0.009,hs=1.0,pad=0.020,sq=0.010,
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
    # épaulettes : épaules hautes et carrées (veste), rétrécissement de taille => silhouette en V
    pad=S(ax,0.07,0.16)*(1-S(ax,0.32,0.46))*S(z,1.34,1.43)*(1-S(z,1.50,1.56))
    D[:,2]+=p['pad']*pad
    D[:,0]+=sg*p['sq']*S(ax,0.18,0.30)*S(z,1.30,1.40)*(1-S(z,1.46,1.52))
    D[:,0]-=x*0.05*(1-arm)*S(z,0.95,1.05)*(1-S(z,1.12,1.22))
    if p.get('tie_mask') is not None:
        tm=p['tie_mask']*(1-S(z,1.40,1.47));D[:,0]+=x*(p['tie_k']-1)*tm;D[:,1]-=0.004*tm
    # cou (et col) : échelle radiale autour de l'axe du cou
    nk=1+(p['neck_k']-1)*S(z,1.455,1.50)*(1-S(z,1.590,1.640))
    nw=np.clip(W['Bip01 Neck']*1.6,0,1)       # seulement les sommets pondérés cou (pas la mâchoire)
    D[:,0]+= (x-0.0)*(nk-1)*nw*(1-arm)
    D[:,1]+= (y-0.015)*(nk-1)*nw*(1-arm)*0.7
    return D

def face(P,p,head_mask):
    """V3 : sculpt de la tête (repère monde, z haut, -y devant) : tête allongée (menton descendu, front relevé), mâchoire et menton carrés et avancés,
    pommettes, arcades, orbites creusées, nez long et fin, oreilles plaquées. Champ continu appliqué à la base ET aux shape keys."""
    x,y,z=P[:,0],P[:,1],P[:,2];ax=np.abs(x);sg=np.sign(x);D=np.zeros_like(P)
    m=head_mask.astype(float);k=p.get('hs',1.0)
    fw=S(-y,0.05,0.12)                      # 0 derrière, 1 devant
    E=1.683
    # allongement : menton vers le bas (jusqu'au bord du cou), front relevé
    low=np.where(z<E,-(p['len_low'])*(E-z)*S(z,1.50,1.585),0.0)
    up=p['len_up']*S(z,1.69,1.76)
    D[:,2]+=(low+up)*m
    # menton : avancé, élargi (carré), mâchoire : angle marqué
    cz=1-S(z,1.585,1.640)
    D[:,1]-=p['chin_fwd']*fw*cz*S(z,1.52,1.58)*m
    D[:,0]+=x*p['chin_w']*fw*cz*S(-y,0.10,0.125)*m
    D[:,0]+=sg*p['jaw_w']*S(ax,0.035,0.075)*S(z,1.545,1.585)*(1-S(z,1.63,1.68))*(1-S(-y,0.095,0.13))*m
    D[:,2]+=-0.004*S(ax,0.05,0.08)*S(z,1.55,1.60)*(1-S(z,1.60,1.63))*m
    # pommettes saillantes + joues creuses dessous
    ck=S(ax,0.04,0.07)*(1-S(ax,0.085,0.10))*S(z,1.625,1.650)*(1-S(z,1.685,1.705))*fw
    D[:,0]+=sg*p['cheek']*ck*m
    hol=S(ax,0.045,0.07)*(1-S(ax,0.085,0.10))*S(z,1.575,1.60)*(1-S(z,1.625,1.645))*fw
    D[:,0]-=sg*p['cheek']*0.8*hol*m
    # arcades fortes, orbites creusées
    br=(1-S(ax,0.05,0.085))*S(z,1.692,1.703)*(1-S(z,1.722,1.738))*fw
    D[:,1]-=p['brow']*br*m
    sock=S(ax,0.012,0.03)*(1-S(ax,0.05,0.065))*S(z,1.668,1.678)*(1-S(z,1.690,1.700))*fw
    D[:,1]+=p['socket']*sock*m
    # nez long, droit, fin
    nw=1-S(ax,0.010,0.034)
    nb=S(z,1.610,1.640)*(1-S(z,1.655,1.690))
    D[:,1]-=p['nose_fwd']*nw*nb*fw*m
    D[:,2]-=p['nose_len']*nw*S(z,1.615,1.645)*(1-S(z,1.652,1.675))*fw*m
    D[:,0]-=x*p['nose_thin']*nw*S(z,1.600,1.640)*(1-S(z,1.675,1.700))*fw*m
    D[:,1]-=p['bridge']*(1-S(ax,0.006,0.02))*S(z,1.665,1.685)*(1-S(z,1.69,1.71))*fw*m
    # crâne un peu plus étroit, oreilles plaquées
    D[:,0]-=x*p['skull_n']*S(z,1.65,1.72)*m
    ear=S(ax,0.076,0.088)*S(z,1.62,1.64)*(1-S(z,1.71,1.73))*(1-S(-y,0.0,0.07))*(S(y,-0.07,-0.04))
    D[:,0]-=sg*p['ear_in']*ear*m
    return D*k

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
