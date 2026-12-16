import sys, re, os
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
BASE = sys.argv[1] if len(sys.argv) > 1 else "rootfs_x"
SPECS = [
 ("usr/lib/libydubus_sender.so", ["ydubus_sender_init","ydubus_sender_deinit","ydubus_sender_send_event","ydubus_sender_test","queue_create","queue_push","queue_pop","queue_destory","isRunning"]),
 ("usr/lib/libydhal_base.so", ["youdao_console_run"]),
 ("usr/lib/libydubus_center.so", ["ydubus_center_init","ydubus_center_deinit","ydubus_center_exit"]),
]
def load(rel):
    with open(os.path.join(BASE, rel), "rb") as f: data = f.read()
    return data, ELFFile(open(os.path.join(BASE, rel), "rb"))
def v2o(elf, va):
    for seg in elf.iter_segments():
        if seg["p_type"] == "PT_LOAD" and seg["p_vaddr"] <= va < seg["p_vaddr"] + seg["p_filesz"]:
            return seg["p_offset"] + (va - seg["p_vaddr"])
    return None
def symtab(elf):
    out = []
    for sn in (".dynsym", ".symtab"):
        sec = elf.get_section_by_name(sn)
        if not sec: continue
        for s in sec.iter_symbols():
            if s.name and s["st_value"] and s["st_info"]["type"] == "STT_FUNC":
                out.append((s["st_value"], s["st_size"], s.name, sn))
    return out
def relocs(elf):
    m = {}
    for sn in (".rela.plt", ".rela.dyn"):
        sec = elf.get_section_by_name(sn)
        if not sec: continue
        for r in sec.iter_relocations():
            sym = None
            try:
                if r["r_info_sym"]: sym = elf.get_section(sec["sh_link"]).get_symbol(r["r_info_sym"]).name
            except Exception: pass
            m[r["r_offset"]] = (sn, sym)
    return m
def pltmap(elf):
    sec = elf.get_section_by_name(".rela.plt"); plt = elf.get_section_by_name(".plt")
    m = {}
    if not sec or not plt: return m
    base = plt["sh_addr"]
    # AArch64 PLT: header 32 bytes, 16-byte stubs in .rela.plt order
    for i, r in enumerate(sec.iter_relocations()):
        try: nm = elf.get_section(sec["sh_link"]).get_symbol(r["r_info_sym"]).name
        except Exception: nm = "?"
        m[base + 32 + 16 * i] = nm
    return m
for rel, wants in SPECS:
    print("===== " + rel)
    data, elf = load(rel)
    st = symtab(elf); pm = pltmap(elf)
    byname = {}
    for va, sz, nm, sn in st: byname.setdefault(nm, (va, sz, sn))
    if rel.endswith("libydubus_sender.so"):
        print("--- strings(>=4) ---")
        for m in re.finditer(rb"[\x20-\x7e]{4,}", data):
            s = m.group().decode("latin-1")
            if any(x in s for x in ["/"+"home/", "/"+"data1/", "hard"+"ware", "/"+"build/"]): continue
            print("  " + s[:180])
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM); md.detail = True
    for w in wants:
        if w not in byname: print("  MISSING", w); continue
        va, sz, sn = byname[w]
        off = v2o(elf, va)
        if off is None: print("  NO_OFFSET", w); continue
        print("--- func %s @0x%x size=%d (%s)" % (w, va, sz, sn))
        code = data[off:off + max(sz, 64)]
        n = 0
        for ins in md.disasm(code, va):
            if n >= 400: print("  ... truncated"); break
            cmt = ""
            if ins.mnemonic in ("bl", "b", "b.eq", "b.ne", "cbz", "cbnz", "tbz", "tbnz") and ins.operands and ins.operands[0].type == 2:
                tgt = ins.operands[0].imm
                if tgt in pm: cmt = " ; -> PLT " + pm[tgt]
                else:
                    for v2, s2, n2, _ in st:
                        if v2 == tgt: cmt = " ; -> " + n2; break
            print("  %x: %s %s%s" % (ins.address, ins.mnemonic, ins.op_str, cmt))
            n += 1
print("=== DONE ===")