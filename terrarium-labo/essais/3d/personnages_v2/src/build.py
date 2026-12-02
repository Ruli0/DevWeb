"""bpy : FBX Rocketbox + textures repeintes -> GLB personnage (matériaux PBR, yeux brillants, cheveux alpha, montre, lunettes, poses).
usage : python build.py <perso> <out.glb>   (textures dans /tmp/w2/pers/<perso>/, FBX dans /tmp/w/rb2/bm0N.fbx)"""
import bpy,bmesh,sys,os,json,math
from mathutils import Vector,Matrix,Euler
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import pose
name,out=sys.argv[-2:]
RB=os.environ.get('RB_DIR','/tmp/w/rb2');TEX=os.environ.get('PERS_TEX','/tmp/w2/pers')+'/'+name
CFG=dict(michael=dict(n=1,geo=dict(tie_k=1.25),dial='silver',glasses=False,pocket=(0.90,0.90,0.92,0.9)),onyx=dict(n=5,geo=dict(tie_k=1.6),dial='black',glasses=False,pocket=(0.05,0.008,0.02,0.45)),lewis=dict(n=3,geo=dict(tie_k=1.3),dial='silver',glasses=True,pocket=(0.80,0.84,0.92,0.8)))[name]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=f'{RB}/bm0{CFG["n"]}.fbx')
A=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
M=[o for o in bpy.data.objects if o.type=='MESH'][0]
M.name=name.capitalize()+'_Corps';M.data.name=M.name
me=M.data

# ---------- îlots yeux -> matériau 'eye' (4e emplacement)
bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table();uv=bm.loops.layers.uv.active
par=list(range(len(bm.faces)))
def fd(a):
    while par[a]!=a: par[a]=par[par[a]];a=par[a]
    return a
vm={}
for fc in bm.faces:
    for l in fc.loops:
        k=(l.vert.index,round(l[uv].uv.x,4),round(l[uv].uv.y,4))
        if k in vm: par[fd(fc.index)]=fd(vm[k])
        else: vm[k]=fc.index
isl={}
for fc in bm.faces: isl.setdefault(fd(fc.index),[]).append(fc.index)
eye_faces=[]
for k,fs in isl.items():
    f0=bm.faces[fs[0]]
    if f0.material_index!=1: continue
    zs=[v.co.z for i in fs for v in bm.faces[i].verts];xs=[abs(v.co.x) for i in fs for v in bm.faces[i].verts]
    if 120<=len(fs)<=130 and 164<min(zs) and max(zs)<172 and 1<min(xs) and max(xs)<6: eye_faces+=fs
print('eye faces',len(eye_faces))
for i in eye_faces: bm.faces[i].material_index=3
bm.to_mesh(me);bm.free()

# ---------- matériaux
def tex(path,nonc=False):
    im=bpy.data.images.load(path);
    if nonc: im.colorspace_settings.name='Non-Color'
    return im
def mkmat(nm,color=None,orm=None,normal=None,alpha=False,rough=None,metal=None,base=None,coat=0.0):
    m=bpy.data.materials.new(nm);m.use_nodes=True;nt=m.node_tree
    for n in list(nt.nodes):
        if n.type!='OUTPUT_MATERIAL': nt.nodes.remove(n)
    out_=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]
    b=nt.nodes.new('ShaderNodeBsdfPrincipled');nt.links.new(b.outputs[0],out_.inputs[0])
    if color:
        t=nt.nodes.new('ShaderNodeTexImage');t.image=tex(color);nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
        if alpha: nt.links.new(t.outputs['Alpha'],b.inputs['Alpha'])
    if base: b.inputs['Base Color'].default_value=base
    if orm:
        t=nt.nodes.new('ShaderNodeTexImage');t.image=tex(orm,True)
        s=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(t.outputs['Color'],s.inputs['Color'])
        nt.links.new(s.outputs['Green'],b.inputs['Roughness']);nt.links.new(s.outputs['Blue'],b.inputs['Metallic'])
    if rough is not None: b.inputs['Roughness'].default_value=rough
    if metal is not None: b.inputs['Metallic'].default_value=metal
    if normal:
        t=nt.nodes.new('ShaderNodeTexImage');t.image=tex(normal,True)
        nm_=nt.nodes.new('ShaderNodeNormalMap');nm_.inputs['Strength'].default_value=1.0
        nt.links.new(t.outputs['Color'],nm_.inputs['Color']);nt.links.new(nm_.outputs[0],b.inputs['Normal'])
    if coat: b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=0.03
    return m
