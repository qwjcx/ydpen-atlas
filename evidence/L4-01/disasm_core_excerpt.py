#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Read-only capstone excerpt for key JSAPI methods (run on server: python3 - < this < so_path).
# Prints resolved BL/B targets (defined symbols or PLT relocations) and approximate ADRP+ADD string refs.
# BL/B targets are exact; string-ref pairing is a heuristic and must be cross-checked against exact strings.
import sys, struct, re
try:
    from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
except Exception as e:
    print('capstone unavailable:', e); sys.exit(2)

SO = sys.argv[1] if len(sys.argv) > 1 else '/home/ydpen/ydpen/data/rootfs_x/etc/miniapp/jsapis/libjsapi_export_core.so'
TARGETS = [
    '_ZN16JSystemInfoProxy12setAdbEnableER22JQFunctionCallbackInfo',
    '_ZN16JSystemInfoProxy12getAdbEnableER22JQFunctionCallbackInfo',
    '_ZN17JSBrightnessProxy13setBrightnessER22JQFunctionCallbackInfo',
    '_ZN18JSSoundPlayerProxy4playER22JQFunctionCallbackInfo',
    '_ZN13JSGlobalProxy11getPlatformER22JQFunctionCallbackInfo',
    '_ZN11JSWifiProxy4openER22JQFunctionCallbackInfo',
    '_ZN11JSWifiProxy4scanER22JQFunctionCallbackInfo',
    '_ZN15JSStrUtilsProxy17guessTextLanguageER22JQFunctionCallbackInfo',
    'custom_init_jsapis',
    'custom_init_jsapi_core',
    'global_module_init_jsapis',
    'headCamera_module_init_jsapis',
    'systemInfo_module_init_jsapis',
]
b = open(SO, 'rb').read()
if b[:4] != b'\x7fELF': raise SystemExit('not ELF')
e_shoff, = struct.unpack_from('<Q', b, 0x28)
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x3A)
secs = []
for i in range(e_shnum):
    o = e_shoff + i * e_shentsize
    sh = struct.unpack_from('<IIQQQQIIQQ', b, o)
    secs.append({'name_off': sh[0], 'type': sh[1], 'flags': sh[2], 'addr': sh[3], 'offset': sh[4], 'size': sh[5], 'link': sh[6], 'entsize': sh[9]})
shstr = secs[e_shstrndx]
def cstr(off):
    e = b.find(b'\x00', off); return b[off:e].decode('latin1', 'replace') if e >= 0 else ''
for s in secs: s['name'] = cstr(shstr['offset'] + s['name_off'])
by = {s['name']: s for s in secs}
dynsym = by['.dynsym']; dynstr = by['.dynstr']; plt = by['.plt']; relaplt = by['.rela.plt']
sym_by_name = {}
for i in range(dynsym['size'] // 24):
    o = dynsym['offset'] + i * 24
    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', b, o)
    nm = cstr(dynstr['offset'] + st_name) if st_name else ''
    sym_by_name[nm] = (st_value, st_size, st_shndx)
addr_to_sym = {}
for nm, (v, sz, ix) in sym_by_name.items():
    if ix != 0 and v: addr_to_sym.setdefault(v, nm)
rela_by_got = {}
for i in range(relaplt['size'] // 24):
    o = relaplt['offset'] + i * 24
    r_offset, r_info, r_addend = struct.unpack_from('<QQq', b, o)
    symi = r_info >> 32
    o2 = dynsym['offset'] + symi * 24
    st_name, = struct.unpack_from('<I', b, o2)
    rela_by_got[r_offset] = cstr(dynstr['offset'] + st_name) if st_name else '?'
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM); md.detail = True
print('# capstone 5.0.7; calls exact; ADRP+ADD string refs approximate (heuristic pairing)')
# map every 16-byte PLT slot to its relocation symbol via the ldr-got pattern
plt_map = {}
for a in range(plt['addr'], plt['addr'] + plt['size'], 16):
    off = plt['offset'] + (a - plt['addr'])
    ins = list(md.disasm(b[off:off+16], a))
    if len(ins) < 2: continue
    i0, i1 = ins[0], ins[1]
    if i0.mnemonic != 'adrp' or i1.mnemonic != 'ldr': continue
    # ldr x17, [x16, #imm] -> compute GOT slot
    m = re.search(r'\[x16, #(0x[0-9a-f]+|\d+)\]', i1.op_str)
    if not m: continue
    try:
        page = int(re.search(r'#(-?0x[0-9a-f]+)', i0.op_str).group(1), 16)
    except Exception:
        continue
    base = page  # capstone prints the absolute ADRP page target
    got = base + int(m.group(1), 0)
    nm = rela_by_got.get(got)
    if nm: plt_map[a] = nm
ro = by.get('.rodata')
def ro_str(addr):
    if not ro or not (ro['addr'] <= addr < ro['addr'] + ro['size']): return None
    off = ro['offset'] + (addr - ro['addr'])
    s = cstr(off)
    if 3 <= len(s) <= 120 and all(32 <= ord(ch) < 127 for ch in s) and '/' not in s and '\\' not in s:
        return s
    return None
def resolve(t):
    if t is None: return None
    if t in plt_map: return plt_map[t] + '@plt'
    if t in addr_to_sym: return addr_to_sym[t]
    # nearest preceding defined symbol if within 16 bytes
    for d in range(1, 17):
        if t - d in addr_to_sym: return addr_to_sym[t-d] + '+%d' % d
    return '0x%x' % t
for tname in TARGETS:
    if tname not in sym_by_name:
        print('## MISSING', tname); continue
    v, sz, ix = sym_by_name[tname]
    print('## %s | 0x%x | size=%d' % (tname, v, sz))
    off = None
    for s in secs:
        if s['addr'] <= v < s['addr'] + s['size'] and s['flags'] & 4:
            off = s['offset'] + (v - s['addr']); break
    if off is None:
        print('  (no executable section mapping)'); continue
    insns = list(md.disasm(b[off:off+sz], v))
    calls = []; strings = []; last_adrp = None
    for ins in insns:
        if ins.mnemonic == 'bl':
            tgt = ins.operands[0].imm
            calls.append('0x%x: bl -> %s' % (ins.address, resolve(tgt)))
            last_adrp = None
        elif ins.mnemonic in ('b',):
            tgt = ins.operands[0].imm
            if not (v <= tgt < v + sz):
                calls.append('0x%x: b  -> %s' % (ins.address, resolve(tgt)))
            last_adrp = None
        elif ins.mnemonic == 'adrp':
            last_adrp = ins
        elif ins.mnemonic == 'add' and last_adrp is not None:
            try:
                page = int(re.search(r'#(-?0x[0-9a-f]+)', last_adrp.op_str).group(1), 16)
                imm = int(re.search(r'#(0x[0-9a-f]+|\d+)$', ins.op_str).group(1), 0)
                s = ro_str(page + imm)  # capstone prints the absolute ADRP page target
                if s: strings.append('0x%x: str %r' % (ins.address, s))
            except Exception:
                pass
            last_adrp = None
        else:
            if ins.mnemonic not in ('nop',): last_adrp = None
    print('  insns=%d calls=%d' % (len(insns), len(calls)))
    for x in calls: print('  ' + x)
    for x in strings[:18]: print('  ' + x)
