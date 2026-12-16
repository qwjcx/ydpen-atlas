#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""02_atoms.py <x_dir> <out_json> — QuickJS atom 表解析（version/count/atoms），同 L5-24 口径。"""
import sys, os, json
def leb(d,i):
    v=0; sh=0
    while True:
        b=d[i]; i+=1; v |= (b & 0x7f) << sh
        if not (b & 0x80): break
        sh += 7
        if sh > 35: raise ValueError('leb too long')
    return v,i
def parse_atoms(path):
    d=open(path,'rb').read(); i=0
    ver,i = leb(d,i); cnt,i = leb(d,i); atoms=[]
    for k in range(cnt):
        h,i = leb(d,i); ln = h >> 1; wide = h & 1
        if wide: s = d[i:i+2*ln].decode('utf-16le','replace'); i += 2*ln
        else: s = d[i:i+ln].decode('utf-8','replace'); i += ln
        atoms.append(('W' if wide else 'A', s))
    return ver, cnt, atoms, i, len(d)
root, outp = sys.argv[1], sys.argv[2]
res={}; fails=[]
for dp,dn,fn in os.walk(root):
    for f in sorted(fn):
        if not f.endswith('.js.bin'): continue
        p=os.path.join(dp,f); rel=os.path.relpath(p,root).replace(os.sep,'/')
        try:
            ver,cnt,atoms,pos,size = parse_atoms(p)
        except Exception as e:
            fails.append((rel,str(e))); continue
        wide=[s for k,s in atoms if k=='W']
        res[rel]={'version':ver,'atom_count':cnt,'atoms':[s for k,s in atoms],'wide':wide,'table_end':pos,'file_size':size}
json.dump(res, open(outp,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('files', len(res), 'fails', fails)
print('total atoms', sum(v['atom_count'] for v in res.values()), 'wide', sum(len(v['wide']) for v in res.values()))
for k in sorted(res): print('%-58s ver=%d atoms=%5d wide=%3d end=%6d size=%7d' % (k,res[k]['version'],res[k]['atom_count'],len(res[k]['wide']),res[k]['table_end'],res[k]['file_size']))
