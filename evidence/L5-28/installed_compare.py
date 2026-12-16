#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compare installed a/ md5 list (raw device probe) against the amr extracted pkg."""
import os, sys, json, hashlib, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('PKG_RAW') or os.path.join(HERE, 'raw', 'pkg')
RAW = sys.argv[1]
lines = open(RAW, encoding='utf-8', errors='ignore').read().splitlines()
inst = {}
for l in lines:
    m = re.match(r'^([0-9a-f]{32})  (.+)$', l)
    if m:
        pp = m.group(2).strip()
        if '/a/' in pp: pp = pp.split('/a/', 1)[1]
        inst[pp] = m.group(1)
local = {}
for dp, dn, fn in os.walk(ROOT):
    for f in fn:
        p = os.path.join(dp, f); rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        local[rel] = hashlib.md5(open(p, 'rb').read()).hexdigest()
same = sorted(k for k in local if k in inst and inst[k] == local[k])
diff = sorted(k for k in local if k in inst and inst[k] != local[k])
only_local = sorted(set(local) - set(inst))
only_inst = sorted(set(inst) - set(local))
out = []
out.append('amr files: %d ; installed a/ files: %d' % (len(local), len(inst)))
out.append('same md5: %d ; different md5: %d' % (len(same), len(diff)))
out.append('only in amr: %s' % ', '.join(only_local))
out.append('only in installed: %s' % ', '.join(only_inst))
out.append('different: %s' % ', '.join(diff))
open(os.path.join(HERE, 'installed_compare.txt'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('\n'.join(out))
# device_probe.txt = header lines (sanitized) + md5 list
hdr = [l for l in lines if l.startswith('#') or l.startswith('808') is False and not re.match(r'^[0-9a-f]{32}  ', l) and l.strip()]
clean = []
for l in lines:
    if l.startswith('sh:') or 'not found' in l: continue
    clean.append(l)
open(os.path.join(HERE, 'device_probe.txt'), 'w', encoding='utf-8').write('\n'.join(clean) + '\n')
print('device_probe lines', len(clean))