mb=mkmat('body',color=f'{TEX}/body_color.jpg',orm=f'{TEX}/body_orm.jpg',normal=f'{TEX}/body_normal.jpg')
mh=mkmat('head',color=f'{TEX}/head_color.jpg',orm=f'{TEX}/head_orm.jpg',normal=f'{TEX}/head_normal.jpg')
mo=mkmat('hair_cards',color=f'{TEX}/hair_cards.png',alpha=True,rough=0.55)
mye=mkmat('eye',color=f'{TEX}/head_color.jpg',rough=0.06,coat=1.0)
_idx=[p.material_index for p in me.polygons]
me.materials.clear()
me.materials.append(mb);me.materials.append(mh)
me.materials.append(mo if mo else mkmat('hair_cards_empty',rough=0.6))
me.materials.append(mye)
for p,i in zip(me.polygons,_idx): p.material_index=i

import geo,hair
import textures as _tx
def _tie_mask(cl='tie'):
    from mathutils import kdtree
    d=[x for x in json.load(open(f'{HERE}/islands/d{CFG["n"]}.json')) if x['mat']==0]
    kd=kdtree.KDTree(len(me.vertices))
    for v in me.vertices: kd.insert(v.co,v.index)
    kd.balance();m=np.zeros(len(me.vertices))
    for k in _tx.CHARS[name]['cls'][cl]:
        for poly in d[k]['polys']:
            for u,vv,x,y,z in poly:
                for co,i,dist in kd.find_range((x,y,z),0.05): m[i]=1
    return m
import numpy as np
GEO=geo.apply(A,M,dict(CFG.get('geo',{}),tie_mask=_tie_mask(),shirt_mask=_tie_mask('shirt'),**(json.loads(os.environ['GEO_JSON']) if os.environ.get('GEO_JSON') else {})))

hair.build_hair(M,hair.STYLES[name])

# ---------- accessoires skinnés (rest pose monde)
def rest_head(b): return A.matrix_world@A.data.bones[b].head_local
def skin_to(ob,bone):
    vg=ob.vertex_groups.new(name=bone);vg.add([v.index for v in ob.data.vertices],1.0,'REPLACE')
    md=ob.modifiers.new('Armature','ARMATURE');md.object=A
    ob.parent=A;ob.matrix_parent_inverse=A.matrix_world.inverted()
def add_mesh(nm,verts,faces,mat,bone,uvs=None):
    me_=bpy.data.meshes.new(nm);me_.from_pydata(verts,[],faces);me_.update()
    for p in me_.polygons: p.use_smooth=True
    ob=bpy.data.objects.new(nm,me_);bpy.context.collection.objects.link(ob)
    me_.materials.append(mat)
    if uvs:
        uvl=me_.uv_layers.new(name='UVMap')
        for loop in me_.loops: uvl.data[loop.index].uv=uvs[loop.vertex_index]
    skin_to(ob,bone);return ob
def tube(c,ax,r,h,seg=32,r2=None):
    """cylindre (axe ax) : renvoie verts,faces"""
    ax=Vector(ax).normalized();u=ax.orthogonal().normalized();v=ax.cross(u)
    vs=[];fs=[]
    for k in (-0.5,0.5):
        for i in range(seg):
            a=2*math.pi*i/seg;rr=r if r2 is None else (r if k<0 else r2)
            vs.append(Vector(c)+ax*h*k+(u*math.cos(a)+v*math.sin(a))*rr)
    for i in range(seg):
        j=(i+1)%seg;fs.append([i,j,seg+j,seg+i])
    vs.append(Vector(c)-ax*h*0.5);vs.append(Vector(c)+ax*h*0.5)
    for i in range(seg):
        j=(i+1)%seg;fs.append([2*seg,j,i]);fs.append([2*seg+1,seg+i,seg+j])
    return vs,fs
