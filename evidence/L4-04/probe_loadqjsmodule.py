#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only server probe: disassemble falcon::loadQJSModule in libjsapi_proxy.so.

Usage (on the analysis server, capstone available):
  sudo python3 probe_loadqjsmodule.py <path-to-rootfs_x>/usr/lib/libjsapi_proxy.so

Finding (recorded 2026-12): libjsapi_proxy.so defines both overloads of
falcon::loadQJSModule; the (std::string const&, JSContext*, JSContext*) overload
(0x82540, 328 B) looks the module name up in two std::map registries and calls
the registered function pointer, else tail-calls 0x2c830. libfalcon imports
this symbol (dynsym idx 471, UND). registerCModuleLoader is exported by the
same library (0x81610, 308 B).
"""
import sys, struct, capstone

p = sys.argv[1]
b = open(p, "rb").read()
shoff = struct.unpack_from("<Q", b, 0x28)[0]
shes, shn, shstr = struct.unpack_from("<HHH", b, 0x3a)
secs = []
for i in range(shn):
    nm, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from("<IIQQQQIIQQ", b, shoff + i*shes)
    secs.append(dict(nm=nm, typ=typ, addr=addr, off=off, size=size, link=link, entsize=entsize))
sh = secs[shstr]
for s in secs:
    o = sh["off"] + s["nm"]; e = b.find(b"\x00", o); s["name"] = b[o:e].decode("utf-8", "replace")
def v2o(va):
    for s in secs:
        if s["addr"] and s["typ"] != 8 and s["addr"] <= va < s["addr"] + s["size"]:
            return s["off"] + va - s["addr"]
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM); md.detail = True
o = v2o(0x82540)
for ins in md.disasm(b[o:o+328], 0x82540):
    line = "%x %s %s" % (ins.address, ins.mnemonic, ins.op_str)
    if ins.mnemonic == "bl": line += "   ; bl"
    print(line)
