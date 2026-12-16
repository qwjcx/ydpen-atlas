#!/usr/bin/env python3
"""Annotated aarch64 disassembly of one or more dynsym functions.
Resolves ADRP/ADD/LDR targets to .rodata strings and relocation symbol names."""
import sys, struct, json, re
import capstone as cs

class ELF:
    def __init__(self, path):
        self.data=open(path,'rb').read(); d=self.data
        self.e_shoff,=struct.unpack_from('<Q',d,0x28)
        e_shentsize,e_shnum,e_shstrndx=struct.unpack_from('<HHH',d,0x3a)
        secs=[]
        for i in range(e_shnum):
            off=self.e_shoff+i*e_shentsize
            name,typ,flags,addr,offset,size,link,info,align,entsize=struct.unpack_from('<IIQQQQIIQQ',d,off)
            secs.append(dict(name_off=name,typ=typ,flags=flags,addr=addr,offset=offset,size=size,link=link,entsize=entsize))
        shstr=secs[e_shstrndx]
        for s in secs:
            s['name']=self.cstr(shstr['offset']+s['name_off'])
        self.secs=secs; self.byname={s['name']:s for s in secs}
        # dynsym
        ds=self.byname['.dynsym']; dstr=self.byname['.dynstr']
        self.dynsyms=[]
        for k in range(ds['size']//(ds['entsize'] or 24)):
            off=ds['offset']+k*(ds['entsize'] or 24)
            nm,info,other,shndx,val,sz=struct.unpack_from('<IBBHQQ',d,off)
            self.dynsyms.append(dict(name=self.cstr(dstr['offset']+nm) if nm else '',info=info,shndx=shndx,value=val,size=sz))
        self.sym_by_val={ (s['value'],s['size']):s for s in self.dynsyms if s['name'] and s['shndx']!=0 }
        # relocations
        self.relocs={}
        for s in secs:
            if s['typ'] != 4: continue
            for o in range(s['offset'], s['offset']+s['size'], 24):
                r_offset,r_info,r_addend=struct.unpack_from('<QQq',d,o)
                si=r_info>>32; rt=r_info&0xffffffff
                sym=self.dynsyms[si]['name'] if si < len(self.dynsyms) else ''
                self.relocs[r_offset]=(sym,rt,r_addend,s['name'])
        # exec/rw ranges
        self.text=self.byname.get('.text'); self.rodata=[s for s in secs if s['name'] in ('.rodata','.rodata.str1.1','.rodata.str1.8','.dynstr')]
    def cstr(self,off):
        e=self.data.find(b'\x00',off); e = e if e>=0 else off+120
        return self.data[off:e].decode('utf-8','replace')
    def v2o(self,va):
        for s in self.secs:
            if s['addr'] and s['addr']<=va<s['addr']+s['size'] and s['typ']!=8: return s['offset']+(va-s['addr'])
        return None
    def string_at(self,va):
        if not any(s['addr']<=va<s['addr']+s['size'] for s in self.rodata): return None
        o=self.v2o(va)
        if o is None: return None
        c=self.data[o:o+200].split(b'\x00')[0]
        if len(c)<2: return None
        try: return c.decode('utf-8')
        except Exception: return None
    def func(self,name):
        for s in self.dynsyms:
            if s['name']==name and s['shndx']!=0: return s
        return None

def disasm_func(e, sym):
    md=cs.Cs(cs.CS_ARCH_ARM64, cs.CS_MODE_ARM); md.detail=True
    start=sym['value']; code=e.data[e.v2o(start):e.v2o(start)+sym['size']] if e.v2o(start) is not None else code
    code=e.data[e.v2o(start):e.v2o(start)+sym['size']]
    out=[]; regs={}
    for i in md.disasm(code, start):
        ann=[]; ops=i.operands; mn=i.mnemonic
        if mn=='adrp' and len(ops)>=2 and ops[0].type==cs.arm64.ARM64_OP_REG and ops[1].type==cs.arm64.ARM64_OP_IMM:
            regs[i.reg_name(ops[0].reg)]=ops[1].imm
        elif mn=='add' and len(ops)>=3 and ops[0].type==cs.arm64.ARM64_OP_REG and ops[1].type==cs.arm64.ARM64_OP_REG and ops[2].type==cs.arm64.ARM64_OP_IMM:
            b=i.reg_name(ops[1].reg)
            if b in regs:
                v=regs[b]+ops[2].imm; regs[i.reg_name(ops[0].reg)]=v
                s=e.string_at(v)
                if s: ann.append('STR@%x %r'%(v,s[:120]))
                if v in e.relocs: ann.append('RELOC %s'%e.relocs[v][0])
        elif mn in ('ldr','ldur') and len(ops)>=2 and ops[1].type==cs.arm64.ARM64_OP_MEM:
            b=i.reg_name(ops[1].mem.base); disp=ops[1].mem.disp
            if b in regs:
                v=regs[b]+disp
                if v in e.relocs: ann.append('GOT-> %s'%e.relocs[v][0])
                else:
                    s=e.string_at(v)
                    if s: ann.append('STR@%x %r'%(v,s[:120]))
        elif mn=='ldr' and len(ops)>=2 and ops[1].type==cs.arm64.ARM64_OP_REG and ops[1].reg in (cs.arm64.ARM64_REG_X0,):
            pass
        out.append('%x: %-8s %-40s %s'%(i.address, mn, i.op_str, ' ; '.join(ann)))
    return out

def main():
    path=sys.argv[1]; names=sys.argv[2:]
    e=ELF(path)
    for n in names:
        if n.startswith('@'):
            va,sz=n[1:].split(':'); s=dict(name=n,value=int(va,16),size=int(sz,16))
        else:
            s=e.func(n)
        print('==== %s @0x%x size=%d'%(n, s['value'], s['size']) if s else '==== %s NOT FOUND'%n)
        if not s: continue
        for ln in disasm_func(e,s): print(ln)

if __name__=='__main__': main()