def torus(c,ax,R,r,segR=40,segr=8,sa=1.0):
    ax=Vector(ax).normalized();u=ax.orthogonal().normalized();v=ax.cross(u)
    vs=[];fs=[]
    for i in range(segR):
        a=2*math.pi*i/segR;d=u*math.cos(a)+v*math.sin(a)
        for j in range(segr):
            b=2*math.pi*j/segr
            vs.append(Vector(c)+d*(R+r*math.cos(b))+ax*r*sa*math.sin(b))
    for i in range(segR):
        for j in range(segr):
            i2=(i+1)%segR;j2=(j+1)%segr
            fs.append([i*segr+j,i2*segr+j,i2*segr+j2,i*segr+j2])
    return vs,fs

# montre au poignet gauche (os Forearm)
fh=rest_head('Bip01 L Forearm');hh=rest_head('Bip01 L Hand')
axis=(hh-fh).normalized()
wc=hh-axis*0.028          # 5,5 cm avant l'articulation du poignet
dors=Vector((1,0,0))       # dos de la main = vers l'extérieur en pose de repos
dors=(dors-axis*dors.dot(axis)).normalized()
steel=mkmat('watch_steel',base=(0.78,0.79,0.82,1),rough=0.22,metal=1.0)
if CFG['dial']=='silver': dial_col=(0.93,0.94,0.95)
else: dial_col=(0.05,0.05,0.06)
from PIL import Image,ImageDraw
im=Image.new('RGB',(256,256),tuple(int(c*255) for c in dial_col));d=ImageDraw.Draw(im)
fg=(30,30,34) if CFG['dial']=='silver' else (200,200,205)
for k in range(12):
    a=k*math.pi/6;d.line([(128+math.sin(a)*100,128-math.cos(a)*100),(128+math.sin(a)*118,128-math.cos(a)*118)],fill=fg,width=6 if k%3==0 else 3)
d.line([(128,128),(128+50,128-60)],fill=fg,width=8);d.line([(128,128),(128-20,128-92)],fill=fg,width=5);d.line([(128,128),(128-60,128+30)],fill=(180,40,40),width=2)
dp=os.path.join(TEX,'dial.png');im.save(dp)
dialm=mkmat('watch_dial',color=dp,rough=0.25,metal=0.0)
band_r=0.0335
vs,fs=torus(wc,axis,band_r,0.0035,segR=48,segr=6)   # fin anneau acier (bracelet)
# bracelet plus large : empile 5 anneaux
allv,allf=torus(wc,axis,band_r,0.0028,48,8,sa=4.0)
add_mesh('Montre_bracelet',allv,allf,steel,'Bip01 L Forearm')
cv,cf=tube(wc+dors*(band_r+0.0025),dors,0.019,0.0085,36)
add_mesh('Montre_boitier',cv,cf,steel,'Bip01 L Forearm')
# cadran : disque légèrement au-dessus
cu=axis;cvv=dors.cross(axis).normalized()
dv=[];df=[];duv=[];n=36
cen=wc+dors*(band_r+0.0070)
dv.append(cen);duv.append((0.5,0.5))
for i in range(n):
    a=2*math.pi*i/n;p=cen+(cu*math.cos(a)+cvv*math.sin(a))*0.0165;dv.append(p);duv.append((0.5+0.5*math.cos(a),0.5+0.5*math.sin(a)))
for i in range(n): df.append([0,1+i,1+(i+1)%n])
add_mesh('Montre_cadran',dv,df,dialm,'Bip01 L Forearm',duv)

# pochette (pochette de costume, poitrine gauche = +X)
pk=CFG['pocket'];pm=mkmat('pochette',base=(pk[0],pk[1],pk[2],1),rough=pk[3])
prof=[(-0.036,0),(-0.036,0.010),(-0.026,0.031),(-0.013,0.017),(0.0,0.034),(0.013,0.017),(0.026,0.031),(0.036,0.010),(0.036,0)]
pv=[];pf=[];t_=0.010
for k,(x,z) in enumerate(prof): pv.append(Vector((x,-t_/2,z)))
for k,(x,z) in enumerate(prof): pv.append(Vector((x,t_/2,z)))
n_=len(prof);pf.append(list(range(n_)));pf.append(list(range(2*n_-1,n_-1,-1)))
for k in range(n_): pf.append([k,(k+1)%n_,n_+(k+1)%n_,n_+k])
R=Matrix.Rotation(-0.16,3,'Y')
pc=Vector((0.098,-0.150,1.345))
pv=[pc+R@v for v in pv]
add_mesh('Pochette',pv,pf,pm,'Bip01 Spine2')

