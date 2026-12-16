#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""depgraph.py - L5-16: require-edge dependency graph rebuilt from QuickJS atoms. Use: python depgraph.py <atom_tables.json> <out_depgraph.json>"""
import json,sys,collections,posixpath
a=json.load(open(sys.argv[1],encoding='utf-8'))
nodes=set(a.keys())
edges={}; dangling=[]
for k,v in a.items():
    base=posixpath.dirname(k)
    t=[]
    for x in v['atoms']:
        if not (x.startswith('./') or x.startswith('../')): continue
        name=x[2:] if x.startswith('./') else x
        cand=posixpath.normpath(posixpath.join(base,name))
        fn=cand if cand.endswith('.bin') else cand+'.bin' if cand.endswith('.js') else cand
        if fn==k: continue
        if fn not in nodes: dangling.append([k,x,fn]); continue
        t.append(fn)
    edges[k]=sorted(set(t))
ec=sum(len(t) for t in edges.values())
print('NODES',len(nodes),'EDGES',ec)
print('DANGLING',len(dangling))
for d in dangling: print('  ',d)
for k in sorted(nodes): print('%-46s %2d -> %s' % (k, len(edges[k]), ', '.join(x[:-7] if x.endswith('.js.bin') else x for x in edges[k]) or '-'))
indeg=collections.Counter()
for k,t in edges.items():
    for x in t: indeg[x]+=1
print('ROOTS', sorted(n[:-7] for n in nodes if indeg[n]==0))
print('TOP_INDEG', [(k,v) for k,v in indeg.most_common(15)])
print('INDEG all:', sorted(indeg.items(), key=lambda kv: (-kv[1], kv[0])))
json.dump({'nodes':sorted(nodes),'edges':edges,'edge_count':ec,'dangling':dangling,'indegree':dict(indeg)}, open(sys.argv[2],'w',encoding='utf-8'), ensure_ascii=False, indent=1)