#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""app_audit.py - L5-16 (8001684209830578, amr zip members + manifest + cert reconciliation). Use: python app_audit.py <extracted_amr_dir>"""
import json,sys,os,hashlib,collections
root=sys.argv[1]
m=json.load(open(os.path.join(root,'manifest.json'),encoding='utf-8'))
print('keys',list(m.keys()))
for k in ['appName','version','appid','icon','quickjs','meta']:
    print(k,'=',json.dumps(m.get(k),ensure_ascii=False)[:400])
props=m.get('props',{})
print('props keys',list(props.keys()))
print('supportUnInstall',props.get('supportUnInstall'))
print('addDesktop',json.dumps(props.get('addDesktop'),ensure_ascii=False))
print('other props',{k:v for k,v in props.items() if k not in ('addDesktop',)})
cert=m.get('cert')
print('cert n',len(cert))
ext=collections.Counter(os.path.splitext(k)[1] for k in cert)
print('cert ext',dict(ext))
print('cert size sum',sum(v['size'] for v in cert.values()))
files=[]
for r,ds,fs in os.walk(root):
    for f in fs: files.append(os.path.relpath(os.path.join(r,f),root).replace(os.sep,'/'))
files.sort()
print('files',len(files))
rels=set(files); ck=set(cert)
print('in cert not disk',len(ck-rels),sorted(ck-rels)[:10])
print('disk not in cert',len(rels-ck),sorted(rels-ck))
bad=[]
for rel in sorted(ck&rels):
    dd=open(os.path.join(root,rel.replace('/',os.sep)),'rb').read(); v=cert[rel]
    if len(dd)!=v['size'] or hashlib.md5(dd).hexdigest()!=v['md5']: bad.append((rel,len(dd),v['size']))
print('cert mismatch',len(bad),bad[:10])
grp=collections.Counter()
gsz=collections.Counter()
for f in files:
    g='images' if f.startswith('images/') else 'libs' if f.startswith('libs/') else 'services' if f.startswith('services/') else ('root' if '/' not in f else f.split('/')[0])
    grp[g]+=1; gsz[g]+=os.path.getsize(os.path.join(root,f))
print('groups',dict(grp))
print('group bytes',dict(gsz))
js=[f for f in files if f.endswith('.js.bin')]
print('js.bin',len(js),sum(os.path.getsize(os.path.join(root,f)) for f in js))
print('js root',sum(1 for f in js if '/' not in f),'js sub',sorted(f for f in js if '/' in f))
for f in js: print('  jsbin %-46s %7d md5=%s' % (f, os.path.getsize(os.path.join(root,f)), hashlib.md5(open(os.path.join(root,f),'rb').read()).hexdigest()))
png=[f for f in files if f.endswith('.png')]; gif=[f for f in files if f.endswith('.gif')]
print('png',len(png),sum(os.path.getsize(os.path.join(root,f)) for f in png))
print('gif',len(gif),sum(os.path.getsize(os.path.join(root,f)) for f in gif))
so=[f for f in files if f.endswith('.so')]
for f in so: print('  so',f,os.path.getsize(os.path.join(root,f)),'md5',hashlib.md5(open(os.path.join(root,f),'rb').read()).hexdigest())
print('all files (md5 size rel):')
for f in files:
    d=open(os.path.join(root,f),'rb').read()
    print('  %s  %9d  %s' % (hashlib.md5(d).hexdigest(), len(d), f))