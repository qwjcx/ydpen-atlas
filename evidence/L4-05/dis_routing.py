#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Curated Capstone disassembly excerpts for libfalcon routing/page-stack analysis."""
import struct, sys, os, bisect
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
def dump(a, sz, lab):
    lines.append('===== %s @0x%x (0x%x bytes)' % (lab, a, sz))
    o = v2o(a)
    if o is None: lines.append('  (no section)'); return
    pages = {}
    for ins in md.disasm(b[o:o+sz], a):
        m = ins.mnemonic; ops = ins.operands; extra = ''
        if m == 'adrp': pages[ops[0].reg] = ops[1].imm
        if m in ('bl','b') and ops and ops[0].type == capstone.arm64.ARM64_OP_IMM:
            extra = '  ; ' + byval.get(ops[0].imm, '0x%x' % ops[0].imm)
        elif m in ('add','adds') and len(ops)==3 and ops[1].type==capstone.arm64.ARM64_OP_REG and ops[2].type==capstone.arm64.ARM64_OP_IMM:
            base = pages.get(ops[1].reg)
            if base is not None:
                t = base+ops[2].imm; oo = v2o(t)
                if oo and b[oo-1]==0 and 32<=b[oo]<127:
                    e = b.find(b'\x00', oo, oo+160); s = b[oo:e].decode('utf-8','replace')
                    if all(32<=ord(c)<127 for c in s): extra = '  ; str %r' % s
            pages.pop(ops[0].reg, None)
        elif ops and ops[0].type==capstone.arm64.ARM64_OP_REG and m not in ('cmp','tst','str','stp','strb','strh','strd','ldr','ldrb','ldrh'):
            pages.pop(ops[0].reg, None)
        lines.append('  0x%x  %-6s %s%s' % (ins.address, m, ins.op_str, extra))
lines = []
dump(0x5e488c, 0x1f4, 'hidden URI handler (service form; refs arg0 must be falcon://{appid}/{serviceName} or {serviceName} @0x5e48f0)')
dump(0x5e4c00, 0x380, 'hidden URI handler (page form; refs arg0 must be falcon://{appid}/{pageName} or {pageName} @0x5e4dac)')
dump(0x5e5040, 0x1c0, 'hidden URI handler (service form 2 @0x5e509c)')
dump(0x33a5b0, 0x10, 'falcon::navToApp (thunk -> JQuick::startApp)')
dump(0x33a5c0, 0x40, 'falcon::navToPage (tail -> FalconApp::launchPage)')
dump(0x2e1b30, 0x10, 'FalconStack::startAppNotShowPage (w5=0 -> startAppInternal)')
dump(0x2e1b40, 0x10, 'FalconStack::startApp (w5=1 -> startAppInternal)')
dump(0x33af20, 0x244, 'JSNavigator::init')
dump(0x33b2f0, 0x584, 'JSNavigatorHandler::wrap_navToApp')
dump(0x33b880, 0x6ec, 'JSNavigatorHandler::wrap_navToPage')
dump(0x327720, 0x400, 'FalconApp::launchPage (head: default index / launchMode / appid set)')
dump(0x328360, 0x170, 'FalconApp::launchPage (multi-instance branch: MultiPage eldest)')
dump(0x323c60, 0x70, 'FalconApp::getCurrentPageName')
dump(0x324c30, 0x48, 'FalconApp::safeGetTopPage')
dump(0x324c80, 0x10, 'FalconApp::hasPage')
dump(0x323fe0, 0x278, 'FalconApp::popPage')
dump(0x324930, 0x15c, 'FalconApp::handleBackPress')
dump(0x320cb0, 0x40, 'last-page branch target (sets [app+0xfa]=1)')
dump(0x332a60, 0x1c, 'FalconPage::onBackPressed (loads [page+0x1c0], virtual call vtable+0x10)')
open(out, 'w', encoding='utf-8').write('\n'.join(lines)+'\n')
print('wrote', out, 'lines', len(lines))