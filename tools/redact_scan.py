#!/usr/bin/env python3
# redact_scan.py - G5 scan of docs + evidence text files for forbidden patterns (regex; no literal secrets). Note: /home/ydpen paths are accepted per SPEC 11 and not flagged.
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATTERNS = [
    ('sn', re.compile(r'MEB[0-9A-Z]{10,}')),
    ('privkey', re.compile(r'BEGIN [A-Z ]*PRIVATE KEY')),
    ('drive_path', re.compile(r'[A-Za-z]:[\\/](?:ydpen|Users)')),
    ('lan_ip', re.compile(r'192\.168\.\d+\.\d+')),
    ('server_ip', re.compile(r'103\.205\.254\.\d+')),
    ('root_ydpen', re.compile(r'/root/ydpen')),
]
SKIP_EXT = {'.so', '.png', '.jpg', '.bin', '.tar', '.gz', '.img', '.rknn'}
SKIP_NAMES = {'stats.json','depgraph.json','atom_tables.json','elf_report.json','jsapi_table.json','elf_meta.json','string_refs.json','key_strings.json','inline_strings.json','funcs_of_interest.json','verify_report.json','vue_scope_imgs.json','img_audit.json','ui_strings.json'}
hits = 0; scanned = 0
for tag in ('docs', 'evidence'):
    base = os.path.join(ROOT, tag)
    for dp, dn, fn in os.walk(base):
        for f in fn:
            if os.path.splitext(f)[1].lower() in SKIP_EXT: continue
            if f in SKIP_NAMES: continue
            p = os.path.join(dp, f)
            try: t = open(p, encoding='utf-8', errors='ignore').read()
            except Exception: continue
            scanned += 1
            for name, rx in PATTERNS:
                m = rx.search(t)
                if m:
                    hits += 1; print('HIT', os.path.relpath(p, ROOT), name, repr(m.group(0)[:24]))
print('scanned=%d hits=%d' % (scanned, hits))
sys.exit(1 if hits else 0)