#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Find direct BL/B callers of selected functions in libfalcon.so.
Usage: python find_callers.py <libfalcon.so> <out.json> <addr_hex> [<addr_hex> ...]
Pure stdlib scan of .text (no capstone needed).
"""
import sys, struct, json, bisect

b = open(sys.argv[1], "rb").read()
out = sys.argv[2]
targets = [int(x, 16) for x in sys.argv[3:]]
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
    return nm if (pc < a + max(sz, 1) or pc < a + 200000) else None
tset = set(targets)
res = {hex(t): [] for t in targets}
off = text["off"]; size = text["size"]; base = text["addr"]
for i in range(0, size - 3, 4):
    w = struct.unpack_from("<I", b, off + i)[0]
    op = w & 0xFC000000
    if op in (0x94000000, 0x14000000):  # BL / B
        imm26 = w & 0x3FFFFFF
        if imm26 & 0x2000000: imm26 -= 0x4000000
        tgt = base + i + imm26*4
        if tgt in tset:
            pc = base + i
            res[hex(tgt)].append(dict(pc=hex(pc), kind="BL" if op == 0x94000000 else "B", owner=owner(pc)))
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for t in targets:
    print(hex(t), len(res[hex(t)]), sorted(set(x["owner"] for x in res[hex(t)])))
