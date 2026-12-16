import os, sys, json, subprocess
from elftools.elf.elffile import ELFFile
ROOT=sys.argv[1]  # rootfs_x 路径由调用方传入
rows=[]
for dirpath, dirs, files in os.walk(ROOT):
    for fn in files:
        p=os.path.join(dirpath,fn)
        if os.path.islink(p): continue
        try:
            with open(p,'rb') as f:
                if f.read(4)!=b'\x7fELF': continue
                f.seek(0); elf=ELFFile(f)
                und=[]
                for sec in elf.iter_sections():
                    if sec.name=='.dynsym':
                        for s in sec.iter_symbols():
                            if s.name and str(s['st_shndx'])=='SHN_UNDEF': und.append(s.name)
                cv=[x for x in und if x.startswith('_ZN2cv') or x.startswith('_ZNK2cv') or (x.startswith('cv') and x[2:3].isupper())]
                jp=[x for x in und if x.startswith('jpeg_')]
                pg=[x for x in und if x.startswith('png_')]
                tr=[x for x in und if x.startswith('QRcode')]
                tj=[x for x in und if x.startswith('tj') and len(x)>2 and x[2].isupper()]
                if cv or jp or pg or tr or tj:
                    rel=os.path.relpath(p,ROOT)
                    samples=[]
                    if cv:
                        pr=subprocess.run(['c++filt'], input='\n'.join(cv[:6]).encode(), stdout=subprocess.PIPE)
                        samples=pr.stdout.decode('utf-8','replace').split('\n')
                    rows.append({'p':rel,'cv':len(cv),'jpeg':len(jp),'png':len(pg),'qrencode':len(tr),'turbojpeg':len(tj),'cv_samples':samples})
        except Exception as e:
            pass
json.dump(rows, sys.stdout, ensure_ascii=False)