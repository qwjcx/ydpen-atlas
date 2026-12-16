#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Emit routing_class_symbols.tsv: direct member functions (incl. const) of the core routing classes from .dynsym, with short names."""
import sys, re, collections
rows = open(sys.argv[1], encoding='utf-8').read().splitlines()[1:]
outp = sys.argv[2]
CLASSES = ['FalconStack','FalconApp','FalconPage','FalconPageAnimator','FalconJSBridge','JSNavigator','JSNavigatorHandler','JSPageInstance']
out = []; cnt = collections.Counter()
for l in rows:
    r = l.split('\t')
    if len(r) < 7 or r[5] == '0': continue
    nm = r[-1]
    mm0 = re.match(r'^_ZNK?6falcon(\d+)', nm)
    if not mm0: continue
    clen = int(mm0.group(1)); cls = nm[mm0.end():mm0.end()+clen]
    if cls not in CLASSES: continue
    s = nm[mm0.end()+clen:]
    if s[:1].isdigit():
        mm = re.match(r'(\d+)', s); n = int(mm.group(1)); method = s[len(mm.group(1)):len(mm.group(1))+n]
    elif s[:2] in ('C1','C2'): method = 'ctor'
    elif s[:2] in ('D0','D1','D2'): method = 'dtor'
    else: method = '?' + s[:8]
    out.append((cls, r[1], r[2], method, nm)); cnt[cls] += 1
with open(outp, 'w', encoding='utf-8') as f:
    f.write('class\taddr\tsize\tmethod\tmangled\n')
    for c,a,s,mth,nm in out: f.write('%s\t%s\t%s\t%s\t%s\n' % (c,a,s,mth,nm))
print('rows', len(out), dict(cnt))
for cls in CLASSES:
    items = [(mth,a,s) for c,a,s,mth,nm in out if c == cls]
    print('##', cls, len(items), ':', ', '.join('%s@0x%s' % (mth,a) for mth,a,s in items))