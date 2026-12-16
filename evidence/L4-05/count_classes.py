#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Count defined .dynsym symbols per falcon class using the same itanium_comps rule as evidence/L3-01/analyze_libfalcon.py."""
import json, sys, collections
def itanium_comps(name):
    if not name.startswith('_Z'): return None
    s = name[2:]
    if not s.startswith('N'): return []
    s = s[1:]
    while s and s[0] in 'KVrRO': s = s[1:]
    comps = []
    while s and s[0] != 'E':
        if s[0].isdigit():
            j = 0
            while j < len(s) and s[j].isdigit(): j += 1
            ln = int(s[:j]); comps.append(s[j:j+ln]); s = s[j+ln:]
        elif s.startswith('St'):
            comps.append('std'); s = s[2:]
        elif len(s) > 1 and s[0] == 'S':
            comps.append(s[:2]); s = s[2:]
        else: break
    return comps
rows = open(sys.argv[1], encoding='utf-8').read().splitlines()[1:]
cnt = collections.Counter()
for l in rows:
    r = l.split('\t')
    if len(r) < 7 or r[5] == '0': continue
    c = itanium_comps(r[-1])
    if c and len(c) >= 2 and c[0] == 'falcon': cnt[c[1]] += 1
pick = ['FalconApp','FalconStack','FalconPage','FalconPageAnimator','FalconJSBridge','JSNavigator','JSNavigatorHandler','FalconVWindow','FalconAppExtend','PrimaryStartup','JSPageInstance','JSAms','ServiceStack','ServiceEntry','ServiceProvider','ServiceAppImpl']
outp = {k: cnt[k] for k in pick}
outp['_rule'] = 'defined .dynsym symbols; itanium_comps[:2] class; same rule as L3-01 exports_grouped.tsv'
outp['_input'] = 'evidence/L3-01/dynsym_named.tsv'
print(json.dumps(outp, ensure_ascii=False))
json.dump(outp, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)