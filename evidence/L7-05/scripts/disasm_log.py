#!/usr/bin/env python3
# AArch64 disassembly summary for log/report functions: PLT-resolved BL targets + ADRP/ADD string literals.
import os, re, sys
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
ROOT = os.environ['ROOTFS_X']
OUT = os.environ['OUT']
os.makedirs(OUT, exist_ok=True)
JOBS = [
 ('libyddal_business_core', 'oem/YoudaoDictPen/output/libs/libyddal_business_core.so', [
   'initLogSpy', 'initLogSpyForLearningTrack', 'zipUploadDir', 'uploadStartupLog', 'YLogManagerModulePrivate6logSpy', 'YLogManagerModulePrivate11writeToFile', 'YLogManagerModulePrivate11printReport', 'YLogManagerModulePrivate11clearReport', 'writeErrorLog', 'addClock', 'pageCreateFinishCallback', 'appUseTimeUploadCallback',
 ]),
 ('libyddal_base_core_logspy', 'oem/YoudaoDictPen/output/libs/libyddal_base_core.so', [
   'YLogSpy', 'YLogSpyEntity', 'YLogSpyGzipEntity', 'ILogSpyEntity', 'YLogger',
 ]),
]
def load(rel):
    p = os.path.join(ROOT, rel); f = open(p, 'rb'); return f, ELFFile(f)
def symtab(elf):
    out = []
    for sec_name in ('.dynsym', '.symtab'):
        sec = elf.get_section_by_name(sec_name)
        if sec:
            for s in sec.iter_symbols():
                if s['st_value'] and s['st_info']['type'] == 'STT_FUNC' and s['st_shndx'] != 'SHN_UNDEF': out.append((s['st_value'], s['st_size'], s.name))
    out.sort(); return out
def rela_map(elf):
    m = {}
    dyn = elf.get_section_by_name('.dynsym')
    if not dyn: return m
    for sec_name in ('.rela.plt', '.rela.dyn'):
        sec = elf.get_section_by_name(sec_name)
        if not sec: continue
        for r in sec.iter_relocations():
            if r['r_info_type'] not in (1026, 1027, 1025):  # GLOB_DAT/JUMP_SLOT/ABS64 AArch64
                continue
            sym = dyn.get_symbol(r['r_info_sym']) if r['r_info_sym'] else None
            if sym and sym.name: m.setdefault(r['r_offset'], sym.name)
    return m
def secdata(elf, addr):
    for sec in elf.iter_sections():
        a = sec['sh_addr']; sz = sec['sh_size']
        if a and a <= addr < a + sz: return sec
    return None
def cstr(elf, addr):
    sec = secdata(elf, addr)
    if sec is None or not (sec['sh_flags'] & 2): return None
    data = sec.data(); off = addr - sec['sh_addr']
    if off < 0 or off >= len(data): return None
    b = data[off:off+260].split(b'\x00')[0]
    try: s = b.decode('ascii')
    except Exception: return None
    if len(s) < 2: return None
    return s
for label, rel, want in JOBS:
    f, elf = load(rel)
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    syms = symtab(elf); rela = rela_map(elf)
    md0 = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    def stub_name(t):
        try:
            sec = secdata(elf, t)
            off = t - sec['sh_addr']
            code16 = sec.data()[off:off+16]
            page = None; got = None
            for ins in md0.disasm(code16, t):
                if ins.mnemonic == 'adrp':
                    reg, rest = ins.op_str.split(', ')
                    page = int(rest.split(' ')[-1].lstrip('#'), 0)
                elif ins.mnemonic == 'ldr' and page is not None:
                    ops = [x.strip() for x in ins.op_str.replace(']','').split(',')]
                    if len(ops) == 3 and ops[1].startswith('['):
                        got = page + int(ops[2].lstrip('#'), 0)
            if got is not None: return rela.get(got)
        except Exception:
            return None
        return None
    def sym_at(a):
        for v, sz, n in syms:
            if v == a: return n
        return stub_name(a) or (rela.get(a))
    lines = []
    used = set()
    for a, sz, nm in syms:
        if sz == 0: continue
        if not any(w in nm for w in want): continue
        sec = secdata(elf, a)
        code = sec.data()[a - sec['sh_addr']:][:sz]
        lines.append('===== {:08x} size={} {}'.format(a, sz, nm))
        prev_adrp = {}
        for ins in md.disasm(code, a):
            note = ''
            if ins.mnemonic == 'bl':
                try:
                    t = int(ins.op_str.lstrip('#'), 16); note = '  ; -> ' + (sym_at(t) or hex(t))
                except Exception: pass
            if ins.mnemonic == 'adrp':
                try:
                    reg, rest = ins.op_str.split(', ')
                    prev_adrp[reg] = int(rest.split(' ')[-1].lstrip('#'), 0)
                except Exception: pass
                lines.append('  {:08x}: {:<8} {}{}'.format(ins.address, ins.mnemonic, ins.op_str, note)); continue
            if ins.mnemonic in ('add', 'ldr') and ins.op_str:
                ops = [x.strip() for x in ins.op_str.split(',')]
                base = None; imm = 0
                if len(ops) == 3 and ops[0] in prev_adrp and ops[1] == ops[0] and ops[2].startswith('#'):
                    base = prev_adrp[ops[0]]; imm = int(ops[2].lstrip('#'), 0); rd = ops[0]
                elif len(ops) == 3 and ops[1] in prev_adrp and ops[2].startswith('#'):
                    base = prev_adrp[ops[1]]; imm = int(ops[2].lstrip('#'), 0)
                if base is not None:
                    s = cstr(elf, base + imm)
                    if s: note = '  ; str @{:x} = {!r}'.format(base + imm, s[:120])
            lines.append('  {:08x}: {:<8} {}{}'.format(ins.address, ins.mnemonic, ins.op_str, note))
    open(os.path.join(OUT, 'disasm_' + label + '.txt'), 'w').write('\n'.join(lines))
    print(label, 'lines', len(lines), 'rela', len(rela))