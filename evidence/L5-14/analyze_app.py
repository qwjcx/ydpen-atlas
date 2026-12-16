#!/usr/bin/env python3
"""L5-14 背诵 (8001678699362882) 静态解剖：
manifest/cert 对账、QuickJS atom 表、依赖图、页面、UI 串、资源对账、关键词矩阵、生命周期钩子、凭据扫描。
用法: python3 analyze_app.py <解包目录> <输出目录>
不执行字节码、不联网、不写设备。
"""
import sys, os, json, hashlib, collections, glob, re

APPDIR, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()

# ---------- 1) manifest / cert / file audit ----------
m = json.load(open(os.path.join(APPDIR, 'manifest.json'), encoding='utf-8'))
props = m.get('props', {})
cert = m['cert']
files = []
for root, ds, fs in os.walk(APPDIR):
    for f in fs:
        files.append(os.path.relpath(os.path.join(root, f), APPDIR).replace(os.sep, '/'))
files_set = set(files)
cert_keys = set(cert)
bad = []
for rel in sorted(cert_keys & files_set):
    if os.path.getsize(os.path.join(APPDIR, rel)) != cert[rel]['size'] or md5(os.path.join(APPDIR, rel)) != cert[rel]['md5']:
        bad.append(rel)
lines = []
A = lines.append
A('appName=%s version=%s appid=%s icon=%s' % (m['appName'], m['version'], m['appid'], m.get('icon')))
A('top_keys=%s' % list(m.keys()))
A('quickjs=%s meta=%s' % (m['quickjs'], m.get('meta')))
A('props_keys=%s' % list(props.keys()))
add = props.get('addDesktop', {})
A('addDesktop=%d true=%s false=%s' % (len(add), [k for k, v in add.items() if v is True], [k for k, v in add.items() if v is False]))
A('supportUnInstall=%s supportCleanUp=%s AppTitle=%s' % (props.get('supportUnInstall'), props.get('supportCleanUp'), props.get('AppTitle')))
A('Icons_entries=%d %s' % (len(props.get('Icons', {})), json.dumps(props.get('Icons', {}), ensure_ascii=False)))
A('cert_entries=%d cert_size_sum=%d fields=%s' % (len(cert), sum(v['size'] for v in cert.values()), sorted({tuple(sorted(v.keys())) for v in cert.values()})))
A('cert_ext=%s' % dict(collections.Counter(os.path.splitext(k)[1] or '(noext)' for k in cert)))
A('cert_js=%d cert_png=%d cert_so=%d' % (sum(1 for k in cert if k.endswith('.js.bin')), sum(1 for k in cert if k.endswith('.png')), sum(1 for k in cert if k.endswith('.so'))))
A('files_on_disk=%d' % len(files))
A('in_cert_not_on_disk=%s' % sorted(cert_keys - files_set))
A('on_disk_not_in_cert=%s' % sorted(files_set - cert_keys))
A('size_md5_mismatch=%d %s' % (len(bad), bad[:5]))
A('cert_so_keys=%s' % sorted(k for k in cert if k.endswith('.so')))
groups = {
    'root_js_bin': sorted(glob.glob(os.path.join(APPDIR, '*.js.bin'))),
    'providers_js_bin': sorted(glob.glob(os.path.join(APPDIR, 'providers', '*.js.bin'))),
    'images_png': sorted(glob.glob(os.path.join(APPDIR, 'images', '**', '*.png'), recursive=True)),
    'assets_png': sorted(glob.glob(os.path.join(APPDIR, 'assets', '**', '*.png'), recursive=True)),
    'libs_so': sorted(glob.glob(os.path.join(APPDIR, 'libs', '**', '*.so'), recursive=True)),
}
for g, lst in groups.items():
    A('%s=%d bytes=%d' % (g, len(lst), sum(os.path.getsize(p) for p in lst)))
for p in groups['libs_so']:
    A('SO %s size=%d sha256=%s md5=%s' % (os.path.relpath(p, APPDIR), os.path.getsize(p), sha256(p), md5(p)))
