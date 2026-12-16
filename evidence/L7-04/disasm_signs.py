#!/usr/bin/env python3
# L7-04 AArch64 signing-function disassembly summary (capstone 5.x; pyelftools).
# Reads preset .amr members in memory; emits literals/calls/immediates, no raw bytes.
import sys, struct, hashlib, re, io, zipfile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_MEM, ARM64_OP_REG
ROOT = os.environ['ROOTFS_X']
PRESET = ROOT + '/oem/secondary/etc/miniapp/resources/presetpkgs'

def sanitize(t):
    t = re.sub(r'/data1/[^\s\"\']*', '<BUILD_PATH>', t)
    t = re.sub(r'<BUILD_PATH>[^\s\"\']*', '<BUILD_PATH>', t)
    t = re.sub(r'\bMEB[0-9A-Za-z]{6,}\b', '<SN>', t)
    t = re.sub(r'ydsecret://[^\s\"\']+', 'ydsecret://<REDACTED>', t)
    if re.fullmatch(r'[A-Za-z0-9@#!$%^&*+_.\-]{12,80}', t):
        cls = sum([bool(re.search(r'[A-Z]', t)), bool(re.search(r'[a-z]', t)), bool(re.search(r'[0-9]', t)), bool(re.search(r'[@#!$%^&*+]', t))])
        if cls >= 3: return '<REDACTED-CRED len=%d>' % len(t)
    return t

