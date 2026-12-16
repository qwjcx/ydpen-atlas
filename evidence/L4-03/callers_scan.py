#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Raw BL caller scan for key libfalcon.so contract symbols.
Usage: python callers_scan.py <libfalcon.so> <evidence/L3-01/dynsym_named.tsv> <out.tsv>
Scans .text 32-bit words for BL imm26 whose target is the symbol itself or its PLT stub.
PLT stub i (16 B) = .plt.addr + 0x20 + 16*i, mapped to .rela.plt[i] symbol (r_info>>32).
Caller resolved via .dynsym FUNC range. Reports unresolved callers as '?'.
"""
import sys, struct, csv, bisect

so, dynsym_tsv, out = sys.argv[1], sys.argv[2], sys.argv[3]
b = open(so, "rb").read()
shoff = struct.unpack_from("<Q", b, 0x28)[0]
shes, shn, shstr = struct.unpack_from("<HHH", b, 0x3a)
secs = []
for i in range(shn):
    nm, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from("<IIQQQQIIQQ", b, shoff + i * shes)
    secs.append(dict(nm=nm, typ=typ, flags=flags, addr=addr, off=off, size=size, link=link, info=info, entsize=entsize))
so_ = secs[shstr]
def cstr(o):
    e = b.find(b"\x00", o, o + 400)
    return b[o:e].decode("utf-8", "replace")
for s in secs:
    s["name"] = cstr(so_["off"] + s["nm"])
text = [s for s in secs if s["name"] == ".text"][0]
plt = [s for s in secs if s["name"] == ".plt"][0]
rela = [s for s in secs if s["name"] == ".rela.plt"][0]
dyn = [s for s in secs if s["name"] == ".dynsym"][0]
strt = secs[dyn["link"]]

# dynsym array
dsym = []
for j in range(dyn["size"] // 24):
    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", b, dyn["off"] + j * 24)
    nm = cstr(strt["off"] + st_name) if st_name else ""
    dsym.append((nm, st_info & 0xf, st_shndx, st_value, st_size))

# PLT stub -> symbol name
plt_map = {}
rela_off = rela["off"]
for i in range(rela["size"] // 24):
    r_offset, r_info, r_addend = struct.unpack_from("<QQq", b, rela_off + i * 24)
    si = r_info >> 32
    if si < len(dsym):
        plt_map[plt["addr"] + 0x20 + 16 * i] = dsym[si][0]

funcs = []
for line in open(dynsym_tsv, encoding="utf-8"):
    p = line.rstrip("\n").split("\t")
    if len(p) < 7 or p[0] == "idx":
        continue
    if p[4] == "2" and p[5] not in ("0", "UND") and int(p[2]) > 0:
        funcs.append((int(p[1], 16), int(p[2]), p[6]))
funcs.sort()
starts = [f[0] for f in funcs]

def resolve(pc):
    i = bisect.bisect_right(starts, pc) - 1
    if i >= 0:
        va, sz, nm = funcs[i]
        if va <= pc < va + sz:
            return nm
    return "?"

TARGETS = [
    ("Vue::_initElmApiCls", 0x36c3f0),
    ("JQuick::gst::VideoElmApiRegister", 0x30d740),
    ("Vue::createElmApi", 0x36f450),
    ("Vue::getElmApiCls", 0x36f310),
    ("JQuick::CSSStyleParser::CSSStyleParser", 0x3e62c0),
    ("JQuick::getColor", 0x3ea330),
    ("JQuick::Component::onAddEvent", 0x3b2860),
    ("JQuick::JSBridge::fireEvent", 0x3a7b00),
    ("JQuick::Component::fireEvent", 0x3b1910),
    ("falcon::JSCanvasContext::createCanvasContext", 0x3481c0),
    ("register_jq_jsapi", 0x75e3e0),
    ("Vue::_initModuleCls", 0x36e380),
    ("falcon::JSApi::init", 0x60ef60),
    ("installJSEnvironment", 0x5fe9f0),
    ("Vue::_initJSE", 0x36ebf0),
    ("JQuick::init_runtime", 0x398420),
    ("FalconJSBridge::onCreateApp", 0x32d410),
    ("JQuick::WXJSBridge::onInit", 0x3426b0),
]
hits = {va: [] for _, va in TARGETS}
# also map PLT stubs to target address
plt_target = {}
for stub, nm in plt_map.items():
    for tname, tva in TARGETS:
        if nm == tname or nm == tname.replace("falcon::", "").replace("JQuick::", ""):
            hits[tva].append((stub, "PLT<" + nm + ">", "stub"))
            plt_target[stub] = tva
# fallback: match PLT symbol by substring against known mangled names
target_mangled = {}
for nm, ty, sh, va, sz in dsym:
    for tname, tva in TARGETS:
        if va == tva and nm:
            target_mangled[tva] = nm
for stub, nm in plt_map.items():
    for tva, mname in target_mangled.items():
        if nm == mname and stub not in plt_target:
            plt_target[stub] = tva
            hits[tva].append((stub, "PLT<" + nm + ">", "stub"))

base = text["addr"]; off = text["off"]; size = text["size"]
for i in range(0, size // 4):
    w = struct.unpack_from("<I", b, off + i * 4)[0]
    if (w & 0xFC000000) != 0x94000000:
        continue
    imm = w & 0x03FFFFFF
    if imm & 0x02000000:
        imm -= 0x04000000
    pc = base + i * 4
    tgt = pc + imm * 4
    tva = None
    if tgt in hits:
        tva = tgt
    elif tgt in plt_target:
        tva = plt_target[tgt]
    if tva is not None:
        hits[tva].append((pc, resolve(pc), "direct" if tgt == tva else "plt"))

rows = []
for name, va in TARGETS:
    seen = set()
    for pc, caller, kind in sorted(hits[va]):
        if (pc, caller) in seen:
            continue
        seen.add((pc, caller))
        rows.append([name, "0x%x" % va, caller, "0x%x" % pc, kind])
with open(out, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["target", "target_addr", "caller_symbol", "bl_pc", "kind"])
    w.writerows(rows)
for name, va in TARGETS:
    direct = [h for h in hits[va] if h[2] in ("direct", "plt", "stub")]
    print(name, "0x%x" % va, "hits", len(direct))
    for pc, caller, kind in direct[:8]:
        if kind != "stub":
            print("   0x%x [%s] %s" % (pc, kind, caller[:120]))
