#!/usr/bin/env python3
"""derive_launchers.py - replay the init-script launch/stop sites for guardian_run.

Source: evidence/L2-04/03_initd.txt (snapshot capture of /etc/init.d scripts).
Prints, for S01systeminit / S22-app-launcher / S50launcher, every line that
mentions guardian_run or the guard_list/kill path, with up to 2 lines of
context and the capture's own line numbers.
Usage: python evidence/L2-02/scripts/derive_launchers.py [initd_txt]
"""
import sys, re, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'evidence', 'L2-04', '03_initd.txt')
lines = open(p, encoding='utf-8', errors='ignore').read().splitlines()

# split into file blocks on "===== /path"
blocks = {}
cur = None
for i, ln in enumerate(lines, 1):
    m = re.match(r'^===== (\S+)\s*$', ln)
    if m:
        cur = m.group(1); blocks[cur] = []; continue
    if ln.startswith('### '):
        cur = None; continue
    if cur is not None: blocks[cur].append((i, ln))

TARGETS = ['/etc/init.d/S01systeminit', '/etc/init.d/S22-app-launcher', '/etc/init.d/S50launcher']
PAT = re.compile(r'guardian_run|guard_list|kill_services|killall -9 \$service_name')
print('# guardian_run launch/stop sites in init scripts (evidence/L2-04/03_initd.txt)')
for t in TARGETS:
    blk = blocks.get(t, [])
    print()
    print('===== %s (%d captured lines)' % (t, len(blk)))
    hits = [k for k, (no, ln) in enumerate(blk) if PAT.search(ln)]
    shown = set()
    for k in hits:
        for j in range(max(0, k - 2), min(len(blk), k + 3)):
            if j in shown: continue
            shown.add(j)
            no, ln = blk[j]
            mark = '>>' if j == k else '  '
            print('%s L%-5d %s' % (mark, no, ln.rstrip()))
        print('   ----')
    print('matching_lines=%d' % len(hits))
