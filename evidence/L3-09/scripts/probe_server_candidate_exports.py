#!/usr/bin/env python3
"""Emit defined dynamic export symbols for the L3-09 candidate libraries.

Usage: sudo -n python3 - <rootfs_root>
Read-only; emits TSV: lib_path soname bind type shndx value size name
"""
import sys, os, struct

ROOT = sys.argv[1]
LIBS = [
    "usr/lib/libavcodec.so.58.134.100",
    "usr/lib/libMobileAPI_SHARED.so",
    "usr/lib/libdmgr.so.1",
    "usr/lib/librknnrt.so",
    "usr/lib/liblvgl.so",
]

def cstr(b, off):
    e = b.find(b"\x00", off)
    if e < 0:
        e = min(len(b), off + 512)
    return b[off:e].decode("utf-8", "replace")

def exports(b):
    end = "<" if b[5] == 1 else ">"
    bits = 64 if b[4] == 2 else 32
    if bits == 64:
        (shoff, _fl, _eh, _pe, _pn, shentsize, shnum, _si) = struct.unpack_from(end + "QIHHHHHH", b, 0x28)
        shfmt = end + "IIQQQQIIQQ"
    else:
        shoff = struct.unpack_from(end + "I", b, 0x20)[0]
        (shentsize, shnum, _si) = struct.unpack_from(end + "HHH", b, 0x2E)
        shfmt = end + "IIIIIIIIII"
    secs = []
    for i in range(min(shnum, 4096)):
        v = struct.unpack_from(shfmt, b, shoff + i * shentsize)
        secs.append(dict(type=v[1], offset=v[4], size=v[5], link=v[6], entsize=v[9]))
    dynsym = next((s for s in secs if s["type"] == 11), None)
    if not dynsym or dynsym["link"] >= len(secs):
        return "", []
    strsec = secs[dynsym["link"]]
    sb = b[strsec["offset"]:strsec["offset"] + strsec["size"]]
    ent = dynsym["entsize"] or (24 if bits == 64 else 16)
    n = dynsym["size"] // ent
    out = []
    for i in range(min(n, 200000)):
        off = dynsym["offset"] + i * ent
        if off + ent > len(b):
            break
        if bits == 64:
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from(end + "IBBHQQ", b, off)
        else:
            st_name, st_value, st_size, st_info, st_other, st_shndx = struct.unpack_from(end + "IIIBBH", b, off)
        if not st_name or st_shndx == 0:
            continue
        bind = st_info >> 4
        typ = st_info & 0xF
        if bind not in (1, 2, 10):
            continue
        name = cstr(sb, st_name)
        out.append((str(bind), str(typ), str(st_shndx), str(st_value), str(st_size), name))
    return "", out

print("lib_path\tsoname\tbind\ttype\tshndx\tvalue\tsize\tname")
for rel in LIBS:
    full = os.path.join(ROOT, rel.replace("/", os.sep))
    b = open(full, "rb").read()
    # soname via small scan (DT_SONAME)
    # reuse generic parse below
    soname = ""
    end = "<" if b[5] == 1 else ">"
    bits = 64 if b[4] == 2 else 32
    if bits == 64:
        (shoff, _fl, _eh, _pe, _pn, shentsize, shnum, _si) = struct.unpack_from(end + "QIHHHHHH", b, 0x28)
        shfmt = end + "IIQQQQIIQQ"
    else:
        shoff = struct.unpack_from(end + "I", b, 0x20)[0]
        (shentsize, shnum, _si) = struct.unpack_from(end + "HHH", b, 0x2E)
        shfmt = end + "IIIIIIIIII"
    secs = []
    for i in range(min(shnum, 4096)):
        v = struct.unpack_from(shfmt, b, shoff + i * shentsize)
        secs.append(dict(type=v[1], offset=v[4], size=v[5], link=v[6], entsize=v[9]))
    dyn = next((s for s in secs if s["type"] == 6), None)
    if dyn and dyn["link"] < len(secs):
        strsec = secs[dyn["link"]]
        sb = b[strsec["offset"]:strsec["offset"] + strsec["size"]]
        ent = dyn["entsize"] or (16 if bits == 64 else 8)
        for i in range(dyn["size"] // ent):
            if bits == 64:
                tag, val = struct.unpack_from(end + "QQ", b, dyn["offset"] + i * ent)
            else:
                tag, val = struct.unpack_from(end + "II", b, dyn["offset"] + i * ent)
            if tag == 14:
                soname = cstr(sb, val); break
            if tag == 0:
                break
    _, ex = exports(b)
    for bind, typ, shndx, val, size, name in ex:
        print("%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s" % (rel, soname, bind, typ, shndx, val, size, name))
    sys.stderr.write("%s exports=%d\n" % (rel, len(ex)))
