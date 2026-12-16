#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parse QuickJS bytecode atom table of every *.js.bin from the preset .amr.
Input : raw/pkg (Tier 0, outside the evidence dir; restore with fetch_amr.sh)
Output: atom_tables.json  (keys = path relative to pkg root)
Layout: version(LEB), count(LEB), count x (header LEB: len<<1 | wide, bytes)"""
import os, glob, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('PKG_RAW') or os.path.join(HERE, 'raw', 'pkg')
def leb(d, i):
    v = 0; sh = 0
    while True:
        b = d[i]; i += 1
        v |= (b & 0x7f) << sh
        if not (b & 0x80): break
        sh += 7
        if sh > 35: raise ValueError('leb too long')
    return v, i
def parse_atoms(path):
    d = open(path, 'rb').read()
    i = 0
    ver, i = leb(d, i)
    cnt, i = leb(d, i)
    atoms = []
    for _ in range(cnt):
        h, i = leb(d, i)
        ln = h >> 1; wide = h & 1
        if wide:
            s = d[i:i + 2 * ln].decode('utf-16le', 'replace'); i += 2 * ln
        else:
            s = d[i:i + ln].decode('utf-8', 'replace'); i += ln
        atoms.append(('W' if wide else 'A', s))
    return ver, cnt, atoms, i, len(d)
def main():
    files = sorted(glob.glob(os.path.join(ROOT, '**', '*.js.bin'), recursive=True))
    res = {}
    for p in files:
        ver, cnt, atoms, pos, size = parse_atoms(p)
        key = os.path.relpath(p, ROOT).replace(os.sep, '/')
        res[key] = {'version': ver, 'atom_count': cnt,
                    'atoms': [s for _, s in atoms],
                    'wide': [s for k, s in atoms if k == 'W'],
                    'table_end': pos, 'file_size': size}
    out = os.path.join(HERE, 'atom_tables.json')
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('modules=%d atoms=%d wide=%d table_end_ok=%d' % (len(res),
          sum(v['atom_count'] for v in res.values()),
          sum(len(v['wide']) for v in res.values()),
          sum(1 for v in res.values() if v['table_end'] <= v['file_size'])))
if __name__ == '__main__':
    main()
