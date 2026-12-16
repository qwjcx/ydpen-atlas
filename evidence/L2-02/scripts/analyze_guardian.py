#!/usr/bin/env python3
"""analyze_guardian.py - replayable static anatomy of /usr/bin/guardian_run.

Usage: python evidence/L2-02/scripts/analyze_guardian.py <local-copy-of-guardian_run>
Output: deterministic text (sha256, ELF header, sections, dynamic, relocs,
        PLT stubs, strings, annotated disassembly, call/branch summary).
Requires: capstone (CS_ARCH_ARM64). The firmware binary itself is NOT stored
in the repo; pass a local copy obtained from the snapshot image.
"""
import hashlib, struct, sys, re

try:
    from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
except Exception as e:
    print("# capstone unavailable:", e); sys.exit(3)

if len(sys.argv) < 2:
    print("usage: analyze_guardian.py <guardian_run>"); sys.exit(2)

MD = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
MD.detail = True

p = sys.argv[1]
b = open(p, 'rb').read()
print("# guardian_run static analysis (replay)")
print("# reader: analyze_guardian.py; input_bytes=%d sha256=%s" % (len(b), hashlib.sha256(b).hexdigest()))

e_ident = b[:16]
print("## ELF_HEADER")
print("class=%d (2=ELF64) data=%d (1=LE) osabi=%d" % (e_ident[4], e_ident[5], e_ident[7]))
e_type, e_machine, e_version, e_entry, e_phoff, e_shoff, e_flags, e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHIQQQIHHHHHH', b, 16)
print("type=%d machine=%d(%s) entry=0x%x phnum=%d shnum=%d flags=0x%x" % (e_type, e_machine, 'AArch64' if e_machine == 183 else '?', e_entry, e_phnum, e_shnum, e_flags))

secs = []
for i in range(e_shnum):
    o = e_shoff + i * e_shentsize
    nameoff, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', b, o)
    secs.append(dict(nameoff=nameoff, typ=typ, flags=flags, addr=addr, off=off, size=size, link=link, info=info, align=align, entsize=entsize))
shstr = secs[e_shstrndx]
def cstr(off):
    e = b.index(b'\0', off); return b[off:e].decode('latin1')
for s in secs:
    s['name'] = cstr(shstr['off'] + s['nameoff'])
byname = {s['name']: s for s in secs}

print("## SECTIONS")
for s in secs:
    if s['size']:
        print("  %-16s addr=0x%05x off=0x%05x size=%6d flags=0x%x" % (s['name'], s['addr'], s['off'], s['size'], s['flags']))

dynsym = byname['.dynsym']; dynstr = byname['.dynstr']
def symname(idx):
    o = dynsym['off'] + idx * 24
    st_name = struct.unpack_from('<I', b, o)[0]
    e = b.index(b'\0', dynstr['off'] + st_name)
    return b[dynstr['off'] + st_name:e].decode('latin1')

print("## DYNSYM (imports)")
for j in range(0, dynsym['size'], 24):
    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', b, dynsym['off'] + j)
    nm = cstr(dynstr['off'] + st_name)
    if nm:
        print("  %-28s bind=%d type=%d shndx=%d value=0x%x size=%d" % (nm, st_info >> 4, st_info & 0xf, st_shndx, st_value, st_size))

print("## DYNAMIC (NEEDED / FLAGS)")
dyn = byname['.dynamic']
DT = {1: 'NEEDED', 14: 'SONAME', 30: 'FLAGS', 0x6ffffffb: 'FLAGS_1', 24: 'BIND_NOW', 0x6ffffffa: 'RELACOUNT', 7: 'RELA', 17: 'RELASZ', 23: 'JMPREL', 2: 'PLTRELSZ', 3: 'PLTGOT', 4: 'HASH', 5: 'STRTAB', 6: 'SYMTAB'}
for j in range(0, dyn['size'], 16):
    tag, val = struct.unpack_from('<qQ', b, dyn['off'] + j)
    if tag == 0: print("  NULL"); break
    nm = DT.get(tag, hex(tag))
    if tag == 1: print("  %-10s %s" % (nm, cstr(dynstr['off'] + val)))
    else: print("  %-10s 0x%x" % (nm, val))

