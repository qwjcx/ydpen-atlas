#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Disassembly summary (BL names + strings) for JSNavigator globals and the five __NAVIGATOR wrappers."""
import struct, sys, os
sys.path.insert(0, os.path.join(os.getcwd(), 'sub_falcon', '_vendor'))
import capstone
so = sys.argv[1]; out = sys.argv[2]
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
byidx = {}; byval = {}
for j in range(dyn['size']//24):
    nm_,info,other,shndx,val,size = struct.unpack_from('<IBBHQQ', b, dyn['off']+j*24)
    nm = cs(strt['off']+nm_) if nm_ else ''; byidx[j] = nm
    if (info&0xf)==2 and shndx!=0 and size: byval.setdefault(val, nm)
plt = [s for s in secs if s['name']=='.plt'][0]; rp = [s for s in secs if s['name']=='.rela.plt'][0]
slots = []
for o in range(rp['off'], rp['off']+rp['size'], 24):
    r_off, r_info, r_add = struct.unpack_from('<QQq', b, o); slots.append(byidx.get(r_info>>32, ''))
pbase = plt['addr']+32
for i in range(min((plt['size']-32)//16, len(slots))):
    if slots[i]: byval.setdefault(pbase+i*16, slots[i])
def v2o(va):
    for s in secs:
        if s['addr'] and s['typ']!=8 and s['addr'] <= va < s['addr']+s['size']: return s['off']+va-s['addr']
    return None
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM); md.detail = True
funcs = [
 ('JSNavigator::init', 0x33af20, 0x244),
 ('JSNavigatorHandler::wrap_navToApp', 0x33b2f0, 0x584),
 ('JSNavigatorHandler::wrap_navToPage', 0x33b880, 0x6ec),
 ('JSNavigatorHandler::wrap_closePageById', 0x33bf70, 0x548),
 ('JSNavigatorHandler::wrap_closePageByName', 0x33c4c0, 0x524),
 ('JSNavigatorHandler::wrap_closeApp', 0x33c9f0, 0xa58),
]
NOISE = ('_ZNSt', '_ZdlPv', '_Znwm', 'memmove', 'memcpy', 'memset', 'memcmp', 'strlen', '__stack_chk_fail', '_Unwind', 'jquick_atomic', 'YLog_print')
lines = []
for lab, va, sz in funcs:
    lines.append('### %s @0x%x size=%d' % (lab, va, sz))
    o = v2o(va); pages = {}; seen = []
    for ins in md.disasm(b[o:o+sz], va):
        m = ins.mnemonic; ops = ins.operands
        if m == 'adrp': pages[ops[0].reg] = ops[1].imm
        elif m == 'bl':
            nm = byval.get(ops[0].imm, '')
            if nm and not any(x in nm for x in NOISE) and nm not in seen: seen.append(nm)
        elif m in ('add','adds') and len(ops)==3 and ops[1].type==capstone.arm64.ARM64_OP_REG and ops[2].type==capstone.arm64.ARM64_OP_IMM:
            base = pages.get(ops[1].reg)
            if base is not None:
                t = base+ops[2].imm; oo = v2o(t)
                if oo and b[oo-1]==0 and 32<=b[oo]<127:
                    e = b.find(b'\x00', oo, oo+120); s = b[oo:e].decode('utf-8','replace')
                    if all(32<=ord(c)<127 for c in s) and ('str:' not in ' '.join(seen)): seen.append('str:' + s)
            pages.pop(ops[0].reg, None)
        elif ops and ops[0].type==capstone.arm64.ARM64_OP_REG and m not in ('cmp','tst','str','stp','strb','strh','strd','ldr','ldrb','ldrh'):
            pages.pop(ops[0].reg, None)
    for s in seen: lines.append('  ' + s)
    lines.append('')
open(out, 'w', encoding='utf-8').write('\n'.join(lines)+'\n')
print('wrote', out)