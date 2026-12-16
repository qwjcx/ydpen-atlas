#!/usr/bin/env python3
# L7-02 re-check of YDALAPI::YHttpCommonParams::v110::signParams (AArch64).
# Requires capstone 5.x (pip install capstone); ELF parsing is stdlib-only.
# Output lists, per template instantiation, the rodata literals referenced and
# the imported calls resolved through .plt GOT relocations.
import sys, struct, hashlib, re, bisect
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_MEM, ARM64_OP_REG

path = sys.argv[1]
b = open(path, 'rb').read()
print('file_sha256', hashlib.sha256(b).hexdigest(), 'size', len(b))
e_shoff, = struct.unpack_from('<Q', b, 0x28)
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x3a)
secs = []
for i in range(e_shnum):
    f = struct.unpack_from('<IIQQQQIIQQ', b, e_shoff + i * e_shentsize)
    secs.append(dict(name_off=f[0], type=f[1], addr=f[3], off=f[4], size=f[5], link=f[6]))
shstr = secs[e_shstrndx]
for s in secs:
    n = shstr['off'] + s['name_off']
    s['name'] = b[n:b.index(b'\x00', n)].decode('latin1')
bn = {s['name']: s for s in secs}
text, rodata, plt = bn['.text'], bn['.rodata'], bn['.plt']

def va2off(va):
    for s in secs:
        if s['addr'] and s['addr'] <= va < s['addr'] + s['size'] and s['type'] != 8:
            return s['off'] + va - s['addr']
    return None

def cstr(va, maxlen=100):
    o = va2off(va)
    if o is None: return None
    e = b.find(b'\x00', o, o + maxlen)
    if e < 0: e = o + maxlen
    s = b[o:e]
    if not s or any(c < 32 or c > 126 for c in s): return None
    t = s.decode('latin1').replace('/data1/' + 'hardware/', '<BUILD_PATH>/')
    return re.sub(r'(ydsecret://[^ \t]*/sign/)(..)[ -~]+', r'\1\2****', t)

# --- dynsym ---
dynsym, dynstr, relaplt = bn['.dynsym'], bn['.dynstr'], bn['.rela.plt']
def symname(idx):
    st_name, = struct.unpack_from('<I', b, dynsym['off'] + idx * 24)
    p = dynstr['off'] + st_name
    return b[p:b.index(b'\x00', p)].decode('latin1')
nsym = dynsym['size'] // 24
syms = {}
for i in range(nsym):
    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', b, dynsym['off'] + i * 24)
    if st_name and st_size:
        syms[st_value] = (st_size, symname(i))

# --- resolve PLT stubs through GOT relocations ---
relbyoff = {}
for i in range(relaplt['size'] // 24):
    r_offset, r_info, _ = struct.unpack_from('<QQq', b, relaplt['off'] + i * 24)
    relbyoff[r_offset] = symname(r_info >> 32)
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN); md.detail = True
pages = {}; cur = None; stubmap = {}
for ins in md.disasm(b[plt['off']:plt['off'] + plt['size']], plt['addr']):
    m = ins.mnemonic; ops = ins.operands
    if m == 'adrp' and len(ops) == 2 and ops[1].type == ARM64_OP_IMM:
        pages[ops[0].reg] = ops[1].imm
    elif m == 'ldr' and len(ops) == 2 and ops[1].type == ARM64_OP_MEM and ops[1].mem.base in pages:
        a = pages[ops[1].mem.base] + ops[1].mem.disp
        if a in relbyoff: cur = relbyoff[a]
    elif m == 'br' and cur:
        stubmap[ins.address - 12] = cur; cur = None
print('plt_stubs_resolved', len(stubmap))

insts = sorted([(va, sz, nm) for va, (sz, nm) in syms.items() if 'v110signParams' in nm])
def label(nm):
    for k, v in (('cpr10Parameters', 'cpr::Parameters'), ('cpr9Multipart', 'cpr::Multipart'), ('cpr7Payload', 'cpr::Payload'),
                 ('St3map', 'std::map<string,string>'), ('St13unordered_map', 'std::unordered_map<string,string>')):
        if k in nm: return v
    return '?'
