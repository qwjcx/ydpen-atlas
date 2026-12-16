#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""so_strings_extract.py — 从 .so 抽取可打印 ASCII 串(>=6)到 <outdir>/<basename>.strings.txt
用法: python so_strings_extract.py <outdir> <a.so> [b.so ...]
"""
import re, sys, os
outdir = sys.argv[1]
for p in sys.argv[2:]:
    b = open(p, 'rb').read()
    st = [(m.start(), m.group().decode('latin1')) for m in re.finditer(rb'[\x20-\x7e]{6,}', b)]
    out = os.path.join(outdir, os.path.basename(p) + '.strings.txt')
    open(out, 'w', encoding='utf-8').write('\n'.join('%d\t%s' % (o, x) for o, x in st))
    print(os.path.basename(p), 'strings', len(st), '->', out)
