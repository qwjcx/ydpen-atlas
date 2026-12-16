#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""05_depgraph.py <02_atoms.json> <out_json> — 模块依赖图（两种口径）。
口径 A（W5 L5-00 原口径）：仅统计以 ./ 或 ../ 开头且以 .js 结尾的 atom，经 +'.bin' 规范化后命中的现节点。
口径 B（扩展口径）：任意以 .js 结尾、去掉 .js 加 .bin 后命中现节点的 atom（含裸包相对路径）。
本包 4 个模块、345 atom：A=0 边；B=1 边（app.js.bin → services/record-service.js.bin）。"""
import sys, os, json, posixpath, collections
src, outp = sys.argv[1], sys.argv[2]
d = json.load(open(src, encoding='utf-8'))
nodes = sorted(d.keys())
node_set = set(nodes)
def norm(base, a):
    cand = posixpath.normpath(posixpath.join(posixpath.dirname(base), a + '.bin'))
    return cand
edgesA = {}; edgesB = {}; dangling = []; literals = {}
for b in nodes:
    tA = set(); tB = set(); lits = []
    for a in d[b]['atoms']:
        if not a.endswith('.js'): continue
        lits.append(a)
        cand = norm(b, a)
        if cand == b: continue
        if cand in node_set:
            tB.add(cand)
            if a.startswith('./') or a.startswith('../'): tA.add(cand)
        else:
            if a.startswith('./') or a.startswith('../') or '/' in a:
                if not a.endswith('app.js') and not a.endswith('record-service.js') or '/' in a:
                    dangling.append({'from': b, 'atom': a, 'resolved': cand})
    edgesA[b] = sorted(tA); edgesB[b] = sorted(tB)
    literals[b] = lits
def roots(edges):
    indeg = {n: 0 for n in nodes}
    for b in nodes:
        for t in edges[b]: indeg[t] += 1
    return sorted(n for n in nodes if indeg[n] == 0), indeg
rootsA, indegA = roots(edgesA); rootsB, indegB = roots(edgesB)
res = {
 'nodes': nodes, 'node_count': len(nodes),
 'total_atoms': sum(v['atom_count'] for v in d.values()),
 'ruleA': {'desc': 'W5 L5-00 口径：./ 或 ../ 前缀的 .js atom', 'edges': edgesA,
           'edge_count': sum(len(v) for v in edgesA.values()), 'roots': rootsA, 'indeg': indegA},
 'ruleB': {'desc': '扩展口径：任意 .js atom（含裸包相对路径）', 'edges': edgesB,
           'edge_count': sum(len(v) for v in edgesB.values()), 'roots': rootsB, 'indeg': indegB},
 'js_atom_literals_per_module': literals,
 'dangling_candidates': dangling,
 'note': 'app.js.bin 的 atom 序列含 services/record-service.js（无 ./ 前缀），另有 ./ 与 .js 两个拼接片段于原子表末尾（46/47），推断为动态 require 拼接；静态口径 A 记 0 边，口径 B 记 1 边。'
}
json.dump(res, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('nodes', len(nodes), 'atoms', res['total_atoms'])
print('ruleA edges', res['ruleA']['edge_count'], 'roots', rootsA)
print('ruleB edges', res['ruleB']['edge_count'], 'edges', {k:v for k,v in edgesB.items() if v}, 'roots', rootsB)
print('js literals', json.dumps(literals, ensure_ascii=False))
print('dangling', dangling)
