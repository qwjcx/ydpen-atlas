import sys, os
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
BASE = sys.argv[1]; rel = sys.argv[2]; start = int(sys.argv[3], 0); size = int(sys.argv[4], 0)
p = os.path.join(BASE, rel)
data = open(p, "rb").read(); elf = ELFFile(open(p, "rb"))
def v2o(va):
    for seg in elf.iter_segments():
        if seg["p_type"] == "PT_LOAD" and seg["p_vaddr"] <= va < seg["p_vaddr"] + seg["p_filesz"]:
            return seg["p_offset"] + (va - seg["p_vaddr"])
st = []
for sn in (".dynsym", ".symtab"):
    sec = elf.get_section_by_name(sn)
    if not sec: continue
    for s in sec.iter_symbols():
        if s.name and s["st_value"] and s["st_info"]["type"] == "STT_FUNC": st.append((s["st_value"], s.name))
rsec = elf.get_section_by_name(".rela.plt"); psec = elf.get_section_by_name(".plt")
pm = {}
if rsec and psec:
    for i, r in enumerate(rsec.iter_relocations()):
        try: nm = elf.get_section(rsec["sh_link"]).get_symbol(r["r_info_sym"]).name
        except Exception: nm = "?"
        pm[psec["sh_addr"] + 32 + 16 * i] = nm
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM); md.detail = True
off = v2o(start); code = data[off:off + size]
for ins in md.disasm(code, start):
    cmt = ""
    if ins.mnemonic in ("bl", "b") and ins.operands and ins.operands[0].type == 2:
        tgt = ins.operands[0].imm
        if tgt in pm: cmt = " ; -> PLT " + pm[tgt]
        else:
            for v, n in st:
                if v == tgt: cmt = " ; -> " + n; break
    print("%x: %s %s%s" % (ins.address, ins.mnemonic, ins.op_str, cmt))