relocs = {}
for sn in ('.rela.plt', '.rela.dyn'):
    s = byname.get(sn)
    if not s: continue
    for j in range(0, s['size'], 24):
        off, info, addend = struct.unpack_from('<QQq', b, s['off'] + j)
        sym = info >> 32
        relocs[off] = symname(sym) if sym else 'RELATIVE+0x%x' % addend

print("## RELOCS (GOT slot -> symbol)")
for k in sorted(relocs): print("  0x%05x %s" % (k, relocs[k]))

text = byname['.text']; plt = byname['.plt']
plt_insns = list(MD.disasm(b[plt['off']:plt['off'] + plt['size']], plt['addr']))
insns = list(MD.disasm(b[text['off']:text['off'] + text['size']], text['addr']))
stub_map = {}
cur = []
for i in plt_insns:
    cur.append(i)
    if i.mnemonic == 'br' and i.op_str == 'x17':
        page = None; slot = None; key = None
        for x in cur:
            if x.mnemonic == 'adrp' and x.op_str.startswith('x16, #'):
                page = int(x.op_str.split('#')[1], 16); key = x.address
            if x.mnemonic == 'ldr' and x.op_str.startswith('x17, [x16'):
                m = re.search(r'#(0x[0-9a-f]+|\d+)', x.op_str)
                if m and page is not None: slot = page + int(m.group(1), 0)
        if slot is not None and key is not None:
            stub_map[key] = relocs.get(slot) or ('GOT 0x%x' % slot)
        cur = []

print("## PLT_STUBS (stub addr -> libc symbol)")
for k in sorted(stub_map): print("  0x%04x %s" % (k, stub_map[k]))

print("## TEXT_DISASM (%d insns, 0x%x..0x%x)" % (len(insns), text['addr'], text['addr'] + text['size']))

def note_for(i):
    if i.mnemonic == 'bl' and i.operands:
        t = i.operands[0].imm
        return 'call ' + stub_map.get(t, '0x%x' % t)
    if i.mnemonic == 'b' and i.operands and i.operands[0].type == 2:
        return '-> 0x%x' % i.operands[0].imm
    if i.mnemonic in ('b.eq', 'b.ne', 'b.gt', 'b.ge', 'b.lt', 'b.le') and i.operands and i.operands[0].type == 2:
        return '-> 0x%x' % i.operands[0].imm
    return ''

for i in insns:
    n = note_for(i)
    print("  0x%04x: %-7s %s%s" % (i.address, i.mnemonic, i.op_str, ('   ; ' + n) if n else ''))

print("## CALLS (bl in .text)")
for i in insns:
    if i.mnemonic == 'bl' and i.operands:
        t = i.operands[0].imm
        print("  0x%04x -> 0x%04x %s" % (i.address, t, stub_map.get(t, '(internal)' if text['addr'] <= t < text['addr'] + text['size'] else '(other)')))

print("## CONTROL_FLOW in main body 0xac0..0xc64")
for i in insns:
    if i.address < 0xac0 or i.address >= 0xc64: continue
    if i.mnemonic in ('b', 'b.eq', 'b.ne', 'b.gt', 'b.ge', 'b.lt', 'b.le', 'cbz', 'cbnz', 'tbz', 'tbnz', 'cmp', 'cmn', 'ret'):
        tgt = ''
        if i.operands and i.operands[-1].type == 2:
            tgt = ' -> 0x%x' % i.operands[-1].imm
        print("  0x%04x: %-8s %s%s" % (i.address, i.mnemonic, i.op_str, tgt))

print("## RODATA_STRINGS")
ro = byname['.rodata']
data = b[ro['off']:ro['off'] + ro['size']]
for m in re.finditer(rb'[ -~]{3,}', data):
    print("  0x%04x %r" % (ro['addr'] + m.start(), m.group().decode('latin1')))
