#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-17 depgraph.py — 由 atom 表的 ./、../ 引用重建 JS 模块依赖图。
用法: python depgraph.py <atom_tables.json> <out_depgraph.json>
口径: 仅统计解析后命中同包 *.js.bin 的引用；其余为未解析串（共享 UI .vue / 残片）。
"""
import json, sys, os, posixpath, collections

A = json.load(open(sys.argv[1], encoding='utf-8'))
out = sys.argv[2]
nodes = sorted(A.keys())
nodeset = set(nodes)
edges = []
unresolved = []
for rel in nodes:
    seen = set()
    for k, s in A[rel]['atoms']:
        if k != 'A':
            continue
        if not (s.startswith('./') or s.startswith('../')):
            continue
        t = posixpath.normpath(posixpath.join(posixpath.dirname(rel), s))
        if not t.endswith('.bin'):
            t2 = t + '.bin'
        else:
            t2 = t
        if t2 in nodeset:
            key = (rel, t2)
            if key not in seen:
                seen.add(key); edges.append([rel, t2])
        else:
            unresolved.append({'source': rel, 'ref': s, 'resolved': t})
indeg = collections.Counter(t for s, t in edges)
outdeg = collections.Counter(s for s, t in edges)
roots = [n for n in nodes if indeg[n] == 0]
unres_by_src = collections.Counter(u['source'] for u in unresolved)
g = {'method': 'atom ./ ../ ref -> posixpath.normpath + .bin; hit only if same-package .js.bin',
     'nodes': nodes, 'node_count': len(nodes), 'edges': edges, 'edge_count': len(edges),
     'outdegree': dict(outdeg), 'indegree': dict(indeg), 'roots': roots,
     'unresolved_count': len(unresolved), 'unresolved': unresolved,
     'unresolved_by_source': dict(unres_by_src)}
json.dump(g, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('nodes', len(nodes), 'edges', len(edges), 'roots', len(roots), roots)
print('unresolved', len(unresolved), dict(unres_by_src))
print('indegree top', indeg.most_common(10))
for rel in nodes:
    tg = [b for a, b in edges if a == rel]
    print('%-44s out=%d -> %s' % (rel, len(tg), ', '.join(tg)))
