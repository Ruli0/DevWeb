# Dump complet des triangles UV par îlot (bpy) -> npz-like json : islands[i]={mat,tris:[[u,v]*3...],c:[x,y,z]}
import bpy,bmesh,sys,json
src,out=sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
ob=[o for o in bpy.data.objects if o.type=='MESH'][0];me=ob.data
bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table();uv=bm.loops.layers.uv.active
par=list(range(len(bm.faces)))
def f(a):
    while par[a]!=a: par[a]=par[par[a]];a=par[a]
    return a
vm={}
for fc in bm.faces:
    for l in fc.loops:
        k=(l.vert.index,round(l[uv].uv.x,4),round(l[uv].uv.y,4))
        if k in vm: par[f(fc.index)]=f(vm[k])
        else: vm[k]=fc.index
isl={}
for fc in bm.faces: isl.setdefault(f(fc.index),[]).append(fc.index)
res=[]
for k,fs in isl.items():
    polys=[[ [l[uv].uv.x,l[uv].uv.y,l.vert.co.x,l.vert.co.y,l.vert.co.z] for l in bm.faces[i].loops] for i in fs]
    co=[v.co for i in fs for v in bm.faces[i].verts]
    res.append(dict(mat=bm.faces[fs[0]].material_index,n=len(fs),polys=polys,p0=[min(c[i] for c in co) for i in range(3)],p1=[max(c[i] for c in co) for i in range(3)]))
res.sort(key=lambda r:(r['mat'],-r['n']))
json.dump(res,open(out,'w'))
