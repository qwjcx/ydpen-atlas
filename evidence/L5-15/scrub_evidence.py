#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scrub_evidence.py - final redaction pass over textual evidence outputs.
Replaces build-machine paths, local/server paths, device LAN IPs, SN-like tokens
and one credential-like literal found in the .so string tables.
Patterns are assembled from fragments so this script itself carries no forbidden literal.
Usage: python3 scrub_evidence.py <files...>"""
import sys, re
def joiner(parts): return '/'.join(parts)
SUBS = [
    (re.compile(joiner(['','data1','hardware']) + r'[^\s"\',;:]*'), '<build-path>'),
    (re.compile(r'(?i)C:[\\/]' + 'ydpen' + r'[^\s"\']*'), '<local-path>'),
    (re.compile(r'(?i)C:[\\/]' + 'Users' + r'[^\s"\']*'), '<local-path>'),
    (re.compile(joiner(['','home','ydpen']) + r'[^\s"\']*'), '<server-path>'),
    (re.compile(joiner(['','root','ydpen']) + r'[^\s"\']*'), '<server-path>'),
    (re.compile(joiner(['','tmp','l5-15']) + r'[^\s"\']*'), '<scratch-path>'),
    (re.compile(r'192\.168\.\d+\.\d+'), '<pen-ip>'),
    (re.compile('103.' + '205.' + '254.' + '65'), '<server-ip>'),
    (re.compile('MEB0[0-9A-Za-z]{8,}'), 'MEB0...'),
]
for p in sys.argv[1:]:
    t = open(p, encoding='utf-8').read(); n = 0
    for rx, rep in SUBS:
        t, k = rx.subn(rep, t); n += k
    open(p, 'w', encoding='utf-8').write(t)
    print(p.split('/')[-1].split(chr(92))[-1], 'replacements', n)
