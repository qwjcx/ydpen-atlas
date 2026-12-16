#!/usr/bin/env python3
# L8-02: generic function disassembler with call-symbol resolution (read-only).
import sys, json, os, re
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

P = os.environ["TARGET"]  # ELF path passed via env; never hardcode host paths
SYM = os.environ["SYM"]
with open(P, "rb") as f:
    ef = ELFFile(f)
    dyn = ef.get_section_by_name(".dynsym")
    addrs = {}
    for s in dyn.iter_symbols():
        if s.name and s["st_shndx"] != "SHN_UNDEF":
            addrs.setdefault(s["st_value"], s.name.split("@")[0])
    plt_names = {}
    plt_sec = ef.get_section_by_name(".plt")
    try:
        rela = ef.get_section_by_name(".rela.plt")
        rels = list(rela.iter_relocations()) if rela is not None else []
        if plt_sec is not None:
            for i, r in enumerate(rels):
                sym = dyn.get_symbol(r["r_info_sym"])
                plt_names[plt_sec["sh_addr"] + 0x20 + i * 16] = sym.name.split("@")[0]
    except Exception:
        pass
    secs = []
    for s in ef.iter_sections():
        if s["sh_type"] == "SHT_PROGBITS" and (s["sh_flags"] & 2) and s["sh_size"]:
            secs.append((s["sh_addr"], s["sh_addr"] + s["sh_size"], s.data(), s.name))
    def cstr(addr):
        for lo, hi, d, nm in secs:
            if lo <= addr < hi:
                off = addr - lo
                e = d.find(b"\x00", off)
                raw = d[off:e if e >= 0 else off + 96][:96]
                if len(raw) >= 3 and all(32 <= c < 127 or c in (9, 10, 13) for c in raw):
                    return raw.decode("ascii", "replace")
        return None
    text = ef.get_section_by_name(".text")
    base = text["sh_addr"]; data = text.data()
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    syms = [s for s in dyn.iter_symbols() if s.name and re.search(SYM, s.name.split("@")[0]) and s["st_shndx"] != "SHN_UNDEF"]
    out = []
    for sym in syms[:6]:
        a = sym["st_value"]; sz = sym["st_size"]
        calls = []; strings = []; prev_adrp = None
        for ins in md.disasm(data[a - base:a - base + sz], a):
            if ins.mnemonic == "adrp":
                m = re.search(r"#(0x[0-9a-f]+)", ins.op_str)
                prev_adrp = int(m.group(1), 16) if m else None
            elif ins.mnemonic in ("add", "ldr") and prev_adrp is not None:
                m = re.search(r"#(0x[0-9a-f]+)", ins.op_str)
                if m:
                    st = cstr(prev_adrp + int(m.group(1), 16))
                    if st and len(st) >= 3:
                        strings.append(st[:100])
            elif ins.mnemonic in ("bl", "b"):
                try:
                    tgt = int(ins.op_str.lstrip("#"), 16)
                except Exception:
                    tgt = None
                nm = (addrs.get(tgt) or plt_names.get(tgt)) if tgt else None
                if nm or (tgt and 0x40000 < tgt < 0x20000000):
                    calls.append({"at": hex(ins.address), "mn": ins.mnemonic, "tgt": hex(tgt) if tgt else None, "sym": nm})
            if ins.mnemonic not in ("adrp", "add", "ldr"):
                prev_adrp = None
        out.append({"sym": sym.name, "addr": hex(a), "size": sz, "calls": calls, "strings": strings[:40]})
    print(json.dumps(out, ensure_ascii=False, indent=1))
