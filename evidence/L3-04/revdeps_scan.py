import os, sys, json, hashlib, re, collections
from elftools.elf.elffile import ELFFile

root = sys.argv[1]
libdir = os.path.join(root, 'oem/YoudaoDictPen/output/libs')
outdir = sys.argv[2]
os.makedirs(outdir, exist_ok=True)
targets = ['libyocr.so','libytts.so','libyasr2.so','libmini-nmt.so','libqwen2translate.so','libmini-llm.so','libvhumanoffline.so','libfuzzy_search.so']
short = {t: t.replace('.so','').replace('lib','',1) for t in targets}

def sha256(p):
    h = hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda: f.read(1<<20), b''): h.update(c)
    return h.hexdigest()

tdefs = {}; tsoname = {}
for t in targets:
    with open(os.path.join(libdir, t),'rb') as f:
        ef = ELFFile(f)
        ds = ef.get_section_by_name('.dynsym')
        defs = set()
        for s in ds.iter_symbols():
            if s.name and s['st_shndx'] != 'SHN_UNDEF' and s['st_info']['type'] in ('STT_FUNC','STT_OBJECT','STT_NOTYPE'):
                defs.add(s.name.split('@')[0])
        tdefs[t] = defs
        dyn = ef.get_section_by_name('.dynamic'); so = ''
        if dyn is not None:
            for tg in dyn.iter_tags():
                if tg.entry.d_tag == 'DT_SONAME': so = tg.soname
        tsoname[t] = so or t
print('targets defined symbols:', {short[t]: len(tdefs[t]) for t in targets})

pat = {t: re.compile(re.escape(t.encode()) + rb'(\x00|[^A-Za-z0-9_.-])') for t in targets}
# consumers: needed map; imports intersection
needed_rows = []
rev = {t: [] for t in targets}
mentions = {t: [] for t in targets}
same_names = []
elf_count = 0; err_count = 0
skip_dirs = {'proc','sys','dev','run','tmp','mnt','media'}
for dirpath, dirnames, filenames in os.walk(root):
    rel = os.path.relpath(dirpath, root)
    if rel == '.':
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
    for fn in filenames:
        p = os.path.join(dirpath, fn)
        try:
            if os.path.islink(p): continue
            st = os.stat(p)
        except OSError:
            continue
        if not os.path.isfile(p): continue
        relp = os.path.relpath(p, root).replace('\\','/')
        if fn in targets and relp != 'oem/YoudaoDictPen/output/libs/' + fn:
            try: same_names.append((fn, relp, st.st_size, sha256(p)))
            except Exception: pass
        sz = st.st_size
        if sz > 200 * 1024 * 1024: continue
        try:
            with open(p,'rb') as f: magic = f.read(4)
        except OSError:
            continue
        is_elf = (magic == b'\x7fELF')
        if is_elf:
            elf_count += 1
            try:
                with open(p,'rb') as f:
                    ef = ELFFile(f)
                    dyn = ef.get_section_by_name('.dynamic'); needed = []; so = ''
                    if dyn is not None:
                        for tg in dyn.iter_tags():
                            if tg.entry.d_tag == 'DT_NEEDED': needed.append(tg.needed)
                            elif tg.entry.d_tag == 'DT_SONAME': so = tg.soname
                    undef = set()
                    ds = ef.get_section_by_name('.dynsym')
                    if ds is not None:
                        for s in ds.iter_symbols():
                            if s.name and s['st_shndx'] == 'SHN_UNDEF': undef.add(s.name.split('@')[0])
                    needed_rows.append((relp, so, needed))
                    for t in targets:
                        if any(n == t or n == tsoname[t] for n in needed):
                            common = sorted(undef & tdefs[t])
                            rev[t].append((relp, so, 'NEEDED', common))
                    # dlopen string mention (scan whole ELF file)
                    with open(p,'rb') as f: data = f.read()
                    for t in targets:
                        if pat[t].search(data):
                            via_needed = any(n == t or n == tsoname[t] for n in needed)
                            mentions[t].append((relp, 'NEEDED' if via_needed else 'string-only'))
            except Exception:
                err_count += 1
        elif sz <= 2 * 1024 * 1024 and (fn.endswith(('.sh','.js','.json','.cfg','.conf','.xml','.txt','.ini','.js.bin','.mjs')) or fn in ('rcS','Version')):
            try:
                with open(p,'rb') as f: data = f.read()
                for t in targets:
                    if pat[t].search(data): mentions[t].append((relp, 'text-mention'))
            except Exception: pass

print('ELF scanned:', elf_count, 'errors:', err_count, 'needed_rows:', len(needed_rows))
with open(os.path.join(outdir,'rootfs_elf_needed.tsv'),'w',encoding='utf-8') as fo:
    fo.write('path\tsoname\tneeded\n')
    for relp, so, needed in needed_rows:
        fo.write('%s\t%s\t%s\n' % (relp, so, ','.join(needed)))
with open(os.path.join(outdir,'same_basename_copies.tsv'),'w',encoding='utf-8') as fo:
    fo.write('basename\tpath\tsize\tsha256\n')
    for fn, relp, sz, h in sorted(same_names):
        fo.write('%s\t%s\t%d\t%s\n' % (fn, relp, sz, h))
    print('same_basename_copies:', same_names)
summary = {}
for t in targets:
    s = short[t]
    revs = sorted(rev[t], key=lambda x: (x[2], x[0]))
    summary[t] = {'soname': tsoname[t], 'defined_symbols_total': len(tdefs[t]), 'needed_by': [r[0] for r in revs if r[2]=='NEEDED'], 'mentions': [(r[0], r[1]) for r in mentions[t]], 'needed_consumer_count': sum(1 for r in revs if r[2]=='NEEDED')}
    with open(os.path.join(outdir,'revdeps_%s.tsv' % s),'w',encoding='utf-8') as fo:
        fo.write('kind\tconsumer_path\tconsumer_soname\timported_common_count\tsymbols\n')
        for relp, so, kind, common in revs:
            fo.write('%s\t%s\t%s\t%d\t%s\n' % (kind, relp, so, len(common), ' | '.join(common)))
        for relp, kind in sorted(set((a,b) for a,b in mentions[t] if b != 'NEEDED')):
            fo.write('%s\t%s\t\t0\t\n' % (kind, relp))
    with open(os.path.join(outdir,'revdeps_imports_%s.txt' % s),'w',encoding='utf-8') as fo:
        for relp, so, kind, common in revs:
            if kind != 'NEEDED': continue
            for sym in common: fo.write('%s\t%s\n' % (relp, sym))
    print('%-22s needed_by=%d mentions=%d' % (t, sum(1 for r in revs if r[2]=='NEEDED'), len(mentions[t])))
    for relp, so, kind, common in revs:
        print('   NEEDED', relp, 'common_imports=', len(common))
    for relp, kind in sorted(set((a,b) for a,b in mentions[t] if b != 'NEEDED'))[:10]:
        print('   MENTION', kind, relp)
json.dump(summary, open(os.path.join(outdir,'revdeps_summary.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('DONE')
