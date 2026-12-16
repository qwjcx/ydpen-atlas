#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""atom_table.py - parse the QuickJS bytecode atom table of every *.js.bin.
Format (QJS bytecode): leb128 version, leb128 atom_count, then for each atom
leb128 header (len<<1 | is_wide), then utf-8 bytes or utf-16le code units.
Usage: python3 atom_table.py <unpacked_dir> <out.json>"""
import sys, os, json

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
    d = open(path,'rb').read()
    ver, i = leb(d, 0)
    cnt, i = leb(d, i)
    atoms = []
    for _ in range(cnt):
        h, i = leb(d, i)
        ln = h >> 1; wide = h & 1
        if wide:
            s = d[i:i+2*ln].decode('utf-16le','replace'); i += 2*ln
        else:
            s = d[i:i+ln].decode('utf-8','replace'); i += ln
        atoms.append(('W' if wide else 'A', s))
    return ver, cnt, atoms, i, len(d)

def main():
    bdir, outp = sys.argv[1], sys.argv[2]
    res = {}
    for dp, dn, fn in os.walk(bdir):
        for f in sorted(fn):
            if not f.endswith('.js.bin'): continue
            p = os.path.join(dp,f)
            rel = os.path.relpath(p, bdir).replace(os.sep,'/')
            try:
                ver, cnt, atoms, pos, size = parse_atoms(p)
            except Exception as e:
                print('FAIL', rel, e); continue
            res[rel] = dict(version=ver, atom_count=cnt,
                            atoms=[s for k,s in atoms],
                            atom_kinds=[k for k,s in atoms],
                            wide=[s for k,s in atoms if k=='W'],
                            table_end=pos, file_size=size)
    json.dump(res, open(outp,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
    print('modules', len(res), 'atoms', sum(v['atom_count'] for v in res.values()),
          'wide', sum(len(v['wide']) for v in res.values()))

if __name__ == '__main__':
    main()
