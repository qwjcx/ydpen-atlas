import json, os, re, collections
BASE = os.path.dirname(os.path.abspath(__file__))
det = json.load(open(os.path.join(BASE,'libs_detail.json'), encoding='utf-8-sig'))
P = 'oem/YoudaoDictPen/output/libs/'
libs = {'core': P+'libopencv_core.so.3.4.3','imgproc': P+'libopencv_imgproc.so.3.4.3','imgcodecs': P+'libopencv_imgcodecs.so.3.4.3','objdetect': P+'libopencv_objdetect.so.3.4.3','core3415':'usr/lib/libopencv_core.so.3.4.15','imgproc3415':'usr/lib/libopencv_imgproc.so.3.4.15'}
def dm(s):
    return s.get('demangled') or s['name']
def group_of(s):
    d = dm(s); n = s['name']
    if not s.get('demangled'):
        return 'C:' + (re.match(r'[A-Za-z_]+', n).group(0)[:8] if re.match(r'[A-Za-z_]+', n) else 'other')
    for pre in ('cv::','std::','__gnu_cxx::','operator','typeinfo for ','typeinfo name for ','vtable for ','guard variable for '):
        pass
    m = re.match(r'^(typeinfo for |typeinfo name for |vtable for |guard variable for |VTT for |construction vtable for )?([A-Za-z_][A-Za-z0-9_]*)::([A-Za-z_][A-Za-z0-9_]*)', d)
    if m:
        return m.group(2) + '::' + m.group(3)
    m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)::', d)
    if m: return m.group(1) + '::(free)'
    return '(other)'
with open(os.path.join(BASE,'exports_grouped_opencv.tsv'),'w',encoding='utf-8',newline='') as f:
    f.write('lib\tgroup\tdefined_symbols\tsamples\n')
    for nm, rel in libs.items():
        v = det[rel]
        exps = [s for s in v['dynsym'] if s['shndx'] != 'SHN_UNDEF']
        g = collections.Counter(group_of(s) for s in exps)
        print('==', nm, 'exports', len(exps), 'groups', len(g))
        for grp, c in g.most_common(18):
            samp = [s['name'] for s in exps if group_of(s)==grp][:3]
            print('   ', c, grp, '|', ' ; '.join(x[:60] for x in samp))
        for grp, c in g.most_common():
            samp = [s['name'] for s in exps if group_of(s)==grp][:3]
            f.write('%s\t%s\t%d\t%s\n' % (nm, grp, c, ' | '.join(samp)))
# version diff
def exports(rel):
    return {s['name']: s for s in det[rel]['dynsym'] if s['shndx'] != 'SHN_UNDEF'}
for nm, a, b in [('core','oem/YoudaoDictPen/output/libs/libopencv_core.so.3.4.3','usr/lib/libopencv_core.so.3.4.15'),('imgproc','oem/YoudaoDictPen/output/libs/libopencv_imgproc.so.3.4.3','usr/lib/libopencv_imgproc.so.3.4.15')]:
    A=exports(a); B=exports(b)
    onlyA=sorted(set(A)-set(B)); onlyB=sorted(set(B)-set(A)); common=set(A)&set(B)
    print('DIFF', nm, 'A', len(A), 'B', len(B), 'common', len(common), 'onlyA(3.4.3)', len(onlyA), 'onlyB(3.4.15)', len(onlyB))
    with open(os.path.join(BASE,'version_diff_%s.tsv'%nm),'w',encoding='utf-8',newline='') as f:
        f.write('mangled\tdemangled_343\tdemangled_3415\tpresence\n')
        for k in onlyA: f.write('%s\t%s\t\tonly_3.4.3\n' % (k, dm(A[k]).replace('\t',' ')))
        for k in onlyB: f.write('%s\t\t%s\tonly_3.4.15\n' % (k, dm(B[k]).replace('\t',' ')))
    print('   sample only343:', [dm(A[k])[:70] for k in onlyA[:8]])
    print('   sample only3415:', [dm(B[k])[:70] for k in onlyB[:8]])