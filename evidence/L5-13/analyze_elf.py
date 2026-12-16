#!/usr/bin/env python3
"""L5-13 两个原生库 ELF 元数据 / dynsym / JS API 方法表 / 端点与 SQL / 中文串摘录。
用法: python3 analyze_elf.py <libs 目录> <输出目录>
"""
import sys, os, re, json, hashlib, subprocess, collections
LIBDIR, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, errors='replace').stdout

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
    rp_build = any(('data1' in l) or ('workspace' in l) or ('yd-dictpen' in l) or ('/home/' in l) or ('/tmp/' in l) for l in rp)
    hdr = [l.strip() for l in run(['readelf', '-h', p]).splitlines() if any(k in l for k in ('Class:', 'Machine:', 'Type:', 'Entry point'))]
    secs = [l.split()[1] for l in run(['readelf', '-S', '-W', p]).splitlines() if '] .' in l]
    report[f] = {
        'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'md5': hashlib.md5(data).hexdigest(),
        'elf_header': hdr, 'soname': soname, 'needed_count': len(needed), 'needed': needed,
        'rpath_kind': rp_kind, 'rpath_present': bool(rp), 'rpath_contains_build_path': rp_build,
        'sections': secs,
        'dynsym_count': len(syms),
        'exported_count': sum(1 for s in syms if s['ndx'] != 'UND'),
        'exported_func': sum(1 for s in syms if s['ndx'] != 'UND' and s['type'] == 'FUNC'),
        'exported_object': sum(1 for s in syms if s['ndx'] != 'UND' and s['type'] == 'OBJECT'),
        'imported_count': sum(1 for s in syms if s['ndx'] == 'UND'),
        'dynsym': syms,
        'plain_func': [{'name': s['name'], 'size': s['size'], 'bind': s['bind']} for s in syms if s['ndx'] != 'UND' and s['type'] == 'FUNC' and not s['name'].startswith('_Z')],
        'plain_object': [{'name': s['name'], 'size': s['size'], 'bind': s['bind']} for s in syms if s['ndx'] != 'UND' and s['type'] == 'OBJECT' and not s['name'].startswith('_Z')],
    }

json.dump(report, open(os.path.join(OUT, 'elf_report.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# ---- JS API method tables ----
methods = {'libs': sorted(report.keys()), 'classes': {}, 'signals': {}, 'plain_func_by_lib': {}, 'plain_object_by_lib': {}}
for f, rep in report.items():
    ex = [s for s in rep['dynsym'] if s['ndx'] != 'UND' and s['type'] == 'FUNC']
    methods['plain_func_by_lib'][f] = rep['plain_func']
    methods['plain_object_by_lib'][f] = rep['plain_object']
    cls = collections.defaultdict(lambda: {'js_facing': {}, 'other': {}})
    for s in ex:
        d = s['demangled']
        mm = re.match(r'^(JS[A-Za-z0-9_]+Proxy)::([A-Za-z_~][A-Za-z0-9_]*)\(', d)
        if mm:
            cn, mn = mm.group(1), mm.group(2)
            if mn.startswith('~'): continue
            sig = d[d.index('('):][:260]
            bucket = 'js_facing' if (sig.lstrip('(').startswith('JQFunctionCallbackInfo&') or sig.lstrip('(').startswith('JQAsyncCallbackInfo&')) else 'other'
            cls[cn][bucket].setdefault(mn, sig)
    for cn, v in cls.items():
        methods['classes'][cn] = {'js_facing_count': len(v['js_facing']), 'other_count': len(v['other']),
                                  'js_facing': dict(sorted(v['js_facing'].items())), 'other': dict(sorted(v['other'].items()))}

json.dump(methods, open(os.path.join(OUT, 'jsapi_methods.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- strings: urls / sql / paths / chinese messages ----
URLRE = re.compile(rb'https?://[A-Za-z0-9._~:/?#@!$&()*+,;=%-]{4,}')
SQLRE = re.compile(rb'\b(SELECT|INSERT|UPDATE|DELETE|CREATE|PRAGMA|DROP)\b[ -~]{4,}')
def chinese_runs(data, minlen=4):
    out = set(); cur = []
    for ch in data.decode('utf-8', 'ignore'):
        if ('\u4e00' <= ch <= '\u9fff') or ch in '，。！？：；、（）【】《》“”‘’…％%·-—0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ /._:':
            cur.append(ch)
        else:
            if sum(1 for c in cur if '\u4e00' <= c <= '\u9fff') >= minlen or (sum(1 for c in cur if '\u4e00' <= c <= '\u9fff') >= 1 and len(''.join(cur)) >= 6):
                s = ''.join(cur).strip()
                if len(s) >= 4: out.add(s)
            cur = []
    return sorted(out)

SECRET_KV = re.compile(r'(?i)(key|sign|token|secret|passwd|password|sn)=([^&\s]{2,})')
def redact(s):
    return SECRET_KV.sub(lambda m: m.group(1) + '=****', s)

strdump = []
for f in sorted(report.keys()):
    p = os.path.join(LIBDIR, f)
    data = open(p, 'rb').read()
    strdump.append('== ' + f)
    us = sorted({u.decode('utf-8', 'ignore') for u in URLRE.findall(data)})
    strdump.append('-- urls (%d)' % len(us))
    strdump += [redact(u) for u in us]
    ps = run(['strings', '-n', '4', p]).splitlines()
    SQLKW = re.compile(r'^(select|insert|update|delete|create|drop|pragma)\b', re.I)
    SQLS = sorted({s.strip() for s in ps if SQLKW.match(s.strip()) and len(s) < 400 and not s.startswith('_Z')})
    strdump.append('-- sql (%d)' % len(SQLS))
    strdump += SQLS
    BUILD = re.compile(r'(/data1/|yd-dictpen|/home/|/workspace/)')
    def maskpath(s):
        if BUILD.search(s):
            return '<redacted-build-path>/' + s.replace('\\\\', '/').rsplit('/', 1)[-1]
        return s
    urls_from_strings = sorted({redact(s) for s in ps if 'http://' in s or 'https://' in s})
    strdump.append('-- urls-from-strings (%d)' % len(urls_from_strings))
    strdump += urls_from_strings
    paths = sorted({maskpath(s) for s in ps if ('/' in s and not s.startswith('_Z') and ('data/' in s or s.startswith('/') or '.db' in s or '.dat' in s or '.so' in s or 'pkg/' in s))})
    strdump.append('-- paths/files (%d)' % len(paths))
    strdump += paths[:200]
    cn = chinese_runs(data)
    strdump.append('-- chinese-runs (%d)' % len(cn))
    strdump += cn[:600]
open(os.path.join(OUT, 'so_strings_filtered.txt'), 'w', encoding='utf-8').write('\n'.join(strdump) + '\n')

# endpoints json from .so
ep = {}
for f in sorted(report.keys()):
    data = open(os.path.join(LIBDIR, f), 'rb').read()
    ep[f] = sorted({redact(u.decode('utf-8', 'ignore')) for u in URLRE.findall(data)})
json.dump(ep, open(os.path.join(OUT, 'endpoints_so.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK', list(report.keys()), {k: v['dynsym_count'] for k, v in report.items()})
