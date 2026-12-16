#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""List DT_NEEDED of an ELF64 shared object (read-only, pure stdlib).
Usage: python parse_needed_sample.py <elf_file>
"""
import struct, sys, hashlib
b = open(sys.argv[1], "rb").read()
print("size", len(b), "sha256", hashlib.sha256(b).hexdigest())
shoff = struct.unpack_from("<Q", b, 0x28)[0]; shes, shn, shstr = struct.unpack_from("<HHH", b, 0x3a)
secs = []
for i in range(shn):
    nm, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from("<IIQQQQIIQQ", b, shoff + i * shes)
    secs.append(dict(nm=nm, typ=typ, off=off, size=size, link=link))
sh = secs[shstr]
def cs(o):
    e = b.find(b"\x00", o); return b[o:e].decode("utf-8", "replace")
for s in secs: s["name"] = cs(sh["off"] + s["nm"])
by = {s["name"]: s for s in secs}
dyn = by[".dynamic"]; strt = secs[dyn["link"]]
needed = []
for o in range(dyn["off"], dyn["off"] + dyn["size"], 16):
    tag, val = struct.unpack_from("<qQ", b, o)
    if tag == 0: break
    if tag == 1: needed.append(cs(strt["off"] + val))
print("NEEDED", len(needed), needed)
print("libfalcon.so in NEEDED:", "libfalcon.so" in needed)