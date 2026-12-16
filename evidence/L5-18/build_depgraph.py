#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the require graph from atom_tables.json.
edge = atom starting with ./ or ../ and ending .js, resolved (posix-normalised) to *.js.bin
Output: depgraph.json
"""
import os, json, posixpath, collections

HERE = os.path.dirname(os.path.abspath(__file__))
atoms = json.load(open(os.path.join(HERE, 'atom_tables.json'), encoding='utf-8'))
mods = set(atoms)

edges = {}
unresolved = []
for k, v in atoms.items():
    out = set()
    for a in v['atoms']:
        if (a.startswith('./') or a.startswith('../')) and a.endswith('.js'):
            t = posixpath.normpath(posixpath.join(posixpath.dirname(k), a + '.bin'))
            if t in mods:
                out.add(t)
            else:
                unresolved.append([k, a, t])
    edges[k] = sorted(out)

indeg = collections.Counter()
for k, outs in edges.items():
    for t in outs:
        indeg[t] += 1

dg = {
    'nodes': len(mods),
    'edges': sum(len(v) for v in edges.values()),
    'roots': sorted(k for k in mods if indeg[k] == 0),
    'unresolved': unresolved,
    'outdeg': {k: len(v) for k, v in sorted(edges.items())},
    'indeg': {k: indeg[k] for k in sorted(mods)},
    'edges_map': {k: v for k, v in sorted(edges.items()) if v},
}
json.dump(dg, open(os.path.join(HERE, 'depgraph.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('nodes=%d edges=%d roots=%d unresolved=%d' % (dg['nodes'], dg['edges'], len(dg['roots']), len(unresolved)))
