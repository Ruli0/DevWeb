# Analyse : liste les îlots UV du maillage Rocketbox (bpy). usage: python islands.py src.fbx out.json
import bpy,bmesh,sys,json
src,out=sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
ob=[o for o in bpy.data.objects if o.type=='MESH'][0]
me=ob.data
print('mats',[(i,m.name) for i,m in enumerate(me.materials)])
bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
uv=bm.loops.layers.uv.active
# union-find on faces via shared UV coords
par=list(range(len(bm.faces)))
def f(a):
    while par[a]!=a: par[a]=par[par[a]];a=par[a]
    return a
vmap={}
for fc in bm.faces:
    for l in fc.loops:
        key=(l.vert.index,round(l[uv].uv.x,4),round(l[uv].uv.y,4))
        if key in vmap: par[f(fc.index)]=f(vmap[key])
        else: vmap[key]=fc.index
isl={}
for fc in bm.faces: isl.setdefault(f(fc.index),[]).append(fc.index)
res=[]
for k,fs in isl.items():
    us=[l[uv].uv for i in fs for l in bm.faces[i].loops]
    co=[v.co for i in fs for v in bm.faces[i].verts]
    res.append(dict(n=len(fs),mat=bm.faces[fs[0]].material_index,uv=[min(u.x for u in us),min(u.y for u in us),max(u.x for u in us),max(u.y for u in us)],
      p0=[min(c[i] for c in co) for i in range(3)],p1=[max(c[i] for c in co) for i in range(3)]))
res.sort(key=lambda r:-r['n'])
json.dump(res,open(out,'w'))
for r in res[:40]: print(r['n'],r['mat'],[round(x,2) for x in r['uv']],[round(x,2) for x in r['p0']],[round(x,2) for x in r['p1']])
