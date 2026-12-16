#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""depgraph.py - reconstruct the JS module require graph from ./X.js atoms.
Edge: atom starts with './', ends with '.js', and <name>.bin exists in the same package.
Usage: python3 depgraph.py <atom_tables.json> <depgraph.json>"""
import json, sys, collections
a = json.load(open(sys.argv[1], encoding='utf-8'))
nodes = set(a.keys())
edges = {}; dangling = []
for k, v in a.items():
    t = []
    for x in v['atoms']:
        if not x.startswith('./'): continue
        name = x[2:]
        fn = name + '.bin' if name.endswith('.js') else name
        if fn == k: continue
        if fn not in nodes:
            dangling.append((k, x)); continue
        t.append(fn)
    edges[k] = sorted(set(t))
indeg = collections.Counter()
for k, t in edges.items():
    for x in t: indeg[x] += 1
out = dict(nodes=sorted(nodes), edges=edges, edge_count=sum(len(t) for t in edges.values()),
           roots=sorted(n for n in nodes if indeg[n] == 0),
           indeg={k: indeg[k] for k in sorted(nodes)},
           outdeg={k: len(edges[k]) for k in sorted(nodes)},
           dangling=dangling)
json.dump(out, open(sys.argv[2],'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('NODES', len(nodes), 'EDGES', out['edge_count'], 'ROOTS', len(out['roots']), 'DANGLING', len(dangling))
for k in sorted(nodes):
    print('%-44s %2d -> %s' % (k[:-7], len(edges[k]), ', '.join(x[:-7] for x in edges[k]) or '-'))
print('TOP_INDEG', indeg.most_common(15))
