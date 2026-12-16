#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""08_depgraph.py <atoms.json> <out_graph.json> <out_wide.json> — require 边重建 + 宽 atom UI 词条。"""
import sys, json, collections
a = json.load(open(sys.argv[1], encoding='utf-8'))
nodes = set(a.keys())
edges = {}; dangling = []
for k, v in a.items():
    t = []
    for x in v['atoms']:
        if not (x.startswith('./') or x.startswith('../')): continue
        name = x[2:] if x.startswith('./') else x[3:]
        if not name.endswith('.js'): continue
        fn = name + '.bin'
        base = fn.split('/')[-1]
        # 扁平包：'./' 与 '../' 引用均按同包顶层文件名解析
        cand = base if base in nodes else None
        if cand is None: continue
        if cand == k: continue
        if cand not in nodes: dangling.append((k, x)); continue
        t.append(cand)
    edges[k] = sorted(set(t))
indeg = collections.Counter()
for k, t in edges.items():
    for x in t: indeg[x] += 1
roots = sorted(n for n in nodes if indeg[n] == 0)
g = {'nodes': sorted(nodes), 'edges': edges, 'edge_count': sum(len(t) for t in edges.values()),
     'dangling': dangling, 'roots': roots, 'top_indeg': [(k, v) for k, v in indeg.most_common(15)]}
json.dump(g, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
wide = {k: v['wide'] for k, v in a.items() if v['wide']}
json.dump(wide, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('NODES', len(nodes), 'EDGES', g['edge_count'], 'DANGLING', len(dangling), dangling[:10])
print('ROOTS', len(roots), roots[:20])
print('TOP_INDEG', [(k[:-7], v) for k, v in g['top_indeg']])
for k in sorted(nodes):
    print('%-58s %2d -> %s' % (k[:-7], len(edges[k]), ', '.join(x[:-7] for x in edges[k]) or '-'))
print('--- wide files', len(wide), 'wide atoms', sum(len(v) for v in wide.values()))
for k, v in wide.items(): print('  %-55s %d' % (k, len(v)))