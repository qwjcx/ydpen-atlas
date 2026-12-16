#!/usr/bin/env python3
"""Scan L1-02 outputs for forbidden strings. Usage: python3 redact_check.py"""
import re, sys
from pathlib import Path
HERE = Path(__file__).resolve()
REPO = HERE.parents[3]
TARGETS = [REPO / 'docs' / 'L1-02-cmdline与内核模块.md'] + sorted((REPO / 'evidence' / 'L1-02').rglob('*'))
BS = chr(92)
PATS = [
    ('win-abs-path', re.compile('[A-Za-z]:' + re.escape(BS))),
    ('server-path', re.compile('/home/' + 'ydpen')),
    ('private-ip', re.compile('192' + re.escape('.') + '168' + re.escape('.') + r'\d+' + re.escape('.') + r'\d+')),
    ('key-filename', re.compile('server_' + 'key')),
    ('full-sn', re.compile(r'MEB0[0-9A-Za-z]{4,}')),
]
bad = 0; n = 0
for p in TARGETS:
    if not p.is_file(): continue
    if p.name == 'redact_check.py': continue
    n += 1
    txt = p.read_text(encoding='utf-8', errors='replace')
    for name, rx in PATS:
        for m in rx.finditer(txt):
            bad += 1
            print(f'HIT {name} {p.relative_to(REPO)} offset={m.start()}')
print(f'scanned_files={n} hits={bad}')
sys.exit(1 if bad else 0)
