#!/usr/bin/env python3
import struct
from capstone import *
class ELF:
    def __init__(self,path):
        self.b=open(path,'rb').read(); e=self.b
        self.e_phoff,self.e_shoff=struct.unpack_from('<QQ',e,32)
        self.e_phentsize,self.e_phnum,self.e_shentsize,self.e_shnum,self.e_shstrndx=struct.unpack_from('<HHHHH',e,54)
        self.ph=[]
        for i in range(self.e_phnum):
            o=self.e_phoff+i*self.e_phentsize
            t,fl,off,va,pa,fs,ms,al=struct.unpack_from('<IIQQQQQQ',e,o); self.ph.append((t,off,va,fs))
        self.sh=[]
        for i in range(self.e_shnum):
            o=self.e_shoff+i*self.e_shentsize
            nm,ty,fl,ad,off,sz,lk,inf,al,es=struct.unpack_from('<IIQQQQIIQQ',e,o); self.sh.append(dict(name=nm,off=off,addr=ad,size=sz,link=lk,entsize=es,type=ty))
        so=self.sh[self.e_shstrndx]['off']; self.secs={}
        for s in self.sh:
            end=e.index(b'\x00',so+s['name']); s['sname']=e[so+s['name']:end].decode(); self.secs[s['sname']]=s
    def v2o(self,v):
        for t,o,va,fs in self.ph:
            if t==1 and va<=v<va+fs: return o+(v-va)
        return None
    def syms(self):
        out={}; d=self.secs['.dynsym']; ds=self.secs['.dynstr']
        for i in range(d['size']//24):
            o=d['off']+i*24; n,info,oth,ix,val,sz=struct.unpack_from('<IBBHQQ',self.b,o)
            e=self.b.index(b'\x00',ds['off']+n); out[i]=(self.b[ds['off']+n:e].decode('utf-8','replace'),val,sz,ix)
        return out
    def relocs(self):
        m={}; sy=self.syms()
        for sec in ('.rela.dyn','.rela.plt'):
            s=self.secs.get(sec)
            if not s: continue
            for i in range(s['size']//24):
                o=s['off']+i*24; ro,ri,ra=struct.unpack_from('<QQq',self.b,o)
                m[ro]=(sy.get(ri>>32,('?',))[0], ra)
        return m
R='/home/ydpen/ydpen/data/rootfs_x'
bc=ELF(R+'/oem/YoudaoDictPen/output/libs/libyddal_business_core.so')
rel=bc.relocs(); md=Cs(CS_ARCH_ARM64,CS_MODE_ARM); md.detail=True
def resolve(addr):
    o=bc.v2o(addr); code=bc.b[o:o+16]
    ins=list(md.disasm(code,addr))
    if len(ins)>=3 and ins[0].mnemonic=='adrp' and ins[1].mnemonic=='ldr':
        page=ins[0].operands[1].imm
        # ldr x17,[x16,#imm]
        off=ins[1].operands[1].mem.disp if ins[1].operands[1].type==3 else 0
        slot=page+off
        name,addend=rel.get(slot,('<no-reloc@0x%x>'%slot,0))
        print('  stub 0x%x -> GOT 0x%x -> %s'%(addr,slot,name))
    else:
        print('  addr 0x%x is a real function: %s %s'%(addr,ins[0].mnemonic,ins[0].op_str))
for a in (0xadff0,0xb3c00,0xae290,0xb1180,0xb19f0,0xae820,0x12bf30,0xb1090,0xafc80,0x12bff8):
    resolve(a)
print('--- lookup by name: PLT stubs for key symbols')
for nm in ('_ZN7YDALAPI17YSystemInfoModule12getAdbEnableEv','_ZN7YDALAPI17YSystemInfoModule12setAdbEnableEi','_ZN7YDALAPI17YSystemInfoModule8InstanceEv'):
    for ro,(n,ra) in rel.items():
        if n==nm:
            # find adrp/ldr stub referencing ro
            print(' ',nm.split('17')[-1],'GOT slot 0x%x'%ro)
