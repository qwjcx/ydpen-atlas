import json, os, re, io
BASE = os.path.dirname(os.path.abspath(__file__))
def J(name):
    return json.load(open(os.path.join(BASE, name), encoding='utf-8-sig'))
ATLAS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
inv = json.load(open(os.path.join(ATLAS,'inventory.json'), encoding='utf-8'))
scan = J('elf_scan.json')
det = J('libs_detail.json')
byPath = {x['p']: x for x in scan if 'p' in x}
# ---------- 1. image_inventory.tsv ----------
pat = re.compile(r'(opencv|jpeg|jpg|png|yuv|webp|tiff|gif|heif|avif|image|imgproc|imgcodecs|objdetect|freetype|harfbuzz|dng|stb|zbar|zxing|qrencode)', re.I)
rows = [it for it in inv['items'] if pat.search(it['p'])]
with open(os.path.join(BASE,'image_inventory.tsv'),'w',encoding='utf-8',newline='') as f:
    f.write('path\tkind\tsize\tsha256_or_target\tsoname\tneeded\texports\timports\tnote\n')
    for it in sorted(rows, key=lambda x: x['p']):
        p = it['p']
        if it['t'] == 'l':
            f.write('%s\tlink\t%s\t%s\t\t\t\t\t\n' % (p, it['s'], it.get('to','')))
            continue
        e = byPath.get(p)
        if e and 'error' not in e:
            f.write('%s\tfile\t%d\t%s\t%s\t%s\t%d\t%d\tELF64\n' % (p, it['s'], it['h'], e['soname'], ';'.join(e['needed']), e['defined'], e['imports']))
        else:
            f.write('%s\tfile\t%d\t%s\t\t\t\t\tnon-ELF\n' % (p, it['s'], it['h']))
# ---------- 2. revdeps.tsv ----------
targets = ['libopencv_core.so.3.4','libopencv_imgproc.so.3.4','libopencv_imgcodecs.so.3.4','libopencv_objdetect.so.3.4','libopencv_flann.so.3.4','libjpeg.so.8','libpng16.so.16','libturbojpeg.so.0','libqrencode.so.4','libfreetype.so.6','liblavjpeg-2.2.so.0','libmjpegutils-2.2.so.0','libgstjpeg.so','libgstpng.so']
rev = {}
for x in scan:
    for n in x.get('needed', []):
        rev.setdefault(n, []).append(x['p'])
with open(os.path.join(BASE,'revdeps.tsv'),'w',encoding='utf-8',newline='') as f:
    f.write('soname\tconsumer_path\tconsumer_soname\tkind\n')
    for t in targets:
        for c in sorted(rev.get(t, [])):
            f.write('%s\t%s\t%s\tDT_NEEDED\n' % (t, c, byPath.get(c,{}).get('soname','')))
    print('revdep counts:', {t: len(rev.get(t, [])) for t in targets})
# ---------- 3. dynsym tsv for main libs ----------
MAIN = ['oem/YoudaoDictPen/output/libs/libopencv_core.so.3.4.3','oem/YoudaoDictPen/output/libs/libopencv_imgproc.so.3.4.3','oem/YoudaoDictPen/output/libs/libopencv_imgcodecs.so.3.4.3','oem/YoudaoDictPen/output/libs/libopencv_objdetect.so.3.4.3','usr/lib/libjpeg.so.8.2.2','usr/lib/libpng16.so.16.37.0','usr/lib/libturbojpeg.so.0.2.0','usr/lib/libqrencode.so.4.1.1','usr/lib/libopencv_core.so.3.4.15','usr/lib/libopencv_imgproc.so.3.4.15']
short = {'libopencv_core.so.3.4.3':'opencv343_core','libopencv_imgproc.so.3.4.3':'opencv343_imgproc','libopencv_imgcodecs.so.3.4.3':'opencv343_imgcodecs','libopencv_objdetect.so.3.4.3':'opencv343_objdetect','libjpeg.so.8.2.2':'jpeg8','libpng16.so.16.37.0':'png16','libturbojpeg.so.0.2.0':'turbojpeg0','libqrencode.so.4.1.1':'qrencode4','libopencv_core.so.3.4.15':'opencv3415_core','libopencv_imgproc.so.3.4.15':'opencv3415_imgproc'}
for rel in MAIN:
    v = det[rel]
    nm = short[os.path.basename(rel)]
    with open(os.path.join(BASE,'dynsym_%s.tsv'%nm),'w',encoding='utf-8',newline='') as f:
        f.write('seq\tvalue\tsize\tbind\ttype\tshndx\tdefined\tname\tdemangled\n')
        for i,s in enumerate(v['dynsym']):
            f.write('%d\t0x%x\t%d\t%s\t%s\t%s\t%d\t%s\t%s\n' % (i, s['value'], s['size'], s['bind'], s['type'], s['shndx'], 0 if s['shndx']=='SHN_UNDEF' else 1, s['name'], s.get('demangled','')))
    print(nm, 'dynsym', len(v['dynsym']), 'exp', v['exports'], 'imp', v['imports'])