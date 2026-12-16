#!/usr/bin/env python3
"""Replayable static analysis of libquickjs.so (rubric B).
Usage: python analyze_libquickjs.py <libquickjs.so> <outdir>
Requires: pyelftools (vendored under evidence/L3-02/_vendor in the original run) and capstone 5.0.7.
Outputs are text-only (no firmware binary is copied into the evidence pack).
"""
import sys, os, json, re, hashlib, struct
from collections import Counter, OrderedDict

def load_elftools(vendor_hint=None):
    if vendor_hint and os.path.isdir(vendor_hint):
        sys.path.insert(0, vendor_hint)
    try:
        from elftools.elf.elffile import ELFFile
        return ELFFile
    except Exception:
        here = os.path.dirname(os.path.abspath(__file__))
        sys.path.insert(0, os.path.join(here, "_vendor"))
        from elftools.elf.elffile import ELFFile
        return ELFFile

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def cstr(blob, off, maxlen=300):
    end = blob.find(b"\x00", off)
    if end < 0: end = min(len(blob), off + maxlen)
    return blob[off:end].decode("utf-8", "replace")[:maxlen]

def main():
    binp, outdir = sys.argv[1], sys.argv[2]
    vendor = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_vendor")
    ELFFile = load_elftools(vendor)
    from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
    raw = open(binp, "rb").read()
    ef = ELFFile(open(binp, "rb"))
    os.makedirs(outdir, exist_ok=True)
    meta = OrderedDict()
    meta["file"] = "usr/lib/libquickjs.so"
    meta["sha256"] = sha256_file(binp)
    meta["size"] = len(raw)
    h = ef.header
    meta["elf"] = {"class": ef.elfclass, "little_endian": ef.little_endian, "e_type": h["e_type"],
                   "e_machine": h["e_machine"], "e_entry": h["e_entry"], "e_flags": h["e_flags"]}
    meta["phnum"] = ef.num_segments(); meta["shnum"] = ef.num_sections()
    meta["sections"] = [{"name": s.name, "type": s["sh_type"], "addr": s["sh_addr"],
                         "offset": s["sh_offset"], "size": s["sh_size"], "flags": s["sh_flags"]}
                        for s in ef.iter_sections()]
    dyn = {}
    needed = []; rpath_info = None
    for seg in ef.iter_segments():
        if seg["p_type"] == "PT_DYNAMIC":
            for t in seg.iter_tags():
                dt = t.entry.d_tag
                if dt == "DT_NEEDED": needed.append(t.needed)
                elif dt == "DT_SONAME": dyn["SONAME"] = t.soname
                elif dt == "DT_RPATH": rpath_info = ("DT_RPATH", t.rpath)
                elif dt == "DT_RUNPATH": rpath_info = ("DT_RUNPATH", t.runpath)
                elif dt == "DT_FLAGS_1": dyn["FLAGS_1"] = t.entry.d_val
                elif dt == "DT_BIND_NOW": dyn["BIND_NOW"] = True
    if rpath_info:
        dyn[rpath_info[0]] = "<redacted:build-path len=%d sha256_12=%s>" % (
            len(rpath_info[1]), hashlib.sha256(rpath_info[1].encode()).hexdigest()[:12])
    dyn["NEEDED"] = needed
    meta["dynamic"] = dyn
    meta["debug_symbols"] = ef.get_section_by_name(".symtab") is not None
    meta["debug_sections"] = [s.name for s in ef.iter_sections() if s.name.startswith(".debug")]
    meta["build_id_section"] = ef.get_section_by_name(".note.gnu.build-id") is not None
    com = ef.get_section_by_name(".comment")
    meta["comment"] = com.data().rstrip(b"\x00").decode("utf-8", "replace") if com else None
    vr = ef.get_section_by_name(".gnu.version_r")
    vneed = {}
    if vr:
        for desc, aux in vr.iter_versions():
            try: names = [a.name for a in aux]
            except TypeError: names = [aux.name]
            vneed[desc.name] = names
    meta["verneed"] = vneed
    meta["verdef_section"] = ef.get_section_by_name(".gnu.version_d") is not None
    # dynsym
    dynsym = ef.get_section_by_name(".dynsym")
    syms = []
    for i, sym in enumerate(dynsym.iter_symbols()):
        if not sym.name: continue
        syms.append({"idx": i, "name": sym.name, "value": sym["st_value"], "size": sym["st_size"],
                     "bind": sym["st_info"]["bind"], "type": sym["st_info"]["type"],
                     "shndx": str(sym["st_shndx"]),
                     "defined": str(sym["st_shndx"]) != "SHN_UNDEF"})
    defined = [s for s in syms if s["defined"]]
    undef = [s for s in syms if not s["defined"]]
    meta["dynsym"] = {"total": dynsym.num_symbols(), "named": len(syms), "defined": len(defined), "undefined": len(undef),
                      "bind_counts": dict(Counter(s["bind"] for s in syms)),
                      "type_counts": dict(Counter(s["type"] for s in syms))}
    meta["verneed"] = vneed
    with open(os.path.join(outdir, "elf_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    # full tables
    def row(s):
        return "\t".join([str(s["idx"]), hex(s["value"]), str(s["size"]), s["bind"], s["type"], s["shndx"], s["name"]])
    hdr = "idx\tvalue\tsize\tbind\ttype\tshndx\tname\n"
    open(os.path.join(outdir, "dynsym_named.tsv"), "w", encoding="utf-8", newline="").write(hdr + "\n".join(row(s) for s in syms) + "\n")
    open(os.path.join(outdir, "exports_defined.tsv"), "w", encoding="utf-8", newline="").write(hdr + "\n".join(row(s) for s in sorted(defined, key=lambda x: x["value"])) + "\n")
    open(os.path.join(outdir, "imports.tsv"), "w", encoding="utf-8", newline="").write(hdr + "\n".join(row(s) for s in sorted(undef, key=lambda x: x["name"])) + "\n")
    # grouping of defined exports
    def group(n):
        if n.startswith("QJS_"): return "QJS_* (custom API)"
        if n.startswith("QJSMVVM"): return "QJSMVVM* (custom MVVM debug)"
        if n.startswith("JS_") or n.startswith("__JS_"): return "JS_* (public/internal engine API)"
        if n.startswith("js_"): return "js_* (engine internals)"
        if n.startswith("bfdec_"): return "bfdec_* (decimal)"
        if n.startswith("bf_"): return "bf_* (libbf)"
        if n.startswith("mp_"): return "mp_* (libbf limb)"
        if n.startswith("lre_") or n.startswith("cr_"): return "lre_*/cr_* (libregexp)"
        if n.startswith("unicode_"): return "unicode_* (libunicode)"
        if n.startswith("dbuf_") or n in ("rqsort","pstrcpy","pstrcat","strstart","has_suffix"): return "cutils"
        if n.startswith("McHash") or n.startswith("McStr") or n.startswith("McBin") or n=="mc_utf16_to_utf8": return "McHash* (custom hash/string)"
        if n.startswith("_SS") or n.startswith("SS") or n.startswith("_write") or n.startswith("qjs_") or n.startswith("QJS_SS") or n.startswith("QJS_prof") or n=="js_init_module_prof" or n=="get_js_prof_funcs" or n=="qjs_dump_error": return "heap-snapshot/profiler helpers (custom)"
        if n.startswith("Adp"): return "Adp* (alloc wrapper, custom)"
        if n.startswith("JSStringToCStr") or n.startswith("doNotEscape"): return "custom string helpers"
        return "other"
    groups = OrderedDict()
    for s in sorted(defined, key=lambda x: x["name"]):
        groups.setdefault(group(s["name"]), []).append(s["name"])
    with open(os.path.join(outdir, "exports_grouped.tsv"), "w", encoding="utf-8", newline="") as f:
        f.write("group\tcount\tsymbols\n")
        for g, ns in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            f.write("%s\t%d\t%s\n" % (g, len(ns), ",".join(ns)))
    # strings
    ro = ef.get_section_by_name(".rodata")
    rod = ro.data(); roaddr = ro["sh_addr"]
    strings = []
    for m in re.finditer(rb"[\x20-\x7e]{4,}", rod):
        strings.append((roaddr + m.start(), m.group().decode("ascii", "replace")))
    keypat = re.compile(r"QuickJS|version|invalid version|bytecode|module|snapshot|MVVM|prof|qjs|QJS|could not load|CompiledFunc|Stack|out of memory|interrupted|maximum call stack|not a function|Exception|Cannot read", re.I)
    key_strings = [{"addr": hex(a), "s": w[:400]} for a, w in strings if keypat.search(w)]
    json.dump({"rodata_string_count_ge4": len(strings), "key_strings": key_strings},
              open(os.path.join(outdir, "key_strings.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(outdir, "strings_rodata_all.txt"), "w", encoding="utf-8").write(
        "\n".join("%s\t%s" % (hex(a), w) for a, w in strings) + "\n")
    # symbol range map for accurate naming
    byrange = []
    for s in defined:
        if s["value"] and s["size"]:
            byrange.append((s["value"], s["value"] + s["size"], s["name"]))
    byrange.sort()
    starts = {s["value"]: s["name"] for s in defined if s["value"]}
    def name_at(addr, exact_only=False):
        # binary search
        lo, hi = 0, len(byrange)
        while lo < hi:
            mid = (lo + hi) // 2
            if byrange[mid][0] <= addr: lo = mid + 1
            else: hi = mid
        if lo:
            a, e, n = byrange[lo - 1]
            if a <= addr < e:
                return n + ("+0x%x" % (addr - a) if addr != a else "")
        if addr in starts: return starts[addr]
        return None
    # PLT/GOT mapping
    pltmap = {}
    relaplt = ef.get_section_by_name(".rela.plt")
    symtab = ef.get_section_by_name(".dynsym")
    got2sym = {}
    if relaplt:
        for r in relaplt.iter_relocations():
            si = r["r_info_sym"]
            if si < symtab.num_symbols():
                got2sym[r["r_offset"]] = symtab.get_symbol(si).name
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    text = ef.get_section_by_name(".text"); tb = text["sh_addr"]; tsz = text["sh_size"]; toff = text["sh_offset"]
    plt = ef.get_section_by_name(".plt")
    if plt:
        pb = plt.data()
        for off in range(0, len(pb), 16):
            chunk = pb[off:off+16]
            if len(chunk) < 16: break
            ins = list(md.disasm(chunk, plt["sh_addr"] + off))
            page = None; got = None
            for x in ins:
                if x.mnemonic == "adrp":
                    mm = re.search(r"#0x([0-9a-f]+)", x.op_str)
                    if mm: page = int(mm.group(1), 16)
                elif x.mnemonic == "ldr" and page is not None:
                    mm = re.search(r"#0x([0-9a-f]+)", x.op_str)
                    if mm: got = page + int(mm.group(1), 16)
            if got in got2sym:
                pltmap[plt["sh_addr"] + off] = got2sym[got]
    def text_bytes(a, n): return raw[toff + (a - tb): toff + (a - tb) + n]
    KEY = ["JS_NewRuntime","JS_NewRuntime2","JS_FreeRuntime","JS_NewContext","JS_NewContextRaw","JS_FreeContext",
           "JS_Eval","JS_EvalFunction","JS_ExecutePendingJob","JS_ReadObject","JS_WriteObject2","JS_ResolveModule",
           "QJS_ImportModule","QJS_CompileScript","QJS_RunSnapshot","QJS_DumpSnapshot","QJS_SSInit","QJS_SetModuleName",
           "JS_SetModuleLoaderFunc","JS_Call","JS_CallConstructor","JS_SetInterruptHandler","JS_RunGC",
           "QJS_SetMVVMHook","QJS_GetStack","QJS_DumpMemoryUsageOfCtx","JS_NewClass","JS_SetPropertyInternal","JS_GetPropertyInternal"]
    byname = {s["name"]: s for s in defined}
    callgraph = []; strrefs = {}
    for fn in KEY:
        s = byname.get(fn)
        if not s: continue
        data = text_bytes(s["value"], s["size"]) if tb <= s["value"] < tb + tsz else b""
        insns = list(md.disasm(data, s["value"]))
        callees = Counter(); pages = {}; refs = []
        for x in insns:
            m = x.mnemonic
            if m == "adrp":
                mm = re.search(r"(x\d+), #0x([0-9a-f]+)", x.op_str)
                if mm:
                    try: pages[mm.group(1)] = int(mm.group(2), 16)
                    except Exception: pass
            elif m in ("add", "ldr") and "], " not in x.op_str:
                mm = re.match(r"(x\d+), (x\d+), #0x([0-9a-f]+)", x.op_str)
                if mm and mm.group(1) == mm.group(2) and mm.group(2) in pages:
                    addr = pages[mm.group(2)] + int(mm.group(3), 16)
                    if roaddr <= addr < roaddr + len(rod):
                        refs.append({"insn": hex(x.address), "target": hex(addr), "string": cstr(rod, addr - roaddr)})
            if m in ("bl", "b") and x.op_str.startswith("#0x"):
                t = int(x.op_str[3:], 16)
                nm = name_at(t) or pltmap.get(t)
                if nm and "+0x" not in nm: callees[nm] += 1
        # only keep direct BL/B callees for callgraph (first-hop), dedupe
        callgraph.append({"func": fn, "addr": hex(s["value"]), "size": s["size"],
                          "callees": [{"name": k, "n": v} for k, v in sorted(callees.items())]})
        seen = set(); uniq = []
        for r in refs:
            k = r["string"]
            if k in seen: continue
            seen.add(k); uniq.append(r)
        strrefs[fn] = uniq
    open(os.path.join(outdir, "callgraph_keyfuncs.txt"), "w", encoding="utf-8").write(
        "\n".join("%s @%s size=%d -> %s" % (c["func"], c["addr"], c["size"],
                  ", ".join("%s(x%d)" % (x["name"], x["n"]) for x in c["callees"])) for c in callgraph) + "\n")
    json.dump(strrefs, open(os.path.join(outdir, "refs_keyfuncs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # verify report
    rep = OrderedDict()
    rep["sha256"] = meta["sha256"]; rep["size"] = meta["size"]
    rep["dynsym_total"] = dynsym.num_symbols(); rep["named"] = len(syms)
    rep["defined"] = len(defined); rep["undefined"] = len(undef)
    rep["defined_by_bind"] = dict(Counter(s["bind"] for s in defined))
    rep["defined_by_type"] = dict(Counter(s["type"] for s in defined))
    rep["undefined_by_type"] = dict(Counter(s["type"] for s in undef))
    rep["qjs_prefix_defined"] = sum(1 for s in defined if s["name"].startswith("QJS_"))
    rep["qjs_prefix_incl_qjsmvvm"] = sum(1 for s in defined if s["name"].startswith("QJS"))
    rep["js_prefix_defined"] = sum(1 for s in defined if s["name"].startswith("JS_"))
    rep["needed_count"] = len(needed)
    rep["group_counts"] = {g: len(v) for g, v in groups.items()}
    rep["quickjs_memory_version_string"] = [w for a, w in strings if "QuickJS memory usage" in w][:3]
    rep["rodata_strings"] = len(strings)
    rep["plt_symbols_resolved"] = len(pltmap)
    rep["keyfunc_callgraph_entries"] = len(callgraph)
    json.dump(rep, open(os.path.join(outdir, "verify_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: rep[k] for k in ["sha256","size","dynsym_total","named","defined","undefined","qjs_prefix_defined","js_prefix_defined","needed_count","group_counts","rodata_strings"]}, ensure_ascii=False, indent=1))
    print("groups:", json.dumps(rep["group_counts"], ensure_ascii=False))

if __name__ == "__main__":
    main()
