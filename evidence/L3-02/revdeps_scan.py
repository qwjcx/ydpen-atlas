import os,hashlib,json
ROOT="/home/ydpen/ydpen/data/rootfs_x"
from elftools.elf.elffile import ELFFile
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(1<<20),b""): h.update(b)
    return h.hexdigest()
rows=[]; quick_named=[]; elf_count=0
for dp,dns,fns in os.walk(ROOT):
    for fn in fns:
        p=os.path.join(dp,fn); rel=os.path.relpath(p,ROOT)
        if "quickjs" in fn.lower():
            st=os.lstat(p); quick_named.append({"p":rel,"t":"link" if os.path.islink(p) else "file","s":st.st_size,"h":sha(p) if not os.path.islink(p) else None})
        if os.path.islink(p): continue
        try:
            with open(p,"rb") as f:
                if f.read(4)!=b"\x7fELF": continue
            elf_count+=1
            with open(p,"rb") as f:
                ef=ELFFile(f); need=[]; son=""
                for seg in ef.iter_segments():
                    if seg["p_type"]=="PT_DYNAMIC":
                        for t in seg.iter_tags():
                            if t.entry.d_tag=="DT_NEEDED": need.append(t.needed)
                            elif t.entry.d_tag=="DT_SONAME": son=t.soname
                if any("quickjs" in n for n in need):
                    st=os.lstat(p); rows.append({"p":rel,"soname":son,"s":st.st_size,"h":sha(p),"needed_quickjs":[n for n in need if "quickjs" in n]})
        except Exception: pass
out={"source":"rootfs_x (erofs unpack, SNAP-2026-12-15)","method":"pyelftools: walk all regular files, ELF magic, PT_DYNAMIC DT_NEEDED contains 'quickjs'","elf_count":elf_count,"quick_named_files":quick_named,"dt_needed_consumers":sorted(rows,key=lambda r:r["p"])}
print(json.dumps(out,ensure_ascii=False,indent=1))
