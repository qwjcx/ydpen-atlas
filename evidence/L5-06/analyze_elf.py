#!/usr/bin/env python3
"""L5-06 两个原生库的 ELF 元数据 / dynsym 全表 / JS API 方法表 / 关键字符串。
用法: python3 analyze_elf.py <libs 目录> <输出目录>
"""
import sys, os, re, json, hashlib, subprocess, collections
LIBDIR, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout

report = {}
for f in sorted(os.listdir(LIBDIR)):
    if not f.endswith('.so'): continue
    p = os.path.join(LIBDIR, f)
    data = open(p, 'rb').read()
    dyn = run(['readelf', '-d', p])
    syms = []
    for l in run(['readelf', '-W', '--dyn-syms', '-D', p]).splitlines():
        mm = re.match(r'\s*\d+:\s+([0-9a-f]+)\s+(\d+)\s+(\w+)\s+(\w+)\s+(\w+)\s+(\w+)\s+(\S+)\s*(.*)$', l)
        if mm:
            syms.append({'value': mm.group(1), 'size': int(mm.group(2)), 'type': mm.group(3), 'bind': mm.group(4),
                         'vis': mm.group(5), 'ndx': mm.group(6), 'name': mm.group(7)})
    mangled = [s for s in syms if s['name'].startswith('_Z')]
    dem = run(['c++filt'] + [s['name'] for s in mangled]).splitlines() if mangled else []
    di = 0
    for s in syms:
        if s['name'].startswith('_Z') and di < len(dem):
            s['demangled'] = dem[di]; di += 1
        else:
            s['demangled'] = s['name']
    needed = [l.split('[')[1].split(']')[0] for l in dyn.splitlines() if '(NEEDED)' in l]
    soname = [l.split('[')[1].split(']')[0] for l in dyn.splitlines() if '(SONAME)' in l]
    rp = [l for l in dyn.splitlines() if '(RPATH)' in l or '(RUNPATH)' in l]
    rp_kind = 'RPATH' if any('(RPATH)' in l for l in rp) else ('RUNPATH' if rp else None)
    rp_build = any(('data1' in l) or ('workspace' in l) for l in rp)
    hdr = [l.strip() for l in run(['readelf', '-h', p]).splitlines() if any(k in l for k in ('Class:', 'Machine:', 'Type:', 'Entry point'))]
    secs = [l.split()[1] for l in run(['readelf', '-S', '-W', p]).splitlines() if '] .' in l]
    report[f] = {
        'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'md5': hashlib.md5(data).hexdigest(),
        'elf_header': hdr, 'soname': soname, 'needed_count': len(needed), 'needed': needed,
        'rpath_kind': rp_kind, 'rpath_contains_build_path': rp_build,
        'sections': secs,
        'dynsym_count': len(syms),
        'exported_count': sum(1 for s in syms if s['ndx'] != 'UND'),
        'exported_func': sum(1 for s in syms if s['ndx'] != 'UND' and s['type'] == 'FUNC'),
        'exported_object': sum(1 for s in syms if s['ndx'] != 'UND' and s['type'] == 'OBJECT'),
        'imported_count': sum(1 for s in syms if s['ndx'] == 'UND'),
        'dynsym': syms,
    }
