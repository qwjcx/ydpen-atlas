import json,os
from elftools.elf.elffile import ELFFile
ROOT="/home/ydpen/ydpen/data/rootfs_x"
want=["jquick_mutex_create","jquick_mutex_lock","jquick_mutex_unlock","jquick_condition_create","jquick_condition_destroy","jquick_condition_signal","jquick_condition_wait","jquick_condition_wait_with_timeout","jquick_get_current_time"]
def info(rel):
    ef=ELFFile(open(os.path.join(ROOT,rel),"rb"))
    d=ef.get_section_by_name(".dynsym")
    names={s.name for s in d.iter_symbols() if s.name and s["st_shndx"]!="SHN_UNDEF"}
    need=[]
    for seg in ef.iter_segments():
        if seg["p_type"]=="PT_DYNAMIC":
            for t in seg.iter_tags():
                if t.entry.d_tag=="DT_NEEDED": need.append(t.needed)
    return names,need
q,need=info("usr/lib/libJQuickBase.so")
out={"note":"checks whether libquickjs's jquick_* undefined imports are defined by libJQuickBase.so",
     "libJQuickBase":{"path":"usr/lib/libJQuickBase.so","defined_named":len(q),"needed":need,
        "jquick_import_resolution":{w:(w in q) for w in want},"unresolved":[w for w in want if w not in q]},
     "note2":"libquickjs undefined imports total 78; remaining are libc/libm/libgcc symbols (see imports.tsv)"}
print(json.dumps(out,ensure_ascii=False,indent=1))
