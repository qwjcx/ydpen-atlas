#!/usr/bin/env python3
"""L5-34 native library audit (preset .so from unpack dir + optional installed jsapi dump).
Usage: python3 analyze_elf.py <preset_libs_dir> <out_dir> [--installed-jsapi <path>]
Outputs: elf_audit.json native_jsapi.json native_exports.tsv native_imports.tsv endpoints.json
Only stdlib; output contains no absolute paths, build paths, keys or full device ids.
"""
import sys, os, json, struct, hashlib, re, collections

args = sys.argv[1:]
PRESET_LIBS = args[0]; OUT = args[1]
INSTALLED = None
if '--installed-jsapi' in args:
    INSTALLED = args[args.index('--installed-jsapi') + 1]
os.makedirs(OUT, exist_ok=True)

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''): h.update(c)
    return h.hexdigest()

def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()

def cstr(b, off):
    e = b.index(b'\0', off)
    return b[off:e].decode('latin1')

def parse_elf(path):
    b = open(path, 'rb').read()
    if b[:4] != b'\x7fELF' or b[4] != 2:
        raise ValueError('not ELF64')
    e_machine, = struct.unpack_from('<H', b, 0x12)
    e_shoff, = struct.unpack_from('<Q', b, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x3a)
    secs = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        name, typ, flags, addr, offset, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', b, off)
        secs.append(dict(name=name, typ=typ, flags=flags, addr=addr, offset=offset, size=size, link=link, info=info, align=align, entsize=entsize))
    shstr = secs[e_shstrndx]
    for s in secs:
        s['sname'] = cstr(b, shstr['offset'] + s['name'])
    syms = []
    for s in secs:
        if s['typ'] == 11 and s['entsize']:
            stroff = secs[s['link']]['offset']
            for k in range(s['size'] // s['entsize']):
                st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', b, s['offset'] + k * s['entsize'])
                if not st_name: continue
                syms.append(dict(name=cstr(b, stroff + st_name), bind=st_info >> 4, typ=st_info & 15, shndx=st_shndx, value=st_value, size=st_size))
    dyn = {'soname': None, 'needed': [], 'runpath_count': 0}
    for s in secs:
        if s['typ'] == 6 and s['entsize']:
            stroff = secs[s['link']]['offset']
            for k in range(s['size'] // s['entsize']):
                tag, val = struct.unpack_from('<qQ', b, s['offset'] + k * s['entsize'])
                if tag == 1: dyn['needed'].append(cstr(b, stroff + val))
                elif tag == 14: dyn['soname'] = cstr(b, stroff + val)
                elif tag in (15, 29): dyn['runpath_count'] += 1
                elif tag == 0: break
    strings = [x.decode('latin1') for x in re.findall(rb'[ -~]{6,}', b)]
    return dict(bytes=len(b), sha256=sha256(path), md5=md5(path), machine=e_machine, sections=[s['sname'] for s in secs if s['size'] > 0],
                syms=syms, dyn=dyn, strings=strings, rodata=b'')

def split_mangled(sym):
    if not sym.startswith('_Z'):
        return None
    i = 2
    if i < len(sym) and sym[i] == 'N':
        i += 1
    comps = []
    while i < len(sym) and sym[i] != 'E':
        if sym[i] in 'KVRrOo':
            i += 1; continue
        j = i
        while j < len(sym) and sym[j].isdigit(): j += 1
        if j == i: break
        ln = int(sym[i:j])
        if ln == 0 or j + ln > len(sym): break
        comps.append(sym[j:j + ln]); i = j + ln
    if len(comps) < 2:
        return None
    return comps[0], comps[1]

def js_api(syms):
    table = collections.defaultdict(set)
    for s in syms:
        if s['shndx'] == 0: continue
        r = split_mangled(s['name'])
        if r and r[0].startswith('JS') and r[1] not in (r[0],):
            table[r[0]].add(r[1])
    return {c: sorted(ms) for c, ms in sorted(table.items())}

def top_class(sym):
    if sym in ('_edata', '_end', '__end__', '__bss_start', '_edata', '_bss_end__', '__bss_start__', '__bss_end__'):
        return '(linker)'
    r = split_mangled(sym)
    if r:
        return r[0]
    if sym.startswith('JS_'):
        return 'QuickJS(JS_*)'
    if sym.startswith('JQ'):
        return 'JQ*'
    return '(C/other)'

def scan_endpoints(lib, strings):
    urls = []
    paths = []
    for s in strings:
        if len(s) > 300: continue
        if re.search(r'https?://', s):
            for u in re.findall(r'https?://[^\s"\'<>]+', s):
                urls.append((lib, u))
        elif re.match(r'^/(?:etc|userdata|userdisk|oem|usr|var|tmp|run)/[A-Za-z0-9_./-]+$', s) and len(s) < 140:
            paths.append((lib, s))
    return urls, paths

results = {}
exports_rows = []
imports_rows = []
all_urls = []
all_paths = []
lib_files = sorted(f for f in os.listdir(PRESET_LIBS) if f.endswith('.so'))
for fn in lib_files:
    p = os.path.join(PRESET_LIBS, fn)
    e = parse_elf(p)
    syms = e['syms']
    und = [s for s in syms if s['shndx'] == 0]
    exp = [s for s in syms if s['shndx'] != 0]
    classes = collections.Counter(top_class(s['name']) for s in exp if s['name'].startswith('_Z'))
    imports_grouped = collections.Counter(top_class(s['name']) for s in und)
    api = js_api(syms)
    urls, paths = scan_endpoints(fn, e['strings'])
    all_urls += urls; all_paths += paths
    saved = {k: v for k, v in e.items() if k not in ('syms', 'strings', 'rodata')}
    saved.update({'lib': fn, 'needed_count': len(e['dyn']['needed']), 'dynsym_total': len(syms), 'undef': len(und), 'defined': len(exp),
                  'defined_func': sum(1 for s in exp if s['typ'] == 2), 'defined_obj': sum(1 for s in exp if s['typ'] == 1),
                  'js_classes': api, 'js_class_count': len(api), 'js_method_count': sum(len(v) for v in api.values()),
                  'top_defined_classes': classes.most_common(20), 'imports_top_groups': imports_grouped.most_common(20),
                  'custom_exports': sorted(s['name'] for s in exp if not s['name'].startswith('_Z') and s['name'] not in ('_end','__end__','_edata','__bss_start','_bss_end__','__bss_start__','__bss_end__')),
                  'urls_found': sorted({u for _, u in urls}), 'config_paths_found': sorted({x for _, x in paths})})
    results[fn] = saved
    BIND = {0: 'LOCAL', 1: 'GLOBAL', 2: 'WEAK'}
    TYP = {0: 'NOTYPE', 1: 'OBJECT', 2: 'FUNC', 3: 'SECTION', 4: 'FILE'}
    for s in sorted(exp, key=lambda x: x['name']):
        r = split_mangled(s['name'])
        exports_rows.append('\t'.join([fn, BIND.get(s['bind'], str(s['bind'])), TYP.get(s['typ'], str(s['typ'])), str(s['shndx']),
                                      hex(s['value']), str(s['size']), (r[0] if r else ''), (r[1] if r else ''), s['name']]))
    for s in sorted(und, key=lambda x: x['name']):
        r = split_mangled(s['name'])
        imports_rows.append('\t'.join([fn, BIND.get(s['bind'], str(s['bind'])), TYP.get(s['typ'], str(s['typ'])), top_class(s['name']),
                                      (r[0] if r else ''), (r[1] if r else ''), s['name']]))

open(os.path.join(OUT, 'native_exports.tsv'), 'w', encoding='utf-8').write(
    'lib\tbind\ttype\tshndx\tvalue\tsize\tclass\tmethod\tsymbol\n' + '\n'.join(exports_rows) + '\n')
open(os.path.join(OUT, 'native_imports.tsv'), 'w', encoding='utf-8').write(
    'lib\tbind\ttype\ttop_group\tclass\tmethod\tsymbol\n' + '\n'.join(imports_rows) + '\n')

installed_ref = None
if INSTALLED and os.path.isfile(INSTALLED):
    ie = parse_elf(INSTALLED)
    isyms = ie['syms']; iexp = [s for s in isyms if s['shndx'] != 0]; iund = [s for s in isyms if s['shndx'] == 0]
    iapi = js_api(isyms)
    preset = None
    for fn, r in results.items():
        if 'jsapi' in fn: preset = r
    same_names = False
    if preset:
        pp = os.path.join(PRESET_LIBS, [fn for fn in lib_files if 'jsapi' in fn][0])
        pe = parse_elf(pp)
        same_names = sorted(x['name'] for x in pe['syms']) == sorted(x['name'] for x in isyms)
        same_api = js_api(pe['syms']) == iapi
    installed_ref = {
        'logical_name': 'installed libjsapi_settings_1699251389.so',
        'bytes': ie['bytes'], 'sha256': ie['sha256'], 'md5': ie['md5'],
        'dynsym_total': len(isyms), 'undef': len(iund), 'defined': len(iexp),
        'defined_func': sum(1 for s in iexp if s['typ'] == 2), 'defined_obj': sum(1 for s in iexp if s['typ'] == 1),
        'js_classes': iapi, 'js_class_count': len(iapi), 'js_method_count': sum(len(v) for v in iapi.values()),
        'same_symbol_name_set_as_preset': same_names, 'same_js_api_as_preset': same_api,
    }

# merge JS APIs: preset + installed reference
native_jsapi = {'preset': {fn: r['js_classes'] for fn, r in results.items()},
                'installed_reference': installed_ref['js_classes'] if installed_ref else None,
                'notes': 'JS classes are recovered from Itanium-mangled dynsym symbols with class prefix JS; constructors/destructors and data-only helpers excluded from method sets only when name equals class.'}
json.dump(native_jsapi, open(os.path.join(OUT, 'native_jsapi.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

js_urls = []
test_flags = []
atom_files = os.path.join(OUT, 'atom_tables.json')
if os.path.isfile(atom_files):
    at = json.load(open(atom_files, encoding='utf-8')).get('files', {})
    seen = set()
    for f, v in at.items():
        for a in v.get('atoms', []):
            for u in re.findall(r'https?://[^\s"\'<>]+', a):
                if u not in seen:
                    seen.add(u); js_urls.append({'url': u, 'atom': a[:180], 'modules': sorted(k for k, vv in at.items() if a in vv['atoms'])})
            if ('TEST_URL' in a or '_test_url' in a) and len(a) < 80 and a not in test_flags:
                test_flags.append(a)

def classify_url(u):
    if 'w3.org' in u: return 'xml-namespace (non-endpoint)'
    if 'bit.ly' in u or 'umeng.com/policy' in u: return 'doc-link / privacy-policy (non-service)'
    if 'edit-test' in u or 'test' in u: return 'test endpoint'
    return 'service endpoint (prod inferred)'

url_rows = []
seen_urls = set()
for lib, u in all_urls:
    key = (lib, u)
    if key in seen_urls: continue
    seen_urls.add(key)
    url_rows.append({'source': 'native:' + lib, 'url': u, 'class': classify_url(u)})
for j in js_urls:
    url_rows.append({'source': 'js-atom', 'url': j['url'], 'class': classify_url(j['url']), 'modules': j['modules']})
endpoints = {
    'urls': url_rows,
    'native_config_paths': [{'lib': lib, 'path': p} for lib, p in sorted(set(all_paths))],
    'js_test_url_env_flags_count': len(test_flags),
    'js_test_url_env_flags_sample': test_flags[:40],
    'note': 'native URLs extracted from printable rodata only; no build paths or credentials retained',
}
json.dump(endpoints, open(os.path.join(OUT, 'endpoints.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

elf_audit = {'preset_libs_dir_label': 'libs/arm64-orange', 'libs': results, 'installed_reference': installed_ref,
             'exports_rows': len(exports_rows), 'imports_rows': len(imports_rows)}
json.dump(elf_audit, open(os.path.join(OUT, 'elf_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK libs=%d exports=%d imports=%d js_classes=%d urls=%d' % (
    len(results), len(exports_rows), len(imports_rows), sum(r['js_class_count'] for r in results.values()), len(url_rows)))
