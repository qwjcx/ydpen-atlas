#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""analyze_amr.py - L5-25 YoudaoOpenEar (8001736586947101) 静态解剖（纯标准库，只读 .amr）。
用法: python3 analyze_amr.py [amr_path] [out_json]
默认 amr 路径: 从 __file__ 上溯 ../../../vault_evidence_raw/L5-25/8001736586947101.amr
              （或环境变量 L525_AMR；原始二进制不入 evidence/）。
输出: amr_analysis.json（ZIP/manifest/cert/js.bin atom/依赖图/页面/资源/关键词/端点/脱敏计数）。
"""
import sys, os, zipfile, json, hashlib, re, collections

HERE = os.path.dirname(os.path.abspath(__file__))
AMR = sys.argv[1] if len(sys.argv) > 1 else (os.environ.get('L525_AMR') or os.path.normpath(os.path.join(HERE, '..', '..', '..', 'vault_evidence_raw', 'L5-25', '8001736586947101.amr')))
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'amr_analysis.json')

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

# --- 凭据脱敏：疑似凭据只保留前2位+****（不输出原值） ---
NUDGE = {'STREAM_TTS','appKey','appSecret','secretKey','secret','keyId','key_id','keyid','dictpen_keyid','token','accessToken','refreshToken','password','passwd','signKey','apiKey','api_key','AK','SK','credential'}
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
            out.append('[REDACTED]'); masked.append(i)
        else:
            out.append(s)
    return out, masked

def file_sha(b): return hashlib.sha256(b).hexdigest()

zb = open(AMR, 'rb').read()
z = zipfile.ZipFile(AMR)
infos = z.infolist()
names = [i.filename for i in infos]
crc_bad = z.testzip()
res = {}
res['amr'] = {
    'repo_path': 'oem/secondary/etc/miniapp/resources/presetpkgs/8001736586947101.amr',
    'bytes': len(zb), 'sha256': file_sha(zb), 'magic': zb[:4].hex(),
    'zip_comment': z.comment.decode('utf-8', 'replace'),
    'members': len(infos), 'member_bytes': sum(i.file_size for i in infos),
    'compressed_bytes': sum(i.compress_size for i in infos),
    'compress_types': dict(collections.Counter(i.compress_type for i in infos)),
    'create_systems': dict(collections.Counter(i.create_system for i in infos)),
    'duplicates': [n for n, c in collections.Counter(names).items() if c > 1],
    'unsafe_names': [n for n in names if n.startswith('/') or '..' in n.split('/') or '\\' in n],
    'testzip_bad': crc_bad, 'has_zip64': any(i.file_size > 0xffffffff for i in infos),
    'ext_breakdown': dict(collections.Counter((n.rsplit('.', 1)[-1] if '.' in n.split('/')[-1] else '(none)') for n in names)),
    'root_breakdown': dict(collections.Counter(n.split('/')[0] if '/' in n else '(root)' for n in names)),
}

# ---- manifest / cert ----
mfb = z.read('manifest.json')
mf = json.loads(mfb)
cert = mf.get('cert', {})
csum = {
    'entries': len(cert),
    'size_sum': sum(v.get('size', 0) for v in cert.values()),
    'keys_ok': all(set(v.keys()) == {'size', 'md5'} for v in cert.values()),
    'md5_format_ok': all(re.fullmatch(r'[0-9a-f]{32}', v.get('md5', '')) for v in cert.values()),
    'path_relative': all(not k.startswith('/') and '..' not in k.split('/') and '\\' not in k for k in cert),
    'missing_in_zip': sorted(k for k in cert if k not in names),
    'not_in_cert': sorted(n for n in names if n != 'manifest.json' and n not in cert),
    'ext_breakdown': dict(collections.Counter(k.rsplit('.', 1)[-1] for k in cert)),
    'top_breakdown': dict(collections.Counter(k.split('/')[0] if '/' in k else '(root)' for k in cert)),
}
ok = 0; bad = []
for k, v in cert.items():
    if k not in names:
        bad.append([k, 'missing']); continue
    data = z.read(k)
    if len(data) == v.get('size') and hashlib.md5(data).hexdigest() == v.get('md5'): ok += 1
    else: bad.append([k, 'mismatch'])
csum['matched'] = ok; csum['bad'] = bad
res['manifest'] = {k: v for k, v in mf.items() if k != 'cert'}
res['manifest']['manifest_json_bytes'] = len(mfb)
res['manifest']['manifest_json_sha256'] = file_sha(mfb)
res['manifest']['manifest_json_md5'] = hashlib.md5(mfb).hexdigest()
res['manifest']['cert_summary'] = csum

# ---- js.bin ----
jsfiles = sorted(n for n in names if n.endswith('.js.bin'))
atom_report = {}; parse_fail = []; masked_total = 0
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
    sources = sorted(set(s for s in scrubbed if (s.endswith('.vue') or s.endswith('.js')) and '/' in s))
    atom_report[n] = {
        'version': ver, 'atom_count': cnt, 'wide_count': len(wide), 'table_end': end, 'file_size': len(data),
        'sha256': file_sha(data), 'md5': hashlib.md5(data).hexdigest(),
        'unparsed_bytes': len(data) - end,
        'atoms': scrubbed, 'wide': wide, 'sources': sources,
        'masked_count': len(masked), 'masked_indices': masked,
    }
res['parse_fail'] = parse_fail
res['js_bins'] = atom_report
res['js_summary'] = {
    'files': len(atom_report), 'bytes': sum(v['file_size'] for v in atom_report.values()),
    'atoms': sum(v['atom_count'] for v in atom_report.values()),
    'wide_atoms': sum(v['wide_count'] for v in atom_report.values()),
    'files_with_wide': sum(1 for v in atom_report.values() if v['wide_count']),
    'masked_atoms': masked_total,
    'sources_total': sum(len(v['sources']) for v in atom_report.values()),
    'sources_unique': len(set(s for v in atom_report.values() for s in v['sources'])),
}

# ---- depgraph: require 边 = atom 以 ./ 开头且 .js 结尾，映射到同包 <name>.js.bin ----
nodes = set(atom_report.keys())
edges = {}; dangling = []; require_atoms = []
for k, v in atom_report.items():
    t = []
    for x in v['atoms']:
        if x.startswith('./') and x.endswith('.js'):
            fn = x[2:] + '.bin'
            if fn == k: continue
            if fn not in nodes:
                dangling.append([k, x]); continue
            t.append(fn); require_atoms.append([k, x, fn])
    edges[k] = sorted(set(t))
res['depgraph'] = {
    'nodes': sorted(nodes), 'edges': edges, 'edge_count': sum(len(v) for v in edges.values()),
    'roots': sorted(n for n in nodes if all(n not in t for t in edges.values())),
    'dangling': dangling, 'indegree': dict(collections.Counter(x for t in edges.values() for x in t)),
    'require_atoms': require_atoms,
    'bare_dot_slash': [[k, x] for k, v in atom_report.items() for x in v['atoms'] if x == './'],
}
# pages
app_atoms = atom_report.get('app.js.bin', {}).get('atoms', [])
res['app'] = {
    'pages_atoms': [x for x in app_atoms if x.startswith('pages/')],
    'top_atoms': app_atoms[:60],
}
res['sources_by_bin'] = {k: v['sources'] for k, v in atom_report.items()}
res['wide_by_bin'] = {k: v['wide'] for k, v in atom_report.items()}

# ---- 图片 / 资产 ----
img_names = sorted(n for n in names if n.startswith('images/'))
img_bytes = sum(z.getinfo(n).file_size for n in img_names)
res['images'] = {
    'count': len(img_names), 'bytes': img_bytes,
    'ext': dict(collections.Counter(n.rsplit('.', 1)[-1].lower() for n in img_names)),
    'files': [{'name': n, 'bytes': z.getinfo(n).file_size, 'sha256': file_sha(z.read(n))} for n in img_names],
}
ref_atoms = set()
ref_raw = set()
raw_re = re.compile(rb'images/[0-9a-f]{32}\.(?:png|jpg|jpeg|gif|webp)')
for k, v in atom_report.items():
    for a in v['atoms']:
        if a.startswith('images/') and a in set(img_names): ref_atoms.add(a)
    raw_re_hits = raw_re.findall(z.read(k))
    for h in raw_re_hits:
        s = h.decode('latin1')
        if s in set(img_names): ref_raw.add(s)
missing_atoms = sorted(set(x for k, v in atom_report.items() for x in v['atoms'] if x.startswith('images/') and x not in set(img_names)))
res['images']['referenced_by_atoms'] = len(ref_atoms)
res['images']['referenced_by_raw'] = len(ref_raw)
res['images']['unreferenced_by_atoms'] = sorted(set(img_names) - ref_atoms)
res['images']['missing_atoms'] = missing_atoms[:50]
res['images']['atom_refs_by_file'] = {k: sorted(set(a for a in v['atoms'] if a.startswith('images/') and a in set(img_names))) for k, v in atom_report.items() if any(a.startswith('images/') for a in v['atoms'])}
res['images']['raw_only'] = sorted(ref_raw - ref_atoms)

asset_names = sorted(n for n in names if n.startswith('assets/'))
res['assets'] = {
    'count': len(asset_names),
    'files': [{'name': n, 'bytes': z.getinfo(n).file_size, 'sha256': file_sha(z.read(n))} for n in asset_names],
    'manifest_icons': mf.get('props', {}).get('Icons', {}),
}
res['icon'] = {
    'manifest_icon': mf.get('icon'),
    'in_zip': 'app_icon.png' in names,
    'bytes': z.getinfo('app_icon.png').file_size if 'app_icon.png' in names else None,
    'sha256': file_sha(z.read('app_icon.png')) if 'app_icon.png' in names else None,
}

# ---- 关键词矩阵（atom 精确 == token 的模块数 / 次数） ----
KW = ['onLaunch','onShow','onHide','onDestroy','onLoad','onUnload','onNewOptions','onReady','onPageScroll',
      'beforeCreate','created','beforeMount','mounted','beforeUpdate','updated','beforeDestroy','destroyed',
      'pageShowing','pageHidden','$falcon','Page','App','__pages','__AppClazz','__loadModuleDefault',
      'useDefaultBasePageClass','isSingleJsBundle','trigger','render','staticRenderFns','_compiled',
      '_withStripped','_scopeId','__file','$createElement','_self','computed','methods','watch','props',
      'data','components','$refs','$set','$emit','$nextTick',
      'bluetooth','getBluetoothManager','getHttpBridgeManager','getLogManager','getGlobalManager',
      'httpbridge','httpBridge','logmanager','LogManager','GET','POST','isOpenApi','useCookies','timeout',
      'params','errorCode','result','code','isRequestError','rlogs','logSpy','baseUrl','appId','dictpen_keyid',
      'keyId','secretKey','qrCodeString','navTo','finishApp','finishPage','jump','launchMode','multi-instance',
      'scanStart','scanStop','connectDevice','disconnectDevice','removeDevice','btGetInfo','btGetBattery',
      'btMacAddr','btName','btGetColor','deviceListChanged','pairedListChanged','bluetoothScanChanged',
      'bluetoothSwitchChanged','onBatteryChanged','btError','stopConnect','bluetoothDeviceName',
      'isGuideVisible','isPurchaseVisible','requestEarphoneInfo','purchaseButtonClicked','guideImageSrc',
      'requestInputPassword','timer','setTimeout','setInterval','$openUrl','openUrl','closeUrl','backButtonFunction',
      'toast','loading','dialog','isArray','stringify','encodeURI','console','theme','style','styles','lessPaths']
kw = {}
for w in KW:
    per = {k.split('.js.bin')[0]: sum(1 for a in v['atoms'] if a == w) for k, v in atom_report.items()}
    per = {k: c for k, c in per.items() if c}
    kw[w] = {'total': sum(per.values()), 'modules': len(per), 'per_file': per}
res['keyword_matrix'] = kw
res['getters'] = {k.split('.js.bin')[0]: sorted(set(a for a in v['atoms'] if re.match(r'^get[A-Z][A-Za-z0-9_]{2,40}$', a))) for k, v in atom_report.items()}
res['hooks_present'] = [w for w in ['onLaunch','onShow','onHide','onDestroy','onLoad','onUnload','onNewOptions','onReady','beforeCreate','created','beforeMount','mounted','beforeUpdate','updated','beforeDestroy','destroyed','pageShowing','pageHidden'] if kw[w]['total']]
res['scope_ids'] = sorted(set(m for v in atom_report.values() for a in v['atoms'] for m in re.findall(r'data-v-[0-9a-f]{8}', a)))
res['bare_dollar_atoms'] = {k.split('.js.bin')[0]: sorted(set(a for a in v['atoms'] if a.startswith('$'))) for k, v in atom_report.items()}

# ---- 端点 / URI 扫描（atom + raw 字节） ----
url_re = re.compile(rb'(?:https?|wss?)://[A-Za-z0-9_./:%?&=+#~-]+')
dom_re = re.compile(rb'[A-Za-z0-9][A-Za-z0-9.-]{2,60}\.(?:com|cn|net|org|io)(?:/[A-Za-z0-9_./:?&=+#~-]*)?')
fal_re = re.compile(rb'falcon://[A-Za-z0-9_./:-]+')
ep = {'urls': {}, 'domains': {}, 'falcon_uris': {}, 'paths_raw': {}}
for n in names:
    if not (n.endswith('.js.bin') or n.endswith('.so')):
        continue
    b = z.read(n)
    for label, rx in (('urls', url_re), ('domains', dom_re), ('falcon_uris', fal_re)):
        for m in rx.findall(b):
            s = m.decode('latin1')
            ep[label].setdefault(s, []).append(n)
    if n.endswith('.js.bin'):
        for m in re.findall(rb'/[a-z][a-z0-9_-]+(?:/[a-z0-9_-]+){1,4}', b):
            s = m.decode('latin1')
            if len(s) <= 60 and not s.startswith(('/userdata','/userdisk','/etc','/oem','/data','/usr','/dev','/proc','/sys','/var','/tmp','/home')):
                ep['paths_raw'].setdefault(s, []).append(n)
ep = {k: {kk: sorted(set(vv)) for kk, vv in v.items()} for k, v in ep.items()}
res['endpoints'] = ep

# ---- 疑似凭据 / 脱敏计数 ----
res['sensitive'] = {
    'masked_atoms_total': masked_total,
    'masked_by_file': {k: v['masked_count'] for k, v in atom_report.items() if v['masked_count']},
    'secret_adjacent_field_names': [w for w in ('appId','appSecret','dictpen_keyid','keyId','secretKey','accessToken','token','password') if kw.get(w, {}).get('total')],
    'note': '疑似凭据字面量已整体替换为 [REDACTED]，原值不写入任何派生文件；文档不入原值/前缀。',
}
json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('WROTE', os.path.basename(OUT), 'bytes', os.path.getsize(OUT))
print('AMR', res['amr']['bytes'], res['amr']['sha256'], 'members', res['amr']['members'], 'member_bytes', res['amr']['member_bytes'], 'compressed', res['amr']['compressed_bytes'])
print('MANIFEST', mf.get('appName'), mf.get('version'), mf.get('appid'), 'cert', csum['entries'], 'matched', csum['matched'], 'bad', len(csum['bad']))
print('JS', res['js_summary'])
print('DEPGRAPH edges', res['depgraph']['edge_count'], 'roots', res['depgraph']['roots'], 'indegree', res['depgraph']['indegree'], 'dangling', res['depgraph']['dangling'])
print('IMAGES', len(img_names), img_bytes, res['images']['ext'], 'ref_atoms', len(ref_atoms), 'ref_raw', len(ref_raw), 'unref', len(res['images']['unreferenced_by_atoms']), 'missing_atoms', len(missing_atoms))
print('ASSETS', res['assets']['count'], [f['name'] for f in res['assets']['files']])
print('EP urls', ep['urls'], 'domains', ep['domains'], 'falcon', ep['falcon_uris'])
