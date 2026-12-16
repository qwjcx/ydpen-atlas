#!/usr/bin/env python3
"""Produce compact AArch64 disassembly excerpts with rodata string annotations.
Usage: python disasm_excerpts.py <libquickjs.so> <outfile>
"""
import sys,re,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"_vendor"))
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
p=sys.argv[1]; outp=sys.argv[2]
ef=ELFFile(open(p,"rb")); raw=open(p,"rb").read()
text=ef.get_section_by_name(".text"); tb=text["sh_addr"]; toff=text["sh_offset"]
ro=ef.get_section_by_name(".rodata"); roaddr=ro["sh_addr"]; rod=ro.data()
md=Cs(CS_ARCH_ARM64,CS_MODE_ARM)
L=[]
def cstr(a):
    o=a-roaddr
    return rod[o:rod.find(b"\x00",o)].decode("utf-8","replace")
def dis(title,beg,size,maxn=200):
    L.append("===== %s @0x%x size=%d ====="%(title,beg,size))
    data=raw[toff+(beg-tb):toff+(beg-tb)+size]; pages={}
    for i,ins in enumerate(md.disasm(data,beg)):
        if i>=maxn: L.append("... (truncated)"); break
        extra=""; m=re.search(r"(x\d+), #0x([0-9a-f]+)",ins.op_str)
        if ins.mnemonic=="adrp" and m: pages[m.group(1)]=int(m.group(2),16)
        if ins.mnemonic=="add":
            m2=re.match(r"(x\d+), (x\d+), #0x([0-9a-f]+)",ins.op_str)
            if m2 and m2.group(1)==m2.group(2) and m2.group(2) in pages:
                a=pages[m2.group(2)]+int(m2.group(3),16)
                if roaddr<=a<roaddr+len(rod): extra=" ; -> 0x%x %r"%(a,cstr(a)[:90])
        L.append("%06x: %-8s %-36s%s"%(ins.address,ins.mnemonic,ins.op_str,extra))
dis("JS_ReadObject (header check, atoms, exception paths)",0xb6f90,764,85)
L.append("")
dis("JS_Eval (dispatch via ctx->eval_internal @+0x1b0, else throw)",0x652e0,64)
L.append("")
dis("JS_AddIntrinsicEval (installs ctx->eval_internal)",0xb32d0,16)
L.append("")
dis("QJS_CompileScript (wraps function CompiledFunc(...), calls eval_internal)",0xbc430,604,110)
L.append("")
dis("QJS_ImportModule (module loader @ctx->rt+0x138, resolve, JS_EvalFunction)",0xbcd00,564,90)
L.append("")
dis("JS_NewRuntime (default runtime; calls JS_NewRuntime2 + jquick_mutex_create)",0xb9670,44)
open(outp,"w",encoding="utf-8").write("\n".join(L)+"\n")
print("wrote",outp,len(L),"lines")
