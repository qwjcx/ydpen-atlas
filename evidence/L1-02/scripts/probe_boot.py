#!/usr/bin/env python3
"""Scan fw_dump/boot_a.img for kernel version string and embedded IKCONFIG (IKCFG_ST)."""
import hashlib, sys
from pathlib import Path
HERE = Path(__file__).resolve()
REPO = HERE.parents[3]
p = REPO.parent / 'fw_dump' / 'boot_a.img'
d = p.read_bytes()
print('path (relative to fw_dump): boot_a.img')
print('size', len(d))
print('sha256', hashlib.sha256(d).hexdigest())
for magic, name in [(b'IKCFG_ST', 'IKCFG_ST'), (b'Linux version 5.10', 'Linux version 5.10'),
                    (b'5.10.160', '5.10.160'), (b'CONFIG_MODULES', 'CONFIG_MODULES'),
                    (b'\x1f\x8b\x08', 'gzip-magic')]:
    idx = []; s = 0
    while len(idx) < 5:
        i = d.find(magic, s)
        if i < 0: break
        idx.append(i); s = i + 1
    print(f'{name}: count(up to 5)={len(idx)} offsets={idx}')
i = d.find(b'Linux version 5.10')
if i >= 0:
    j = d.find(b'\x00', i)
    print('version-string-offset', i)
    print('version-string', d[i:j].decode('ascii', 'replace'))
print('IKCONFIG embedded:', d.find(b'IKCFG_ST') >= 0)
