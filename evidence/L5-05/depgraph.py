#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-05 depgraph.py - 用 atom 中 ./X.js 引用重建 require 依赖图。用法: depgraph.py <atoms.json> <out.json>"""
import json, sys, collections
a = json.load(open(sys.argv[1], encoding='utf-8'))
nodes = set(a.keys()); edges = {}; dangling = []
for k, v in a.items():
    t = []
    for x in v['atoms']:
        if x.startswith('./'):
            nm = x[2:]; fn = nm + '.bin' if nm.endswith('.js') else nm
            if fn == k: continue
            if fn not in nodes: dangling.append([k, x]); continue
            t.append(fn)
    edges[k] = sorted(set(t))
indeg = collections.Counter()
for k, t in edges.items():
    for x in t: indeg[x] += 1
print('NODES', len(nodes), 'EDGES', sum(len(t) for t in edges.values()))
print('DANGLING', dangling)
print('ROOTS', sorted(n for n in nodes if indeg[n] == 0))
print('TOP_INDEG', [(k, v) for k, v in indeg.most_common(15)])
json.dump({'nodes': sorted(nodes), 'edges': edges, 'edge_count': sum(len(t) for t in edges.values()),
           'dangling': dangling, 'roots': sorted(n for n in nodes if indeg[n] == 0)},
          open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)