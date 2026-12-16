#!/usr/bin/env python3
# dyninfo.py -- print DT_NEEDED / RPATH(redacted) / RUNPATH(redacted) and selected undefined symbols for given ELF files.
# Usage: python3 dyninfo.py --root <rootfs_x> <relpath> [<relpath> ...]
import argparse, os, re, struct, sys

def cstr(d, base, off):
    e = d.find(b'\x00', base + off)
    if e < 0: e = len(d)
    return d[base + off:e].decode('utf-8', 'replace')

def parse(fp):
    d = open(fp, 'rb').read()
    if d[:4] != b'\x7fELF' or d[4] != 2:
        return None
    end = '<' if d[5] == 1 else '>'
    h = struct.unpack_from(end + '16sHHIQQQIHHHHHH', d, 0)
    shoff, shentsize, shnum, shstrndx = h[6], h[11], h[12], h[13]
    secs = []
    for i in range(shnum):
        off = shoff + i * shentsize
        vals = struct.unpack_from(end + 'IIQQQQIIQQ', d, off)
        secs.append(vals)
    shstr = secs[shstrndx]
    nm = lambda s: cstr(d, shstr[4], s[0])
    by = {}
    for s in secs:
        by.setdefault(nm(s), s)
    dyn = by.get('.dynamic'); dstr = by.get('.dynstr'); dsym = by.get('.dynsym')
    base = dstr[4]
    needed = []; soname = ''; rpaths = []; runpaths = []; flags = None; flags1 = None
    for i in range(dyn[5] // 16):
        tag, val = struct.unpack_from(end + 'qQ', d, dyn[4] + i * 16)
        if tag == 0: break
        if tag == 1: needed.append(cstr(d, base, val))
        elif tag == 14: soname = cstr(d, base, val)
        elif tag == 15: rpaths.append(cstr(d, base, val))
        elif tag == 29: runpaths.append(cstr(d, base, val))
        elif tag == 30: flags = val
        elif tag == 0x6ffffffb: flags1 = val
    undef = []
    for i in range(dsym[5] // 24):
        name, info, other, shndx, val, sz = struct.unpack_from(end + 'IBBHQQ', d, dsym[4] + i * 24)
        if shndx == 0 and name:
            undef.append(cstr(d, base, name))
    return dict(needed=needed, soname=soname, rpaths=rpaths, runpaths=runpaths,
                flags=flags, flags1=flags1, undef=undef, size=len(d))

def clean(p):
    if not p: return p
    parts = p.split(':')
    out = []
    for x in parts:
        if ('data1' in x) or ('workspace' in x) or ('hardware' in x) or ('buildroot' in x):
            out.append('<redacted-build-path>')
        else:
            out.append(x)
    return ':'.join(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--pat', default='')
    ap.add_argument('files', nargs='+')
    a = ap.parse_args()
    rx = re.compile(a.pat) if a.pat else None
    for rel in a.files:
        fp = os.path.join(a.root, rel)
        try:
            r = parse(fp)
        except Exception as ex:
            print('==', rel, 'ERROR', ex); continue
        if not r:
            print('==', rel, 'not ELF64'); continue
        print('==', rel, 'size', r['size'])
        print('   SONAME:', r['soname'] or '-')
        print('   NEEDED:', ', '.join(r['needed']))
        print('   RPATH:', clean(':'.join(r['rpaths'])) if r['rpaths'] else '-', '  RUNPATH:', clean(':'.join(r['runpaths'])) if r['runpaths'] else '-')
        if rx:
            hits = sorted(set(x for x in r['undef'] if rx.search(x)))
            print('   UNDEF_MATCH(%s) n=%d: %s' % (a.pat, len(hits), ', '.join(hits[:80])))

if __name__ == '__main__':
    main()
