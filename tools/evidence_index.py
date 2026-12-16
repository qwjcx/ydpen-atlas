#!/usr/bin/env python3
# evidence_index.py - build global evidence index from all bucket manifests
import os, json, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'evidence')
rows = []
for b in sorted(os.listdir(EV)):
    mf = os.path.join(EV, b, 'manifest.json')
    if not os.path.isfile(mf): continue
    try: d = json.load(open(mf, encoding='utf-8'))
    except Exception: continue
    ents = []
    for k in ('items','entries','evidence','artifacts'):
        if isinstance(d.get(k), list): ents = d[k]; break
    for e in ents:
        eid = e.get('id') or e.get('eid') or ''
        rows.append({'bucket': b, 'id': eid, 'path': e.get('path') or e.get('file') or '', 'sha256': e.get('sha256',''), 'bytes': e.get('bytes', e.get('size_bytes')), 'tier': e.get('tier',''), 'replay': e.get('replay', e.get('mode','')), 'desc': (e.get('description') or e.get('desc') or '')[:120]})
out = os.path.join(ROOT, 'evidence_index.json')
json.dump({'generated_by':'tools/evidence_index.py','count':len(rows),'items':rows}, open(out,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print('evidence_index: %d entries from %d buckets -> evidence_index.json' % (len(rows), len(set(r['bucket'] for r in rows))))
print('by bucket:', dict(Counter(r['bucket'] for r in rows)))
print('tier:', dict(Counter(r['tier'] for r in rows)))