# lunettes fines (Lewis)
if CFG['glasses']:
    hb=rest_head('Bip01 Head')
    metal=mkmat('lunettes_metal',base=(0.62,0.64,0.68,1),rough=0.18,metal=1.0)
    glass=mkmat('lunettes_verre',base=(0.85,0.92,1.0,1),rough=0.02,metal=0.0)
    glass.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=0.10
    glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=0.0
    ey=-0.1285;ez=1.683   # plan des verres (m), au niveau des yeux
    pieces_v=[];pieces_f=[]
    def addp(v_,f_):
        global pieces_v,pieces_f
        pieces_f+= [[i+len(pieces_v) for i in f] for f in f_];pieces_v+=v_
    gv=[];gf=[]
    for sx in (1,-1):
        cx=sx*0.0325
        # monture rectangulaire arrondie ~ tore aplati
        v_,f_=torus(Vector((cx,ey,ez)),(0,1,0),0.0235,0.0009,40,6)
        def sq(p,cx=cx):
            dx=p.x-cx;dz=p.z-ez;r=math.hypot(dx,dz)+1e-9;a=math.atan2(dz,dx)
            k=1/((abs(math.cos(a))**4+abs(math.sin(a))**4)**0.25)   # superellipse (coins arrondis)
            return Vector((cx+dx*(1.0+(k-1)*0.85)*1.08,p.y,ez+dz*(1.0+(k-1)*0.85)*0.80))
        v_=[sq(p) for p in v_];addp(v_,f_)
        # verre
        cv_=[Vector((cx,ey+0.0003,ez))];cf_=[]
        for i in range(40):
            a=2*math.pi*i/40;c_=math.cos(a);s_=math.sin(a);k_=1/((abs(c_)**4+abs(s_)**4)**0.25);cv_.append(Vector((cx+0.0235*(1+(k_-1)*0.85)*1.08*c_,ey+0.0003,ez+0.0235*(1+(k_-1)*0.85)*0.80*s_)))
        for i in range(40): cf_.append([0,1+i,1+(i+1)%40]);cf_.append([0,1+(i+1)%40,1+i])
        gv+=[p for p in cv_];gf+=cf_
        # branche vers l'oreille
        a0=Vector((sx*(0.0325+0.0235*1.05),ey,ez+0.004));a1=Vector((sx*0.0735,ey+0.045,ez+0.004));a2=Vector((sx*0.0765,ey+0.11,ez-0.006))
        for p,q in ((a0,a1),(a1,a2)):
            ax_=(q-p);v_,f_=tube((p+q)/2,ax_,0.0010,ax_.length,8);addp(v_,f_)
    # pont
    p=Vector((-0.0325+0.0235*1.05,ey,ez+0.004));q=Vector((0.0325-0.0235*1.05,ey,ez+0.004));ax_=q-p
    v_,f_=tube((p+q)/2,ax_,0.0009,ax_.length,8);addp(v_,f_)
    add_mesh('Lunettes_monture',pieces_v,pieces_f,metal,'Bip01 Head')
    add_mesh('Lunettes_verres',gv,gf,glass,'Bip01 Head')

# ---------- poses
bpy.context.view_layer.objects.active=A;bpy.ops.object.mode_set(mode='POSE')
for pb in A.pose.bones: pb.rotation_mode='QUATERNION'
P=json.load(open(os.environ['POSE_JSON'])) if os.environ.get('POSE_JSON') else {}
pose.pose_seated(A,P.get('seated'));pose.bake(A,'Assis')
A.animation_data.action=None
pose.pose_repos(A,P.get('repos'));pose.bake(A,'Repos')
A.animation_data.action=None
pose.clear(A)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_image_format='AUTO',export_jpeg_quality=90,export_morph=True,export_morph_normal=False,
  export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_optimize_animation_size=False,export_yup=True,export_apply=False)
print('OK',out)