json.dump(report, open(os.path.join(OUT, 'elf_report.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# ---- JS API method tables ----
js = report['libjsapi_chinesebook.so']['dynsym']
ex = [s for s in js if s['ndx'] != 'UND' and s['type'] == 'FUNC']
cb = collections.defaultdict(list)
for s in ex:
    mm = re.match(r'^JSChineseBookProxy::([A-Za-z_][A-Za-z0-9_]*)\(', s['demangled'])
    if mm:
        cb[mm.group(1)].append({'sig': s['demangled'][s['demangled'].index('('):][:240], 'size': s['size'], 'bind': s['bind']})
jsf = {}
cbo = {}
for k, v in cb.items():
    if any(x['sig'].lstrip().startswith('(JQFunctionCallbackInfo&') or x['sig'].lstrip().startswith('(JQAsyncCallbackInfo&') for x in v):
        jsf[k] = v
    else:
        cbo[k] = v
media = {}
for s in ex:
    if 'JSMediaListProxy<' not in s['demangled']: continue
    mm = re.search(r'JSMediaListProxy<[^>]*>::([A-Za-z_~][A-Za-z0-9_]*)\(', s['demangled'])
    if not mm: continue
    name = mm.group(1)
    if name.startswith('~'): continue
    media.setdefault(name, {'sig': s['demangled'][s['demangled'].index('('):][:200], 'count': 0})
    media[name]['count'] += 1
media_js = {k: v for k, v in media.items() if v['sig'].lstrip().startswith('(JQAsyncCallbackInfo&')}
plain_func = [{'name': s['name'], 'size': s['size']} for s in js if s['ndx'] != 'UND' and s['type'] == 'FUNC' and not s['name'].startswith('_Z')]
plain_obj = [{'name': s['name'], 'size': s['size']} for s in js if s['ndx'] != 'UND' and s['type'] == 'OBJECT' and not s['name'].startswith('_Z')]
biz = report['libbusiness_chinesebook.so']['dynsym']
biz_ex = [s for s in biz if s['ndx'] != 'UND' and s['type'] == 'FUNC']
ns = collections.Counter()
for s in biz_ex:
    d = s['demangled']
    ns[d.split('::')[0][:60] if '::' in d else '(plain)'] += 1
methods = {
    'libjsapi': 'libjsapi_chinesebook.so',
    'JSChineseBookProxy': {'js_facing_count': len(jsf), 'callback_count': len(cbo),
                           'js_facing': {k: v[0]['sig'] for k, v in sorted(jsf.items())},
                           'callbacks': {k: v[0]['sig'] for k, v in sorted(cbo.items())}},
    'JSMediaListProxy': {'method_names': sorted(media.keys()), 'method_count': len(media),
                         'js_async_signatures': {k: v['sig'] for k, v in sorted(media_js.items())}},
    'module_init_exports': plain_func, 'plain_objects': plain_obj,
    'libbusiness_namespaces_top': ns.most_common(30),
    'libbusiness_func_total': len(biz_ex),
    'ydalapi_class_counts': collections.Counter(re.match(r'^\w+', s['demangled']).group(0) for s in biz_ex if s['demangled'].startswith(('YDALAPI', 'YDALBASEAPI', 'YChineseBookCommon'))).most_common(40),
}
json.dump(methods, open(os.path.join(OUT, 'jsapi_methods.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- filtered strings ----
out = []
for f in sorted(report):
    p = os.path.join(LIBDIR, f)
    s = run(['strings', '-n', '4', p]).splitlines()
    out.append('===== ' + f)
    urls = sorted({x for x in s if re.search(r'https?://|wss?://', x) and 'xmlns' not in x})
    out.append('[URLs] ' + str(len(urls)))
    out += ['  ' + u for u in urls]
    sql = sorted({x for x in s if re.match(r'^(SELECT|INSERT|UPDATE|DELETE|CREATE TABLE|PRAGMA)\b', x, re.I)})
    out.append('[SQL] ' + str(len(sql)))
    out += ['  ' + q for q in sql]
    paths = sorted({x for x in s if x.startswith(('/userdisk', '/tmp', '/usr', '/var')) and 'data1' not in x and 'workspace' not in x})
    out.append('[paths] ' + str(len(paths)))
    out += ['  ' + x for x in paths]
    files = sorted({x for x in s if re.search(r'\.(db|zip|json|dat|mp3|mp4|lrc|txt|dat)$', x) and len(x) < 80})
    out.append('[asset/files] ' + str(len(files)))
    out += ['  ' + x for x in files]
    out.append('[build-path strings redacted] ' + str(sum(1 for x in s if 'data1' in x or 'workspace' in x)))
open(os.path.join(OUT, 'so_strings_filtered.txt'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('OK', {f: (report[f]['dynsym_count'], report[f]['exported_count']) for f in report}, 'jsf', len(jsf), 'cb', len(cbo), 'media', len(media))
