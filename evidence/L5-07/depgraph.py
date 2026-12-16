#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""depgraph.py - rebuild require edges from atom tables (./x.js, ../x.js -> x.js.bin)."""
import json,sys,os,collections
a=json.load(open(sys.argv[1],encoding='utf-8'))
nodes=set(a.keys())
edges={}; dangling=[]; skipped=[]
for k,v in a.items():
    base=os.path.dirname(k)
    t=set()
    for x in v['atoms']:
        if not (x.startswith('./') or x.startswith('../')): continue
        if not x.endswith('.js'): continue
        rel=os.path.normpath(os.path.join(base,x)).replace(os.sep,'/')
        fn=rel+'.bin'
        if fn==k: continue
        if fn not in nodes:
            dangling.append([k,x]); continue
        t.add(fn)
    edges[k]=sorted(t)
indeg=collections.Counter()
for k,t in edges.items():
    for x in t: indeg[x]+=1
out={'nodes':sorted(nodes),'edges':edges,'edge_count':sum(len(t) for t in edges.values()),
     'roots':sorted(n for n in nodes if indeg[n]==0),'dangling':dangling,
     'indegree':{n:indeg.get(n,0) for n in sorted(nodes)}}
json.dump(out, open(sys.argv[2],'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('NODES',len(nodes),'EDGES',out['edge_count'],'DANGLING',dangling)
for k in sorted(nodes):
    print('%-40s %2d -> %s' % (k.replace('.js.bin',''), len(edges[k]), ', '.join(x.replace('.js.bin','') for x in edges[k]) or '-'))
print('ROOTS',out['roots'])
print('INDEG',[(k,v) for k,v in indeg.most_common()])
