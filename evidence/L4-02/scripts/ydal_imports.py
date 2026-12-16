#!/usr/bin/env python3
import sys, re, collections, json
pref=sys.argv[1]
rows=[]
for ln in open(pref+'_dynsym.tsv',encoding='utf-8'):
    p=ln.rstrip('\n').split('\t')
    if p[0]=='idx': continue
    rows.append(dict(i=int(p[0]),bind=int(p[1]),typ=int(p[2]),shndx=p[3],value=p[4],size=int(p[5]),name=p[6]))
dem=[l.rstrip('\n') for l in open(pref+'_demangled.txt',encoding='utf-8')]
named=[r for r in rows if r['name']]
for r,d in zip(named,dem): r['dem']=d
und=[r for r in named if r['shndx']=='UND']
ns=collections.Counter()
groups=collections.defaultdict(list)
for r in und:
    d=r['dem']
    m=re.match(r'(YDALAPI|YADAPTERAPI|YDALCOMMONAPI|YDALBASEAPI)::([A-Za-z_][A-Za-z0-9_]*)::', d)
    if m:
        key=m.group(1)+'::'+m.group(2); groups[key].append(d); ns[m.group(1)]+=1
for k in sorted(groups):
    print('== %s (%d)'%(k,len(groups[k])))
    for d in sorted(set(groups[k])): print('   ',d)
print('# namespace counts', dict(ns), 'total', sum(ns.values()))
json.dump({k:sorted(set(v)) for k,v in groups.items()}, open(pref+'_ydal_imports.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
