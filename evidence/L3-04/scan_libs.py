import os, sys, json, hashlib, struct, subprocess
from elftools.elf.elffile import ELFFile
from elftools.elf.dynamic import DynamicSection

root = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else '.'

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

rows = []
for name in sorted(os.listdir(root)):
    p = os.path.join(root, name)
    st = os.lstat(p)
    islink = os.path.islink(p)
    r = {'name': name, 'type': 'link' if islink else ('file' if os.path.isfile(p) else 'other'),
         'size': st.st_size, 'mode': oct(st.st_mode & 0o7777), 'sha256': None, 'to': None}
    if islink:
        r['to'] = os.readlink(p)
        real = os.path.realpath(p)
        r['size'] = os.stat(real).st_size
        r['sha256'] = sha256(real) if os.path.isfile(real) else None
    elif os.path.isfile(p):
        r['sha256'] = sha256(p)
    if r['type'] in ('file', 'link') and (name.endswith('.so') or '.so.' in name):
        try:
            with open(p, 'rb') as f:
                ef = ELFFile(f)
                r['elf_class'] = ef.elfclass
                r['machine'] = ef.header['e_machine']
                r['e_type'] = ef.header['e_type']
                dyn = ef.get_section_by_name('.dynamic')
                needed = []; soname = None; rpath = False; runpath = False; flags = None; flags1 = None
                if dyn is not None:
                    for t in dyn.iter_tags():
                        if t.entry.d_tag == 'DT_NEEDED': needed.append(t.needed)
                        elif t.entry.d_tag == 'DT_SONAME': soname = t.soname
                        elif t.entry.d_tag == 'DT_RPATH': rpath = True
                        elif t.entry.d_tag == 'DT_RUNPATH': runpath = True
                        elif t.entry.d_tag == 'DT_FLAGS': flags = t.entry.d_val
                        elif t.entry.d_tag == 'DT_FLAGS_1': flags1 = t.entry.d_val
                r['soname'] = soname or ''
                r['needed'] = needed
                r['rpath_present'] = rpath; r['runpath_present'] = runpath
                r['flags'] = flags; r['flags_1'] = flags1
                ds = ef.get_section_by_name('.dynsym')
                named_def = named_undef = 0; funcs = objs = 0; total = 0
                top = {}
                if ds is not None:
                    for s in ds.iter_symbols():
                        total += 1
                        nm = s.name
                        if not nm: continue
                        if s['st_shndx'] == 'SHN_UNDEF': named_undef += 1; continue
                        named_def += 1
                        if s['st_info']['type'] == 'STT_FUNC': funcs += 1
                        elif s['st_info']['type'] == 'STT_OBJECT': objs += 1
                        key = nm.split('@')[0]
                        # C++ Itanium: take leading _ZNS/_ZN... first identifier after _ZN; else C prefix up to _
                        if key.startswith('_Z'):
                            pref = '_Z'
                        else:
                            pref = key.split('_')[0][:24]
                        top[pref] = top.get(pref, 0) + 1
                r['dynsym_total'] = total
                r['dynsym_named_def'] = named_def
                r['dynsym_named_undef'] = named_undef
                r['dynsym_def_func'] = funcs
                r['dynsym_def_obj'] = objs
                r['top_prefix'] = sorted(top.items(), key=lambda kv: -kv[1])[:8]
                r['sections'] = len(ef._section_name_map) if hasattr(ef, '_section_name_map') else None
        except Exception as e:
            r['elf_error'] = str(e)[:200]
    rows.append(r)

json.dump(rows, open(os.path.join(out, 'libs_identify.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for r in rows:
    print('%-46s %-4s %9d %s son=%s def=%s und=%s need=%s' % (r['name'], r['type'], r['size'], (r['sha256'] or '')[:12], r.get('soname',''), r.get('dynsym_named_def',''), r.get('dynsym_named_undef',''), ','.join(r.get('needed') or [])[:70]))
print('TOTAL entries', len(rows), 'files', sum(1 for r in rows if r['type']=='file'), 'links', sum(1 for r in rows if r['type']=='link'))
so = [r for r in rows if r['name'].endswith('.so') or '.so.' in r['name']]
print('SO entries', len(so))
import collections
print('unique basenames', len(set(r['name'] for r in so)))