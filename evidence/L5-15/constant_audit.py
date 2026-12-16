#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""constant_audit.py - extract the Constant module appid->name table and falcon atoms.
Usage: python3 constant_audit.py <atom_tables.json> <constant_audit.json>"""
import sys, json, re
a = json.load(open(sys.argv[1], encoding='utf-8'))
const = a['Constant-2a9809ba.js.bin']['atoms']
pairs = []; i = 0
while i < len(const):
    if re.fullmatch(r'\d{16}', const[i]):
        nxt = const[i+1] if i+1 < len(const) else ''
        pairs.append(dict(idx=len(pairs), appid=const[i], name=nxt))
        i += 2
    else:
        i += 1
falcon = {}
for k, v in a.items():
    f = sorted(set(x for x in v['atoms'] if x.startswith('falcon://')))
    if f: falcon[k[:-7]] = f
appid_modules = {}
for k, v in a.items():
    ids = sorted(set(x for x in v['atoms'] if re.fullmatch(r'\d{16}', x) and k != 'Constant-2a9809ba.js.bin'))
    if ids: appid_modules[k[:-7]] = ids
own = next((p for p in pairs if p['appid'] == '8001679380845889'), None)
out = dict(constant_appid_count=len(pairs), pairs=pairs, own_appid=own,
           falcon_by_module=falcon, appid_atoms_by_module=appid_modules)
json.dump(out, open(sys.argv[2],'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('constant appids', len(pairs), 'own', own, 'falcon modules', len(falcon), 'appid modules', len(appid_modules))
