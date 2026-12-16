import json,sys,os,hashlib,collections,zipfile
root=sys.argv[1]
m=json.load(open(os.path.join(root,'manifest.json'),encoding='utf-8'))
print('keys',list(m.keys()))
for k in ['appName','version','appid','icon','quickjs','meta']:
    print(k,'=',json.dumps(m.get(k),ensure_ascii=False)[:600])
props=m.get('props',{})
print('props keys',list(props.keys()))
print('supportUnInstall',props.get('supportUnInstall'))
add=props.get('addDesktop',{})
print('addDesktop n=',len(add),'true=',sum(1 for v in add.values() if v is True), list(add)[:20])
print('Icons',json.dumps(props.get('Icons'),ensure_ascii=False)[:300])
for k,v in props.items():
    if k not in ('addDesktop','Icons'): print(' prop',k,json.dumps(v,ensure_ascii=False)[:400])
cert=m.get('cert')
print('cert type',type(cert),'n',len(cert))
ks=list(cert)[:5]; print('cert sample',[(k,cert[k]) for k in ks])
ext=collections.Counter(os.path.splitext(k)[1] or os.path.splitext(k)[0] for k in cert)
print('cert ext',dict(ext))
print('cert size sum',sum(v['size'] for v in cert.values()))
files=[]
for r,ds,fs in os.walk(root):
    for f in fs: files.append(os.path.relpath(os.path.join(r,f),root).replace(os.sep,'/'))
print('files',len(files))
rels=set(files); ck=set(cert)
print('in cert not disk',len(ck-rels),sorted(ck-rels)[:20])
print('disk not in cert',len(rels-ck),sorted(rels-ck)[:40])
bad=[]
for rel in sorted(ck&rels):
    p=os.path.join(root,rel.replace('/',os.sep)); dd=open(p,'rb').read(); v=cert[rel]
    if len(dd)!=v['size'] or hashlib.md5(dd).hexdigest()!=v['md5']: bad.append((rel,len(dd),v['size']))
print('mismatch',len(bad),bad[:10])
grp=collections.Counter()
for f in files:
    g = 'images' if f.startswith('images/') else 'assets' if f.startswith('assets/') else 'libs' if f.startswith('libs/') else 'services' if f.startswith('services/') else 'root'
    grp[g]+=1
print('groups',dict(grp))
for g in ['images','assets','libs','services']:
    gg=[f for f in files if f.startswith(g+'/')]
    print(g,len(gg),sum(os.path.getsize(os.path.join(root,f)) for f in gg))
js=[f for f in files if f.endswith('.js.bin')]
print('js.bin',len(js),sum(os.path.getsize(os.path.join(root,f)) for f in js))
print('js top',sum(1 for f in js if '/' not in f),'js services',sum(1 for f in js if '/' in f))
print('png',len([f for f in files if f.endswith('.png')]))