print('signParams_instances', len(insts))

KEY = ('getSNInfo', 'getTimestampWithMilliseconds', 'md5Hex', 'addParam', 'YSystemInfoModule')
def scan(va, size, verbose):
    code = b[text['off'] + va - text['addr']:][:size]
    pg = {}; events = []
    for ins in md.disasm(code, va):
        m = ins.mnemonic; ops = ins.operands
        if m == 'adrp' and len(ops) == 2 and ops[1].type == ARM64_OP_IMM:
            pg[ops[0].reg] = ops[1].imm
        elif m == 'add' and len(ops) == 3 and ops[1].type == ARM64_OP_REG and ops[2].type == ARM64_OP_IMM:
            base = ops[1].reg
            if base in pg:
                a = pg[base] + ops[2].imm
                if rodata['addr'] <= a < rodata['addr'] + rodata['size']:
                    s = cstr(a)
                    if s in ('deviceSn', 'keyid', 'mysticTime', 'key=', 'sign', 'pointParam', 'signSrc', 'signParams', 'md5', '='):
                        events.append((ins.address, 'lit', a, s))
        elif m == 'bl' and ops and ops[0].type == ARM64_OP_IMM:
            nm = stubmap.get(ops[0].imm)
            if nm and any(k in nm for k in KEY):
                events.append((ins.address, 'call', ops[0].imm, nm))
        elif m in ('mov', 'movz') and len(ops) == 2 and ops[1].type == ARM64_OP_IMM and ops[1].imm in (0x3d, 0x26):
            events.append((ins.address, 'imm', ops[1].imm, repr(chr(ops[1].imm))))
        if verbose and m in ('mov', 'movz') and len(ops) == 2 and ops[0].type == ARM64_OP_REG and ins.reg_name(ops[0].reg) in ('w1', 'x1') and ops[1].type == ARM64_OP_IMM and ops[1].imm in (0, 1):
            events.append((ins.address, 'arg1?', ins.reg_name(ops[0].reg), ops[1].imm))
    return events

print('--- per-instance summary ---')
results = {}
for va, sz, nm in insts:
    ev = scan(va, sz, False)
    lb = label(nm); results[lb] = (va, sz, nm, ev)
    lits = [e[3] for e in ev if e[1] == 'lit']
    calls = [re.sub(r'^_Z.*?StrUtils6md5Hex.*', 'StrUtils::md5Hex(...)', e[3]).split('(')[0] for e in ev if e[1] == 'call']
    imms = [e[3] for e in ev if e[1] == 'imm']
    print('%s va=0x%x size=%d' % (lb, va, sz))
    print('  literals_in_order: %s' % ' -> '.join(lits))
    print('  calls: %s' % ' | '.join(calls))
    print('  sep_imms: %s' % (' '.join(imms) or '-'))

print('--- annotated order (std::map instance) ---')
va, sz, nm, ev = results['std::map<string,string>']
for a, kind, val, txt in ev:
    if kind == 'lit': print('  0x%x  lit 0x%x %r' % (a, val, txt))
    elif kind == 'call': print('  0x%x  call %s' % (a, txt))
    else: print('  0x%x  imm %s' % (a, txt))

print('--- context around md5Hex call (std::map instance) ---')
code = b[text['off'] + va - text['addr']:][:sz]
ins_list = list(md.disasm(code, va))
for i, ins in enumerate(ins_list):
    if ins.mnemonic == 'bl' and stubmap.get(ins.operands[0].imm if ins.operands else 0) and 'md5Hex' in (stubmap.get(ins.operands[0].imm) or ''):
        for j in range(max(0, i - 8), min(len(ins_list), i + 3)):
            x = ins_list[j]
            print('  0x%x  %s %s' % (x.address, x.mnemonic, x.op_str))
        break