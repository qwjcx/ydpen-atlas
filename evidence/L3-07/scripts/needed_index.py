#!/usr/bin/env python3
# needed_index.py -- list DT_NEEDED of every ELF in an unpacked rootfs that touches a network/TLS library.
# Pure standard library. Usage: python3 needed_index.py --root <rootfs_x> > needed_network_index.tsv
import argparse, os, re, struct, sys

NET_RE = re.compile(r'^(libcurl\.so|libcpr\.so|libssl\.so|libcrypto\.so|libmbed(tls|x509|crypto)\.so|libgnutls(xx)?\.so|libsoup-2\.4\.so|librtmp\.so|libuwsc\.so|libnanomsg\.so|libevent|libev\.so|libcares\.so|libpsl\.so|libidn2\.so|libtasn1\.so|libnettle\.so|libhogweed\.so|libunistring\.so)')

def parse(data):
    if data[:4] != b'\x7fELF' or data[4] != 2:
        return None
    end = '<' if data[5] == 1 else '>'
    hdr = struct.unpack_from(end + '16sHHIQQQIHHHHHH', data, 0)
    shoff, shentsize, shnum, shstrndx = hdr[6], hdr[11], hdr[12], hdr[13]
    secs = []
    for i in range(shnum):
        off = shoff + i * shentsize
        if off + 64 > len(data): break
        vals = struct.unpack_from(end + 'IIQQQQIIQQ', data, off)
        secs.append(vals)
    shstr = secs[shstrndx] if 0 <= shstrndx < len(secs) else None
    def cstr(base, off):
        e = data.find(b'\x00', base + off)
        if e < 0: e = len(data)
        return data[base + off:e].decode('utf-8', 'replace')
    def sname(s):
        if not shstr: return ''
        return cstr(shstr[4], s[0])
    names = [sname(s) for s in secs]
    by = {}
    for s, n in zip(secs, names):
        by.setdefault(n, s)
    dyn = by.get('.dynamic'); dstr = by.get('.dynstr')
    if not dyn or not dstr: return None
    base = dstr[4]
    needed = []; soname = ''
    n = dyn[5] // 16
    for i in range(n):
        tag, val = struct.unpack_from(end + 'qQ', data, dyn[4] + i * 16)
        if tag == 0: break
        if tag == 1: needed.append(cstr(base, val))
        elif tag == 14: soname = cstr(base, val)
    return soname, needed

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    a = ap.parse_args()
    rows = []
    for dp, dn, fns in os.walk(a.root):
        for fn in fns:
            fp = os.path.join(dp, fn)
            if os.path.islink(fp): continue
            try:
                with open(fp, 'rb') as f:
                    data = f.read()
                if data[:4] != b'\x7fELF': continue
            except Exception:
                continue
            r = parse(data)
            if not r: continue
            soname, needed = r
            hit = [x for x in needed if NET_RE.match(x)]
            if hit or NET_RE.match(soname or ''):
                rel = os.path.relpath(fp, a.root).replace(os.sep, '/')
                rows.append((rel, soname or '-', ','.join(needed), ';'.join(hit)))
    rows.sort()
    print('file\tsoname\tneeded_all\tneeded_network')
    for r in rows:
        print('\t'.join(r))

if __name__ == '__main__':
    main()
