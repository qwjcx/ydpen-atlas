#!/usr/bin/env python3
"""L5-21 数学同步学: pure-python ELF64 metadata/dynsym parser + demangle-map merge +
JS API method table + curated (redacted) strings.
Usage: python3 elf_analyze.py <libs_dir> <out_dir>
Reads demangle_map.json next to this script (recorded via c++filt; optional re-run with c++filt if present).
"""
import sys, os, json, struct, hashlib, re, collections, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
LIBDIR, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

def cstr(buf, off):
    end = buf.find(b'\x00', off)
    if end < 0: end = len(buf)
    return buf[off:end].decode('utf-8', 'replace')

def parse_elf(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'\x7fELF' and b[4] == 2, 'not ELF64'
    e_type, e_machine = struct.unpack_from('<HH', b, 16)
    e_shoff, = struct.unpack_from('<Q', b, 40)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 58)
    secs = []
    for i in range(e_shnum):
        o = e_shoff + i * e_shentsize
        name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', b, o)
        secs.append(dict(name_off=name, type=typ, flags=flags, addr=addr, off=off, size=size, link=link, info=info, align=align, entsize=entsize))
    shstr = secs[e_shstrndx]
    sbuf = b[shstr['off']:shstr['off']+shstr['size']]
    for s in secs:
        s['name'] = cstr(sbuf, s['name_off'])
    byname = {s['name']: s for s in secs}
    needed = []; soname = None; rpath = None; runpath = None
    dyn = byname.get('.dynamic'); dynstr = byname.get('.dynstr')
    dbuf = b[dynstr['off']:dynstr['off']+dynstr['size']] if dynstr else b''
    if dyn:
        for o in range(dyn['off'], dyn['off']+dyn['size'], 16):
            tag, val = struct.unpack_from('<qQ', b, o)
            if tag == 0: break
            if tag == 1: needed.append(cstr(dbuf, val))
            elif tag == 14: soname = cstr(dbuf, val)
            elif tag == 15: rpath = cstr(dbuf, val)
            elif tag == 29: runpath = cstr(dbuf, val)
    syms = []
    ds = byname.get('.dynsym')
    if ds:
        for o in range(ds['off'], ds['off']+ds['size'], 24):
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', b, o)
            nm = cstr(dbuf, st_name) if st_name else ''
            tt = st_info & 0xf
            syms.append(dict(name=nm, value=st_value, size=st_size,
                             type=['NOTYPE','OBJECT','FUNC','SECTION','FILE','COMMON','TLS'][tt] if tt < 7 else str(tt),
                             bind=['LOCAL','GLOBAL','WEAK','OS'][st_info >> 4] if (st_info >> 4) < 4 else str(st_info >> 4),
                             vis=st_other & 3,
                             ndx=('UND' if st_shndx == 0 else ('ABS' if st_shndx == 0xfff1 else str(st_shndx)))))
    return dict(b=b, secs=secs, byname=byname, needed=needed, soname=soname, rpath=rpath, runpath=runpath, syms=syms, etype=e_type, machine=e_machine)

def printable(buf, minlen=4):
    return [m.group(0).decode('latin-1') for m in re.finditer(rb'[\x20-\x7e]{' + str(minlen).encode() + rb',}', buf)]

def sha256(b): return hashlib.sha256(b).hexdigest()
def md5(b): return hashlib.md5(b).hexdigest()

# demangle map: recorded; optionally refresh with c++filt when available
dmap = {}
mp = os.path.join(HERE, 'demangle_map.json')
if os.path.isfile(mp):
    dmap = json.load(open(mp, encoding='utf-8'))
if shutil.which('c++filt'):
    allm = sorted({s['name'] for f in sorted(os.listdir(LIBDIR)) if f.endswith('.so')
                   for s in parse_elf(os.path.join(LIBDIR, f))['syms'] if s['name'].startswith('_Z')})
    if allm:
        r = subprocess.run(['c++filt'], input='\n'.join(allm), capture_output=True, text=True)
        for m, d in zip(allm, r.stdout.splitlines()):
            dmap[m] = d