A('manifest_bytes=%s sha256=%s md5=%s' % (os.path.getsize(os.path.join(APPDIR, 'manifest.json')), sha256(os.path.join(APPDIR, 'manifest.json')), md5(os.path.join(APPDIR, 'manifest.json'))))
A('total_bytes=%d' % sum(os.path.getsize(os.path.join(APPDIR, f)) for f in files))
open(os.path.join(OUT, 'app_audit.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

# ---------- 2) QuickJS atom tables ----------
def leb(b, i):
    v = 0; sh = 0
    while True:
        x = b[i]; i += 1; v |= (x & 0x7f) << sh
        if not (x & 0x80): break
        sh += 7
        if sh > 35: raise ValueError('leb too long')
    return v, i

SECRET_HEX = re.compile(r'^[0-9a-fA-F]{24,}$')
SECRET_MIX = re.compile(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])[A-Za-z0-9]{20,}$')
def scrub(a):
    if SECRET_HEX.match(a) or SECRET_MIX.match(a):
        return a[:2] + '****'
    return a

atoms = {}
cred_hits = []
for p in groups['root_js_bin'] + groups['providers_js_bin']:
    rel = os.path.relpath(p, APPDIR).replace(os.sep, '/')
    b = open(p, 'rb').read(); i = 0
    ver, i = leb(b, i); cnt, i = leb(b, i)
    A_all = []; A_wide = []; raw = []
    for _ in range(cnt):
        h, i = leb(b, i); ln = h >> 1; w = h & 1
        if w:
            s = b[i:i + 2 * ln].decode('utf-16le', 'replace'); i += 2 * ln; A_wide.append(scrub(s))
        else:
            s = b[i:i + ln].decode('utf-8', 'replace'); i += ln
        raw.append(s)
        A_all.append(scrub(s))
    # contextual credential masking: credential-looking atom adjacent to appkey/appSecret labels
    def cred_like(s):
        return bool(SECRET_HEX.match(s) or SECRET_MIX.match(s)
                    or (re.fullmatch(r'[0-9a-fA-F]{8,}', s) and any(c.isdigit() for c in s))
                    or (s.isalnum() and len(s) >= 12 and any(c.isdigit() for c in s)))
    masked_idx = set()
    for idx, a in enumerate(raw):
        if a in ('appkey', 'appSecret'):
            for j in (idx - 1, idx + 1):
                if 0 <= j < len(raw) and raw[j] and raw[j] not in ('appkey', 'appSecret') and cred_like(raw[j]):
                    cred_hits.append({'module': rel, 'atom_index': j, 'label': a,
                                      'length': len(raw[j]),
                                      'class': ('hex' if re.fullmatch(r'[0-9a-fA-F]+', raw[j]) else 'mixed'),
                                      'masked': raw[j][:2] + '****'})
                    A_all[j] = raw[j][:2] + '****'
                    masked_idx.add(j)
    atoms[rel] = {'version': ver, 'atom_count': cnt, 'table_end': i, 'file_size': len(b),
                  'atoms': A_all, 'wide': A_wide, 'masked_cjk': 0}
json.dump(atoms, open(os.path.join(OUT, 'atom_tables.json'), 'w', encoding='utf-8'), ensure_ascii=False)
open(os.path.join(OUT, 'cred_scan.txt'), 'w', encoding='utf-8').write(
    '凭据扫描（只记元数据，不落值）\n' +
    '规则: (a) 24+ 位十六进制 atom 或 20+ 位大小写字母数字混合 atom 掩码为前 2 位+****;\n' +
    '      (b) 与 appkey/appSecret 标签相邻的 atom 一律掩码。\n' +
    '命中明细: ' + json.dumps(cred_hits, ensure_ascii=False) + '\n')

# ---------- 3) dependency graph ----------
names = set(atoms.keys())
edges = []; unresolved = []
for f, v in atoms.items():
    for a in v['atoms']:
        if a.startswith('./') and a.endswith('.js'):
            t = a[2:] + '.bin'
            if t in names: edges.append([f, t])
            else: unresolved.append([f, a])
indeg = {f: 0 for f in names}; outdeg = {f: 0 for f in names}
for s, t in edges:
    outdeg[s] += 1; indeg[t] += 1
dep = {
    'nodes': sorted(names), 'node_count': len(names), 'edge_count': len(edges), 'edge_unique': len({tuple(e) for e in edges}),
    'unresolved': unresolved,
    'edges': sorted({tuple(e) for e in edges}),
    'indegree': dict(sorted(indeg.items(), key=lambda kv: (-kv[1], kv[0]))),
    'outdegree': dict(sorted(outdeg.items(), key=lambda kv: (-kv[1], kv[0]))),
    'roots_indeg0': sorted(f for f in names if indeg[f] == 0),
}
json.dump(dep, open(os.path.join(OUT, 'depgraph.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 4) pages (from app.js.bin atoms) ----------
app_atoms = atoms['app.js.bin']['atoms']
page_paths = []
for idx, a in enumerate(app_atoms):
    if a.startswith('pages/') and (a.endswith('.js') or a.endswith('.vue')):
        nxt = app_atoms[idx + 1] if idx + 1 < len(app_atoms) else ''
        name = nxt if (nxt and not nxt.startswith('pages/')) else None
        page_paths.append({'path': a, 'name_atom': name})
pages = []
for pp in page_paths:
    cand = (pp['name_atom'] or os.path.splitext(os.path.basename(pp['path']))[0]) + '.js.bin'
    v = atoms.get(cand)
    pages.append({'path': pp['path'], 'name_atom': pp['name_atom'], 'entry': cand if v else None,
                  'exists': bool(v), 'atom_count': v['atom_count'] if v else None,
                  'wide_count': len(v['wide']) if v else None, 'file_size': v['file_size'] if v else None})
json.dump({'page_count': len(pages), 'pages': pages}, open(os.path.join(OUT, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 5) UI strings ----------
CJK = re.compile(r'[\u3400-\u9fff]')
ui = {}
for f, v in atoms.items():
    cjk = [a for a in v['atoms'] if CJK.search(a)]
    wid = v['wide']
    if cjk or wid:
        ui[f] = {'cjk': cjk, 'wide_hdr': wid}
uniq_cjk = []
seen = set()
for f, v in ui.items():
    for s in v['cjk']:
        if s not in seen: seen.add(s); uniq_cjk.append(s)
uwide = []
seenw = set()
for v in atoms.values():
    for s in v['wide']:
        if s not in seenw: seenw.add(s); uwide.append(s)
json.dump({'cjk_total': sum(len(v['cjk']) for v in ui.values()), 'cjk_unique': len(uniq_cjk),
           'wide_header_atoms_total': sum(len(v['wide']) for v in atoms.values()), 'wide_header_atoms_unique': len(uwide),
           'by_module': ui, 'unique_cjk': uniq_cjk, 'unique_wide_header': uwide},
          open(os.path.join(OUT, 'ui_strings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 6) images / assets audit ----------
disk_imgs = {'images/' + os.path.relpath(p, os.path.join(APPDIR, 'images')).replace(os.sep, '/') for p in groups['images_png']}
disk_assets = {'assets/' + os.path.relpath(p, os.path.join(APPDIR, 'assets')).replace(os.sep, '/') for p in groups['assets_png']}
ref_imgs = set(); ref_assets = set(); ref_by = collections.defaultdict(list)
for f, v in atoms.items():
    for a in v['atoms']:
        if a.startswith('images/') and a.endswith('.png'):
            ref_imgs.add(a); ref_by[a].append(f)
        elif a.startswith('assets/') and a.endswith('.png'):
            ref_assets.add(a)
imgmods = [f for f, v in atoms.items() if any(a.startswith('images/') for a in v['atoms']) and v['atom_count'] < 14]
img_audit = {
    'disk_images': len(disk_imgs), 'disk_assets': len(disk_assets),
    'referenced_images': len(ref_imgs), 'referenced_assets_static': len(ref_assets),
    'missing_refs': sorted(ref_imgs - disk_imgs), 'unreferenced_images': sorted(disk_imgs - ref_imgs),
    'assets_static_refs': sorted(ref_assets), 'assets_unreferenced_static': sorted(disk_assets - ref_assets),
    'image_stub_modules': sorted(imgmods),
    'top_referenced': sorted(((len(v), k) for k, v in ref_by.items()), reverse=True)[:10],
    'refs_by_module': {f: sorted({a for a in v['atoms'] if a.startswith('images/') and a.endswith('.png')}) for f, v in atoms.items() if any(a.startswith('images/') for a in v['atoms'])},
}
json.dump(img_audit, open(os.path.join(OUT, 'img_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 7) keyword matrix ----------
KWS = ['$falcon', '$service_proxy', 'jsapi', 'storage', 'getStorage', 'setStorage',
       'soundPlayer', 'getSoundPlayerManager', 'logmanager', 'getLogManager', 'logSpy',
       'chinesebook', 'getGlobalManager', 'getRecordManager', 'pm', '$pm',
       '$npage', 'navTo', 'falcon://', 'record-service', 'mediaPlayerService',
       'startPoemRecite', 'stopPoemRecite', 'setPoemReciteAccent', 'setPoemReciteAppKeyAndSecret',
       'startRecord', 'stopRecord', 'onPoemReciteResultChanged', 'startAlwaysScreenOn', 'stopAlwaysScreenOn',
       'pageShowing', 'pageHidden', 'onLoad', 'onNewOptions', 'onShow', 'onHide', 'onUnload', 'beforeVueInstantiate', 'onLaunch', 'onDestroy', 'onChangeLocale',
       'created', 'mounted', 'beforeDestroy', 'watch', 'computed', 'methods', 'render', 'staticRenderFns',
       '_scopeId', '__file', 'themes', 'launchMode', '$emit', '$set', 'y06index', 'gotoChineseBook',
       'theme-y06', 'theme-y05', 'theme-apollo', 'theme-hermes', 'theme-hermes-plus', 'theme-y03', 'theme-coco', 'theme-exam', 'theme-pear', 'theme-pineapple', 'theme-y09', 'theme-y11', 'theme-y07']
kw_lines = []
for k in KWS:
    hit = [f for f, v in atoms.items() if k in v['atoms'] or any(k in a for a in v['atoms'])]
    kw_lines.append('%s (%d): %s' % (k, len(hit), ', '.join(sorted(hit))))
open(os.path.join(OUT, 'kw_matrix.txt'), 'w', encoding='utf-8').write('\n'.join(kw_lines) + '\n')

# ---------- 8) hooks / styling summary ----------
HOOKS = ['beforeVueInstantiate', 'onNewOptions', 'onShow', 'onHide', 'onLoad', 'onUnload', 'onLaunch', 'onDestroy', 'onChangeLocale',
         'created', 'mounted', 'beforeDestroy', 'pageShowing', 'pageHidden', 'render', 'staticRenderFns', 'watch',
         'computed', 'methods', 'mixins', '_scopeId', '__file', 'themes', 'launchMode', '$emit', '$set']
hook_counts = {h: sum(1 for f, v in atoms.items() if h in v['atoms']) for h in HOOKS}
hook_matrix = {}
for h in HOOKS:
    hook_matrix[h] = [f for f, v in atoms.items() if h in v['atoms']]
scope_ids = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('data-v-')})
vue_files = sorted({a for v in atoms.values() for a in v['atoms'] if a.endswith('.vue')})
open(os.path.join(OUT, 'hooks_matrix.txt'), 'w', encoding='utf-8').write(
    '\n'.join('%s (%d): %s' % (h, len(hook_matrix[h]), ', '.join(hook_matrix[h])) for h in HOOKS) + '\n')

# proxy method-list boundary counts (index.js.bin)
ia = atoms['index.js.bin']['atoms']
def span(a, b):
    try:
        i = ia.index(a); j = ia.index(b)
        return ia[i:j + 1] if i <= j else []
    except ValueError:
        return []
rec = span('startRecord', 'getGlobalManager')
mp = span('connect', 'off')
proxy = {
    'record_client_names': rec, 'record_client_count': len(rec),
    'media_player_client_names': mp, 'media_player_client_count': len(mp),
    'record_event_names': [x for x in rec if x.startswith('on') and len(x) > 2],
    'record_poem_names': [x for x in rec if 'PoemRecite' in x or 'RemoteWkp' in x or 'SelfWkp' in x],
}
json.dump(proxy, open(os.path.join(OUT, 'proxy_api.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

stats = {
    'appid': m['appid'], 'appName': m['appName'], 'version': m['version'],
    'manifest_sha256': sha256(os.path.join(APPDIR, 'manifest.json')),
    'manifest_md5': md5(os.path.join(APPDIR, 'manifest.json')),
    'files_total': len(files), 'total_bytes': sum(os.path.getsize(os.path.join(APPDIR, f)) for f in files),
    'js_bin_total': len(atoms),
    'js_bin_root': len(groups['root_js_bin']), 'js_bin_providers': len(groups['providers_js_bin']),
    'js_bin_bytes': sum(v['file_size'] for v in atoms.values()),
    'atoms_total': sum(v['atom_count'] for v in atoms.values()),
    'cjk_atoms_total': sum(len(v['cjk']) for v in ui.values()),
    'cjk_atoms_unique': len(uniq_cjk),
    'wide_header_atoms_total': sum(len(v['wide']) for v in atoms.values()),
    'wide_header_atoms_unique': len(uwide),
    'atoms_versions': dict(collections.Counter(v['version'] for v in atoms.values())),
    'edges': len(edges), 'edge_unique': len({tuple(e) for e in edges}),
    'pages': len(pages), 'images_disk': len(disk_imgs), 'assets_disk': len(disk_assets),
    'images_referenced': len(ref_imgs), 'assets_referenced_static': len(ref_assets),
    'cert_entries': len(cert), 'cert_matched': len(cert_keys & files_set) - len(bad), 'cert_mismatch': len(bad),
    'hook_counts': hook_counts, 'scope_id_count': len(scope_ids), 'vue_file_count': len(vue_files),
    'libs': [{'rel': os.path.relpath(p, APPDIR), 'size': os.path.getsize(p), 'sha256': sha256(p)} for p in groups['libs_so']],
    'images_unreferenced': len(disk_imgs - ref_imgs),
    'record_client_count': len(rec), 'media_player_client_count': len(mp),
    'cred_meta_hits': len(cred_hits),
}
json.dump(stats, open(os.path.join(OUT, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK', stats['files_total'], stats['atoms_total'], stats['edges'], stats['pages'], stats['images_referenced'], stats['cred_meta_hits'])
