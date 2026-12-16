import os,json,hashlib
from elftools.elf.elffile import ELFFile
ROOT="/home/ydpen/ydpen/data/rootfs_x"
Q=os.path.join(ROOT,"usr/lib/libquickjs.so")
def dynsym(p):
    with open(p,"rb") as f:
        ef=ELFFile(f); ns=ef.get_section_by_name(".dynsym"); out=[]
        if ns:
            for sym in ns.iter_symbols():
                if sym.name: out.append((sym.name,str(sym["st_shndx"])))
        return out
qdef={n for n,sh in dynsym(Q) if sh!="SHN_UNDEF"}
consumers=["etc/miniapp/jsapis/libjsapi_export_core.so","oem/secondary/etc/miniapp/jsapis/libjsapi_export.so","oem/YoudaoDictPen/output/libs/libyddal_business_core.so","oem/YoudaoDictPen/output/libs/libyddal_business.so","usr/bin/miniapp","usr/lib/libfalcon.so","usr/lib/libjsapi_proxy.so","usr/bin/miniapp_cli"]
out={}
for c in consumers:
    syms=dynsym(os.path.join(ROOT,c))
    und=sorted({n for n,sh in syms if sh=="SHN_UNDEF"})
    qi=sorted(set(und)&qdef)
    out[c]={"defined":sum(1 for n,sh in syms if sh!="SHN_UNDEF"),"undef":len(und),"quickjs_export_imports":qi,"count":len(qi)}
print(json.dumps({"source":"rootfs_x dynsym UNDEF ∩ libquickjs.so defined exports","libquickjs_defined_exports":len(qdef),"consumers":out},ensure_ascii=False,indent=1))
