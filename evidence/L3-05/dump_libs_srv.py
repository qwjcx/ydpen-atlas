import os, sys, json, hashlib, subprocess
from elftools.elf.elffile import ELFFile
ROOT=sys.argv[1]  # rootfs_x 路径由调用方传入
LIBDIR_IMG=['oem/YoudaoDictPen/output/libs/libopencv_core.so.3.4.3','oem/YoudaoDictPen/output/libs/libopencv_imgproc.so.3.4.3','oem/YoudaoDictPen/output/libs/libopencv_imgcodecs.so.3.4.3','oem/YoudaoDictPen/output/libs/libopencv_objdetect.so.3.4.3','usr/lib/libopencv_core.so.3.4.15','usr/lib/libopencv_imgproc.so.3.4.15','usr/lib/libjpeg.so.8.2.2','usr/lib/libpng16.so.16.37.0','usr/lib/libturbojpeg.so.0.2.0','usr/lib/libqrencode.so.4.1.1','usr/lib/libfreetype.so.6.17.4']
DEPENDENTS=['oem/YoudaoDictPen/output/libs/libyocr.so','oem/YoudaoDictPen/output/libs/libYoudaoStitch.so','usr/lib/libyscreen_class.so','usr/bin/yuyv2bmp','oem/YoudaoDictPen/output/libs/libvhumanoffline.so','usr/lib/libfalcon.so','usr/bin/miniapp','usr/bin/hal-ccamera','usr/lib/libydhal_devices.so']
def symrow(s, sec):
    return {'name':s.name,'bind':s['st_info']['bind'],'type':s['st_info']['type'],'shndx':str(s['st_shndx']),'value':s['st_value'],'size':s['st_size']}
out={}
for rel in LIBDIR_IMG+DEPENDENTS:
    p=os.path.join(ROOT,rel)
    with open(p,'rb') as f:
        raw=f.read()
    with open(p,'rb') as f:
        elf=ELFFile(f)
        needed=[]; soname=''; rpath=0; runpath=0
        for seg in elf.iter_segments():
            if seg['p_type']=='PT_DYNAMIC':
                for t in seg.iter_tags():
                    if t.entry.d_tag=='DT_NEEDED': needed.append(t.needed)
                    elif t.entry.d_tag=='DT_SONAME': soname=t.soname
                    elif t.entry.d_tag=='DT_RPATH': rpath+=1
                    elif t.entry.d_tag=='DT_RUNPATH': runpath+=1
        dyn=[]; imp=[]; exp=[]
        for sec in elf.iter_sections():
            if sec.name=='.dynsym':
                for s in sec.iter_symbols():
                    if not s.name: continue
                    r=symrow(s,sec); dyn.append(r)
                    if str(s['st_shndx'])=='SHN_UNDEF': imp.append(r)
                    else: exp.append(r)
        secs=[{'name':sec.name,'addr':sec['sh_addr'],'size':sec['sh_size'],'type':sec['sh_type']} for sec in elf.iter_sections()]
        hdr={'e_type':elf['e_type'],'e_machine':elf['e_machine'],'e_entry':elf['e_entry'],'e_flags':elf['e_flags'],'phnum':elf.num_segments(),'shnum':elf.num_sections(),'soname':soname,'needed':needed,'rpath_count':rpath,'runpath_count':runpath}
        # demangle all for analysis convenience
        names=[r['name'] for r in dyn if r['name'].startswith('_Z')]
        dem={}
        if names:
            pr=subprocess.run(['c++filt'], input='\n'.join(names).encode(), stdout=subprocess.PIPE)
            dl=pr.stdout.decode('utf-8','replace').split('\n')
            dem=dict(zip(names,dl))
        for r in dyn: r['demangled']=dem.get(r['name'],'')
        out[rel]={'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'hdr':hdr,'sections':secs,'dynsym':dyn,'imports':len(imp),'exports':len(exp)}
json.dump(out, sys.stdout, ensure_ascii=False)