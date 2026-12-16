#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-05 xref_endpoints.py - 服务器端只读: 用 capstone 5.x 在 libbusiness_appstore.so 的 .text 中
找 ADRP+ADD 对 youdao 端点字符串的引用，并映射到最近的 .dynsym 函数。
用法(服务器): python3 xref_endpoints.py <8001657592345846.amr>"""
import sys, zipfile, struct, re, bisect
from collections import defaultdict
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN, CS_OP_IMM, CS_OP_REG

AMR = sys.argv[1] if len(sys.argv) > 1 else '/home/ydpen/ydpen/data/rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001657592345846.amr'
b = zipfile.ZipFile(AMR).read('libs/arm64-orange/libbusiness_appstore.so')
u16 = lambda o: struct.unpack_from('<H', b, o)[0]
u64 = lambda o: struct.unpack_from('<Q', b, o)[0]
e_shoff = u64(0x28); e_shentsize = u16(0x3A); e_shnum = u16(0x3C); e_shstrndx = u16(0x3E)
secs = []
for i in range(e_shnum):
    o = e_shoff + i * e_shentsize
    name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', b, o)
    secs.append(dict(nameoff=name, typ=typ, addr=addr, off=off, size=size, link=link, entsize=entsize))
shstr = secs[e_shstrndx]
for s in secs:
    e = b.index(b'\0', shstr['off'] + s['nameoff'])
    s['name'] = b[shstr['off'] + s['nameoff']:e].decode('latin1')
def sec_of(off):
    for s in secs:
        if s['off'] <= off < s['off'] + s['size'] and s['addr']: return s
text = [s for s in secs if s['name'] == '.text'][0]
dyn = [s for s in secs if s['typ'] == 11][0]; dstr = secs[dyn['link']]
syms = []
for k in range(dyn['size'] // dyn['entsize']):
    o = dyn['off'] + k * dyn['entsize']
    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', b, o)
    if (st_info & 0xf) == 2 and st_shndx != 0 and st_value and st_name:
        e = b.index(b'\0', dstr['off'] + st_name)
        syms.append((st_value, b[dstr['off'] + st_name:e].decode('latin1'), st_size))
syms.sort(); sva = [s[0] for s in syms]
def short(nm):
    if not nm.startswith('_ZN'): return nm
    i = 3; comps = []
    while i < len(nm) and nm[i] != 'E':
        j = i
        while j < len(nm) and nm[j].isdigit(): j += 1
        if j == i: break
        ln = int(nm[i:j]); comps.append(nm[j:j+ln]); i = j + ln
    return '::'.join(comps[-2:]) if len(comps) >= 2 else '::'.join(comps)
def func_of(a):
    i = bisect.bisect_right(sva, a) - 1
    return hex(a) if i < 0 else '%s+0x%x' % (short(syms[i][1]), a - syms[i][0])
strs = []; i = 0
while i < len(b):
    if 0x20 <= b[i] < 0x7f:
        j = i
        while j < len(b) and 0x20 <= b[j] < 0x7f: j += 1
        if j - i >= 6:
            s = sec_of(i)
            if s and s['name'] in ('.rodata', '.data.rel.ro', '.data'):
                strs.append((s['addr'] + (i - s['off']), b[i:j].decode('latin1')))
        i = j
    else: i += 1
want = re.compile(r'(youdao\.com|/front/|/hardware/|/oem/|local_packages|APPSTORE$)', re.I)
targets = {a: s for a, s in strs if want.search(s) and '/data1/' not in s and 'workspace' not in s}
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN); md.detail = True
last = {}; xrefs = []
for insn in md.disasm(b[text['off']:text['off'] + text['size']], text['addr']):
    if insn.mnemonic == 'adrp': last[insn.operands[0].reg] = insn.operands[1].imm
    elif insn.mnemonic == 'add' and len(insn.operands) == 3 and insn.operands[2].type == CS_OP_IMM and insn.operands[1].type == CS_OP_REG:
        rn = insn.operands[1].reg
        if rn in last:
            tgt = last[rn] + insn.operands[2].imm
            if tgt in targets: xrefs.append((insn.address, tgt))
by = defaultdict(list)
for a, t in xrefs: by[t].append(a)
print('targets=%d xrefs=%d' % (len(targets), len(xrefs)))
for t in sorted(by):
    print('XD %s' % targets[t])
    for a in sorted(set(by[t])): print('   0x%x  %s' % (a, func_of(a)))