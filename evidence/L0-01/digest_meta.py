#!/usr/bin/env python3
"""Build out0_meta_excerpts.txt from the snapshot meta dir (sanitized). Run from repo root."""
import hashlib, re
from pathlib import Path
EV = Path(__file__).resolve().parent
ROOT = EV.parents[1]
META = ROOT.parent / 'fw_dump' / 'meta'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
parts = []
header = ['# L0-01 snapshot meta excerpts', '# source: fw_dump/meta (snapshot SNAP-2026-12-15), sanitized: Serial line redacted', '']
parts += header
for name in ['uname.txt','version.txt','cmdline.txt','cpuinfo.txt','meminfo.txt','modules.txt','devices.txt','device_tree_ls.txt','df.txt','mounts.txt']:
    p = META / name
    raw = p.read_text(encoding='utf-8', errors='replace').splitlines()
    if name == 'cpuinfo.txt':
        raw = [('Serial\t\t: <redacted>' if l.startswith('Serial') else l) for l in raw]
    parts.append('===== %s (sha256=%s) =====' % (name, sha(p)))
    parts += raw
    parts.append('')
out = EV / 'out0_meta_excerpts.txt'
out.write_text('\n'.join(parts) + '\n', encoding='utf-8')
print('wrote', out.name, 'bytes', out.stat().st_size)