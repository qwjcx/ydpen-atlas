import struct, sys
from capstone import *
p = sys.argv[1]
b = open(p,'rb').read()
e_shoff = struct.unpack_from('<Q', b, 0x28)[0]
e_shentsize = struct.unpack_from('<H', b, 0x3a)[0]
e_shnum = struct.unpack_from('<H', b, 0x3c)[0]
e_shstrndx = struct.unpack_from('<H', b, 0x3e)[0]
secs = []
for i in range(e_shnum):
    o = e_shoff + i*e_shentsize
    name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', b, o)
    secs.append(dict(nameoff=name, typ=typ, flags=flags, addr=addr, off=off, size=size, link=link, info=info, entsize=entsize))
shstr = secs[e_shstrndx]
def cstr(off):
    e = b.index(b'\0', off); return b[off:e].decode('latin1')
for s in secs:
    s['name'] = cstr(shstr['off'] + s['nameoff'])
print('SECTIONS', [(s['name'], hex(s['addr']), s['size']) for s in secs if s['size']])
byoff = {}
for s in secs:
    if s['addr']: byoff[s['addr']] = s
def sec_of(addr):
    for s in secs:
        if s['addr'] <= addr < s['addr']+s['size'] and s['typ'] != 8: return s
# dynsym / dynstr and .rela.plt
dynsym = next((s for s in secs if s['name']=='.dynsym'), None)
dynstr = next((s for s in secs if s['name']=='.dynstr'), None)
def symname(idx):
    o = dynsym['off'] + idx*24
    st_name = struct.unpack_from('<I', b, o)[0]
    e = b.index(b'\0', dynstr['off']+st_name)
    return b[dynstr['off']+st_name:e].decode('latin1')
pltmap = {}
for s in secs:
    if s['name'] in ('.rela.plt','.rela.dyn'):
        for j in range(0, s['size'], 24):
            off, info, addend = struct.unpack_from('<QQq', b, s['off']+j)
            sym = info >> 32
            if sym: pltmap[off] = symname(sym)
print('RELOCS', {hex(k):v for k,v in pltmap.items()})
symtab = next((s for s in secs if s['name']=='.symtab'), None)
syms = {}
if symtab:
    strtab = secs[symtab['link']]
    for j in range(0, symtab['size'], 24):
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', b, symtab['off']+j)
        e = b.index(b'\0', strtab['off']+st_name)
        nm = b[strtab['off']+st_name:e].decode('latin1')
        if nm: syms[st_value] = nm + (' (size %d)' % st_size if st_size else '')
print('SYMS', {hex(k):v for k,v in syms.items()})
# GOT for external funcs
for s in secs:
    if s['name']=='.got':
        for j in range(0, s['size'], 8):
            addr = s['addr']+j
            val = struct.unpack_from('<Q', b, s['off']+j)[0]
            if val == 0: pass
print('RODATA_STRINGS:')
for s in secs:
    if s['name'] in ('.rodata',):
        data = b[s['off']:s['off']+s['size']]
        import re
        for m in re.finditer(rb'[ -~]{3,}', data):
            print(hex(s['addr']+m.start()), repr(m.group().decode('latin1')))
text = next(s for s in secs if s['name']=='.text')
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = True
print('TEXT_DISASM:')
for insn in md.disasm(b[text['off']:text['off']+text['size']], text['addr']):
    note = ''
    if insn.mnemonic in ('bl','b'):
        tgt = insn.operands[0].imm if insn.operands and insn.operands[0].type == 2 else None
        if tgt in syms: note = '  ; -> '+syms[tgt]
    if insn.mnemonic.startswith('adr') or insn.mnemonic.startswith('adrp'):
        note = '  ; ' + insn.op_str
    print('%x:\t%s\t%s%s' % (insn.address, insn.mnemonic, insn.op_str, note))