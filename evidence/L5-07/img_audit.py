#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""img_audit.py - reconcile images/*.png on disk with atom references."""
import json,sys,os,re,collections
app, atoms_json, out = sys.argv[1], sys.argv[2], sys.argv[3]
a=json.load(open(atoms_json,encoding='utf-8'))
disk=sorted('images/'+f for f in os.listdir(os.path.join(app,'images')) if f.endswith('.png'))
refs=collections.defaultdict(list)
for m,d in a.items():
    for s in d['atoms']:
        for x in re.findall(r'images/[0-9a-f]{32}\.png', s):
            if x not in refs[m]: refs[m].append(x)
allref=set()
for v in refs.values(): allref.update(v)
res={'disk_count':len(disk),'disk_bytes':sum(os.path.getsize(os.path.join(app,p)) for p in disk),
     'ref_unique':len(allref),'ref_tokens':sum(len(v) for v in refs.values()),
     'per_module':{k:len(v) for k,v in sorted(refs.items(), key=lambda z:-len(z[1]))},
     'missing_on_disk':sorted(allref-set(disk)),'unreferenced_on_disk':sorted(set(disk)-allref),
     'app_icon_referenced_in_atoms':any('app_icon' in s for d in a.values() for s in d['atoms'])}
json.dump(res, open(out,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False))
