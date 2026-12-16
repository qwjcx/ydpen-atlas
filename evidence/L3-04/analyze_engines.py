import os, sys, json, hashlib, subprocess, re, collections
from elftools.elf.elffile import ELFFile

libdir = sys.argv[1]
outdir = sys.argv[2]
libs = sys.argv[3:]
os.makedirs(outdir, exist_ok=True)

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

def demangle(names):
    if not names: return []
    r = subprocess.run(['c++filt'], input='\n'.join(names), text=True, capture_output=True)
    out = r.stdout.splitlines()
    if len(out) != len(names):
        out = (out + [''] * len(names))[:len(names)]
    return out

meta_all = {}
for lib in libs:
    short = lib.replace('.so', '').replace('lib', '', 1)
    p = os.path.join(libdir, lib)
    st = os.stat(p)
    m = {'file': lib, 'path_rel': 'oem/YoudaoDictPen/output/libs/' + lib, 'size': st.st_size,
         'mode': oct(st.st_mode & 0o7777), 'sha256': sha256(p)}
    with open(p, 'rb') as f:
        ef = ELFFile(f)
        h = ef.header
        m['elf_class'] = ef.elfclass
        m['little_endian'] = ef.little_endian
        m['e_type'] = str(h['e_type'])
        m['e_machine'] = str(h['e_machine'])
        m['e_entry'] = h['e_entry']
        m['e_flags'] = h['e_flags']
        m['phnum'] = h['e_phnum']
        m['shnum'] = h['e_shnum']
        m['has_symtab'] = ef.get_section_by_name('.symtab') is not None
        m['has_debug'] = any(s.name.startswith('.debug') for s in ef.iter_sections())
        m['has_build_id'] = ef.get_section_by_name('.note.gnu.build-id') is not None
        m['has_interp'] = ef.get_section_by_name('.interp') is not None
        m['sections'] = [{'name': s.name, 'addr': hex(s['sh_addr']), 'size': s['sh_size']} for s in ef.iter_sections()]
        dyn = ef.get_section_by_name('.dynamic')
        needed = []; soname = ''; has_rpath = False; has_runpath = False; flags = None; flags1 = None; bind_now = False
        if dyn is not None:
            for t in dyn.iter_tags():
                tag = t.entry.d_tag
                if tag == 'DT_NEEDED': needed.append(t.needed)
                elif tag == 'DT_SONAME': soname = t.soname
                elif tag == 'DT_RPATH': has_rpath = True
                elif tag == 'DT_RUNPATH': has_runpath = True
                elif tag == 'DT_FLAGS': flags = t.entry.d_val
                elif tag == 'DT_FLAGS_1': flags1 = t.entry.d_val
                elif tag == 'DT_BIND_NOW': bind_now = True
        m['soname'] = soname; m['needed'] = needed
        m['rpath_present'] = has_rpath; m['runpath_present'] = has_runpath
        m['dt_flags'] = flags; m['dt_flags_1'] = flags1; m['bind_now'] = bind_now or bool((flags or 0) & 8)
        vn = {}
        verneed = ef.get_section_by_name('.gnu.version_r')
        if verneed is not None:
            for ent, aux in verneed.iter_versions():
                vn[ent.name] = [str(v.name) for v in aux]
        m['version_needs'] = vn
        ds = ef.get_section_by_name('.dynsym')
        rows = []
        by_bind = collections.Counter(); by_type = collections.Counter()
        ndef = nundef = 0; def_bind = collections.Counter(); def_type = collections.Counter()
        cpp_def = c_def = 0
        for idx, s in enumerate(ds.iter_symbols()):
            nm = s.name
            if not nm: continue
            shndx = s['st_shndx']
            defined = shndx != 'SHN_UNDEF'
            bind = s['st_info']['bind']; typ = s['st_info']['type']
            by_bind[bind] += 1; by_type[typ] += 1
            if defined:
                ndef += 1; def_bind[bind] += 1; def_type[typ] += 1
                if nm.startswith('_Z'): cpp_def += 1
                else: c_def += 1
            else:
                nundef += 1
            rows.append({'idx': idx, 'value': hex(s['st_value']), 'size': s['st_size'], 'bind': bind, 'type': typ, 'shndx': str(shndx), 'defined': defined, 'name': nm})
        allnames = [r['name'] for r in rows]
        dm = demangle(allnames)
        for r, d in zip(rows, dm): r['demangled'] = d
        m['dynsym'] = {'total': len(rows), 'named': len(rows), 'named_defined': ndef, 'named_undef': nundef,
                       'by_bind': dict(by_bind), 'by_type': dict(by_type), 'defined_by_bind': dict(def_bind),
                       'defined_by_type': dict(def_type), 'defined_cpp_mangled': cpp_def, 'defined_c_like': c_def}
        # full named dynsym TSV
        with open(os.path.join(outdir, 'dynsym_%s.tsv' % short), 'w', encoding='utf-8') as fo:
            fo.write('idx\tvalue\tsize\tbind\ttype\tshndx\tdefined\tname\tdemangled\n')
            for r in rows:
                fo.write('%d\t%s\t%d\t%s\t%s\t%s\t%s\t%s\t%s\n' % (r['idx'], r['value'], r['size'], r['bind'], r['type'], r['shndx'], '1' if r['defined'] else '0', r['name'], r['demangled'].replace('\t',' ')))
        # grouped defined symbols
        groups = collections.defaultdict(list)
        for r in rows:
            if not r['defined']: continue
            d = r['demangled']
            if d != r['name'] and '::' in d:
                base = d.split('(')[0]
                g = '::'.join(base.split('::')[:2])
                if g.startswith('youdao::') or g.startswith('vhuman'): g = '::'.join(base.split('::')[:3]) if base.count('::') >= 2 else g
            else:
                nm = r['name']
                g = nm.split('_')[0] if '_' in nm else '(other)'
                if len(g) < 3: g = '(other)'
            groups[g].append(r)
        with open(os.path.join(outdir, 'exports_grouped_%s.tsv' % short), 'w', encoding='utf-8') as fo:
            fo.write('group\tdefined_symbols\tsamples\n')
            for g, rs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
                fo.write('%s\t%d\t%s\n' % (g.replace('\t',' '), len(rs), ' | '.join(x['name'] for x in rs[:4])))
        m['group_count'] = len(groups)
        m['top_groups'] = [(g, len(rs)) for g, rs in sorted(groups.items(), key=lambda kv: -len(kv[1]))[:12]]
        # key API selection
        kr = re.compile(r'(?i)(init|create|destroy|release|process|run|start|stop|reset|recogn|decod|encod|synth|translat|search|load|unload|open|close|feed|accept|set|get|version|prepare|execut|infer|predict|waveform|text|audio|image|build|insert|query|score|index|match|token|vocab)')
        bad = re.compile(r'(::__|::_|^std::|^__gnu|^cereal|^nlohmann|^_ZSt|^_ZNSt|^_ZNKSt|^_ZTV|^_ZTI|^_ZTS|vtable|typeinfo|_M_|operator)')
        api = []
        for r in rows:
            if not r['defined']: continue
            nm = r['name']; d = r['demangled']
            if bad.search(d): continue
            disp = d if d != nm else nm
            if kr.search(disp) or kr.search(nm):
                api.append((r['value'], nm, disp, r['type'], r['size']))
        api.sort(key=lambda x: (len(x[1]), x[1]))
        m['api_count_matched'] = len(api)
        m['key_api'] = [{'addr': a, 'name': n, 'demangled': d, 'type': t, 'size': s} for a, n, d, t, s in api[:80]]
        # strings
        data = open(p, 'rb').read()
        asc = re.findall(rb'[ -~]{5,}', data)
        # utf8 chinese-bearing strings: runs of printable utf8
        utf = re.findall(rb'(?:[\x20-\x7e]|[\xe4-\xe9][\x80-\xbf]{2}){6,}', data)
        allstr = set()
        for b in asc + utf:
            try: s = b.decode('utf-8', 'strict')
            except Exception: continue
            if len(s) >= 6: allstr.add(s)
        red = re.compile(r'(?i)(key\s*[=:]|token|secret|password|passwd|credential|authorization|bearer|/home/|\\users\\|sn\s*[=:])')
        clean = sorted(s for s in allstr if not red.search(s))
        kw_model = re.compile(r'(?i)\.(rknn|param|bin|model|tflite|onnx|dat|vocab|dict|json|cfg|ini|txt|nf|lm|pb|so)(\b|$)|model|vocab|label|piece|dict|config')
        kw_ver = re.compile(r'(?i)(version|build|youdao|yocr|ytts|yasr|nmt|qwen|fuzzy|vhuman|engine|license|copyright|\b(19|20)\d\d[-/]\d\d)')
        def w(name, seq, cap=400):
            with open(os.path.join(outdir, name), 'w', encoding='utf-8') as fo:
                for s in seq[:cap]: fo.write(s[:400] + '\n')
        models = sorted(s for s in clean if kw_model.search(s))
        vers = sorted(s for s in clean if kw_ver.search(s))
        w('strings_model_%s.txt' % short, models, 500)
        w('strings_ver_%s.txt' % short, vers, 500)
        m['strings'] = {'ascii_runs': len(asc), 'utf8_runs': len(utf), 'unique_clean': len(clean), 'model_kw': len(models), 'ver_kw': len(vers)}
        m['sample_key_strings'] = vers[:15]
    meta_all[lib] = m
    print('%-26s sha=%s size=%d def=%d undef=%d groups=%d api=%d strings=%d' % (lib, m['sha256'][:12], m['size'], m['dynsym']['named_defined'], m['dynsym']['named_undef'], m['group_count'], m['api_count_matched'], m['strings']['unique_clean']))

json.dump(meta_all, open(os.path.join(outdir, 'engines_elf_meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('WROTE', os.path.join(outdir, 'engines_elf_meta.json'))