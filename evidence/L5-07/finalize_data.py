#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""finalize_data.py - sanitize ELF reports, build UI strings/API tables and diff preset vs installed .so.
Usage: python finalize_data.py <work_dir> <evidence_dir>"""
import sys, os, json, re, shutil

wd, ev = sys.argv[1], sys.argv[2]

def scrub_obj(o):
    if isinstance(o, dict): return {k: scrub_obj(v) for k, v in o.items()}
    if isinstance(o, list): return [scrub_obj(v) for v in o]
    if isinstance(o, str):
        s = o
        if ('/data' + '1/hardware') in s or ('Orange' + '_Package') in s: return '<build-path-redacted>'
        if re.match(r'^[A-Za-z]:', s): return '<local-path-redacted>'
        return s
    return o

# 1) atoms (already scrubbed in work dir) -> evidence
shutil.copyfile(os.path.join(wd, 'atoms_raw.json'), os.path.join(ev, 'atom_tables.json'))
atoms = json.load(open(os.path.join(ev, 'atom_tables.json'), encoding='utf-8'))

# 2) ELF reports sanitized
for src, dst in [('elf_raw.json', 'elf_report.json'), ('elf_installed_raw.json', 'elf_report_installed.json')]:
    e = json.load(open(os.path.join(wd, src), encoding='utf-8'))
    out = {}
    for p, r in e.items():
        base = os.path.basename(p)
        r = dict(r)
        r['path'] = base
        r['original_path'] = base
        r['rpath'] = ['<build-path-redacted>'] if r.get('rpath') else []
        r['rpath_entries_original'] = len(r.get('rpath', []))
        r = scrub_obj(r)
        out[base] = r
    json.dump(out, open(os.path.join(ev, dst), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

a = list(json.load(open(os.path.join(ev, 'elf_report.json'), encoding='utf-8')).values())[0]
b = list(json.load(open(os.path.join(ev, 'elf_report_installed.json'), encoding='utf-8')).values())[0]
diff = {
  'preset': {'file': 'libs/arm64-orange/libjsapi_softvideo.so', 'bytes': a['size'], 'sha256': a['sha256'], 'soname': a['soname'], 'runpath': a['runpath'], 'rpath_entries': a['rpath_entries_original']},
  'installed': {'file': 'libs/libjsapi_softvideo_1957935931.so', 'bytes': b['size'], 'sha256': b['sha256'], 'soname': b['soname'], 'runpath': b['runpath'], 'rpath_entries': b['rpath_entries_original']},
  'same_summary': a['summary'] == b['summary'],
  'summary': a['summary'],
  'same_jsapi': a['jsapi'] == b['jsapi'],
  'same_needed': a['needed'] == b['needed'],
  'needed_count': len(a['needed']),
  'size_delta_installed_minus_preset': b['size'] - a['size']
}
json.dump(diff, open(os.path.join(ev, 'elf_diff.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 3) UI strings (wide atoms)
def is_cjk(s): return any('\u4e00' <= c <= '\u9fff' for c in s)
ui = {}
for m, d in atoms.items():
    if d['wide']:
        ui[m] = {'count': len(d['wide']),
                 'cjk': [s for s in d['wide'] if is_cjk(s)],
                 'non_cjk_private_use_or_symbol': len([s for s in d['wide'] if not is_cjk(s)])}
json.dump(ui, open(os.path.join(ev, 'ui_strings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 4) strings_filtered.txt from preset .so
so = os.path.join(wd, 'installed_softvideo.so')  # not used for output except count; preset strings come from work dir
preset_so = os.path.join(wd, 'app', 'libs', 'arm64-orange', 'libjsapi_softvideo.so')
def extract_strings(path, minlen=4):
    d = open(path, 'rb').read()
    return [m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{' + str(minlen).encode() + rb',400}', d)]
def interesting(s):
    if s.startswith(('_Z', '_ITM', '__', '_GLOBAL', '_Unwind', '_Jv', '_dl', '_edata', '_end', 'GLIBC', 'CXXABI', 'GCC:', 'LIBAV', 'LIBSWRESAMPLE', 'NSt', 'ZN', 'ZNK', 'ZTS', 'ZTI', 'ZTV', 'ZTIZ', 'ZTI', 'ZTIN')):
        return False
    if ('/data' + '1/hardware') in s or ('Orange' + '_Package') in s: return False
    if len(s) >= 4 and sum(1 for c in s if c.isalnum() or c in ' _-.:/~()%<>=,+*&') / len(s) < 0.85: return False
    return True
for label, path, outp in [('preset', preset_so, 'so_strings_filtered.txt'), ('installed', os.path.join(wd, 'installed_softvideo.so'), 'so_strings_filtered_installed.txt')]:
    ss = extract_strings(path)
    keep = [s for s in ss if interesting(s)]
    with open(os.path.join(ev, outp), 'w', encoding='utf-8') as f:
        f.write('\n'.join(keep))
    print(label, 'strings total', len(ss), 'kept', len(keep))

# 5) so_api.json
def build_api(r, label):
    js = r['jsapi'].get('JSSoftVideoPlayerProxy', [])
    methods = []
    for x in r['exported_named']:
        n = x['name']
        mm = re.match(r'^_ZN22JSSoftVideoPlayerProxy(\d+)(\w+)E', n)
        if mm:
            ln = int(mm.group(1)); name = mm.group(2)[:ln]
            methods.append({'name': name, 'bytes': x['size'], 'mangled': n,
                            'takes_JQFunctionCallbackInfo': 'ER22JQFunctionCallbackInfo' in n})
    methods.sort(key=lambda z: (z['name'], z['bytes']))
    cb = [m for m in methods if m['takes_JQFunctionCallbackInfo']]
    cpp = [m for m in methods if not m['takes_JQFunctionCallbackInfo']]
    return {'file': os.path.basename(r.get('original_path', '')), 'dynsym_count': r['summary']['dynsym'],
            'exported_named': r['summary']['exported'], 'exported_func': r['summary']['exported_func'],
            'imported': r['summary']['imported'],
            'js_class': 'JSSoftVideoPlayerProxy', 'js_methods': js,
            'js_callback_methods': cb, 'cpp_methods': cpp,
            'methods_from_dynsym': methods,
            'module_init_export': [x for x in r['exported_named'] if x['name'] == 'custom_init_jsapis'],
            'imported_quickjs': r['imported'] and [x for x in r['imported'] if x.startswith('JS_')],
            'imported_ydal': sorted(set(x for x in r['imported'] if 'YDAL' in x)),
            'needed': r['needed']}
js_api = {}
for fn in ['elf_report.json', 'elf_report_installed.json']:
    r = list(json.load(open(os.path.join(ev, fn), encoding='utf-8')).values())[0]
    js_api[fn] = build_api(r, fn)
json.dump(js_api, open(os.path.join(ev, 'so_api.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('methods from dynsym', len(js_api['elf_report.json']['methods_from_dynsym']))