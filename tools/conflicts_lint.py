#!/usr/bin/env python3
# conflicts_lint.py - validate conflicts.md table rows
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, 'conflicts.md')
rows = [l for l in open(p, encoding='utf-8').read().splitlines() if l.strip().startswith('| C-')]
bad = 0
for r in rows:
    cols = [c.strip() for c in r.strip().strip('|').split('|')]
    cid = cols[0]; status = cols[6] if len(cols) > 6 else '?'; owner = cols[5] if len(cols) > 5 else '?'
    ok = len(cols) >= 8 and owner and status
    if not ok: bad += 1
    print(('OK ' if ok else 'BAD'), cid, '| owner=' + owner, '| status=' + status, '| cols=%d' % len(cols))
print('conflicts: %d rows, %d bad' % (len(rows), bad))
sys.exit(1 if bad else 0)
