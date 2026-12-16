#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""analyze_amr.py — 8001666679481944.amr 只读静态解剖（ZIP/manifest/cert/js.bin atom/依赖图/资源/关键词）。
用法: python3 analyze_amr.py <path-to-amr> <out-json-path>
不写源包；只写派生 JSON（脱敏）。
"""
import sys, zipfile, json, hashlib, re, collections, os

AMR = sys.argv[1]
OUT = sys.argv[2]

def leb(d, i):
    v = 0; sh = 0
    while True:
        b = d[i]; i += 1
        v |= (b & 0x7f) << sh
        if not (b & 0x80): break
        sh += 7
        if sh > 35: raise ValueError('leb too long')
    return v, i

def parse_atoms_bytes(data):
    i = 0
    ver, i = leb(data, i)
    cnt, i = leb(data, i)
    atoms = []
    for _ in range(cnt):
        h, i = leb(data, i)
        ln = h >> 1; wide = h & 1
        if wide:
            s = data[i:i+2*ln].decode('utf-16le', 'replace'); i += 2*ln
        else:
            s = data[i:i+ln].decode('utf-8', 'replace'); i += ln
        atoms.append(('W' if wide else 'A', s))
    return ver, cnt, atoms, i

# ---- 凭据脱敏：只保留前2位+****；不输出原值 ----
NUDGE = {'STREAM_TTS','appKey','appSecret','secretKey','keyId','key_id','token','accessToken','refreshToken','secret','password','passwd','signKey','apiKey','api_key','AK','SK'}
sym_mix = re.compile(r'^(?=.*[A-Za-z])(?=.*\d)(?=.*[@#$%^&*!])[A-Za-z0-9@#$%^&*!]{10,}$')
alnum_mix = re.compile(r'^[A-Za-z0-9]{12,}$')
hex16 = re.compile(r'^[0-9a-f]{16}$')
hexlong = re.compile(r'^[0-9a-fA-F]{24,}$')
b64like = re.compile(r'^[A-Za-z0-9+/=_-]{24,}$')
def mix(x):
    return any(c.isdigit() for c in x) and any(c.isupper() for c in x) and any(c.islower() for c in x)
WHITELIST = {'getBase64StringDataFromFile','Base64StringDataFromFile'}
def scrub_list(atoms):
    out = []; masked = []
    for i, s in enumerate(atoms):
        hit = False
        if '*' not in s:
            near = ((i > 0 and atoms[i-1] in NUDGE) or (i + 1 < len(atoms) and atoms[i+1] in NUDGE))
            if sym_mix.match(s): hit = True
            elif near and (alnum_mix.match(s) and mix(s)): hit = True
            elif near and (hex16.match(s) or hexlong.match(s) or b64like.match(s)): hit = True
            elif s not in WHITELIST and len(s) >= 24 and s.isalnum() and mix(s): hit = True
            elif s.startswith('eyJ') and len(s) > 30: hit = True
            elif hexlong.match(s) and len(s) >= 32: hit = True
        if hit:
            out.append(s[:2] + '****'); masked.append(i)
        else:
            out.append(s)
    return out, masked

zb = open(AMR, 'rb').read()
amr_sha = hashlib.sha256(zb).hexdigest()
z = zipfile.ZipFile(AMR)
infos = z.infolist()
names = [i.filename for i in infos]
dups = [n for n, c in collections.Counter(names).items() if c > 1]
unsafe = [n for n in names if n.startswith('/') or '..' in n.split('/') or '\\\\' in n]
crc_bad = z.testzip()

res = {}
res['amr'] = {'file': 'oem/secondary/etc/miniapp/resources/presetpkgs/8001666679481944.amr', 'bytes': len(zb), 'sha256': amr_sha,
              'magic': zb[:4].hex(), 'zip_comment': z.comment.decode('utf-8', 'replace'),
              'members': len(infos), 'member_bytes': sum(i.file_size for i in infos),
              'compressed_bytes': sum(i.compress_size for i in infos),
              'compress_types': dict(collections.Counter(i.compress_type for i in infos)),
              'create_systems': dict(collections.Counter(i.create_system for i in infos)),
              'duplicates': dups, 'unsafe_names': unsafe, 'testzip_bad': crc_bad, 'has_zip64': any(i.file_size > 0xffffffff for i in infos),
              'top_dirs': dict(collections.Counter(('images/' if n.startswith('images/') else '(root)') for n in names))}

# manifest
mf = json.loads(z.read('manifest.json'))
cert = mf.get('cert', {})
res['manifest'] = {k: v for k, v in mf.items() if k != 'cert'}
res['manifest']['cert_summary'] = {
    'entries': len(cert),
    'size_sum': sum(v.get('size', 0) for v in cert.values()),
    'keys_ok': all(set(v.keys()) == {'size', 'md5'} for v in cert.values()),
    'md5_format_ok': all(re.fullmatch(r'[0-9a-f]{32}', v.get('md5', '')) for v in cert.values()),
    'path_relative': all(not k.startswith('/') and '..' not in k.split('/') and '\\\\' not in k for k in cert),
    'missing_in_zip': sorted(k for k in cert if k not in names),
    'not_in_cert': sorted(n for n in names if n != 'manifest.json' and n not in cert),
    'members_without_cert_other_than_manifest': sorted(n for n in names if n != 'manifest.json' and n not in cert),
}
# verify cert
ok = 0; bad = []
for k, v in cert.items():
    if k not in names:
        bad.append([k, 'missing']); continue
    data = z.read(k)
    if len(data) == v.get('size') and hashlib.md5(data).hexdigest() == v.get('md5'):
        ok += 1
    else:
        bad.append([k, 'mismatch'])
res['manifest']['cert_summary']['matched'] = ok
res['manifest']['cert_summary']['bad'] = bad
# cert composition
res['manifest']['cert_summary']['ext_breakdown'] = dict(collections.Counter(k.rsplit('.', 1)[-1] for k in cert))
res['manifest']['cert_summary']['top_breakdown'] = dict(collections.Counter(k.split('/')[0] if '/' in k else '(root)' for k in cert))
# manifest itself hash
res['manifest']['manifest_json_sha256'] = hashlib.sha256(z.read('manifest.json')).hexdigest()
res['manifest']['manifest_json_bytes'] = len(z.read('manifest.json'))

# js.bin
jsfiles = sorted(n for n in names if n.endswith('.js.bin'))
atom_report = {}
parse_fail = []
masked_total = 0
for n in jsfiles:
    data = z.read(n)
    try:
        ver, cnt, atoms, end = parse_atoms_bytes(data)
    except Exception as e:
        parse_fail.append([n, str(e)]); continue
    raw = [s for k, s in atoms]
    types = [k for k, s in atoms]
    scrubbed, masked = scrub_list(raw)
    masked_total += len(masked)
    wide = [scrubbed[i] for i in range(len(types)) if types[i] == 'W']
    atom_report[n] = {'version': ver, 'atom_count': cnt, 'wide_count': len(wide), 'table_end': end, 'file_size': len(data),
                      'sha256': hashlib.sha256(data).hexdigest(),
                      'atoms': scrubbed, 'wide': wide, 'masked_count': len(masked), 'masked_indices': masked}
res['parse_fail'] = parse_fail
res['js_bins'] = atom_report
res['js_summary'] = {'files': len(atom_report), 'bytes': sum(len(z.read(n)) for n in jsfiles),
                     'atoms': sum(v['atom_count'] for v in atom_report.values()),
                     'wide_atoms': sum(v['wide_count'] for v in atom_report.values()),
                     'files_with_wide': sum(1 for v in atom_report.values() if v['wide_count']),
                     'masked_atoms': masked_total}

# deps graph
nodes = set(atom_report.keys())
edges = {}; dangling = []
for k, v in atom_report.items():
    t = []
    for x in v['atoms']:
        if x.startswith('./'):
            nm = x[2:]
            fn = nm + '.bin' if nm.endswith('.js') else nm
            if fn == k: continue
            if fn not in nodes:
                dangling.append([k, x]); continue
            t.append(fn)
    edges[k] = sorted(set(t))
res['depgraph'] = {'nodes': sorted(nodes), 'edges': edges,
                   'edge_count': sum(len(t) for t in edges.values()),
                   'roots': sorted(n for n in nodes if all(n not in t for t in edges.values())),
                   'dangling': dangling,
                   'indegree': dict(collections.Counter(x for t in edges.values() for x in t))}
res['dot_slash_atoms'] = [[k, x] for k, v in atom_report.items() for x in v['atoms'] if x.startswith('./')]

# pages candidates from app.js.bin atoms
app_atoms = atom_report.get('app.js.bin', {}).get('atoms', [])
res['app_atoms'] = app_atoms
res['pages_candidates'] = [x for x in app_atoms if re.search(r'(^|/)pages/', x) or x.endswith('.vue') or x.endswith('.js') and '/' in x]

# images
present = sorted(n for n in names if n.startswith('images/') and n.endswith('.png'))
present_set = set(present)
ref_per = {}; ref_all = set(); ref_tokens = 0
for k, v in atom_report.items():
    m = set()
    for x in v['atoms']:
        f = re.findall(r'images/[0-9a-f]{32}\.png', x)
        if f:
            m.update(f); ref_tokens += len(f)
    if m:
        ref_per[k] = sorted(m); ref_all.update(m)
res['images'] = {'present': len(present), 'present_bytes': sum(z.getinfo(p).file_size for p in present),
                 'referenced_unique': len(ref_all), 'ref_tokens': ref_tokens,
                 'missing': sorted(ref_all - present_set), 'unreferenced': sorted(present_set - ref_all),
                 'per_module_count': {k: len(v) for k, v in ref_per.items()},
                 'per_module': ref_per}

# wide atoms (UI strings) per module
res['ui_wide'] = {k: v['wide'] for k, v in atom_report.items() if v['wide']}

# source file atoms & scope ids
vf = {}; scope = {}
for k, v in atom_report.items():
    at = v['atoms']
    vf[k] = sorted(set(x for x in at if x.endswith('.vue')))
    sc = sorted(set(x for x in at if re.match(r'data-v-[0-9a-f]{8}$', x)))
    if sc: scope[k] = sc
res['vue_files'] = vf
res['scope_ids'] = scope
res['scope_id_count'] = len(set(x for v in scope.values() for x in v))

# keyword matrix
KW = ['beforeVueInstantiate','onNewOptions','onLaunch','onShow','onHide','onLoad','onUnload','onDestroy',
      'created','mounted','beforeDestroy','destroyed','activated','deactivated','render','staticRenderFns',
      'pageShowing','pageHidden','watch','computed','methods','mixins','props','data','components',
      '$falcon','__pages','__AppClazz','__loadModuleDefault','Page','App','$jump','$falcon.navTo','falcon://',
      '$service_proxy','$toast','$log','$getIsOnline','launchMode','themeName','themes','lessPaths',
      '__file','_scopeId','_compiled','_withStripped','$createElement',
      'inputMethod','InputMethod','input_method','ime','IME','pinyin','Pinyin','dict_pinyin','ime_res',
      'keyboard','Keyboard','keyCode','keycode','candidate','Candidates','candidateList','preedit','composing',
      'composition','inputText','setInputText','commitText','finishComposingText','selectCandidate',
      'inputChars','callInput','InputConnection','editText','EditText','TextInput',
      'speech','Speech','record','Record','recordManager','voice','Voice','asr','ASR','MIC','microphone',
      'soundPlayer','SoundPlayer','audio','Audio','tts','TTS','brightness','getBrightnessManager',
      'window','screen','display','device','system','System','app','App','logManager','globalManager',
      'lookup','LookUp','lookupServiceManager','$service_proxy','httpbridge','getHttpBridgeManager',
      'requestData','base64','native','Native','jsapi','JSAPI','$register','$on','$emit']
kw = {}
for w in KW:
    hits = [k for k, v in atom_report.items() if w in v['atoms']]
    if hits: kw[w] = hits
res['kw_matrix'] = kw

# literal searches
def lit(search_re, atom_key_only=False):
    out = {}
    for k, v in atom_report.items():
        hits = sorted(set(x for x in v['atoms'] if re.search(search_re, x)))
        if hits: out[k] = hits
    return out
res['lits_falcon'] = lit(r'^falcon://')
res['lits_appids'] = lit(r'^8\d{15}$')
res['lits_urls'] = lit(r'^https?://|^wss?://')
res['lits_paths'] = lit(r'^/[A-Za-z0-9_./-]{4,}$')
res['lits_dict_pinyin'] = lit(r'(?i)dict_pinyin|ime_res|pinyin|\.dat$|dict(/|$)')
res['lits_srcpath'] = lit(r'^(src/|yd-dictpen|@/|\.\.?/)')
res['lits_cred_adj'] = {k: [v['atoms'][i] if i < len(v['atoms']) else '' for i in v['masked_indices']] for k, v in atom_report.items() if v['masked_count']}

# __file atoms
res['file_atoms'] = {k: sorted(set(x for x in v['atoms'] if '/src/' in x or x.startswith('src/') or 'yd-dictpen' in x)) for k, v in atom_report.items()}

# big atom outliers (for potential embedded data)
res['largest_atoms'] = sorted([[k, len(x), x[:120]] for k, v in atom_report.items() for x in v['atoms']], key=lambda t: -t[1])[:20]

if OUT == '-':
    json.dump(res, sys.stdout, ensure_ascii=False, indent=1)
    sys.stdout.write('\n')
else:
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print('WROTE', OUT, 'bytes', os.path.getsize(OUT), file=sys.stderr)
print('amr', len(zb), amr_sha, 'members', len(infos), 'js', len(jsfiles), 'atoms', res['js_summary']['atoms'], 'wide', res['js_summary']['wide_atoms'], file=sys.stderr)
print('masked', masked_total, 'parse_fail', parse_fail, file=sys.stderr)
