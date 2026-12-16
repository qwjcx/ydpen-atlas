#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-05 atom_table.py - 递归解析 QuickJS 字节码 *.js.bin 的 atom 表。用法: atom_table.py <pkg_root> <out.json>"""
import sys, os, json, hashlib

def leb(d, i):
    v = 0; sh = 0
    while True:
        b = d[i]; i += 1; v |= (b & 0x7f) << sh
        if not (b & 0x80): break
        sh += 7
        if sh > 35: raise ValueError('leb too long')
    return v, i

def parse_atoms(path):
    d = open(path, 'rb').read(); i = 0
    ver, i = leb(d, i); cnt, i = leb(d, i)
    atoms = []
    for _ in range(cnt):
        h, i = leb(d, i); ln = h >> 1; wide = h & 1
        if wide:
            s = d[i:i+2*ln].decode('utf-16le', 'replace'); i += 2 * ln
        else:
            s = d[i:i+ln].decode('utf-8', 'replace'); i += ln
        atoms.append(('W' if wide else 'A', s))
    return ver, cnt, atoms, i, len(d)

def main():
    root, outp = sys.argv[1], sys.argv[2]
    res = {}
    for dirpath, _, fn in os.walk(root):
        for f in sorted(fn):
            if not f.endswith('.js.bin'): continue
            p = os.path.join(dirpath, f)
            rel = os.path.relpath(p, root).replace(os.sep, '/')
            ver, cnt, atoms, pos, size = parse_atoms(p)
            raw = open(p, 'rb').read()
            res[rel] = {'version': ver, 'atom_count': cnt, 'atoms': [s for k, s in atoms],
                        'wide': [s for k, s in atoms if k == 'W'], 'table_end': pos, 'file_size': size,
                        'sha256': hashlib.sha256(raw).hexdigest()}
            print('%-40s atoms=%d wide=%d size=%d' % (rel, cnt, sum(1 for k, _ in atoms if k == 'W'), size))
    json.dump(res, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('files=%d total_atoms=%d' % (len(res), sum(v['atom_count'] for v in res.values())))

if __name__ == '__main__':
    main()