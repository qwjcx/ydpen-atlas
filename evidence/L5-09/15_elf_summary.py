#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""15_elf_summary.py <elf.json> <out_json> — 导出符号按命名空间/类聚合计数（只统计，不新增原料）。"""
import sys, json, collections, re
d = json.load(open(sys.argv[1], encoding='utf-8'))
def comps(sym):
    if not sym.startswith('_ZN'): return None
    i, out = 3, []
    while i < len(sym) and sym[i] != 'E':
        j = i
        while j < len(sym) and sym[j].isdigit(): j += 1
        if j == i: break
        n = int(sym[i:j]); out.append(sym[j:j+n]); i = j + n
    return out
res = {}
for k, r in d.items():
    cls = collections.Counter(); api = collections.defaultdict(list)
    for s in r['exported_named']:
        c = comps(s['name'])
        if not c: continue
        ns = c[0] if c[0] not in ('St','NSt') else '(std)'
        if c[0] in ('YDALAPI','YDALBASEAPI','JSCloudDiskProxy','JSCloudDiskShareProxy','JQuick','JQBaseObject') and len(c) >= 2:
            cls[c[0] + '::' + c[1]] += 1
            api[c[0] + '::' + c[1]].append(s['name'])
        else:
            cls['other:' + c[0]] += 1
    res[k] = {'class_export_counts': dict(cls.most_common()), 'api_classes': {a: len(v) for a, v in api.items()}}
json.dump(res, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, r in res.items():
    print('===', k.split(chr(92))[-1].split('/')[-1])
    for c, n in r['class_export_counts'].items(): print('  %-55s %d' % (c, n))
    print('  api_classes', len(r['api_classes']))