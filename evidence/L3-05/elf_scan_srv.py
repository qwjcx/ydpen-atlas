import os, sys, json, hashlib, struct
from elftools.elf.elffile import ELFFile
ROOT=sys.argv[1]  # rootfs_x 路径由调用方传入
out=[]
for dirpath, dirs, files in os.walk(ROOT):
    for fn in files:
        p=os.path.join(dirpath,fn)
        if os.path.islink(p): continue
        try:
            with open(p,'rb') as f:
                magic=f.read(4)
                if magic != b'\x7fELF': continue
                f.seek(0)
                elf=ELFFile(f)
                needed=[]; soname=''; rpath=False; runpath=False
                for seg in elf.iter_segments():
                    if seg['p_type']=='PT_DYNAMIC':
                        for t in seg.iter_tags():
                            if t.entry.d_tag=='DT_NEEDED': needed.append(t.needed)
                            elif t.entry.d_tag=='DT_SONAME': soname=t.soname
                            elif t.entry.d_tag=='DT_RPATH': rpath=True
                            elif t.entry.d_tag=='DT_RUNPATH': runpath=True
                syms=0; defined=0; imports=0; funcs=0; objs=0
                if elf.num_sections()>0:
                    for sec in elf.iter_sections():
                        if sec.name in ('.dynsym','.symtab'):
                            for s in sec.iter_symbols():
                                if not s.name: continue
                                if sec.name=='.dynsym':
                                    syms+=1
                                    if s['st_shndx']=='SHN_UNDEF': imports+=1
                                    else:
                                        defined+=1
                                        if s['st_info']['type']=='STT_FUNC': funcs+=1
                                        elif s['st_info']['type']=='STT_OBJECT': objs+=1
                h=hashlib.sha256(open(p,'rb').read()).hexdigest()
                rel=os.path.relpath(p,ROOT)
                out.append({'p':rel,'size':os.path.getsize(p),'h':h,'type':elf['e_type'],'machine':elf['e_machine'],'soname':soname,'needed':needed,'rpath':rpath,'runpath':runpath,'dynsym_named':syms,'defined':defined,'imports':imports,'funcs':funcs,'objs':objs})
        except Exception as e:
            out.append({'p':os.path.relpath(p,ROOT),'error':str(e)})
json.dump(out, sys.stdout, ensure_ascii=False)