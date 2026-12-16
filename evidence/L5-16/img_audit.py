#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""img_audit.py - L5-16: image file vs JS-reference reconciliation. Use: python img_audit.py <extracted_amr_dir> <atom_tables.json> <out.json>"""
import json,sys,os,re
root=sys.argv[1]; atoms=json.load(open(sys.argv[2],encoding='utf-8'))
files=[]
for r,ds,fs in os.walk(os.path.join(root,'images')):
    for f in fs: files.append('images/'+f)
files.sort()
refs={}
for mod,v in atoms.items():
    for a in v['atoms']:
        for m in re.finditer(r'images/[0-9a-f]{32}\.(png|gif)', a):
            refs.setdefault(m.group(0),set()).add(mod)
unref=[f for f in files if f not in refs]
missing=[r for r in refs if r not in files]
print('image files',len(files),'png',sum(1 for f in files if f.endswith('.png')),'gif',sum(1 for f in files if f.endswith('.gif')))
print('referenced',len(refs),'unreferenced',len(unref),'refs_missing_on_disk',len(missing))
print('unreferenced:',unref)
print('missing:',missing)
by=collections.Counter() if False else {}
for r,mods in refs.items():
    for m in mods: by[m]=by.get(m,0)+1
for m in sorted(by,key=lambda x:-by[x]): print('  %-46s refs=%d' % (m,by[m]))
out={'files':files,'referenced':{k:sorted(v) for k,v in refs.items()},'unreferenced':unref,'missing':missing,'by_module':by}
json.dump(out,open(sys.argv[3],'w',encoding='utf-8'),ensure_ascii=False,indent=1)