def analyze(label, data, names):
    print('=' * 70); print('TARGET', label, 'sha256', hashlib.sha256(data).hexdigest(), 'size', len(data))
    e_shoff, = struct.unpack_from('<Q', data, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', data, 0x3a)
    secs = []
    for i in range(e_shnum):
        f = struct.unpack_from('<IIQQQQIIQQ', data, e_shoff + i * e_shentsize)
        secs.append(dict(name_off=f[0], type=f[1], addr=f[3], off=f[4], size=f[5], link=f[6]))
    shstr = secs[e_shstrndx]
    for s in secs:
        n = shstr['off'] + s['name_off']; s['name'] = data[n:data.index(b'\x00', n)].decode('latin1')
    bn = {s['name']: s for s in secs}
    text = bn['.text']; rodata = bn.get('.rodata'); plt = bn.get('.plt') or bn.get('.plt.sec')
    def va2off(va):
        for s in secs:
            if s['addr'] and s['addr'] <= va < s['addr'] + s['size'] and s['type'] != 8: return s['off'] + va - s['addr']
        return None
    def cstr(va, maxlen=120):
        o = va2off(va)
        if o is None: return None
        e = data.find(b'\x00', o, o + maxlen)
        if e < 0: e = o + maxlen
        s = data[o:e]
        if not s or any(c < 32 or c > 126 for c in s): return None
        return sanitize(s.decode('latin1'))
    dynsym, dynstr = bn['.dynsym'], bn['.dynstr']
    def symname(idx):
        st_name, = struct.unpack_from('<I', data, dynsym['off'] + idx * 24); p = dynstr['off'] + st_name
        return data[p:data.index(b'\x00', p)].decode('latin1')
    nsym = dynsym['size'] // 24; syms = {}
    for i in range(nsym):
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', data, dynsym['off'] + i * 24)
        if st_name and st_size: syms[st_value] = (st_size, symname(i))
    relaplt = bn.get('.rela.plt')
    relbyoff = {}
    if relaplt:
        for i in range(relaplt['size'] // 24):
            r_offset, r_info, _ = struct.unpack_from('<QQq', data, relaplt['off'] + i * 24)
            relbyoff[r_offset] = symname(r_info >> 32)
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN); md.detail = True
    pages = {}; cur = None; stubmap = {}
    if plt:
        for ins in md.disasm(data[plt['off']:plt['off'] + plt['size']], plt['addr']):
            m = ins.mnemonic; ops = ins.operands
            if m == 'adrp' and len(ops) == 2 and ops[1].type == ARM64_OP_IMM: pages[ops[0].reg] = ops[1].imm
            elif m == 'ldr' and len(ops) == 2 and ops[1].type == ARM64_OP_MEM and ops[1].mem.base in pages:
                a = pages[ops[1].mem.base] + ops[1].mem.disp
                if a in relbyoff: cur = relbyoff[a]
            elif m == 'br' and cur: stubmap[ins.address - 12] = cur; cur = None
    def short(nm):
        if nm in stubmap.values(): return nm
        m = re.search(r'(md5Hex|sha256|SHA256|hmac|HMAC|to_string|getTimestampWithMilliseconds|getSNInfo|getDeviceSN|getDeviceInfo|getOsApp|addParam|Payload|append|find|substr|truncate|signOpenApiParams|initialRequestObj|PayloadSignParams|getHardwarePushSign)', nm)
        return m.group(1) if m else nm[:100]
    for target_name, (va, size, nm) in names.items():
        print('-' * 60); print('FUNC %s va=0x%x size=%d' % (target_name, va, size))
        code = data[text['off'] + va - text['addr']:][:size] if text['addr'] <= va < text['addr'] + text['size'] else data[va2off(va):va2off(va)+size]
        pg = {}; events = []
        for ins in md.disasm(code, va):
            m = ins.mnemonic; ops = ins.operands
            if m == 'adrp' and len(ops) == 2 and ops[1].type == ARM64_OP_IMM:
                pg[ops[0].reg] = ops[1].imm; continue
            if m == 'add' and len(ops) == 3 and ops[1].type == ARM64_OP_REG and ops[2].type == ARM64_OP_IMM:
                base = ops[1].reg
                if base in pg:
                    a = pg[base] + ops[2].imm; o = va2off(a)
                    if o is not None and rodata and rodata['addr'] <= a < rodata['addr'] + rodata['size']:
                        s = cstr(a)
                        if s: events.append((ins.address, 'lit', '0x%x' % a, s))
                continue
            if m == 'bl' and ops and ops[0].type == ARM64_OP_IMM:
                tgt = ops[0].imm; nmc = stubmap.get(tgt) or (syms.get(tgt, (0,None))[1])
                events.append((ins.address, 'call', '0x%x' % tgt, short(nmc) if nmc else '?'))
                continue
            if m in ('mov', 'movz', 'movk') and len(ops) == 2 and ops[1].type == ARM64_OP_IMM and ops[1].imm in (0x26, 0x3d, 0x2c, 0x10, 16, 32, 64, 0):
                events.append((ins.address, 'imm', repr(ops[1].imm), m))
        for a, kind, val, txt in events:
            print('  0x%x %-4s %s' % (a, kind, txt))

b = open(ROOT + '/oem/YoudaoDictPen/output/libs/libyddal_business.so', 'rb').read()
analyze('libyddal_business.so', b, {
  'YZhiyunSign::truncate': (0xfd2d4, 620, '_ZN7YDALAPI10YTTSPLAYER11YZhiyunSign8truncateERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEE'),
  'YZhiyunSign::signOpenApiParams': (0xfd540, 624, '_ZN7YDALAPI10YTTSPLAYER11YZhiyunSign17signOpenApiParamsERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES9_RSt3mapIS7_S7_St4lessIS7_ESaISt4pairIS8_S7_EEES9_'),
  'YZhiyunSign::initialRequestObj': (0xfd7b0, 368, '_ZN7YDALAPI10YTTSPLAYER11YZhiyunSign17initialRequestObjERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES9_S9_'),
})
z = zipfile.ZipFile(PRESET + '/8001671616562847.amr')
analyze('libbusiness_parentcontrol.so', z.read('libs/arm64-orange/libbusiness_parentcontrol.so'), {
  'YPARENTCONTROLCOMMON::PayloadSignParams': (0x24048, 2040, 'PayloadSignParams'),
  'YPARENTCONTROLCOMMON::getHardwarePushSignKey': (0x1f8e4, 164, 'getHardwarePushSignKey'),
  'YPARENTCONTROLCOMMON::getHardwarePushSignSecretkey': (0x1f988, 208, 'getHardwarePushSignSecretkey'),
})
