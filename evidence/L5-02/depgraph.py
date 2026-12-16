import json,sys,collections,posixpath
a=json.load(open(sys.argv[1],encoding='utf-8'))
nodes=set(a.keys())
edges={}; dangling=[]
for k,v in a.items():
    base=posixpath.dirname(k)
    t=[]
    for x in v['atoms']:
        if not (x.startswith('./') or x.startswith('../')): continue
        if not x.endswith('.js'): continue
        name=x[2:] if x.startswith('./') else x
        cand=posixpath.normpath(posixpath.join(base, name+'.bin'))
        if cand==k: continue
        if cand not in nodes: dangling.append((k,x)); continue
        t.append(cand)
    edges[k]=sorted(set(t))
print('NODES',len(nodes),'EDGES',sum(len(t) for t in edges.values()))
print('DANGLING', dangling[:20])
for k in sorted(nodes):
    print('%-44s %2d -> %s' % (k, len(edges[k]), ', '.join(edges[k]) or '-'))
indeg=collections.Counter()
for k,t in edges.items():
    for x in t: indeg[x]+=1
print('ROOTS', sorted(n for n in nodes if indeg[n]==0))
print('TOP_INDEG', [(k,v) for k,v in indeg.most_common(12)])
json.dump({'nodes':sorted(nodes),'edges':edges,'edge_count':sum(len(t) for t in edges.values()),'roots':sorted(n for n in nodes if indeg[n]==0),'dangling':dangling}, open(sys.argv[2],'w',encoding='utf-8'), ensure_ascii=False, indent=1)
