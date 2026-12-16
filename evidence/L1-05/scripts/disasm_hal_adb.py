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
            nm,ty,fl,ad,off,sz,lk,inf,al,es=struct.unpack_from('<IIQQQQIIQQ',e,o); self.sh.append(dict(name=nm,off=off,addr=ad,size=sz,link=lk,type=ty))
        so=self.sh[self.e_shstrndx]['off']; self.secs={}
        for s in self.sh:
            end=e.index(b'\x00',so+s['name']); s['sname']=e[so+s['name']:end].decode(); self.secs[s['sname']]=s
    def v2o(self,v):
        for t,o,va,fs in self.ph:
            if t==1 and va<=v<va+fs: return o+(v-va)
        for s in self.sh:
            if s['type']!=8 and s['addr']<=v<s['addr']+s['size']: return s['off']+(v-s['addr'])
        return None
    def cstr(self,v):
        o=self.v2o(v)
        if o is None: return None
        e=self.b.find(b'\x00',o,o+260)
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
def show(path,items):
    el=ELF(path); md=Cs(CS_ARCH_ARM64,CS_MODE_ARM); md.detail=True; plt=el.pltmap()
    print('==== '+path.split('rootfs_x/')[-1])
    for name,addr,size in items:
        print('---- %s @0x%x size=%d'%(name,addr,size))
        off=el.v2o(addr); regs={}
        for ins in md.disasm(el.b[off:off+size],addr):
            note=''
            if ins.mnemonic=='adrp':
                try: regs[ins.operands[0].reg]=ins.operands[1].imm
                except: pass
            elif ins.mnemonic=='add' and len(ins.operands)==3:
                try:
                    if ins.operands[1].reg in regs:
                        s=el.cstr(regs[ins.operands[1].reg]+ins.operands[2].imm)
                        if s: note='  ; "%s"'%s[:130]
                except: pass
            if ins.mnemonic in ('bl','b') and ins.operands and ins.operands[0].type==2:
                t=ins.operands[0].imm
                if t in plt: note+='  ; PLT '+plt[t]
            print('  0x%x: %-7s %s%s'%(ins.address,ins.mnemonic,ins.op_str,note))
        print()
R='/home/ydpen/ydpen/data/rootfs_x'
show(R+'/usr/lib/libydhal_base.so',[('youdao_set_adb',0x2d84,500)])
show(R+'/oem/YoudaoDictPen/output/libs/libyddal_adapter_core.so',[
 ('YSystemInfoAdapter::setAdbStatus',0x4f268,8),
 ('YSystemInfoAdapterPrivate::setAdbStatus',0x4f11c,332),
])
