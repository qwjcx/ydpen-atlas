#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""libfalcon.so static analyzer (pure stdlib).
Usage: python analyze_libfalcon.py <libfalcon.so> <outdir>
Outputs: elf_meta.json, exports_grouped.tsv, dynsym_named.tsv, funcs_of_interest.json, string_refs.json, inline_strings.json
"""
import sys, os, json, struct, hashlib, re, collections

def u16(b,o): return struct.unpack_from("<H",b,o)[0]
def u32(b,o): return struct.unpack_from("<I",b,o)[0]
def u64(b,o): return struct.unpack_from("<Q",b,o)[0]

class ELF:
    def __init__(self, path):
        self.path=path; self.b=open(path,"rb").read()
        b=self.b; assert b[:4]==b"\x7fELF"
        self.sha256=hashlib.sha256(b).hexdigest(); self.size=len(b)
        self.e_type=u16(b,16); self.e_machine=u16(b,18); self.e_entry=u64(b,24)
        self.e_phoff=u64(b,32); self.e_shoff=u64(b,40); self.e_flags=u32(b,48)
        self.e_phentsize=u16(b,54); self.e_phnum=u16(b,56)
        self.e_shentsize=u16(b,58); self.e_shnum=u16(b,60); self.e_shstrndx=u16(b,62)
        self.secs=[]
        for i in range(self.e_shnum):
            o=self.e_shoff+i*self.e_shentsize
            nm,typ,flags,addr,off,size,link,info,align,entsize=struct.unpack_from("<IIQQQQIIQQ",b,o)
            self.secs.append(dict(name_off=nm,type=typ,flags=flags,addr=addr,offset=off,size=size,link=link,info=info,align=align,entsize=entsize))
        shstr=self.secs[self.e_shstrndx]
        for s in self.secs: s["name"]=self.cstr_at_off(shstr["offset"]+s["name_off"])
        self.by_name={s["name"]:s for s in self.secs}
        self.phdrs=[]
        for i in range(self.e_phnum):
            o=self.e_phoff+i*self.e_phentsize
            p_type,p_flags,p_offset,p_vaddr,p_paddr,p_filesz,p_memsz,p_align=struct.unpack_from("<IIQQQQQQ",b,o)
            self.phdrs.append(dict(type=p_type,flags=p_flags,offset=p_offset,vaddr=p_vaddr,filesz=p_filesz,memsz=p_memsz,align=p_align))
    def cstr_at_off(self,o,maxlen=400):
        e=self.b.find(b"\x00",o,o+maxlen)
        if e<0: e=min(len(self.b),o+maxlen)
        return self.b[o:e].decode("utf-8","replace")
    def vaddr_to_off(self,va):
        for s in self.secs:
            if s["addr"] and s["type"]!=8 and s["addr"]<=va<s["addr"]+s["size"]:
                return s["offset"]+(va-s["addr"])
        return None
    def cstr_at_va(self,va,maxlen=300):
        o=self.vaddr_to_off(va)
        if o is None: return None
        e=self.b.find(b"\x00",o,o+maxlen)
        if e<0: return None
        raw=self.b[o:e]
        if not raw: return None
        try:
            t=raw.decode("utf-8")
        except Exception: return None
        if not all(32<=ord(c)<127 or ord(c)>=160 for c in t): return None
        return t

def parse_syms(e):
    sec=e.by_name[".dynsym"]; strtab=e.secs[sec["link"]]
    n=sec["size"]//sec["entsize"]; out=[]
    for j in range(n):
        o=sec["offset"]+j*sec["entsize"]
        st_name,st_info,st_other,st_shndx,st_value,st_size=struct.unpack_from("<IBBHQQ",e.b,o)
        nm=e.cstr_at_off(strtab["offset"]+st_name) if st_name else ""
        out.append(dict(idx=j,name=nm,bind=st_info>>4,type=st_info&0xf,vis=st_other&3,shndx=st_shndx,value=st_value,size=st_size))
    return out

def REDACT_BUILD_PATH(s):
    # SPEC §10: never publish absolute host/build paths found in DT_RPATH/DT_RUNPATH
    if s and s.startswith("/"):
        return "<redacted:build-rpath; %d chars; sha256[:8]=%s>" % (len(s), hashlib.sha256(s.encode()).hexdigest()[:8])
    return s

def dyn_info(e):
    b=e.b; sec=e.by_name.get(".dynamic"); res={"needed":[],"soname":None,"rpath":None,"runpath":None,"other":[]}
    if not sec: return res
    strtab=e.secs[sec["link"]]; names={1:"NEEDED",14:"SONAME",15:"RPATH",29:"RUNPATH",30:"FLAGS",24:"BIND_NOW",12:"INIT",13:"FINI",25:"INIT_ARRAY",26:"FINI_ARRAY",0x6ffffffb:"FLAGS_1",16:"SYMBOLIC"}
    for o in range(sec["offset"],sec["offset"]+sec["size"],16):
        tag,val=struct.unpack_from("<qQ",b,o)
        if tag==0: break
        if tag==1: res["needed"].append(e.cstr_at_off(strtab["offset"]+val))
        elif tag==14: res["soname"]=e.cstr_at_off(strtab["offset"]+val)
        elif tag==15: res["rpath"]=REDACT_BUILD_PATH(e.cstr_at_off(strtab["offset"]+val))
        elif tag==29: res["runpath"]=REDACT_BUILD_PATH(e.cstr_at_off(strtab["offset"]+val))
        else: res["other"].append([names.get(tag,hex(tag)),val])
    return res

def verneed(e):
    sec=e.by_name.get(".gnu.version_r"); res=[]
    if not sec: return res
    strtab=e.secs[sec["link"]]; b=e.b; base=sec["offset"]
    o=base
    while o < base+sec["size"]:
        vn_version,vn_cnt,vn_file,vn_aux,vn_next=struct.unpack_from("<HHIII",b,o)
        lib=e.cstr_at_off(strtab["offset"]+vn_file); vs=[]
        ao=o+vn_aux
        for _ in range(vn_cnt):
            vna_hash,vna_flags,vna_other,vna_name,vna_next=struct.unpack_from("<IHHII",b,ao)
            vs.append(e.cstr_at_off(strtab["offset"]+vna_name)); ao+=vna_next
        res.append(dict(lib=lib,versions=vs))
        if not vn_next: break
        o+=vn_next
    return res

def itanium_comps(name):
    if not name.startswith("_Z"): return None
    s=name[2:]
    if not s.startswith("N"): return []
    s=s[1:]
    while s and s[0] in "KVrRO": s=s[1:]
    comps=[]
    while s and s[0]!="E":
        if s[0].isdigit():
            j=0
            while j<len(s) and s[j].isdigit(): j+=1
            ln=int(s[:j]); comps.append(s[j:j+ln]); s=s[j+ln:]
        elif s.startswith("St"):
            comps.append("std"); s=s[2:]
        elif len(s)>1 and s[0]=="S":
            comps.append(s[:2]); s=s[2:]
        else: break
    return comps

def group_of(nm):
    c=itanium_comps(nm)
    if c is None:
        if nm.startswith("YG"): return "Yoga (YG* C API)"
        if nm.startswith("JS_") or nm.startswith("js_"): return "QuickJS (JS_*/js_* C API)"
        if nm.startswith("jq_"): return "jq::* C 内部符号"
        if nm.startswith("__"): return "C 运行时辅助 (__*)"
        return "其他 C 符号"
    if not c: return "C++ 自由函数 (_Z<n>) "
    return c[0]

def decode_masked(b,off):
    w=u32(b,off); return w

def analyze_refs(e,sym):
    """Linear AArch64 scan: ADRP/ADR + ADD/LDR/LDRB/LDRSW; MOVZ/MOVK inline strings."""
    b=e.b; start=sym["value"]; size=sym["size"]
    if not size: return [],[]
    off=e.vaddr_to_off(start) or start
    end=off+size; regs={}; refs=[]; inl=[]; movvals={}
    seen=set()
    while off+4<=end:
        pc=e.secs[0]["addr"] if False else start+(off-e.b_pc_off if False else 0)
        off+=0
        break
    off=e.vaddr_to_off(start) or start
    pc=start
    while off+4<=end:
        w=u32(b,off)
        # ADRP
        if (w & 0x9F000000)==0x90000000:
            rd=w&31; immlo=(w>>29)&3; immhi=(w>>5)&0x7ffff; imm=(immhi<<2)|immlo
            if imm & (1<<20): imm-= (1<<21)
            regs[rd]=(pc & ~0xfff)+(imm<<12)
        elif (w & 0x9F000000)==0x10000000: # ADR
            rd=w&31; immlo=(w>>29)&3; immhi=(w>>5)&0x7ffff; imm=(immhi<<2)|immlo
            if imm & (1<<20): imm-= (1<<21)
            regs[rd]=pc+imm
        elif (w & 0xFF800000)==0x91000000: # ADD imm 64
            rd=w&31; rn=(w>>5)&31; imm12=(w>>10)&0xfff; sh=(w>>22)&3
            if rn in regs:
                tgt=regs[rn]+(imm12<<(12 if sh else 0)); regs[rd]=tgt
                if e.vaddr_to_off(tgt) is not None and (pc,tgt) not in seen:
                    seen.add((pc,tgt)); refs.append([hex(pc),hex(tgt),"add"])
        elif (w & 0xFFC00000)==0xF9400000 or (w & 0xFFC00000)==0xB9400000 or (w & 0xFFC00000)==0x39400000 or (w & 0xFFC00000)==0xB9800000:
            # LDR/LDRB/LDRSW unsigned imm
            op=w&0xFFC00000; rd=w&31; rn=(w>>5)&31; imm12=(w>>10)&0xfff
            scale=8 if op==0xF9400000 else (4 if op==0xB9400000 else 1)
            if rn in regs:
                tgt=regs[rn]+imm12*scale; regs[rd]=tgt
                if e.vaddr_to_off(tgt) is not None and (pc,tgt) not in seen:
                    seen.add((pc,tgt)); refs.append([hex(pc),hex(tgt),"ldr"])
        # MOVZ/MOVK inline strings
        if (w & 0x7F800000) in (0x52800000,0x72800000,0xD2800000,0xF2800000):
            is_movk=(w & 0x7F800000) in (0x72800000,0xF2800000)
            is64=(w>>31)&1; hw=(w>>21)&3; imm16=(w>>5)&0xffff; rd=w&31
            sh=hw*16
            cur,m64=movvals.get(rd,(0,False))
            if is_movk: cur=(cur & ~(0xffff<<sh)) | (imm16<<sh); m64=m64 or bool(is64)
            else: cur=(imm16<<sh); m64=bool(is64)
            movvals[rd]=(cur,m64)
            width=8 if m64 else 4
            try: bs=cur.to_bytes(width,"little")
            except OverflowError: bs=cur.to_bytes(8,"little")
            z=bs.find(b"\x00")
            if z>=0: bs=bs[:z]
            for st in range(0,min(4,len(bs))):
                seg=bs[st:]
                if len(seg)>=2 and all(0x20<=c<0x7f for c in seg):
                    s=seg.decode("ascii")
                    if re.fullmatch(r"[A-Za-z$][A-Za-z0-9_$-]*", s) and (s,pc) not in seen:
                        seen.add((s,pc)); inl.append([hex(pc),s])
        pc+=4; off+=4
    # attach strings to refs
    out=[]
    for p,tgt,how in refs:
        t=e.cstr_at_va(int(tgt,16))
        if t is not None: out.append([p,tgt,how,t])
    return out, inl

def main():
    path=sys.argv[1]; outdir=sys.argv[2]; os.makedirs(outdir,exist_ok=True)
    e=ELF(path)
    syms=parse_syms(e)
    named=[s for s in syms if s["name"]]
    defined=[s for s in named if s["shndx"]!=0]
    undefined=[s for s in named if s["shndx"]==0]
    meta=dict(sha256=e.sha256,size=e.size,elf=dict(e_type=e.e_type,e_machine=e.e_machine,e_entry=hex(e.e_entry),e_flags=e.e_flags,phnum=e.e_phnum,shnum=e.e_shnum),
              phdrs=[dict(type=p["type"],flags=p["flags"],offset=hex(p["offset"]),vaddr=hex(p["vaddr"]),filesz=p["filesz"],memsz=p["memsz"]) for p in e.phdrs],
              sections=[dict(name=s["name"],type=s["type"],addr=hex(s["addr"]),offset=hex(s["offset"]),size=s["size"],entsize=s["entsize"]) for s in e.secs],
              dynamic=dyn_info(e), verneed=verneed(e),
              dynsym=dict(entries=len(syms),named=len(named),defined=len(defined),undefined=len(undefined),
                          mangled=sum(1 for s in named if s["name"].startswith("_Z")),
                          defined_global=sum(1 for s in defined if s["bind"]==1),
                          defined_weak=sum(1 for s in defined if s["bind"]==2),
                          funcs_defined=sum(1 for s in defined if s["type"]==2),objects_defined=sum(1 for s in defined if s["type"]==1),
                          has_symtab=".symtab" in e.by_name,has_debug=any(s["name"].startswith(".debug") for s in e.secs)))
    bid=e.by_name.get(".note.gnu.build-id")
    if bid: meta["build_id"]=b[bid["offset"]:bid["offset"]+bid["size"]].hex() if (b:=e.b) else None
    json.dump(meta,open(os.path.join(outdir,"elf_meta.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    # exports grouped
    grp=collections.Counter(); gc=collections.defaultdict(collections.Counter)
    for s in defined:
        g=group_of(s["name"]); grp[g]+=1
        c=itanium_comps(s["name"])
        if c and len(c)>=2:
            # class = last component that looks like a class: use first two comps
            gc[g]["::".join(c[:2])]+=1
    with open(os.path.join(outdir,"exports_grouped.tsv"),"w",encoding="utf-8") as f:
        f.write("group\tcount\ttop_classes\n")
        for g,c in grp.most_common():
            tops=", ".join(f"{k}:{v}" for k,v in gc[g].most_common(6))
            f.write(f"{g}\t{c}\t{tops}\n")
    with open(os.path.join(outdir,"dynsym_named.tsv"),"w",encoding="utf-8") as f:
        f.write("idx\tvalue\tsize\tbind\ttype\tshndx\tname\n")
        for s in named:
            f.write(f'{s["idx"]}\t{s["value"]:x}\t{s["size"]}\t{s["bind"]}\t{s["type"]}\t{s["shndx"]}\t{s["name"]}\n')
    # functions of interest
    pats=["_initElmApiCls","_initModuleCls","createElmApi","CSSStyleParserC","getColor","onAddEvent","onRemoveEvent","fireEvent","JSNavigator","JSTimer","JSCanvas","createCanvasContext","onCreateApp","startAppInternal","onCreatePage","JSApi","installJSEnvironment","register_nvue_jsapi","register_jq_jsapi","register_http_jsapi","register_sp_jsapi","register_ams_jsapi","register_input_jsapi","register_service_jsapi","ServiceAppImpl","register_pm_jsapi","register_updater_jsapi","VideoElmApiRegister","loadPage","loadKeyframes","onDestroy","onLoad","process_init","net_init","fs_init","sqlite3_init","crypto_init","http_init","zipfile_init"]
    foi={}
    for s in defined:
        if s["type"]!=2: continue
        for p in pats:
            if p in s["name"]:
                foi.setdefault(p,[]).append(dict(name=s["name"],value=hex(s["value"]),size=s["size"]))
    json.dump(foi,open(os.path.join(outdir,"funcs_of_interest.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    # refs for interesting funcs (dedupe by address)
    refs_out={}; inl_out={}
    for s in defined:
        if s["type"]!=2 or not s["size"] or s["size"]>40000: continue
        nm=s["name"]
        if not any(p in nm for p in ["_initElmApiCls","_initModuleCls","CSSStyleParserC","getColor","onAddEvent","onRemoveEvent","createElmApi","JSNavigator","JSCanvas","JSTimer","installJSEnvironment","register_nvue_jsapi","register_jq_jsapi","createContext","onCreateApp","onCreatePage","startAppInternal","register_http_jsapi","register_sp_jsapi","register_pm_jsapi","register_updater_jsapi","register_ams_jsapi","register_input_jsapi","register_service_jsapi","VideoElmApiRegister","jsfm","JSBridge","process_init","net_init","http_init","crypto_init","sqlite3_init","fs_init","path_init","zipfile_init","miniapp_init","wpa_init","network_init","util_init","JSApi","JSNavigator"]): continue
        refs,inl=analyze_refs(e,s)
        key=f'{nm}@{s["value"]:x}'
        if refs: refs_out[key]=refs
        if inl: inl_out[key]=inl
    json.dump(refs_out,open(os.path.join(outdir,"string_refs.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=0)
    json.dump(inl_out,open(os.path.join(outdir,"inline_strings.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=0)
    print("sha256",e.sha256,"size",e.size)
    print("dynsym",meta["dynsym"])
    print("needed",meta["dynamic"]["needed"],"soname",meta["dynamic"]["soname"],"runpath",meta["dynamic"]["runpath"])
    print("groups:"); 
    for g,c in grp.most_common(25): print(f"  {g}\t{c}")
    print("foi keys",len(foi),"refs funcs",len(refs_out),"inline funcs",len(inl_out))
if __name__=="__main__": main()