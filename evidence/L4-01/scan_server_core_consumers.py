#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Read-only scan of the server's extracted rootfs_x (run on server via ssh stdin).
# Looks for DT_NEEDED / embedded references to libjsapi_export_core.so and its init symbols.
# Output paths are relative to ROOT; no absolute host paths.
import os, struct, hashlib, sys
ROOT = '/home/ydpen/ydpen/data/rootfs_x'
NEEDLES = [b'libjsapi_export_core', b'custom_init_jsapis', b'global_module_init_jsapis']

def cstr(b, off):
    e = b.find(b'\x00', off)
    return b[off:e].decode('latin1', 'replace') if e >= 0 else ''

def elf_info(path, b):
    if b[:4] != b'\x7fELF' or len(b) < 64: return None
    cls, end = b[4], b[5]
    if cls != 2 or end != 1: return {'cls': cls}
    e_machine, = struct.unpack_from('<H', b, 18)
    e_shoff, = struct.unpack_from('<Q', b, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x3A)
    secs = []
    for i in range(e_shnum):
        o = e_shoff + i * e_shentsize
        sh = struct.unpack_from('<IIQQQQIIQQ', b, o)
        secs.append({'type': sh[1], 'offset': sh[4], 'size': sh[5], 'link': sh[6]})
    needed = []
    for s in secs:
        if s['type'] == 6 and s['link'] < len(secs):
            st = secs[s['link']]
            for k in range(s['size'] // 16):
                tag, val = struct.unpack_from('<qQ', b, s['offset'] + k * 16)
                if tag == 1: needed.append(cstr(b, st['offset'] + val))
    return {'machine': e_machine, 'needed': needed}

hits = []
n_elf = 0; n_files = 0
for dp, dn, fn in os.walk(ROOT):
    for name in fn:
        p = os.path.join(dp, name)
        if os.path.islink(p): continue
        try:
            sz = os.path.getsize(p)
            if sz > 40 * 1024 * 1024: continue
            b = open(p, 'rb').read()
        except Exception:
            continue
        n_files += 1
        rel = os.path.relpath(p, ROOT)
        info = elf_info(p, b) if b[:4] == b'\x7fELF' else None
        if info is not None: n_elf += 1
        matched = [n.decode() for n in NEEDLES if n in b]
        needed_hit = bool(info and any('jsapi_export_core' in x for x in info.get('needed', [])))
        if matched or needed_hit:
            hits.append((rel, sz, hashlib.sha256(b).hexdigest()[:16], info.get('machine') if info else None, needed_hit, matched))
print('# server rootfs_x read-only scan: files=%d elfs=%d hits=%d' % (n_files, n_elf, len(hits)))
print('# columns: rel_path | size | sha256[:16] | e_machine | DT_NEEDED_core | byte_needles')
for h in sorted(hits):
    print('%s | %d | %s | %s | %s | %s' % h)