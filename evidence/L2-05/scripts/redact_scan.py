#!/usr/bin/env python3
"""Redaction scan for L2-05 (docs card + evidence dir).

Usage: python evidence/L2-05/scripts/redact_scan.py
Scans docs/L2-05-*.md and evidence/L2-05/** (excluding manifest.json and this script's own
pattern list is fine because patterns are written as fragments). Exit 0 = 0 hits.
"""
import os, re, sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
DOC = os.path.join(REPO, 'docs', 'L2-05-启动时序与自启.md')
EVD = os.path.join(REPO, 'evidence', 'L2-05')

PATS = [
    ('device-ip-192.168', re.compile(r'192\.168\.\d+\.\d+')),
    ('private-ip-10', re.compile(r'\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b')),
    ('wifi-dnsmasq-ip', re.compile(r'10\.201\.\d+\.\d+')),
    ('server-ip', re.compile(r'103\.205\.254\.65')),
    ('sn', re.compile(r'MEB0[0-9A-Za-z]{6,}')),
    ('mac', re.compile(r'(?<![0-9A-Fa-f:])[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}(?![0-9A-Fa-f:])')),
    ('win-abs-path', re.compile(r'[A-Za-z]:\\(?:[A-Za-z0-9_.-]{1,}\\)+[A-Za-z0-9_.-]{2,}')),
    ('win-abs-path-slash', re.compile(r'\b[A-Za-z]:/(?![/])')),
    ('local-c-ydpen', re.compile(r'C:[/\\]ydpen|C:[/\\]Users')),
    ('privkey', re.compile(r'BEGIN [A-Z ]*PRIVATE KEY')),
    ('pubkey-blob', re.compile(r'ssh-(?:rsa|ed25519) AAAA')),
    ('hostname-real', re.compile(r'YoudaoDictionaryPen-[0-9A-Za-z]')),
]

files = []
if os.path.exists(DOC):
    files.append(DOC)
for root, dirs, names in os.walk(EVD):
    for n in sorted(names):
        full = os.path.join(root, n)
        if os.path.basename(full) == 'manifest.json':
            continue
        files.append(full)

hits = []
for f in files:
    try:
        txt = open(f, 'rb').read().decode('utf-8', 'replace')
    except Exception as e:
        hits.append((f, 0, 'unreadable: %s' % e))
        continue
    for i, line in enumerate(txt.splitlines(), 1):
        for name, rx in PATS:
            if rx.search(line):
                hits.append((f, i, name, line.strip()[:120]))

for h in hits:
    print('HIT', *h, sep=' | ')
print('scanned_files=%d hits=%d' % (len(files), len(hits)))
sys.exit(1 if hits else 0)
