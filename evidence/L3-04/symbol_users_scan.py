import os, sys, json
from elftools.elf.elffile import ELFFile
root = sys.argv[1]
libdir = os.path.join(root, 'oem/YoudaoDictPen/output/libs')
outdir = sys.argv[2]
targets = ['libyocr.so','libytts.so','libyasr2.so','libmini-nmt.so','libqwen2translate.so','libmini-llm.so','libvhumanoffline.so','libfuzzy_search.so']
short = {t: t.replace('.so','').replace('lib','',1) for t in targets}
tdefs = {}
for t in targets:
    ef = ELFFile(open(os.path.join(libdir, t),'rb'))
    ds = ef.get_section_by_name('.dynsym')
    tdefs[t] = set(s.name.split('@')[0] for s in ds.iter_symbols() if s.name and s['st_shndx'] != 'SHN_UNDEF' and s['st_info']['type'] in ('STT_FUNC','STT_OBJECT'))
skip_dirs = {'proc','sys','dev','run','tmp','mnt','media'}
hits = {t: [] for t in targets}
n=0
for dirpath, dirnames, filenames in os.walk(root):
    rel = os.path.relpath(dirpath, root)
    if rel == '.': dirnames[:] = [d for d in dirnames if d not in skip_dirs]
    for fn in filenames:
        p = os.path.join(dirpath, fn)
        try:
            if os.path.islink(p) or not os.path.isfile(p): continue
            with open(p,'rb') as f:
                if f.read(4) != b'\x7fELF': continue
            ef = ELFFile(open(p,'rb'))
            ds = ef.get_section_by_name('.dynsym')
            if ds is None: continue
            und = set(s.name.split('@')[0] for s in ds.iter_symbols() if s.name and s['st_shndx']=='SHN_UNDEF')
            if not und: continue
            relp = os.path.relpath(p, root).replace('\\','/')
            n += 1
            for t in targets:
                common = sorted(und & tdefs[t])
                if common: hits[t].append((relp, common))
        except Exception:
            pass
print('ELFs with undef:', n)
summary = {}
for t in targets:
    s = short[t]
    hits[t].sort(key=lambda x: -len(x[1]))
    summary[t] = {'consumers': len(hits[t]), 'edges': [{'path': p, 'imports': c} for p, c in hits[t]]}
    with open(os.path.join(outdir, 'symbol_users_%s.tsv' % s), 'w', encoding='utf-8') as fo:
        fo.write('consumer_path\tcommon_defined_symbols\tsymbols\n')
        for p, c in hits[t]:
            fo.write('%s\t%d\t%s\n' % (p, len(c), ' | '.join(c)))
    print('%-22s consumers=%d' % (t, len(hits[t])))
    for p, c in hits[t][:12]:
        print('   ', p, len(c), c[:6])
json.dump(summary, open(os.path.join(outdir,'symbol_users_summary.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
