import re, json, bisect
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_REG, ARM64_OP_IMM, ARM64_OP_MEM
import sys; P=sys.argv[1] if len(sys.argv)>1 else 'rootfs_x/usr/lib/libfalcon.so'
data=open(P,'rb').read()
elf=ELFFile(open(P,'rb'))
secs={}
for s in elf.iter_sections():
    if s['sh_type']!='SHT_NOBITS': secs[s.name]=(s['sh_addr'],s['sh_offset'],s['sh_size'])
def foff(a):
    for n,(va,off,sz) in secs.items():
        if va<=a<va+sz: return off+(a-va)
    return None
symtab=elf.get_section_by_name('.dynsym')
syms=[]; funcs=[]
for sym in symtab.iter_symbols():
    if sym['st_value']:
        syms.append((sym['st_value'],sym['st_size'],sym.name,sym['st_info']['type']))
        if sym['st_info']['type']=='STT_FUNC' and sym['st_size']:
            funcs.append((sym['st_value'],sym['st_value']+sym['st_size'],sym.name))
syms.sort(); funcs.sort()
fstarts=[x[0] for x in funcs]
def func_at(a):
    i=bisect.bisect_right(fstarts,a)-1
    if i>=0 and funcs[i][0]<=a<funcs[i][1]: return funcs[i]
    return None
def nearest(a):
    i=bisect.bisect_right([x[0] for x in syms],a)-1
    if i>=0: return syms[i][2]+('+0x%x'%(a-syms[i][0]) if a!=syms[i][0] else '')
    return None
ro=secs['.rodata']; rodata=data[ro[1]:ro[1]+ro[2]]
smap={ro[0]+m.start(): m.group().decode('ascii') for m in re.finditer(rb'[\x20-\x7e]{3,}',rodata)}
md=Cs(CS_ARCH_ARM64,CS_MODE_LITTLE_ENDIAN); md.detail=True
targets={
 'JQuick::IotPackageManager::verifyAmrContent':0x620b00,
 'JQuick::IotPackageManager::executeInstallPackage':0x6263b0,
 'JQuick::processArchLibs':0x620300,
 'JQuick::IotPackageManager::installPackageDirect':0x6271b0,
 'JQuick::IotPackageManager::installPackageSync':0x61f410,
 'pm::JSPackageManager::installPackage':0x62e420,
}
want_windows=('[PMS]md5 check failed.','manifest.json','[PMS]parse manifest.json failed.','[PMS]appid(%s) or version(%s) invalid.','[PMS]unzip amr failed.','[PMS]processArchLibs failed.','[PMS]%s md5 = %s, not equal describe md5 %s','[PMS]%s size = %d, not equal describe size %d','[PMS]%s not exist')
out={}
for name,a in targets.items():
    fs=func_at(a)
    if not fs: out[name]={'error':'no symbol'}; continue
    code=data[foff(fs[0]):foff(fs[0])+(fs[1]-fs[0])]
    ins=list(md.disasm(code,fs[0]))
    adrp={}; refs={}; calls=[]; rawbl=[]
    for idx,insn in enumerate(ins):
        if insn.mnemonic=='adrp' and len(insn.operands)>=2 and insn.operands[0].type==ARM64_OP_REG and insn.operands[1].type==ARM64_OP_IMM:
            adrp[insn.reg_name(insn.operands[0].reg)]=insn.operands[1].imm
        elif insn.mnemonic in ('add','ldr') and len(insn.operands)>=2:
            base=None; disp=0
            if insn.operands[1].type==ARM64_OP_MEM:
                base=insn.reg_name(insn.operands[1].mem.base); disp=insn.operands[1].mem.disp
            elif len(insn.operands)>=3 and insn.operands[1].type==ARM64_OP_REG and insn.operands[2].type==ARM64_OP_IMM:
                base=insn.reg_name(insn.operands[1].reg); disp=insn.operands[2].imm
            if base in adrp:
                t=adrp[base]+disp
                if t in smap and len(smap[t])>=3:
                    refs.setdefault(smap[t],[]).append((idx,hex(insn.address)))
        if insn.mnemonic=='bl' and insn.operands and insn.operands[0].type==ARM64_OP_IMM:
            t=insn.operands[0].imm
            rawbl.append((idx,hex(insn.address),hex(t),nearest(t)))
    # windows
    wins=[]
    for idx,insn in enumerate(ins):
        if insn.mnemonic in ('add','ldr') and len(insn.operands)>=2:
            ok=False
            if insn.operands[1].type==ARM64_OP_MEM:
                pass
            elif len(insn.operands)>=3 and insn.operands[1].type==ARM64_OP_REG and insn.operands[2].type==ARM64_OP_IMM:
                pass
            # just find index whose rendered text has address? simpler: recompute adrp state
    # recompute windows with sequential state
    st={}; addr_to_idx={}
    for idx,insn in enumerate(ins):
        if insn.mnemonic=='adrp' and len(insn.operands)>=2 and insn.operands[0].type==ARM64_OP_REG and insn.operands[1].type==ARM64_OP_IMM:
            st[insn.reg_name(insn.operands[0].reg)]=insn.operands[1].imm
        elif insn.mnemonic in ('add','ldr') and len(insn.operands)>=2:
            base=None; disp=0
            if insn.operands[1].type==ARM64_OP_MEM:
                base=insn.reg_name(insn.operands[1].mem.base); disp=insn.operands[1].mem.disp
            elif len(insn.operands)>=3 and insn.operands[1].type==ARM64_OP_REG and insn.operands[2].type==ARM64_OP_IMM:
                base=insn.reg_name(insn.operands[1].reg); disp=insn.operands[2].imm
            if base in st:
                t=st[base]+disp
                if smap.get(t) in want_windows:
                    addr_to_idx.setdefault(idx,smap[t])
    for idx,s in sorted(addr_to_idx.items()):
        lo=max(0,idx-14); hi=min(len(ins),idx+10)
        wins.append({'string':s,'at':hex(ins[idx].address),'insns':['0x%x: %s %s'%(x.address,x.mnemonic,x.op_str) for x in ins[lo:hi]]})
    # call list summary
    callmap={}
    for idx,ia,ta,na in rawbl:
        key=(ta,na)
        callmap.setdefault(key,[]).append(ia)
    out[name]={'addr':hex(fs[0]),'size':fs[1]-fs[0],'insn_count':len(ins),'strrefs':{k:[x[1] for x in v] for k,v in refs.items() if any(w in k for w in ['[PMS]','manifest','appid','version','md5','size','cert','libs','arch','json','path','copy','rename','tmp']) or k in ('appid','cert','size','md5')},'calls':[{'target':ta,'name':na,'count':len(v),'first':v[0]} for (ta,na),v in callmap.items()],'windows':wins}
print(json.dumps(out,ensure_ascii=True))
