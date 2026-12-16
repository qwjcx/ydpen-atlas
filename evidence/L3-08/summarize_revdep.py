#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Summarize out/revdep_needed_all.txt into per-library consumer counts + list.
Usage: python summarize_revdep.py <revdep_needed_all.txt> <out.tsv>"""
import sys, re, collections, json
src, out = sys.argv[1], sys.argv[2]
cur = None; needed = {}; und = {}
for line in open(src, encoding='utf-8'):
    line = line.rstrip('\n')
    if line.startswith('FILE '):
        cur = line[5:]; needed[cur] = []; und[cur] = []
    elif line.startswith('  NEEDED ') and cur:
        needed[cur] = eval(line[9:])
    elif line.startswith('  UND ') and cur:
        und[cur] = eval(line[6:])
libs = ['libfuzzy_search.so', 'libyddal_base_dict.so', 'libopencc.so', 'libpcre32.so.0', 'libpcre32.so']
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write('library\tneeded_by_count\tneeded_by\tund_only_users\n')
    for lib in libs:
        users = sorted(p for p, ns in needed.items() if lib in ns or (lib == 'libpcre32.so.0' and any(n.startswith('libpcre32.so.0') for n in ns)))
        f.write('%s\t%d\t%s\t\n' % (lib, len(users), ';'.join(users)))
    f.write('# und-only (imports a watched token but does not list the library in DT_NEEDED)\n')
    for p, us in und.items():
        if us and not any(x.startswith(('libfuzzy_search.so','libyddal_base_dict.so','libopencc.so','libpcre32.so')) for x in needed[p]):
            f.write('# UND_ONLY\t%s\t%s\n' % (p, ';'.join(us)))
        elif us:
            f.write('# UND_WITH_NEEDED\t%s\t%s\n' % (p, ';'.join(us)))
print(open(out, encoding='utf-8').read())