report = {}
for f in sorted(os.listdir(LIBDIR)):
    if not f.endswith('.so'): continue
    e = parse_elf(os.path.join(LIBDIR, f))
    comment = []
    for s in e['secs']:
        if s['name'] == '.comment':
            comment = printable(e['b'][s['off']:s['off']+s['size']])
    syms = e['syms']
    for s in syms:
        s['demangled'] = dmap.get(s['name'], s['name'])
    rp = e['rpath'] or ''
    report[f] = dict(
        path=f, size=len(e['b']), sha256=sha256(e['b']), md5=md5(e['b']),
        etype=e['etype'], machine=e['machine'], soname=e['soname'], needed=e['needed'], needed_count=len(e['needed']),
        rpath_kind=('RPATH' if e['rpath'] is not None else ('RUNPATH' if e['runpath'] is not None else None)),
        rpath_present=bool(rp), rpath_is_absolute=rp.startswith('/'),
        rpath_contains_build_marker=bool(('data1' in rp) or ('workspace' in rp)),
        runpath_present=e['runpath'] is not None,
        section_sizes={s['name']: s['size'] for s in e['secs'] if s['name'] in ('.text', '.rodata', '.data', '.bss', '.dynsym', '.dynstr', '.rela.plt', '.rela.dyn', '.gnu.version', '.gnu.hash', '.plt', '.init_array', '.fini_array', '.comment')},
        dynsym_count=len(syms),
        exported_count=sum(1 for s in syms if s['ndx'] != 'UND'),
        exported_func=sum(1 for s in syms if s['ndx'] != 'UND' and s['type'] == 'FUNC'),
        exported_object=sum(1 for s in syms if s['ndx'] != 'UND' and s['type'] == 'OBJECT'),
        imported_count=sum(1 for s in syms if s['ndx'] == 'UND'),
        comment=comment, dynsym=syms)
