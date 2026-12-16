#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""17_assets.py <x_dir> <out_summary.json> <out_tsv> — 资源清单汇总（按目录聚合 + 全表 TSV）。"""
import sys, os, json, hashlib, collections
root, oj, ot = sys.argv[1], sys.argv[2], sys.argv[3]
rows = []
for dp, dn, fn in os.walk(root):
    for f in fn:
        p = os.path.join(dp, f); rel = os.path.relpath(p, root).replace(os.sep, '/')
        if not f.lower().endswith(('.png', '.jpg', '.jpeg', '.json')): continue
        b = open(p, 'rb').read(); rows.append((rel, len(b), hashlib.sha256(b).hexdigest()))
rows.sort()
agg = collections.defaultdict(lambda: [0, 0])
for rel, sz, h in rows:
    d = os.path.dirname(rel) or '.'
    agg[d][0] += 1; agg[d][1] += sz
json.dump({'png_total': sum(1 for r in rows if r[0].endswith('.png')), 'dirs': dict(sorted(agg.items()))}, open(oj, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(ot, 'w', encoding='utf-8').write('rel\tbytes\tsha256\n' + '\n'.join('%s\t%d\t%s' % r for r in rows) + '\n')
print('png', sum(1 for r in rows if r[0].endswith('.png')), 'entries', len(rows))
for d, (n, sz) in sorted(agg.items(), key=lambda x: -x[1][1])[:40]: print('  %-60s %4d %9d' % (d, n, sz))