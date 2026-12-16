#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""26_sign_const_shape.py <raw .so> <out_txt> — 签名 getter 引用常量的形态/长度（不输出原值）。"""
import sys, struct, re
path, ot = sys.argv[1], sys.argv[2]
b = open(path, 'rb').read()
import importlib.util, os
spec = importlib.util.spec_from_file_location('e', os.path.join(os.path.dirname(os.path.abspath(__file__)), '03_elf.py'))
_m = importlib.util.module_from_spec(spec); spec.loader.exec_module(_m)
_secs = _m.parse(path)['secs']
def v2o(v):
    for s in _secs:
        if s['addr'] and s['addr'] <= v < s['addr'] + s['size']:
            return s['offset'] + (v - s['addr'])
    return v
def s32(x):
    return x - (1 << 32) if x & 0x80000000 else x
def shape(addr, limit=512):
    o = v2o(addr)
    seg = b[o:o+limit]; z = seg.find(b'\x00'); s = seg if z < 0 else seg[:z]
    if len(s) < 4 or any(c < 0x20 or c >= 0x7f for c in s): return None
    t = s.decode('latin1');
    cls = 'hex' if re.match(r'^[0-9a-f]+$', t) else 'HEX' if re.match(r'^[0-9A-F]+$', t) else 'alnum' if re.match(r'^[A-Za-z0-9]+$', t) else 'other'
    return (len(s), cls, t[:2] + '****')
out = []
# (fn vaddr, name, lit_insn_off, second_add, call_off)
targets = [(0x81f6c, 'getHardwareCloudDiskSignKey', 4, 0x40, 32), (0x81fa0, 'getHardwareCloudDiskSignSecretkey', 4, 0x60, 32), (0x81fd8, 'getHardwareCloudDiskSignApolloKey', 8, 0, 28), (0x82008, 'getHardwareCloudDiskSignApolloSecretkey', 8, 0, 28)]
for v, nm, lo, add2, co in targets:
    w1, = struct.unpack_from('<I', b, v + lo); w2, = struct.unpack_from('<I', b, v + lo + 4)
    immlo = (w1 >> 29) & 3; immhi = (w1 >> 5) & 0x7ffff; imm = (immhi << 2) | immlo
    if imm & (1 << 20): imm -= (1 << 21)
    page = (v + lo) & ~0xfff
    ad = page + (imm << 12)
    addi = ((w2 >> 10) & 4095) << (12 if (w2 >> 22) & 1 else 0)
    lit = ad + addi + add2
    wc, = struct.unpack_from('<I', b, v + co)
    imm26 = wc & 0x3ffffff
    if imm26 & (1 << 25): imm26 -= (1 << 26)
    callee = v + co + imm26 * 4
    out.append('%s: lit=0x%x callee=0x%x' % (nm, lit, callee))
    sh = shape(lit)
    out.append('   direct-as-cstr: %s' % (('len=%d cls=%s %s' % sh) if sh else 'not printable cstr'))
    # 视作 std::string 对象：ptr(8)+size(8)+buf
    lo = v2o(lit)
    p, sz, cap = struct.unpack_from('<QQQ', b, lo)
    if 0 < p < len(b) and 0 < sz <= 256 and sz < 1 << 20:
        sh2 = shape(p, sz + 1)
        out.append('   as-std::string-obj: ptr=0x%x size=%d %s' % (p, sz, ('cls=%s %s' % (sh2[1], sh2[2])) if sh2 else 'data-not-printable'))
    else:
        out.append('   as-std::string-obj: no (p=0x%x sz=%d cap=0x%x)' % (p, sz, cap))
open(ot, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('\n'.join(out))