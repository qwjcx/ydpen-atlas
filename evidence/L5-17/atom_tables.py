#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-17 atom_tables.py — 11 个 *.js.bin 的 QuickJS atom 表解析（不反编译对象区）。
用法: python atom_tables.py <app_root> <out.json>
"""
import sys, os, json

def leb(d, i):
    v = 0
    sh = 0
    while True:
        b = d[i]; i += 1
        v |= (b & 0x7f) << sh
        if not (b & 0x80):
            break
        sh += 7
        if sh > 35:
            raise ValueError('leb too long')
    return v, i

def parse_atoms(path):
    d = open(path, 'rb').read()
    i = 0
    ver, i = leb(d, i)
    cnt, i = leb(d, i)
    atoms = []
    for _ in range(cnt):
        h, i = leb(d, i)
        ln = h >> 1
        wide = h & 1
        if wide:
            s = d[i:i + 2 * ln].decode('utf-16le', 'replace'); i += 2 * ln
        else:
            s = d[i:i + ln].decode('utf-8', 'replace'); i += ln
        atoms.append(('W' if wide else 'A', s))
    return ver, cnt, atoms, i, len(d)

def sensitive(s):
    if '\\Users\\' in s or '/Users/' in s or 'PRIVATE KEY' in s:
        return True
    if s.startswith('/') and ('workspace' in s or 'hardware' in s or 'Backup' in s):
        return True
    return False

root = sys.argv[1]
out = sys.argv[2]
files = []
for r, ds, fs in os.walk(root):
    for f in fs:
        if f.endswith('.js.bin'):
            files.append(os.path.relpath(os.path.join(r, f), root).replace(os.sep, '/'))
res = {}
fails = []
redacted = 0
for rel in sorted(files):
    p = os.path.join(root, rel.replace('/', os.sep))
    try:
        ver, cnt, atoms, pos, size = parse_atoms(p)
    except Exception as e:
        fails.append((rel, str(e))); continue
    out_atoms = []
    for k, s in atoms:
        if sensitive(s):
            redacted += 1
            s = '<redacted>'
        out_atoms.append([k, s])
    res[rel] = {'version': ver, 'atom_count': cnt, 'atoms': out_atoms,
                'table_end': pos, 'file_size': size}
print('parsed', len(res), 'fails', fails, 'redacted', redacted)
print('total_atoms', sum(v['atom_count'] for v in res.values()),
      'wide_atoms', sum(sum(1 for k, s in v['atoms'] if k == 'W') for v in res.values()))
for rel in sorted(res):
    v = res[rel]
    print('%-44s v%d atoms=%-4d wide=%-3d table_end=%-6d size=%d' % (
        rel, v['version'], v['atom_count'],
        sum(1 for k, s in v['atoms'] if k == 'W'), v['table_end'], v['file_size']))
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
