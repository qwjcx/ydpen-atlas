import json,sys
from elftools.elf.elffile import ELFFile
from capstone import Cs,CS_ARCH_ARM64,CS_MODE_LITTLE_ENDIAN
import sys; P=sys.argv[1] if len(sys.argv)>1 else 'rootfs_x/usr/lib/libfalcon.so'
data=open(P,'rb').read(); elf=ELFFile(open(P,'rb'))
seco=None; secr=None
for s in elf.iter_sections():
    if s.name=='.text': seco=(s['sh_addr'],s['sh_offset'],s['sh_size'])
    if s.name=='.rodata': secr=(s['sh_addr'],s['sh_offset'],s['sh_size'])
def foff(a):
    va,off,sz=seco
    return off+(a-va) if va<=a<va+sz else None
md=Cs(CS_ARCH_ARM64,CS_MODE_LITTLE_ENDIAN); md.detail=True
def win(start,end,addrs):
    code=data[foff(start):foff(start)+(end-start)]; ins=list(md.disasm(code,start))
    out={}
    for a in addrs:
        idx=[i for i,x in enumerate(ins) if x.address==a]
        if not idx: continue
        i=idx[0]; lo=max(0,i-16); hi=min(len(ins),i+12)
        out[hex(a)]=['0x%x: %s %s'%(x.address,x.mnemonic,x.op_str) for x in ins[lo:hi]]
    return out
out={}
out['verifyAmrContent']=win(0x620b00,0x620b00+1388,[0x620b44,0x620bdc,0x620c88,0x620d44,0x620f48])
out['processArchLibs']=win(0x620300,0x620300+1192,[0x620400,0x620444,0x620608,0x620664,0x62067c])
out['executeInstallPackage_extra']=win(0x6263b0,0x6263b0+3572,[0x626548,0x6267c0,0x626948,0x626b60,0x626bd8,0x626e40,0x626ef8])
print(json.dumps(out,ensure_ascii=True))
