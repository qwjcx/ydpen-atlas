#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reverse edges: find functions whose BL targets a given symbol (resolved via .dynsym + PLT). Spec JSON = [[label, name_substring], ...]."""
import struct, sys, bisect, json
b = open(sys.argv[1], 'rb').read()
shoff = struct.unpack_from('<Q', b, 0x28)[0]; shes, shn, shstr = struct.unpack_from('<HHH', b, 0x3a)
secs = []
for i in range(shn):
    nm,typ,flags,addr,off,size,link,info,align,entsize = struct.unpack_from('<IIQQQQIIQQ', b, shoff+i*shes)
    secs.append(dict(nm=nm,typ=typ,addr=addr,off=off,size=size,link=link))
sh = secs[shstr]
def cs(o):
    e = b.find(b'\x00', o); return b[o:e].decode('utf-8','replace')
for s in secs: s['name'] = cs(sh['off']+s['nm'])
dyn = [s for s in secs if s['name']=='.dynsym'][0]; strt = secs[dyn['link']]
syms = []; byidx = {}; byval = {}
for j in range(dyn['size']//24):
    nm_,info,other,shndx,val,size = struct.unpack_from('<IBBHQQ', b, dyn['off']+j*24)
    nm = cs(strt['off']+nm_) if nm_ else ''; byidx[j] = nm
    if (info&0xf)==2 and shndx!=0 and size: syms.append((val,size,nm)); byval.setdefault(val, nm)
plt = [s for s in secs if s['name']=='.plt'][0]; rp = [s for s in secs if s['name']=='.rela.plt'][0]
slots = []
for o in range(rp['off'], rp['off']+rp['size'], 24):
    r_off, r_info, r_add = struct.unpack_from('<QQq', b, o); slots.append(byidx.get(r_info>>32, ''))
pbase = plt['addr']+32
for i in range(min((plt['size']-32)//16, len(slots))):
    if slots[i]: byval.setdefault(pbase+i*16, slots[i])
syms.sort(); starts = [s[0] for s in syms]
def owner(va):
    i = bisect.bisect_right(starts, va)-1
    if i >= 0 and syms[i][0] <= va < syms[i][0]+syms[i][1]: return syms[i][2]
    return '<hidden@0x%x>' % va
text = [s for s in secs if s['name']=='.text'][0]; data = b[text['off']:text['off']+text['size']]; base = text['addr']
targets = json.load(open(sys.argv[2], encoding='utf-8'))
wanted = {t[1]: t[0] for t in targets}
res = {t[0]: [] for t in targets}
for off in range(0, len(data)-4, 4):
    w = struct.unpack_from('<I', data, off)[0]
    if (w & 0xFC000000) != 0x94000000: continue
    imm = w & 0x03ffffff
    if imm & (1 << 25): imm -= (1 << 26)
    pc = base+off; t = pc+imm*4
    nm = byval.get(t, '')
    for key, lab in wanted.items():
        if key in nm: res[lab].append((pc, owner(pc)))
lines = []
for t in targets:
    lines.append('### %s [%s] callers=%d' % (t[0], t[1], len(res[t[0]])))
    seen = set()
    for pc, fn in res[t[0]]:
        if fn in seen: continue
        seen.add(fn); lines.append('   <- %s %s' % (hex(pc), fn))
open(sys.argv[3], 'w', encoding='utf-8').write('\n'.join(lines)+'\n')
print('wrote', sys.argv[3])