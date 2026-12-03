import re,os,urllib.request,sys
B='https://raw.githubusercontent.com/OpenTalker/SadTalker/main/'
seen=set();q=['inference.py','src/config/auido2exp.yaml','src/config/auido2pose.yaml','src/config/facerender.yaml','src/config/facerender_still.yaml','src/config/similarity_Lm3D_all.mat','src/utils/safetensor_helper.py']
def get(p):
    try: return urllib.request.urlopen(B+p,timeout=30).read()
    except Exception as e: return None
while q:
    p=q.pop()
    if p in seen: continue
    seen.add(p)
    d=get(p)
    if d is None: print('MISS',p); continue
    os.makedirs(os.path.dirname(p) or '.',exist_ok=True); open(p,'wb').write(d)
    if p.endswith('.py'):
        s=d.decode('utf8','ignore'); base=os.path.dirname(p)
        for m in re.finditer(r'^\s*from\s+([\w\.]+)\s+import\s+(.+)$',s,re.M):
            mod,names=m.groups()
            if mod.startswith('.'):
                lead=len(mod)-len(mod.lstrip('.')); b=base
                for _ in range(lead-1): b=os.path.dirname(b)
                parts=[b]+[x for x in mod.lstrip('.').split('.') if x]
                mp='/'.join(x for x in parts if x)
            elif mod.startswith('src'): mp=mod.replace('.','/')
            else: continue
            q.append(mp+'.py'); q.append(mp+'/__init__.py')
            for n in re.findall(r'\w+',names.split('#')[0]): q.append(mp+'/'+n+'.py')
        for m in re.finditer(r'^\s*import\s+(src[\w\.]*)',s,re.M): q.append(m.group(1).replace('.','/')+'.py')
print(len(seen))
