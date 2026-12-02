"""Poses par directions de segments (bpy). Repère monde Blender : X = côté GAUCHE du perso, -Y = devant, Z = haut."""
import bpy
from mathutils import Vector,Matrix,Quaternion
import math

def _w(A,pb): return A.matrix_world@pb.matrix
def _head(A,pb): return (A.matrix_world@pb.head)
def _set(A,pb,M):
    pb.matrix=A.matrix_world.inverted()@M
    bpy.context.view_layer.update()

def rotate_about(A,pb,pivot,q):
    M=_w(A,pb)
    T=Matrix.Translation(pivot)@q.to_matrix().to_4x4()@Matrix.Translation(-pivot)
    _set(A,pb,T@M)

def translate(A,pb,v):
    _set(A,pb,Matrix.Translation(v)@_w(A,pb))

def seg_dir(A,pb,child):
    return (_head(A,A.pose.bones[child])-_head(A,pb))

def aim(A,name,child,target,roll=0.0):
    """tourne l'os `name` pour que le segment name->child pointe vers `target` ; roll (rad) autour de ce segment"""
    pb=A.pose.bones[name]
    cur=seg_dir(A,pb,child).normalized();t=Vector(target).normalized()
    q=cur.rotation_difference(t)
    rotate_about(A,pb,_head(A,pb),q)
    if roll:
        rotate_about(A,pb,_head(A,pb),Quaternion(t,roll))

def roll_only(A,name,axis,ang):
    pb=A.pose.bones[name];rotate_about(A,pb,_head(A,pb),Quaternion(Vector(axis).normalized(),ang))

def _rest_world(A,name):
    return A.matrix_world@A.data.bones[name].matrix_local

def cur_vec(A,name,v_rest):
    """vecteur v (donné dans le monde en pose de repos) transporté par la pose actuelle de l'os"""
    pb=A.pose.bones[name]
    R=(_w(A,pb)@_rest_world(A,name).inverted()).to_3x3()
    return R@Vector(v_rest)

def roll_to(A,name,axis,v_rest,target):
    """tourne l'os autour de `axis` (monde) pour que le vecteur marqué (v_rest) pointe au mieux vers `target`"""
    ax=Vector(axis).normalized()
    c=cur_vec(A,name,v_rest);c=(c-ax*c.dot(ax));t=Vector(target);t=(t-ax*t.dot(ax))
    if c.length<1e-6 or t.length<1e-6: return
    c.normalize();t.normalize()
    ang=math.atan2(ax.dot(c.cross(t)),c.dot(t))
    pb=A.pose.bones[name];rotate_about(A,pb,_head(A,pb),Quaternion(ax,ang))

def curl(A,s,palm,amount):
    for f in ('1','2','3','4'):
        for j,(a,b) in enumerate((( 'Finger'+f,'Finger'+f+'1'),('Finger'+f+'1','Finger'+f+'2'))):
            pb=A.pose.bones[f'Bip01 {s} {a}']
            cur=seg_dir(A,pb,f'Bip01 {s} {b}').normalized()
            t=(cur+Vector(palm).normalized()*amount*(1+0.6*j)).normalized()
            rotate_about(A,pb,_head(A,pb),cur.rotation_difference(t))

def clear(A):
    for pb in A.pose.bones:
        pb.location=(0,0,0);pb.rotation_quaternion=(1,0,0,0);pb.rotation_euler=(0,0,0);pb.scale=(1,1,1)
    bpy.context.view_layer.update()

FINGERS=['Finger0','Finger1','Finger2','Finger3','Finger4']

def ik2(S,W,l1,l2,pole):
    d=W-S;D=d.length
    D=min(max(D,abs(l1-l2)+1e-4),l1+l2-1e-4);dn=d.normalized()
    a=(l1*l1-l2*l2+D*D)/(2*D);h=math.sqrt(max(l1*l1-a*a,0))
    pv=Vector(pole);pv=(pv-dn*pv.dot(dn)).normalized()
    return S+dn*a+pv*h

def pose_seated(A,P=None):
    """assis derrière un bureau, avant-bras vers l'avant, mains jointes au centre."""
    P=dict(dict(drop=0.43,back=0.04,wrist_x=0.040,wrist_y=-0.30,wrist_z=0.785,pole=(1.0,0.25,-1.0),dorsal_x=0.3,hand_dx=0.9,hand_dz=0.45,curl=0.30),**(P or {}))
    clear(A)
    pel=A.pose.bones['Bip01 Pelvis']
    translate(A,pel,Vector((0,P['back'],-P['drop'])))
    for s in 'LR':
        aim(A,f'Bip01 {s} Thigh',f'Bip01 {s} Calf',(0.03*(1 if s=='L' else -1),-1,-0.08))
        aim(A,f'Bip01 {s} Calf',f'Bip01 {s} Foot',(0,-0.08,-1))
        aim(A,f'Bip01 {s} Foot',f'Bip01 {s} Toe0',(0,-1,-0.1))
    for s,sg in (('L',1),('R',-1)):
        up=A.pose.bones[f'Bip01 {s} UpperArm'];fa=A.pose.bones[f'Bip01 {s} Forearm'];hd=A.pose.bones[f'Bip01 {s} Hand']
        sh=_head(A,up);l1=(_head(A,fa)-sh).length;l2=(_head(A,hd)-_head(A,fa)).length
        wr=Vector((sg*P['wrist_x'],P['wrist_y'],P['wrist_z']))
        pole=(sg*P['pole'][0],P['pole'][1],P['pole'][2])
        el=ik2(sh,wr,l1,l2,pole)
        aim(A,f'Bip01 {s} UpperArm',f'Bip01 {s} Forearm',el-sh)
        elb=_head(A,fa)
        aim(A,f'Bip01 {s} Forearm',f'Bip01 {s} Hand',wr-elb)
        axf=(wr-elb)
        roll_to(A,f'Bip01 {s} Forearm',axf,(sg,0,0),(sg*P['dorsal_x'],0,1))
        fd=(-sg*0.12,-1,-0.10)
        aim(A,f'Bip01 {s} Hand',f'Bip01 {s} Finger2',fd)
        roll_to(A,f'Bip01 {s} Hand',fd,(sg,0,0),(sg*P['hand_dx'],0,P['hand_dz']))
        dors=cur_vec(A,f'Bip01 {s} Hand',(sg,0,0))
        curl(A,s,-dors,P['curl'])
    bpy.context.view_layer.update()

def pose_repos(A,P=None):
    """repos debout : bras le long du corps, mains près des cuisses."""
    clear(A)
    for s,sg in (('L',1),('R',-1)):
        aim(A,f'Bip01 {s} UpperArm',f'Bip01 {s} Forearm',(sg*0.10,0.0,-1))
        aim(A,f'Bip01 {s} Forearm',f'Bip01 {s} Hand',(sg*0.05,-0.12,-1))
        aim(A,f'Bip01 {s} Hand',f'Bip01 {s} Finger2',(0,-0.05,-1))
    bpy.context.view_layer.update()

def bake(A,name):
    """enregistre la pose courante dans une action `name` (2 images identiques)"""
    act=bpy.data.actions.new(name);act.use_fake_user=True
    if A.animation_data is None: A.animation_data_create()
    A.animation_data.action=act
    for fr in (1,2):
        for pb in A.pose.bones:
            pb.rotation_mode='QUATERNION'
            pb.keyframe_insert('location',frame=fr);pb.keyframe_insert('rotation_quaternion',frame=fr)
    return act
