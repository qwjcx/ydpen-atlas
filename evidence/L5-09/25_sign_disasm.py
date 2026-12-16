#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""25_sign_disasm.py <raw .so> <symtargets.json> — 签名 key getter 的裸 AArch64 指令词与 ADRP 目标（无 capstone 的轻量核对）。"""
import sys, json, struct
b = open(sys.argv[1], 'rb').read(); syms = json.load(open(sys.argv[2], encoding='utf-8'))
for s in syms:
    v, n = s['value'], s['size']
    if n > 60 or 'Sign' not in s['name'] and 'fillHttpCommonParams' not in s['name']: continue
    print('=== %s v=0x%x size=%d' % (s['name'][:90], v, n))
    for off in range(0, n, 4):
        w, = struct.unpack_from('<I', b, v + off)
        op = w >> 24
        desc = ''
        if (w & 0x9f000000) == 0x90000000:  # ADRP
            immlo = (w >> 29) & 3; immhi = (w >> 5) & 0x7ffff
            imm = (immhi << 2) | immlo
            if imm & (1 << 20): imm -= (1 << 21)
            desc = 'ADRP x%d, page 0x%x' % (w & 31, (v & ~0xfff) + (imm << 12))
        elif (w & 0x7f800000) == 0x11000000 or (w & 0x7f800000) == 0x51000000:  # ADD/SUB imm
            imm12 = (w >> 10) & 4095; sh = (w >> 22) & 1
            desc = ('ADD' if (w & 0x40000000) == 0 else 'SUB') + ' x%d, x%d, #0x%x%s' % (w & 31, (w >> 5) & 31, imm12, '<<12' if sh else '')
        elif (w & 0xfc000000) == 0x14000000:  # B
            imm = w & 0x3ffffff
            if imm & (1 << 25): imm -= (1 << 26)
            desc = 'B 0x%x' % (v + off + imm * 4)
        elif (w & 0xff000010) == 0x54000000:  # B.cond
            print('   %3d %08x B.cond' % (off, w)); continue
        print('   %3d %08x %s' % (off, w, desc))