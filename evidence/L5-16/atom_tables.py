#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""atom_tables.py - L5-16: QuickJS bytecode atom table dump for all *.js.bin. Use: python atom_tables.py <extracted_amr_dir> <out.json>"""
import sys,os,json
def leb(d,i):
    v=0; sh=0
    while True:
        b=d[i]; i+=1
        v |= (b & 0x7f) << sh
        if not (b & 0x80): break
        sh += 7
        if sh > 35: raise ValueError('leb too long')
    return v, i
def parse_atoms(path):
    d=open(path,'rb').read()
    i=0
    ver,i = leb(d,i)
    cnt,i = leb(d,i)
    atoms=[]
    for k in range(cnt):
        h,i = leb(d,i)
        ln = h >> 1; wide = h & 1
        if wide:
            s = d[i:i+2*ln].decode('utf-16le','replace'); i += 2*ln
        else:
            s = d[i:i+ln].decode('utf-8','replace'); i += ln
        atoms.append(('W' if wide else 'A', s))
    return ver, cnt, atoms, i, len(d)
root=sys.argv[1]; out=sys.argv[2]
res={}; fails=[]
files=[]
for r,ds,fs in os.walk(root):
    for f in fs:
        if f.endswith('.js.bin'): files.append(os.path.relpath(os.path.join(r,f),root).replace(os.sep,'/'))
for rel in sorted(files):
    p=os.path.join(root,rel.replace('/',os.sep))
    try:
        ver,cnt,atoms,pos,size = parse_atoms(p)
    except Exception as e:
        fails.append((rel,str(e))); continue
    res[rel]={'version':ver,'atom_count':cnt,'atoms':[s for k,s in atoms],'kinds':''.join(k for k,s in atoms),'wide':[s for k,s in atoms if k=='W'],'table_end':pos,'file_size':size}
print('parsed',len(res),'fails',fails)
print('total atoms',sum(v['atom_count'] for v in res.values()),'wide',sum(len(v['wide']) for v in res.values()))
for rel in sorted(res): print('%-46s v%d atoms=%-5d wide=%-3d end=%-5d size=%d' % (rel,res[rel]['version'],res[rel]['atom_count'],len(res[rel]['wide']),res[rel]['table_end'],res[rel]['file_size']))
json.dump(res, open(out,'w',encoding='utf-8'), ensure_ascii=False, indent=1)