#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-05 redact_scan.py - 对文档与证据文本做脱敏自检。用法: redact_scan.py <file> [<file> ...]"""
import sys, re, os
PATS = [
  ('build-path', re.compile(r'/data1/|/workspace/|Orange_Package')),
  ('windows-abs-path', re.compile(r'[A-Za-z]:\\')),
  ('lan-ip', re.compile(r'\b192\.168\.\d+\.\d+\b')),
  ('pem-private', re.compile(r'BEGIN [A-Z ]*PRIVATE KEY')),
  ('ssh-key', re.compile(r'ssh-(rsa|ed25519) [A-Za-z0-9+/]{20,}')),
  ('sn-MEB0', re.compile(r'MEB0[A-Z0-9]{10,}')),
]
tot = 0
for p in sys.argv[1:]:
    t = open(p, encoding='utf-8', errors='replace').read()
    for name, rx in PATS:
        ms = rx.findall(t)
        if ms:
            tot += len(ms); print('HIT %s %s x%d' % (os.path.basename(p), name, len(ms)))
print('TOTAL_HITS=%d files=%d' % (tot, len(sys.argv) - 1))