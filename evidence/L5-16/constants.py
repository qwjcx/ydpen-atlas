#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""constants.py - L5-16: extract (appid, name) pairs from Constant-*.js.bin atoms. Use: python constants.py <atom_tables.json> <out.json>"""
import json,sys,re
a=json.load(open(sys.argv[1],encoding='utf-8'))
mod=[k for k in a if k.startswith('Constant-')][0]
at=a[mod]['atoms']
pairs=[]; i=0
while i < len(at)-1:
    if re.fullmatch(r'\d{16}', at[i]):
        pairs.append((at[i], at[i+1])); i+=2
    else: i+=1
ids=[p[0] for p in pairs]; names=[p[1] for p in pairs]
print('constant module',mod,'atoms',len(at))
print('pairs',len(pairs),'distinct_appid',len(set(ids)),'distinct_name',len(set(names)))
print('first_match_index', at.index(pairs[0][0]) if pairs else None)
for i,(k,v) in enumerate(pairs): print('%3d %s %s' % (i,k,v))
selfp=[p for p in pairs if p[0]=='8001684209830578']
print('self:',selfp)
out={'module':mod,'pair_count':len(pairs),'pairs':[{'appid':k,'name':v} for k,v in pairs]}
json.dump(out,open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False,indent=1)