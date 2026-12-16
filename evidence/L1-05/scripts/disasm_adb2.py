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
            nm,ty,fl,ad,off,sz,lk,inf,al,es=struct.unpack_from('<IIQQQQIIQQ',e,o); self.sh.append(dict(name=nm,off=off,addr=ad,size=sz,entsize=es,type=ty))
        so=self.sh[self.e_shstrndx]['off']; self.secs={}
        for s in self.sh:
            end=e.index(b'\x00',so+s['name']); s['sname']=e[so+s['name']:end].decode(); self.secs[s['sname']]=s
    def v2o(self,v):
        for t,o,va,fs in self.ph:
            if t==1 and va<=v<va+fs: return o+(v-va)
        for s in self.sh:
            if s['addr']<=v<s['addr']+s['size'] and s['type']!=8: return s['off']+(v-s['addr'])
        return None
    def cstr(self,v):
        o=self.v2o(v)
        if o is None: return None
        e=self.b.find(b'\x00',o,o+200)
        if e<0: return None
        r=self.b[o:e]
        if r and all(32<=c<127 or c in (9,10,13) for c in r): return r.decode()
        return None
    def syms(self):
        out=[]; d=self.secs.get('.dynsym'); ds=self.secs.get('.dynstr')
        if not d: return out
        for i in range(d['size']//24):
            o=d['off']+i*24; n,info,oth,ix,val,sz=struct.unpack_from('<IBBHQQ',self.b,o)
            e=self.b.index(b'\x00',ds['off']+n); out.append((self.b[ds['off']+n:e].decode('utf-8','replace'),val,sz,ix))
        return out
    def pltmap(self):
        m={}; plt=self.secs.get('.plt'); rela=self.secs.get('.rela.plt'); sy=self.syms()
        for i in range(rela['size']//24):
            o=rela['off']+i*24; ro,ri,ra=struct.unpack_from('<QQq',self.b,o)
            m[plt['addr']+0x20+16*i]=sy[ri>>32][0]
        return m
def dis(el,plt,md,name,addr,size,show_str=True):
    off=el.v2o(addr); code=el.b[off:off+size]
    print('---- %s @0x%x size=%d'%(name,addr,size))
    regs={}
    for ins in md.disasm(code,addr):
        note=''
        if show_str:
            if ins.mnemonic=='adrp':
                try: regs[ins.operands[0].reg]=ins.operands[1].imm
                except: pass
            elif ins.mnemonic=='add' and len(ins.operands)==3:
                try:
                    if ins.operands[1].reg in regs:
                        va=regs[ins.operands[1].reg]+ins.operands[2].imm; s=el.cstr(va)
                        if s: note='  ; "%s"'%s[:90]
                except: pass
        if ins.mnemonic in ('bl','b') and ins.operands and ins.operands[0].type==2:
            t=ins.operands[0].imm
            if t in plt: note+='  ; PLT '+plt[t]
        print('  0x%x: %-7s %s%s'%(ins.address,ins.mnemonic,ins.op_str,note))
R='/home/ydpen/ydpen/data/rootfs_x'
md=Cs(CS_ARCH_ARM64,CS_MODE_ARM); md.detail=True
core=ELF(R+'/etc/miniapp/jsapis/libjsapi_export_core.so'); cp=core.pltmap()
print('==== libjsapi_export_core.so')
dis(core,cp,md,'JSystemInfoProxy::getAdbEnable',0xd2de8,44)
dis(core,cp,md,'JSystemInfoProxy::setAdbEnable',0xd3054,240)
bc=ELF(R+'/oem/YoudaoDictPen/output/libs/libyddal_business_core.so'); bp=bc.pltmap()
print('==== libyddal_business_core.so')
dis(bc,bp,md,'YSystemInfoModule::getAdbEnable',0x12c310,8)
dis(bc,bp,md,'YSystemInfoModulePrivate::getAdbEnable',0x12c0b4,8)
dis(bc,bp,md,'YSystemInfoModule::setAdbEnable',0x12df48,8)
dis(bc,bp,md,'Internal::getAdbEnableImpl? 0xad4d0',0xad4d0,120)
dis(bc,bp,md,'local 0x12bf30 (called with /tmp/.adbOn)',0x12bf30,96)
dis(bc,bp,md,'local 0xb3c00',0xb3c00,64)
dis(bc,bp,md,'local 0xae290',0xae290,96)
dis(bc,bp,md,'local 0xae820',0xae820,80)
dis(bc,bp,md,'local 0xb1180',0xb1180,96)
dis(bc,bp,md,'local 0xb19f0',0xb19f0,64)
