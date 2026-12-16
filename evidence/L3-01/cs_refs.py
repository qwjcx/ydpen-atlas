#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Capstone-based string-reference lister for one function of libfalcon.so.
Usage: python cs_refs.py <so> <func_substr> [--vendor <capstone_parent_dir>] [--all]
Only prints ADRP/ADR(+ADD/LDR) derived targets that point at the START of a C string in a loaded section.
"""
import sys, struct, os
def main():
    args=sys.argv[1:]; so=args[0]; sub=args[1]
    vendor=None; show_all=False
    if "--vendor" in args: vendor=args[args.index("--vendor")+1]
    if "--all" in args: show_all=True
    if vendor: sys.path.insert(0,vendor)
    import capstone
    b=open(so,"rb").read()
    shoff=struct.unpack_from("<Q",b,0x28)[0]; shes,shn,shstr=struct.unpack_from("<HHH",b,0x3a)
    secs=[]
    for i in range(shn):
        nm,typ,flags,addr,off,size,link,info,align,entsize=struct.unpack_from("<IIQQQQIIQQ",b,shoff+i*shes)
        secs.append(dict(nm=nm,typ=typ,addr=addr,off=off,size=size,link=link))
    so_=secs[shstr]; 
    def cstr_off(o):
        e=b.find(b"\x00",o,o+400); return b[o:e].decode("utf-8","replace")
    for s in secs: s["name"]=cstr_off(so_["off"]+s["nm"])
    dyn=[s for s in secs if s["name"]==".dynsym"][0]; strt=secs[dyn["link"]]
    def v2o(va):
        for s in secs:
            if s["addr"] and s["typ"]!=8 and s["addr"]<=va<s["addr"]+s["size"]: return s["off"]+va-s["addr"]
        return None
    def strstart(va):
        o=v2o(va)
        if o is None or o==0: return None
        if b[o-1]!=0: return None
        if not (0x20<=b[o]<0x7f): return None
        e=b.find(b"\x00",o,o+300)
        if e<0: return None
        t=b[o:e].decode("utf-8","replace")
        return t if all(32<=ord(c)<127 for c in t) else None
    targets=[]
    if sub.startswith("0x") and ":" in sub:
        a,sz=sub.split(":"); targets.append(("<raw@%s>"%a,int(a,16),int(sz,16))); sub=None
    for j in range(dyn["size"]//24):
        if sub is None: break
        o=dyn["off"]+j*24
        st_name,st_info,st_other,st_shndx,st_value,st_size=struct.unpack_from("<IBBHQQ",b,o)
        nm=cstr_off(strt["off"]+st_name) if st_name else ""
        hit = (st_value==int(sub,16)) if sub.startswith("0x") else (sub in nm)
        if hit and (st_info&0xf)==2 and st_shndx!=0 and st_size: targets.append((nm,st_value,st_size))
    md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM); md.detail=True
    for nm,va,sz in targets:
        print("### %s 0x%x size=%d"%(nm,va,sz))
        off=v2o(va); chunk=b[off:off+sz]
        pages={}; out=[]
        for ins in md.disasm(chunk,va):
            m=ins.mnemonic; ops=ins.operands
            if m=="adrp":
                pages[ops[0].reg]=ops[1].imm
            elif m=="adr":
                pages.pop(ops[0].reg,None); t=ops[1].imm; s=strstart(t)
                if s is not None: out.append((ins.address,hex(t),m,s))
            elif m in ("add","adds") and len(ops)==3 and ops[1].type==capstone.arm64.ARM64_OP_REG and ops[2].type==capstone.arm64.ARM64_OP_IMM:
                base=pages.get(ops[1].reg)
                if base is not None:
                    t=base+ops[2].imm; s=strstart(t)
                    if s is not None: out.append((ins.address,hex(t),m,s))
                    pages.pop(ops[0].reg,None)
            elif m=="ldr" and len(ops)==2 and ops[1].type==capstone.arm64.ARM64_OP_MEM:
                mem=ops[1].mem; base=pages.get(mem.base)
                if base is not None and mem.index==0:
                    t=base+mem.disp; s=strstart(t)
                    if s is not None: out.append((ins.address,hex(t),m,s))
                pages.pop(ops[0].reg,None)
            elif m in ("bl","b","br","blr","ret","cbz","cbnz","tbz","tbnz"):
                pass
            else:
                # unknown clobber: conservatively drop page for written reg (first operand if reg)
                if ops and ops[0].type==capstone.arm64.ARM64_OP_REG and m not in ("cmp","tst","fadd"):
                    pages.pop(ops[0].reg,None)
        # dedupe consecutive prints
        for pc,t,m,s in out:
            if show_all or s: print("  0x%x %-4s %s  %r"%(pc,m,t,s))
        if not out: print("  (no string refs)")
if __name__=="__main__": main()