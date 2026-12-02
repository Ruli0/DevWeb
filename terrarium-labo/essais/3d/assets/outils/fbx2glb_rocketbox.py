import bpy,sys,os
from PIL import Image
src,tdir,pre,out=sys.argv[-4:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
print('OBJ',[(o.name,o.type,len(o.data.vertices) if o.type=='MESH' else 0, len(o.data.shape_keys.key_blocks) if o.type=='MESH' and o.data.shape_keys else 0) for o in bpy.data.objects])
print('MAT',[(m.name) for m in bpy.data.materials])
def jpg(n,fmt='JPEG'):
    p=f'/tmp/w/tex_{pre}_{n}.jpg'
    if not os.path.exists(p):
        im=Image.open(f'{tdir}/{pre}_{n}.tga').convert('RGB'); im.save(p,quality=88)
    return bpy.data.images.load(p)
for m in bpy.data.materials:
    part='head' if 'head' in m.name else 'opacity' if 'opacity' in m.name else 'body'
    m.use_nodes=True; nt=m.node_tree
    for n in list(nt.nodes):
        if n.type!='OUTPUT_MATERIAL': nt.nodes.remove(n)
    outn=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]
    bsdf=nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(bsdf.outputs[0],outn.inputs[0])
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=jpg(part+'_color'); nt.links.new(t.outputs[0],bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value=0.6
    if part=='opacity':
        # opacity atlas: use colour map alpha? use its own colour with clip
        m.blend_method='CLIP' if hasattr(m,'blend_method') else None
    else:
        nim=jpg(part+'_normal'); nim.colorspace_settings.name='Non-Color'
        nt2=nt.nodes.new('ShaderNodeTexImage'); nt2.image=nim
        nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nt2.outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],bsdf.inputs['Normal'])
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_image_format='JPEG',export_jpeg_quality=85,export_morph=True,export_animations=False,export_yup=True)
