#!/usr/bin/env python3
# L7-03: read-only AArch64 disassembly of env-switch resolver functions in rootfs_x
# Requires: python3 + capstone 5.x on the analyst host. Nothing is written on target.
# Usage: ssh ... 'python3 -' < disasm_env_switch.py > disasm_env_switch.txt
import os, sys, struct, hashlib, zipfile, re
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM, CS_AC_READ, CS_AC_WRITE
from capstone.arm64 import ARM64_OP_REG, ARM64_OP_IMM, ARM64_OP_MEM, ARM64_REG_X16, ARM64_REG_X17

ROOT = os.environ.get('ROOTFS_X') or os.path.join(os.path.expanduser('~'), 'ydpen', 'data', 'rootfs_x')
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = True

def u(fmt, data, off): return struct.unpack_from(fmt, data, off)

class Elf:
    def __init__(self, data):
        self.data = data
        h = u('<16sHHIQQQIHHHHHH', data, 0)
        # h indices: 0 ident,1 type,2 machine,3 version,4 entry,5 phoff,6 shoff,7 flags,8 ehsize,9 phentsize,10 phnum,11 shentsize,12 shnum,13 shstrndx
        self.shoff=h[6]; self.shentsize=h[11]; self.shnum=h[12]; self.shstrndx=h[13]
        self.secs=[]
        for i in range(self.shnum):
            o=self.shoff+i*self.shentsize
            s=u('<IIQQQQIIQQ', data, o)
            self.secs.append(dict(name_off=s[0], type=s[1], flags=s[2], addr=s[3], off=s[4], size=s[5], link=s[6], info=s[7], align=s[8], entsize=s[9]))
        shstr=self.secs[self.shstrndx]
        for s in self.secs:
            s['name']=self.cstr(s['name_off'], shstr['off'], shstr['size'])
        self.dynsym=[]; self.dynstr=b''
        for s in self.secs:
            if s['type']==11:
                self.dynstr=self.data[self.secs[s['link']]['off']:self.secs[s['link']]['off']+self.secs[s['link']]['size']]
                for j in range(s['size']//24):
                    e=u('<IBBHQQ', data, s['off']+j*24)
                    nm=self.cstr(e[0], self.secs[s['link']]['off'], self.secs[s['link']]['size'])
                    self.dynsym.append(dict(name=nm, value=e[4], size=e[5], info=e[1], shndx=e[3]))
    def cstr(self, off, base=None, size=None):
        if base is not None:
            b=self.data[base+off:base+size]
        else:
            b=self.data[off:]
        z=b.find(b'\x00')
        return b[:z if z>=0 else 64].decode('utf-8','replace')
    def va2off(self, va):
        for s in self.secs:
            if s['addr'] and s['type']!=8 and s['addr']<=va<s['addr']+s['size']:
                return s['off']+(va-s['addr'])
        return None
    def readstr(self, va, maxlen=80):
        o=self.va2off(va)
        if o is None: return None
        b=self.data[o:o+maxlen]
        z=b.find(b'\x00')
        if z<3: return None
        b=b[:z]
        if not all(32<=c<127 for c in b): return None
        return b.decode('ascii','replace')

def build_plt(elf, md):
    got2name={}
    for s in elf.secs:
        if s['type']==4 and s['entsize']>=24:
            for j in range(s['size']//24):
                r_off, r_info, r_add = u('<QQq', elf.data, s['off']+j*24)
                idx=r_info>>32
                if idx==0: continue
                nm=elf.dynsym[idx]['name'] if idx < len(elf.dynsym) else '?'
                got2name[r_off]=nm
    stubs={}
    plt=[s for s in elf.secs if s['name'] in ('.plt','.plt.sec','.plt.got')]
    for s in plt:
        code=elf.data[s['off']:s['off']+s['size']]
        regs={}
        for ins in md.disasm(code, s['addr']):
            ops=ins.operands
            if ins.mnemonic=='adrp' and len(ops)>=2 and ops[0].type==ARM64_OP_REG:
                regs[ops[0].reg]=ops[1].imm
            elif ins.mnemonic=='add' and len(ops)>=3 and ops[0].type==ARM64_OP_REG and ops[1].type==ARM64_OP_REG and ops[2].type==ARM64_OP_IMM:
                regs[ops[0].reg]=regs.get(ops[1].reg,0)+ops[2].imm
            elif ins.mnemonic=='ldr' and len(ops)>=2 and ops[1].type==ARM64_OP_MEM:
                base=ops[1].mem.base; disp=ops[1].mem.disp
                addr=regs.get(base,0)+disp
                if addr in got2name: stubs[(ins.address-4) & ~3]=got2name[addr]
            elif ins.mnemonic in ('br','b') and len(ops)>=1 and ops[0].type==ARM64_OP_REG and getattr(ops[0],'reg',None) in regs:
                pass
    return stubs

def disasm_symbol(elf, sym, out, stubs):
    va=sym['value']; size=sym['size']
    off=elf.va2off(va)
    if off is None or size==0 or size>20000:
        out.append('SKIP %s va=0x%x size=%d' % (sym['name'], va, size)); return
    code=elf.data[off:off+size]
    out.append('-- SYMBOL %s va=0x%x size=%d' % (sym['name'], va, size))
    regs={}
    for ins in md.disasm(code, va):
        note=[]
        ops=ins.operands
        if ins.mnemonic=='bl' and len(ops)==1 and ops[0].type==ARM64_OP_IMM:
            t=ops[0].imm
            if t in stubs: note.append('-> '+stubs[t])
        if ins.mnemonic=='adrp' and len(ops)>=2 and ops[0].type==ARM64_OP_REG:
            regs[ops[0].reg]=ops[1].imm
        elif ins.mnemonic=='add' and len(ops)>=3 and ops[0].type==ARM64_OP_REG and ops[1].type==ARM64_OP_REG and ops[2].type==ARM64_OP_IMM:
            v=regs.get(ops[1].reg)
            if v is not None:
                v+=ops[2].imm; regs[ops[0].reg]=v
                s=elf.readstr(v)
                if s: note.append('"'+s+'"')
        elif ins.mnemonic=='ldr' and len(ops)>=2 and ops[0].type==ARM64_OP_REG and ops[1].type==ARM64_OP_MEM:
            v=regs.get(ops[1].mem.base)
            if v is not None:
                v+=ops[1].mem.disp; regs[ops[0].reg]=v
                s=elf.readstr(v)
                if s: note.append('"'+s+'"')
        elif ins.mnemonic=='adr' and len(ops)>=2 and ops[0].type==ARM64_OP_REG:
            s=elf.readstr(ops[1].imm)
            if s: note.append('"'+s+'"')
        elif len(ops)>=1 and ops[0].type==ARM64_OP_REG and ins.mnemonic not in ('stp','str','stur','cmp','cbz','cbnz','tst'):
            regs.pop(ops[0].reg, None)
        line='0x%x:  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)
        if note: line += '   ; ' + ' ; '.join(note)
        out.append(line)

def load_bytes(spec):
    if spec.startswith('amr:'):
        appid, member = spec[4:].split('!',1)
        p=None
        for base in ('oem/secondary/etc/miniapp/resources/presetpkgs','etc/miniapp/resources/presetpkgs'):
            q=os.path.join(ROOT, base, appid+'.amr')
            if os.path.exists(q): p=q; break
        z=zipfile.ZipFile(p)
        return z.read(member), os.path.relpath(p, ROOT)+'!'+member
    p=os.path.join(ROOT, spec)
    return open(p,'rb').read(), spec

TARGETS = [
 ('oem/YoudaoDictPen/output/libs/libyddal_base_core.so', [b'usingTestUrl', b'usingDevUrl', b'YEnvironment8contains', b'YEnvironment5value', b'YEnvironment8setValue']),
 ('etc/miniapp/jsapis/libjsapi_export_core.so', [b'isUsingTestMode']),
 ('amr:8001730445555047!libs/arm64-orange/libbusiness_mathbook.so', [b'shouldUseTestServer', b'getMathBookTestUrl', b'formatMathBookUrl']),
 ('oem/YoudaoDictPen/output/libs/libyddal_business_core.so', [b'usingTestUrl', b'usingDevUrl']),
]
out=[]
for spec, pats in TARGETS:
    data, label = load_bytes(spec)
    out.append('==== %s sha256=%s bytes=%d' % (label, hashlib.sha256(data).hexdigest(), len(data)))
    try:
        elf=Elf(data); stubs=build_plt(elf, md)
    except Exception as e:
        out.append('ELF parse error: %r' % (e,)); continue
    if stubs:
        interesting=[v for v in sorted(set(stubs.values())) if any(k in v.lower() for k in ('getenv','environ','fopen','open','stat','access','read','using','test','config'))]
        out.append('PLT interesting: ' + ', '.join(interesting[:60]))
    hits=[s for s in elf.dynsym if any(p in s['name'].encode() for p in pats) and s['value'] and s['size']]
    if not hits: out.append('NO MATCHING DEFINED SYMBOL')
    for s in hits[:8]:
        try: disasm_symbol(elf, s, out, stubs)
        except Exception as e: out.append('disasm error %s: %r' % (s['name'], e))

sys.stdout.write('\n'.join(out))