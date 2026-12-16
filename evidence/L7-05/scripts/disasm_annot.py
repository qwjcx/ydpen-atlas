#!/usr/bin/env python3
# Annotated AArch64 disassembly: PLT/GOT-resolved BL targets + ADRP/ADD string literals.
# usage: disasm_annot.py <rootfs-relative-path> <out-name> <regex-of-symbol-names>
import os, re, sys
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
ROOT = os.environ['ROOTFS_X']
OUT = os.environ['OUT']
os.makedirs(OUT, exist_ok=True)
rel, name, pat = sys.argv[1], sys.argv[2], re.compile(sys.argv[3])
p = os.path.join(ROOT, rel); f = open(p, 'rb'); elf = ELFFile(f)
def secdata(addr):
    for sec in elf.iter_sections():
        a = sec['sh_addr']; sz = sec['sh_size']
        if a and a <= addr < a + sz: return sec
    return None
def cstr(addr):
    sec = secdata(addr)
    if sec is None or not (sec['sh_flags'] & 2): return None
    data = sec.data(); off = addr - sec['sh_addr']
    if off < 0 or off >= len(data): return None
    b = data[off:off+220].split(b'\x00')[0]
    try: s = b.decode('ascii')
    except Exception: return None
    return s if len(s) >= 2 else None
syms = []
for sn in ('.dynsym', '.symtab'):
    sec = elf.get_section_by_name(sn)
    if sec:
        for s in sec.iter_symbols():
            if s['st_value'] and s['st_info']['type'] == 'STT_FUNC' and s['st_shndx'] != 'SHN_UNDEF': syms.append((s['st_value'], s['st_size'], s.name))
syms.sort()
rela = {}
dyn = elf.get_section_by_name('.dynsym')
for sn in ('.rela.plt', '.rela.dyn'):
    sec = elf.get_section_by_name(sn)
    if not sec: continue
    for r in sec.iter_relocations():
        if dyn and r['r_info_sym']:
            nm = dyn.get_symbol(r['r_info_sym']).name
            if nm: rela.setdefault(r['r_offset'], nm)
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
def sym_at(a):
    for v, sz, n in syms:
        if v == a: return n
    try:
        sec = secdata(a); off = a - sec['sh_addr']; page = None; got = None
        for ins in md.disasm(sec.data()[off:off+16], a):
            if ins.mnemonic == 'adrp':
                page = int(ins.op_str.split(', ')[1].lstrip('#'), 0)
            elif ins.mnemonic == 'ldr' and page is not None:
                ops = [x.strip() for x in ins.op_str.replace(']','').split(',')]
                if len(ops) == 3: got = page + int(ops[2].lstrip('#'), 0)
        if got is not None: return rela.get(got)
    except Exception: pass
    return None
lines = []
for a, sz, nm in syms:
    if not sz or not pat.search(nm): continue
    sec = secdata(a)
    code = sec.data()[a - sec['sh_addr']:][:sz]
    lines.append('===== {:08x} size={} {}'.format(a, sz, nm))
    prev_adrp = {}
    for ins in md.disasm(code, a):
        note = ''
        if ins.mnemonic == 'bl':
            try: note = '  ; -> ' + (sym_at(int(ins.op_str.lstrip('#'), 16)) or ins.op_str)
            except Exception: pass
        elif ins.mnemonic == 'adrp':
            try: prev_adrp[ins.op_str.split(', ')[0]] = int(ins.op_str.split(', ')[1].lstrip('#'), 0)
            except Exception: pass
        elif ins.mnemonic in ('add', 'ldr') and ins.op_str:
            ops = [x.strip() for x in ins.op_str.split(',')]
            base = None; imm = 0
            if len(ops) == 3 and ops[0] in prev_adrp and ops[1] == ops[0] and ops[2].startswith('#'):
                base = prev_adrp[ops[0]]; imm = int(ops[2].lstrip('#'), 0)
            elif len(ops) == 3 and ops[1] in prev_adrp and ops[2].startswith('#'):
                base = prev_adrp[ops[1]]; imm = int(ops[2].lstrip('#'), 0)
            if base is not None:
                s = cstr(base + imm)
                if s: note = '  ; str @{:x} = {!r}'.format(base + imm, s[:110])
        lines.append('  {:08x}: {:<8} {}{}'.format(ins.address, ins.mnemonic, ins.op_str, note))
open(os.path.join(OUT, 'disasm_' + name + '.txt'), 'w').write('\n'.join(lines))
print(name, 'lines', len(lines))