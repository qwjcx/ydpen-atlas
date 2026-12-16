import json, os, re, shutil, hashlib
BASE = os.path.dirname(os.path.abspath(__file__))
ATLAS = os.path.dirname(os.path.dirname(BASE))
def J(name): return json.load(open(os.path.join(BASE,name), encoding='utf-8-sig'))
det = J('libs_detail.json'); symu = J('symbol_users.json'); scan = J('elf_scan.json')
# 1. renames
ren = {'image_inventory.tsv':'01_image_inventory.tsv','revdeps.tsv':'02_revdeps.tsv',
 'dynsym_opencv343_core.tsv':'03_dynsym_opencv343_core.tsv','dynsym_opencv343_imgproc.tsv':'04_dynsym_opencv343_imgproc.tsv',
 'dynsym_opencv343_imgcodecs.tsv':'05_dynsym_opencv343_imgcodecs.tsv','dynsym_opencv343_objdetect.tsv':'06_dynsym_opencv343_objdetect.tsv',
 'dynsym_jpeg8.tsv':'07_dynsym_jpeg8.tsv','dynsym_png16.tsv':'08_dynsym_png16.tsv','dynsym_turbojpeg0.tsv':'09_dynsym_turbojpeg0.tsv',
 'dynsym_qrencode4.tsv':'10_dynsym_qrencode4.tsv','dynsym_opencv3415_core.tsv':'11_dynsym_opencv3415_core.tsv','dynsym_opencv3415_imgproc.tsv':'12_dynsym_opencv3415_imgproc.tsv',
 'exports_grouped_opencv.tsv':'13_exports_grouped_opencv.tsv','version_diff_core.tsv':'14_version_diff_core.tsv','version_diff_imgproc.tsv':'15_version_diff_imgproc.tsv'}
for a,b in ren.items():
    pa=os.path.join(BASE,a); pb=os.path.join(BASE,b)
    if os.path.exists(pa): os.replace(pa,pb)
# 2. 16_symbol_users.tsv
with open(os.path.join(BASE,'16_symbol_users.tsv'),'w',encoding='utf-8',newline='') as f:
    f.write('path\tcv_imports\tjpeg_imports\tpng_imports\tqrencode_imports\tturbojpeg_imports\tcv_samples\n')
    for r in sorted(symu, key=lambda r:-(r['cv']+r['jpeg']+r['png']+r['qrencode']+r['turbojpeg'])):
        f.write('%s\t%d\t%d\t%d\t%d\t%d\t%s\n' % (r['p'], r['cv'], r['jpeg'], r['png'], r['qrencode'], r['turbojpeg'], ' | '.join(x.replace('\t',' ') for x in r.get('cv_samples',[]))))
# 3. 17_dep_imports.tsv
deps = ['oem/YoudaoDictPen/output/libs/libyocr.so','oem/YoudaoDictPen/output/libs/libYoudaoStitch.so','usr/lib/libyscreen_class.so','usr/bin/yuyv2bmp','oem/YoudaoDictPen/output/libs/libvhumanoffline.so','usr/lib/libfalcon.so','usr/bin/miniapp','usr/bin/hal-ccamera','usr/lib/libydhal_devices.so']
def kind(n):
    if n.startswith('_ZN2cv') or n.startswith('_ZNK2cv') or (n.startswith('cv') and n[2:3].isupper()): return 'opencv'
    if n.startswith('jpeg_'): return 'jpeg'
    if n.startswith('png_'): return 'png'
    if n.startswith('QRcode') or n.startswith('QRinput') or n.startswith('QRspec') or n.startswith('QRraw'): return 'qrencode'
    if n.startswith('tj') and n[2:3].isupper(): return 'turbojpeg'
    return None
with open(os.path.join(BASE,'17_dep_imports.tsv'),'w',encoding='utf-8',newline='') as f:
    f.write('dependent_path\tkind\tmangled_symbol\tdemangled\n')
    for dep in deps:
        v = det[dep]
        for s in v['dynsym']:
            if s['shndx'] != 'SHN_UNDEF': continue
            k = kind(s['name'])
            if k: f.write('%s\t%s\t%s\t%s\n' % (dep, k, s['name'], (s.get('demangled') or '').replace('\t',' ')))
# 4. 18_runtime_maps_opencv.tsv
def blocks(path):
    lines=open(path,encoding='utf-8',errors='replace').read().split('\n')
    cur=None; cmd={}; opencv={}
    for i,l in enumerate(lines):
        m=re.match(r'^=== PID (\d+) ===', l) or re.match(r'^--- PID (\d+)', l)
        if m: cur=m.group(1); cmd.setdefault(cur,('',0)); opencv.setdefault(cur,[]); continue
        if cur:
            if l.startswith('cmdline:') and not cmd[cur][0]: cmd[cur]=(l[8:].strip(), i+1)
            if 'libopencv' in l: opencv[cur].append((l.strip(), i+1))
    return [(pid, cmd.get(pid,('',0)), opencv[pid]) for pid in opencv if opencv[pid]]
rows=[]
for src in [os.path.join(ATLAS,'evidence','L2-04','01_ps.txt'), os.path.join(ATLAS,'evidence','L0-06','out3_proc_fd_maps_dt.txt')]:
    rel=os.path.relpath(src, ATLAS).replace(os.sep,'/')
    for pid, (cmd, _), oc in blocks(src):
        rows.append((rel, pid, cmd, [p.split('/')[-1] for p,_ in oc], [str(n) for _,n in oc]))
with open(os.path.join(BASE,'18_runtime_maps_opencv.tsv'),'w',encoding='utf-8',newline='') as f:
    f.write('source_file\tpid\tcmdline\tlibopencv_mapped\tsource_lines\n')
    for r in sorted(rows):
        f.write('%s\t%s\t%s\t%s\t%s\n' % (r[0], r[1], r[2], ';'.join(r[3]), ','.join(r[4])))
print('runtime rows:'); [print('  ', r[0], r[1], r[2][:60], r[3]) for r in rows]
print('done')