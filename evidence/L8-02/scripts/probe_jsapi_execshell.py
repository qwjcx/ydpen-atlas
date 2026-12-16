#!/usr/bin/env python3
# L8-02: disassemble JSGlobalProxy command/file methods in libjsapi_export_core.so (read-only).
# Resolves BL targets through dynsym, .plt (JUMP_SLOT order), and labels string xrefs from adrp+add.
import sys, json, os
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

P = os.environ["TARGET"]  # libjsapi_export_core.so path, passed via env
TARGETS = [
    "_ZN13JSGlobalProxy9execShellER22JQFunctionCallbackInfo",
    "_ZN13JSGlobalProxy10createFileER22JQFunctionCallbackInfo",
    "_ZN13JSGlobalProxy15createDirectoryER22JQFunctionCallbackInfo",
    "_ZN13JSGlobalProxy6rebootER22JQFunctionCallbackInfo",
    "_ZN13JSGlobalProxy21removeStartupScanFileER22JQFunctionCallbackInfo",
    "_ZN16JSystemInfoProxy12setAdbEnableER22JQFunctionCallbackInfo",
]
with open(P, "rb") as f:
    ef = ELFFile(f)
    dyn = ef.get_section_by_name(".dynsym")
    addrs = {}
    for s in dyn.iter_symbols():
        if s.name and s["st_shndx"] != "SHN_UNDEF":
            addrs.setdefault(s["st_value"], s.name.split("@")[0])
    plt_sec = None; plt_names = {}
    for s in ef.iter_sections():
        if s.name == ".plt":
            plt_sec = s
    try:
        rela = ef.get_section_by_name(".rela.plt")
        rels = list(rela.iter_relocations()) if rela is not None else []
        if plt_sec is not None:
            base_plt = plt_sec["sh_addr"]; entsz = 16
            for i, r in enumerate(rels):
                sym = dyn.get_symbol(r["r_info_sym"])
                plt_names[base_plt + 0x20 + i * entsz] = sym.name.split("@")[0]
    except Exception as e:
        pass
    # string sections
    secs = []
    for s in ef.iter_sections():
        if s["sh_type"] == "SHT_PROGBITS" and (s["sh_flags"] & 2) and s.name in (".rodata", ".data.rel.ro", ".data"):
            secs.append((s["sh_addr"], s["sh_addr"] + s["sh_size"], s.data(), s.name))
    def cstr(addr):
        for lo, hi, d, nm in secs:
            if lo <= addr < hi:
                off = addr - lo
                e = d.find(b"\x00", off)
                raw = d[off:e if e >= 0 else off+80][:80]
                if len(raw) >= 3 and all(32 <= c < 127 or c in (9,10,13) for c in raw):
                    return raw.decode("ascii", "replace")
        return None
    text = None
    for s in ef.iter_sections():
        if s.name == ".text":
            text = s
    base = text["sh_addr"]; data = text.data()
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    out = {}
    for sym in TARGETS:
        syms = [s for s in dyn.iter_symbols() if s.name.split("@")[0] == sym and s["st_shndx"] != "SHN_UNDEF"]
        if not syms:
            out[sym] = {"error": "not found"}
            continue
        a = syms[0]["st_value"]; sz = syms[0]["st_size"]
        off = a - base
        calls = []; strings = []
        prev_adrp = None
        for ins in md.disasm(data[off:off+sz], a):
            if ins.mnemonic == "adrp":
                try:
                    prev_adrp = int(ins.op_str.split(",")[-1].strip(), 16)
                except Exception:
                    prev_adrp = None
            elif ins.mnemonic in ("add", "ldr") and prev_adrp is not None:
                try:
                    parts = [p.strip() for p in ins.op_str.split(",")]
                    imm = None
                    for p in parts[1:]:
                        if p.startswith("#"):
                            imm = int(p[1:], 0)
                        elif p.startswith("0x"):
                            imm = int(p, 16)
                    if imm is not None and imm < 0x10000:
                        st = cstr(prev_adrp + imm)
                        if st and len(st) >= 3:
                            strings.append({"at": hex(ins.address), "s": st[:90]})
                    if ins.mnemonic == "ldr" and "[" in ins.op_str:
                        pass
                except Exception:
                    pass
            elif ins.mnemonic in ("bl", "b"):
                op = ins.op_str.lstrip("#")
                try:
                    tgt = int(op, 16)
                except Exception:
                    tgt = None
                nm = None
                if tgt is not None:
                    nm = addrs.get(tgt) or plt_names.get(tgt)
                    if nm is None and plt_sec is not None and plt_sec["sh_addr"] <= tgt < plt_sec["sh_addr"] + plt_sec["sh_size"]:
                        nm = "plt@%x" % tgt
                calls.append({"at": hex(ins.address), "mn": ins.mnemonic, "target": hex(tgt) if tgt else ins.op_str, "sym": nm})
            if ins.mnemonic != "adrp" and ins.mnemonic not in ("add",):
                # keep prev_adrp only across adjacent adrp/add pair
                if ins.mnemonic != "ldr":
                    prev_adrp = None
        out[sym] = {"addr": hex(a), "size": sz, "calls": calls, "strings": strings}
    print(json.dumps(out, ensure_ascii=False, indent=1))
