#!/usr/bin/env python3
"""Remote (Linux) ELF analysis for L5-19 preset amr. Read-only on server data; extracts the two .so into a temp dir."""
import sys, os, json, hashlib, subprocess, collections, tempfile, shutil, base64, re

AMR = '/home/ydpen/ydpen/data/rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001707294117702.amr'
import zipfile
z = zipfile.ZipFile(AMR)
tmp = tempfile.mkdtemp(prefix='l519_elf_')
def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout

def top_split(dem):
    # split at first '::' outside <> ()
    depth = 0
    i = 0
    while i < len(dem) - 1:
        ch = dem[i]
        if ch in '<(':
            depth += 1
        elif ch in '>)':
            depth = max(0, depth - 1)
        elif ch == ':' and dem[i+1] == ':' and depth == 0:
            return dem[:i], dem[i+2:]
        i += 1
    return None, dem

report = {}
strdump = {}
try:
    for name in [n for n in z.namelist() if n.endswith('.so')]:
        base = os.path.basename(name)
        p = os.path.join(tmp, base)
        open(p, 'wb').write(z.read(name))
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
        rp_build = any(('data1' in l) or ('workspace' in l) or ('/home/' in l) for l in rp)
        hdr = [l.strip() for l in run(['readelf', '-h', p]).splitlines() if any(k in l for k in ('Class:', 'Machine:', 'Type:', 'Entry point'))]
        secs = [l.split()[1] for l in run(['readelf', '-S', '-W', p]).splitlines() if '] .' in l]
        strtab = run(['readelf', '-p', '.strtab', p])
        report[base] = {
            'pkg_path': name, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'md5': hashlib.md5(data).hexdigest(),
            'elf_header': hdr, 'soname': soname, 'needed_count': len(needed), 'needed': needed,
            'rpath_kind': rp_kind, 'rpath_contains_build_path': rp_build,
            'rpath_present': bool(rp),
            'sections': secs, 'has_symtab': any(s in ('.symtab',) for s in secs),
            'dynsym_count': len(syms),
            'exported_count': sum(1 for s in syms if s['ndx'] != 'UND'),
            'exported_func': sum(1 for s in syms if s['ndx'] != 'UND' and s['type'] == 'FUNC'),
            'exported_object': sum(1 for s in syms if s['ndx'] != 'UND' and s['type'] == 'OBJECT'),
            'imported_count': sum(1 for s in syms if s['ndx'] == 'UND'),
            'dynsym': syms,
        }
        s = run(['strings', '-n', '4', p]).splitlines()
        strdump[base] = s
finally:
    shutil.rmtree(tmp, ignore_errors=True)

json.dump(report, open(sys.argv[1] if len(sys.argv) > 1 else os.devnull, 'w'), ensure_ascii=False) if False else None

# ---- JS API grouping ----
def jsapi_tables(jar):
    syms = report[jar]['dynsym']
    ex = [s for s in syms if s['ndx'] != 'UND']
    classes = collections.OrderedDict()
    others = []
    for s in ex:
        d = s.get('demangled', s['name'])
        if not s['name'].startswith('_Z'):
            others.append({'name': s['name'], 'size': s['size'], 'type': s['type']})
            continue
        cls, rest = top_split(d)
        if cls is None:
            others.append({'demangled': d, 'size': s['size'], 'type': s['type']})
            continue
        # method = up to first '('
        mname = rest.split('(', 1)[0]
        sig = '(' + rest.split('(', 1)[1] if '(' in rest else ''
        classes.setdefault(cls, []).append({'method': mname, 'sig': sig[:260], 'size': s['size'], 'type': s['type'], 'bind': s['bind']})
    return classes, others

classes, others = jsapi_tables('libjsapi_littlep.so')
jsapi_methods = {'lib': 'libjsapi_littlep.so', 'classes': {}}
for cls, lst in classes.items():
    jsf = []; cb = []
    for x in lst:
        if x['type'] != 'FUNC': continue
        st = x['sig'].lstrip()
        if st.startswith('(JQFunctionCallbackInfo&') or st.startswith('(JQAsyncCallbackInfo&') or st.startswith('(JQFunctionCallbackInfo &'):
            jsf.append(x)
        else:
            cb.append(x)
    jsapi_methods['classes'][cls] = {
        'total_func': sum(1 for x in lst if x['type'] == 'FUNC'),
        'js_facing_count': len(jsf), 'other_count': len(cb),
        'js_facing': {x['method']: x['sig'] for x in jsf},
        'other': {x['method']: x['sig'] for x in cb},
    }
jsapi_methods['plain_exports'] = others

# business classes
bclasses, bothers = jsapi_tables('libbusiness_littlep.so')
biz = {}
for cls, lst in bclasses.items():
    mset = collections.Counter(x['method'] for x in lst)
    biz[cls] = {'count': len(lst), 'methods': sorted(mset)}
# namespace-level rollup
ns_roll = collections.Counter()
for cls, lst in bclasses.items():
    ns_roll[cls[:40]] = len(lst)

# ---- filtered strings ----
out = []
for f in sorted(report):
    s = strdump[f]
    out.append('===== ' + f)
    urls = sorted({x for x in s if re.search(r'https?://|wss?://', x) and 'xmlns' not in x and len(x) < 200})
    out.append('[URLs] ' + str(len(urls)))
    out += ['  ' + u for u in urls]
    sql = sorted({x for x in s if re.match(r'^(SELECT|INSERT|UPDATE|DELETE|CREATE TABLE|PRAGMA)\b', x, re.I)})
    out.append('[SQL] ' + str(len(sql)))
    out += ['  ' + q for q in sql]
    paths = sorted({x for x in s if x.startswith(('/userdisk', '/tmp', '/usr', '/var', '/data')) and 'data1' not in x and 'workspace' not in x and len(x) < 160})
    out.append('[paths] ' + str(len(paths)))
    out += ['  ' + x for x in paths]
    files = sorted({x for x in s if re.search(r'\.(db|zip|json|dat|mp3|mp4|lrc|txt|png|jpg|so)$', x) and len(x) < 80})
    out.append('[asset/files] ' + str(len(files)))
    out += ['  ' + x for x in files]
    mods = sorted({x for x in s if re.search(r'(?i)littlep|little_p|module_init|registerCModuleLoader|JS::|jsapi', x) and len(x) < 120})[:120]
    out.append('[module/bridge hints] ' + str(len(mods)))
    out += ['  ' + x for x in mods]
    out.append('[build-path strings redacted] ' + str(sum(1 for x in s if 'data1' in x or 'workspace' in x or '/home/' in x)))
so_strings = '\n'.join(out) + '\n'

payload = {
    'elf_report': report,
    'jsapi_methods': jsapi_methods,
    'business_classes': biz,
    'business_plain': bothers,
    'so_strings_filtered': so_strings,
}
sys.stdout.write(base64.b64encode(json.dumps(payload, ensure_ascii=False).encode('utf-8')).decode('ascii'))
