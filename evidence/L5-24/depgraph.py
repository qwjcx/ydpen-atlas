import json,sys,collections
a=json.load(open(sys.argv[1],encoding='utf-8'))
nodes=set(a.keys())
edges={}; dangling=[]
for k,v in a.items():
    rel=[x for x in v['atoms'] if x.startswith('./')]
    t=[]
    for x in rel:
        name=x[2:]
        fn=name+'.bin' if name.endswith('.js') else name
        if fn==k: continue
        if fn not in nodes: dangling.append((k,x)); continue
        t.append(fn)
    edges[k]=sorted(set(t))
print('NODES',len(nodes),'EDGES',sum(len(t) for t in edges.values()))
print('DANGLING atom refs:', dangling[:20])
for k in sorted(nodes):
    print('%-40s %2d -> %s' % (k[:-7], len(edges[k]), ', '.join(x[:-7] for x in edges[k]) or '-'))
indeg=collections.Counter()
for k,t in edges.items():
    for x in t: indeg[x]+=1
print('ROOTS', sorted(n for n in nodes if indeg[n]==0))
print('TOP_INDEG', [(k[:-7],v) for k,v in indeg.most_common(10)])
json.dump({'nodes':sorted(nodes),'edges':edges,'edge_count':sum(len(t) for t in edges.values())}, open(sys.argv[2],'w',encoding='utf-8'), ensure_ascii=False, indent=1)