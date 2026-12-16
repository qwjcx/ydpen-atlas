#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fast ADRP scan: find code references in libfalcon.so .text to given rodata addresses and attribute them to .dynsym functions."""
import sys, struct, os, bisect
so = sys.argv[1]; out = sys.argv[2]
vendor = os.path.join(os.getcwd(), 'sub_falcon', '_vendor')
if os.path.isdir(vendor): sys.path.insert(0, vendor)
import capstone
b = open(so, 'rb').read()
shoff = struct.unpack_from('<Q', b, 0x28)[0]; shes, shn, shstr = struct.unpack_from('<HHH', b, 0x3a)
secs = []
for i in range(shn):
    nm,typ,flags,addr,off,size,link,info,align,entsize = struct.unpack_from('<IIQQQQIIQQ', b, shoff+i*shes)
    secs.append(dict(nm=nm,typ=typ,flags=flags,addr=addr,off=off,size=size,link=link))
sh = secs[shstr]
def cs(o):
    e = b.find(b'\x00', o); return b[o:e].decode('utf-8','replace')
for s in secs: s['name'] = cs(sh['off']+s['nm'])
dyn = [s for s in secs if s['name']=='.dynsym'][0]; strt = secs[dyn['link']]
syms = []
for j in range(dyn['size']//24):
    nm_,info,other,shndx,val,size = struct.unpack_from('<IBBHQQ', b, dyn['off']+j*24)
    nm = cs(strt['off']+nm_) if nm_ else ''
    if (info&0xf)==2 and shndx!=0 and size: syms.append((val,size,nm))
syms.sort(); starts = [s[0] for s in syms]
def owner(va):
    i = bisect.bisect_right(starts, va)-1
    while i >= 0:
        v,sz,nm = syms[i]
        if v <= va < v+sz: return nm
        if va-v > 0x40000: break
        i -= 1
    return '<hidden/static>'
targets = {int(a,16): lab for a,lab in [x.split('=',1) for x in sys.argv[3:]]}
pages = {}
for t in targets: pages.setdefault(t & ~0xfff, set()).add(t)
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM); md.detail = True
text = [s for s in secs if s['name']=='.text'][0]
data = b[text['off']:text['off']+text['size']]
res = {a: [] for a in targets}
for off in range(0, len(data)-4, 4):
    w = struct.unpack_from('<I', data, off)[0]
    if (w & 0x9F000000) != 0x90000000: continue
    pc = text['addr'] + off
    immlo = (w >> 29) & 3; immhi = (w >> 5) & 0x7FFFF
    imm = (immhi << 2) | immlo
    if imm & (1 << 20): imm -= (1 << 21)
    page = (pc & ~0xfff) + (imm << 12)
    if page not in pages: continue
    rdname = 'x%d' % (w & 0x1f)
    tset = pages[page]
    for ins in md.disasm(data[off:off+48], pc):
        m = ins.mnemonic; ops = ins.operands
        if ins.address == pc: continue
        if m in ('add','adds') and len(ops)==3 and ops[1].type==capstone.arm64.ARM64_OP_REG and ins.reg_name(ops[1].reg)==rdname and ops[2].type==capstone.arm64.ARM64_OP_IMM:
            t = page + ops[2].imm
            if t in tset: res[t].append((ins.address, 'add', owner(ins.address)))
            break
        elif m=='ldr' and len(ops)==2 and ops[1].type==capstone.arm64.ARM64_OP_MEM and ins.reg_name(ops[1].mem.base)==rdname and ops[1].mem.index==0:
            t = page + ops[1].mem.disp
            if t in tset: res[t].append((ins.address, 'ldr', owner(ins.address)))
            break
        elif m in ('b','bl','ret','br','blr') or (ops and ops[0].type==capstone.arm64.ARM64_OP_REG and ins.reg_name(ops[0].reg)==rdname):
            break
lines = []
for a in sorted(targets):
    lines.append('### 0x%x %r' % (a, targets[a]))
    for pc,m,fn in res[a]: lines.append('  0x%x %-3s in %s' % (pc,m,fn))
    if not res[a]: lines.append('  (no direct ADRP refs found)')
open(out,'w',encoding='utf-8').write('\n'.join(lines)+'\n')
print('wrote', out, 'targets', len(targets))