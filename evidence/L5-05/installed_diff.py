#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-05 installed_diff.py - 预设 .amr 2.8.10 与笔上已安装 2.23.1 的 app.js.bin / manifest 对照。
用法: installed_diff.py <preset_app.js.bin> <installed_app.js.bin> <preset_manifest.json> <installed_manifest.json> <out.json>"""
import sys, json, re

def leb(d, i):
    v = 0; sh = 0
    while True:
        b = d[i]; i += 1; v |= (b & 0x7f) << sh
        if not (b & 0x80): break
        sh += 7
    return v, i

def atoms(p):
    d = open(p, 'rb').read(); i = 0
    ver, i = leb(d, i); cnt, i = leb(d, i); out = []
    for _ in range(cnt):
        h, i = leb(d, i); ln = h >> 1; wide = h & 1
        if wide: s = d[i:i+2*ln].decode('utf-16le', 'replace'); i += 2*ln
        else: s = d[i:i+ln].decode('utf-8', 'replace'); i += ln
        out.append(s)
    return out

a = atoms(sys.argv[1]); b = atoms(sys.argv[2])
ma = json.load(open(sys.argv[3], encoding='utf-8')); mb = json.load(open(sys.argv[4], encoding='utf-8'))
def pages(arr):
    i = arr.index('pages')
    res = []
    for x in arr[i+1:i+30]:
        res.append(x)
        if x == 'pages' and len(res) > 2: break
    return res
r = {'preset': {'version': ma['version'], 'atoms': len(a), 'cert_entries': len(ma.get('cert', {})), 'manifest_keys': list(ma.keys())},
     'installed': {'version': mb['version'], 'atoms': len(b), 'cert_entries': len(mb.get('cert', {})), 'manifest_keys': list(mb.keys())},
     'atoms_only_installed': [x for x in b if x not in set(a)],
     'atoms_only_preset': [x for x in a if x not in set(b)],
     'pages_preset_candidates': pages(a), 'pages_installed_candidates': pages(b)}
json.dump(r, open(sys.argv[5], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(r, ensure_ascii=False, indent=1))