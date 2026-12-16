#!/usr/bin/env python3
import os, re, sys
base = sys.argv[1] if len(sys.argv)>1 else 'evidence/L4-02'
pats = ['/data1/' + 'hardware', 'C:' + r'[\\/]+ydpen', '192' + r'\.168\.\d+\.\d+', 'BEGIN ' + 'OPENSSH', 'MEB' + '0400']
pat = re.compile('|'.join(pats))
hits=0; files=0; nonutf=[]
for dp,dn,fns in os.walk(base):
    for f in fns:
        if f.endswith(('.so','.png','.jpg')): continue
        p=os.path.join(dp,f); t=open(p,'rb').read()
        try: s=t.decode('utf-8')
        except Exception: nonutf.append(p); continue
        files+=1
        for m in pat.finditer(s):
            print('HIT', p, repr(m.group(0))); hits+=1
print('files',files,'hits',hits,'nonutf',nonutf)
sys.exit(1 if hits or nonutf else 0)
