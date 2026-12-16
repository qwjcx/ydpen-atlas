#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scan .text for ADRP/ADR + ADD immediate references to target addresses.
Usage: python xref_scan.py <libfalcon.so> <out.json> <addr_hex> [...]
Pure stdlib, no capstone required.
"""
import sys, struct, json, bisect

b = open(sys.argv[1], "rb").read()
out = sys.argv[2]
targets = set(int(x, 16) for x in sys.argv[3:])
shoff = struct.unpack_from("<Q", b, 0x28)[0]
shes, shn, shstr = struct.unpack_from("<HHH", b, 0x3a)
secs = []
for i in range(shn):
    nm, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from("<IIQQQQIIQQ", b, shoff + i*shes)
    secs.append(dict(nm=nm, typ=typ, addr=addr, off=off, size=size, link=link, entsize=entsize))
for s in secs:
    o = secs[shstr]["off"] + s["nm"]
    e = b.find(b"\x00", o)
    s["name"] = b[o:e].decode("utf-8", "replace")
text = [s for s in secs if s["name"] == ".text"][0]
dyn = [s for s in secs if s["name"] == ".dynsym"][0]
strt = secs[dyn["link"]]
def cstr(o):
    e = b.find(b"\x00", o, o+400)
    return b[o:e].decode("utf-8", "replace")
syms = []
for j in range(dyn["size"] // dyn["entsize"]):
    o = dyn["off"] + j*dyn["entsize"]
    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", b, o)
    nm = cstr(strt["off"] + st_name) if st_name else ""
    if nm and st_shndx != 0 and st_value:
        syms.append((st_value, st_size, nm))
syms_sorted = sorted(syms)
addrs = [s[0] for s in syms_sorted]
def owner(pc):
    i = bisect.bisect_right(addrs, pc) - 1
    if i < 0: return None
    a, sz, nm = syms_sorted[i]
    return nm if pc < a + max(sz, 1) + 4096 else (nm + "+0x%x" % (pc - a))
res = {hex(t): [] for t in targets}
pages = {}
off = text["off"]; size = text["size"]; base = text["addr"]
for i in range(0, size - 3, 4):
    w = struct.unpack_from("<I", b, off + i)[0]
    pc = base + i
    if (w & 0x9F000000) == 0x90000000:  # ADRP
        rd = w & 31; immlo = (w >> 29) & 3; immhi = (w >> 5) & 0x7ffff
        imm = (immhi << 2) | immlo
        if imm & (1 << 20): imm -= (1 << 21)
        pages[rd] = (pc & ~0xfff) + (imm << 12)
    elif (w & 0x9F000000) == 0x10000000:  # ADR
        rd = w & 31; immlo = (w >> 29) & 3; immhi = (w >> 5) & 0x7ffff
        imm = (immhi << 2) | immlo
        if imm & (1 << 20): imm -= (1 << 21)
        pages[rd] = pc + imm
        if pc + imm in targets:
            res[hex(pc + imm)].append(dict(pc=hex(pc), owner=owner(pc), how="ADR"))
    elif (w & 0xFF800000) == 0x91000000:  # ADD (immediate, 64-bit, no flags)
        rd = w & 31; rn = (w >> 5) & 31; imm12 = (w >> 10) & 0xfff; sh = (w >> 22) & 3
        if rn in pages:
            tgt = (pages[rn] + (imm12 << (12 if sh else 0))) & 0xffffffffffffffff
            if tgt in targets:
                res[hex(tgt)].append(dict(pc=hex(pc), owner=owner(pc), how="ADRP+ADD"))
            pages[rd] = tgt
        else:
            pages.pop(rd, None)
    elif (w & 0x7F800000) in (0x52800000, 0x72800000, 0xD2800000, 0xF2800000, 0x12800000, 0x92800000, 0xB2800000):
        pages.pop(w & 31, None)  # movz/movk/movn clobber
    elif (w & 0xFF000000) in (0x91000000, 0xD1000000, 0x91000000) or (w & 0xFFC00000) in (0xF9400000, 0xB9400000, 0x39400000):
        pass
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for t in sorted(targets):
    rows = res[hex(t)]
    print(hex(t), len(rows), sorted(set(x["owner"] for x in rows)))