json.dump(report, open(os.path.join(OUT, 'elf_report.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# ---- JS API tables ----
js = report['libjsapi_mathbook.so']
ex = [s for s in js['dynsym'] if s['ndx'] != 'UND' and s['type'] == 'FUNC']
jsproxy = collections.defaultdict(list)
for s in ex:
    d = s['demangled']
    mm = re.match(r'^JSMathBookProxy::([A-Za-z_~][A-Za-z0-9_]*)\(', d)
    if mm:
        jsproxy[mm.group(1)].append(d[d.index('('):][:240])
    elif 'JQFunctionTemplate::SetProtoMethodAsync<JSMathBookProxy>' in d:
        jsproxy['<SetProtoMethodAsync<JSMathBookProxy>>'].append(d[:240])
jsf = {k: sorted(set(v))[0] for k, v in jsproxy.items() if k not in ('~JSMathBookProxy', 'OnGCCollect', '<SetProtoMethodAsync<JSMathBookProxy>>') and any(x.lstrip().startswith('(JQAsyncCallbackInfo&') for x in v)}
other = {k: sorted(set(v))[0] for k, v in jsproxy.items() if k not in jsf}
plain_func = [{'name': s['name'], 'size': s['size']} for s in ex if not s['name'].startswith('_Z')]
plain_obj = [{'name': s['name'], 'size': s['size']} for s in js['dynsym'] if s['ndx'] != 'UND' and s['type'] == 'OBJECT' and not s['name'].startswith('_Z')]

biz = report['libbusiness_mathbook.so']
biz_ex = [s for s in biz['dynsym'] if s['ndx'] != 'UND' and s['type'] == 'FUNC']
classes = collections.defaultdict(list)
for s in biz_ex:
    d = s['demangled']
    head = re.split(r'\(', d)[0]
    if '::' in head:
        cls = '::'.join(head.split('::')[:-1])
    else:
        cls = '(std/rapidjson/cpr/free)'
    if cls.startswith(('std', 'rapidjson', 'cpr', 'void ', 'bool ', 'unsigned ', 'typeinfo', 'vtable')):
        cls = '(std/rapidjson/cpr/free)'
    classes[cls].append(d[:260])
biz_app = {k: sorted(v) for k, v in classes.items() if not k.startswith('(')}

methods = {
    'libjsapi': 'libjsapi_mathbook.so',
    'JSMathBookProxy': {
        'js_async_count': len(jsf), 'js_async': dict(sorted(jsf.items())),
        'lifecycle_and_other': other,
        'total_exports_named_JSMathBookProxy': sum(len(v) for v in jsproxy.values()),
    },
    'module_init_exports': plain_func,
    'plain_objects': plain_obj,
    'libbusiness': {
        'app_classes': biz_app,
        'app_class_method_counts': {k: len(v) for k, v in biz_app.items()},
        'exported_func_total': len(biz_ex),
        'namespace_heads': collections.Counter((s['demangled'].split('::')[0] if '::' in s['demangled'] else '(plain)') for s in biz_ex).most_common(12),
    },
}
json.dump(methods, open(os.path.join(OUT, 'jsapi_methods.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- curated + redacted strings ----
KNOWN_OK = {
    'USE_TEST_URL', 'USE_MATH_BOOK_TEST_URL', 'dictpen_keyid', 'osAppName', 'osAppVersion', 'osAppCategory',
    'osAppId', 'is_success', 'db_is_full', 'has error', 'checkResponse', 'request error', 'code', 'requestData',
    'success', 'request', 'response', 'mathbook', 'MathBook', 'mathBookJSapi', 'OnGCCollect', 'default',
    'pinYinPos', 'pinyinWithNum', 'Reference lifecycle error', 'basic_string::_M_construct null not valid',
    '~YMathBookModulePrivate', '~YMathBookModulePrivate ended', 'YMathBookPrivate', 'YMathBookModulePrivate start',
    'document===json:', 'request result parse error, text:', 'JSON ',
}
PREFIX_OK = ('http://', 'https://', '/math/sync/', '<speak version=', '=lw=funcName=', '=lw=request==', '8001730445555047')
NAME_OK = re.compile(r'(getTextbook|getKnowledgePoint|getLearningContent|knowledgePointStudyInfoRecord|getMathSeniorTextbook|YMathBook|JSMathBook|init_jsapis|formatMathBookUrl|shouldUseTestServer)')
MARKERS = ('data1', 'workspace', 'Orange_Package', 'yd-smarthardware-app', 'hardware/')

out_lines = []
for f in sorted(report):
    e = parse_elf(os.path.join(LIBDIR, f))
    ro = b''
    for s in e['secs']:
        if s['name'] == '.rodata':
            ro = e['b'][s['off']:s['off']+s['size']]
    items = printable(ro)
    kept = []; build_redacted = 0; other_dropped = 0
    for s in items:
        if any(mk in s for mk in MARKERS):
            build_redacted += 1; continue
        if (s in KNOWN_OK) or s.startswith(PREFIX_OK) or NAME_OK.search(s):
            kept.append(s); continue
        other_dropped += 1
    out_lines.append('===== ' + f)
    out_lines.append('[strings_total] %d  [kept] %d  [build_path_redacted] %d  [other_dropped(secret/high-entropy)] %d' % (len(items), len(kept), build_redacted, other_dropped))
    for s in kept:
        out_lines.append('  ' + s)
open(os.path.join(OUT, 'so_strings_filtered.txt'), 'w', encoding='utf-8').write('\n'.join(out_lines) + '\n')
print('OK', {f: (report[f]['dynsym_count'], report[f]['exported_count']) for f in report}, 'js_async', len(jsf))
