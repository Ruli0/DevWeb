"""Post-traitement du GLB : alpha des cheveux (MASK), doubleSided, licence dans asset.extras. usage: glb_patch.py in.glb out.glb perso"""
import json,struct,sys
src,dst,perso=sys.argv[1:4]
b=open(src,'rb').read()
jl=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+jl]);rest=b[20+jl:]
for m in j['materials']:
    n=m['name']
    m['doubleSided']=n in('hair_cards','lunettes_verre')
    if n=='hair_cards': m['alphaMode']='MASK';m['alphaCutoff']=0.38
    if n=='lunettes_verre': m['alphaMode']='BLEND'
    if n in('body','head','eye','watch_steel','watch_dial','lunettes_metal') : m.pop('alphaMode',None)
j['asset']['copyright']='Base: Microsoft Rocketbox Business_Male avatars (MIT License, (c) Microsoft Corporation; Gonzalez-Franco et al. 2020). Textures repeintes, accessoires et poses: terrarium-labo.'
j['asset'].setdefault('extras',{})['personnage']=perso
js=json.dumps(j,separators=(',',':')).encode()
js+=b' '*((4-len(js)%4)%4)
out=b'glTF'+struct.pack('<II',2,12+8+len(js)+len(rest))+struct.pack('<I',len(js))+b'JSON'+js+rest
open(dst,'wb').write(out)
