#!/usr/bin/env python3
"""Compare libquickjs.so defined exports against upstream Bellard QuickJS 2020-07-05 sources.
Usage: python compare_upstream.py <libquickjs.so> <outdir> [cache_dir]
Pinned upstream commit: 89007660998db0ee55f0ab3b34bb1a84f86fd3c4 (release 2020-07-05).
Network is needed only when cache_dir lacks the files; downloaded files are not kept in the evidence pack.
"""
import sys,os,json,re,hashlib,urllib.request
def load_elf(vendor):
    sys.path.insert(0,vendor)
    from elftools.elf.elffile import ELFFile
    return ELFFile
COMMIT="89007660998db0ee55f0ab3b34bb1a84f86fd3c4"
FILES=["quickjs.c","libregexp.c","libunicode.c","cutils.c","libbf.c","quickjs.h"]
BASE="https://raw.githubusercontent.com/bellard/quickjs/%s/"%COMMIT
def main():
    binp,outdir=sys.argv[1],sys.argv[2]
    cache=sys.argv[3] if len(sys.argv)>3 else None
    vendor=os.path.join(os.path.dirname(os.path.abspath(__file__)),"_vendor")
    ELFFile=load_elf(vendor)
    ef=ELFFile(open(binp,"rb"))
    d=ef.get_section_by_name(".dynsym")
    defd={}
    for s in d.iter_symbols():
        if s.name and s["st_shndx"]!="SHN_UNDEF":
            defd[s.name]={"type":s["st_info"]["type"],"value":s["st_value"],"size":s["st_size"]}
    files={}; text=""
    for f in FILES:
        cand=os.path.join(cache,f) if cache else None
        if not (cand and os.path.exists(cand)):
            cand=os.path.join(cache,"up_"+f) if cache else None
        if cand and os.path.exists(cand):
            data=open(cand,"rb").read()
        else:
            data=urllib.request.urlopen(BASE+f,timeout=60).read()
        files[f]={"sha256":hashlib.sha256(data).hexdigest(),"size":len(data)}
        text+=data.decode("utf-8","replace")+"\n"
    ids=set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*",text))
    absent=sorted(n for n in defd if n not in ids)
    present=sorted(n for n in defd if n in ids)
    def cat(n):
        if n.startswith("QJS_"): return "QJS_*"
        if n.startswith("QJSMVVM"): return "QJSMVVM*"
        if n.startswith(("McHash","McStr","McBin","mc_")): return "McHash*/mc_*"
        if n.startswith(("SS","_SS","_write")) or n in ("doNotEscapeUtf16","doNotEscapeUtf8","qjs_dump_error","qjs_addr_id_bin_search"): return "SS*/_write*/escape*"
        if n.startswith("Adp"): return "Adp*"
        if n.startswith("QJS_prof") or n in ("get_js_prof_funcs","js_init_module_prof"): return "prof*"
        return "other"
    groups={}
    for n in absent: groups.setdefault(cat(n),[]).append(n)
    out={"upstream_repo":"https://github.com/bellard/quickjs","upstream_commit":COMMIT,"upstream_release":"2020-07-05",
         "upstream_files":files,"defined_exports":len(defd),"present_in_upstream_sources":len(present),"absent_from_upstream_sources":len(absent),
         "absent_group_counts":{k:len(v) for k,v in groups.items()},"absent_symbols":absent,"present_symbols":present,
         "method":"textual identifier membership of each defined dynsym name in the six pinned upstream source/header files; absence is evidence of vendor addition or rename, not proof of origin"}
    json.dump(out,open(os.path.join(outdir,"upstream_diff.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print(json.dumps({k:out[k] for k in ["upstream_commit","defined_exports","present_in_upstream_sources","absent_from_upstream_sources","absent_group_counts"]},ensure_ascii=False,indent=1))
if __name__=="__main__": main()
