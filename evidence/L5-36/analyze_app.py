#!/usr/bin/env python3
"""L5-36 验证引导 (8080282888534774) static anatomy from unpacked preset .amr.
Usage: python analyze_app.py <unpacked_dir> <out_dir>
Emits manifest/cert audit, QuickJS atom tables, dependency graph, pages, hook table,
UI strings, image/asset audit, keyword matrix, JS-side endpoint candidates and stats.
Only relative repo/asset paths are written; shared build prefixes normalise to <src>/.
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

def md5b(b):
    return hashlib.md5(b).hexdigest()

SECRET_HEX = re.compile(r'^[0-9a-fA-F]{24,}$')
SECRET_MIX = re.compile(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])[A-Za-z0-9/+]{20,}={0,2}$')
def clean(a):
    if SECRET_HEX.match(a) or SECRET_MIX.match(a):
        return a[:2] + '****'
    a = re.sub(r'(?:\.\./)+yd-dictpen-haasui/', '<src>/', a)
    a = re.sub(r'(?<![A-Za-z0-9])[A-Za-z]:[\\/][^\s"\']+', '<abs-path>', a)
    a = re.sub(r'/(?:home|root|Users)/[^\s"\']+', '<abs-path>', a)
    return a

def ext_of(name):
    b = name.rsplit('/', 1)[-1]
    return b.rsplit('.', 1)[-1] if '.' in b else '(noext)'

# ---------- 1) manifest / cert / on-disk audit ----------
m = json.load(open(os.path.join(APPDIR, 'manifest.json'), encoding='utf-8'))
props = m.get('props', {})
cert = m['cert']
files = []
for root, ds, fs in os.walk(APPDIR):
    for f in fs:
        files.append(os.path.relpath(os.path.join(root, f), APPDIR).replace(os.sep, '/'))
files.sort(); files_set = set(files); cert_keys = set(cert)
bad = []
for rel in sorted(cert_keys & files_set):
    p = os.path.join(APPDIR, rel)
    if os.path.getsize(p) != cert[rel]['size'] or md5b(open(p, 'rb').read()) != cert[rel]['md5']:
        bad.append(rel)
lines = []; A = lines.append
A('appName=%s version=%s appid=%s icon=%s' % (m.get('appName'), m.get('version'), m.get('appid'), m.get('icon')))
A('top_keys=%s' % list(m.keys()))
A('quickjs=%s meta=%s' % (json.dumps(m.get('quickjs'), ensure_ascii=False), json.dumps(m.get('meta'), ensure_ascii=False)))
A('props_keys=%s' % list(props.keys()))
A('props=%s' % json.dumps(props, ensure_ascii=False, sort_keys=True))
A('cert_entries=%d cert_size_sum=%d fields=%s' % (len(cert), sum(v['size'] for v in cert.values()), sorted({tuple(sorted(v.keys())) for v in cert.values()})))
A('cert_ext=%s' % json.dumps(dict(collections.Counter(ext_of(k) for k in cert)), sort_keys=True))
A('cert_so=%s' % sorted(k for k in cert if k.endswith('.so')))
A('files_on_disk=%d files_bytes=%d' % (len(files), sum(os.path.getsize(os.path.join(APPDIR, f)) for f in files)))
A('in_cert_not_on_disk=%s' % sorted(cert_keys - files_set))
A('on_disk_not_in_cert=%s' % sorted(files_set - cert_keys))
A('size_md5_mismatch=%d %s' % (len(bad), bad[:10]))
A('manifest_sha256=%s manifest_md5=%s manifest_bytes=%d' % (sha256(os.path.join(APPDIR, 'manifest.json')), md5b(open(os.path.join(APPDIR, 'manifest.json'), 'rb').read()), os.path.getsize(os.path.join(APPDIR, 'manifest.json'))))
A('')
A('== non-image files (path size sha256 md5) ==')
for rel in files:
    if rel.startswith('images/'):
        continue
    p = os.path.join(APPDIR, rel)
    A('%s size=%d sha256=%s md5=%s' % (rel, os.path.getsize(p), sha256(p), md5b(open(p, 'rb').read())))
imgs = [f for f in files if f.startswith('images/')]
A('')
A('== images summary ==')
A('images_count=%d images_bytes=%d' % (len(imgs), sum(os.path.getsize(os.path.join(APPDIR, f)) for f in imgs)))
A('images_ext=%s' % json.dumps(dict(collections.Counter(ext_of(f) for f in imgs)), sort_keys=True))
# png header sanity for a bounded sample (first 8 + largest 8)
def png_dims(p):
    b = open(p, 'rb').read(32)
    if b[:8] != b'\x89PNG\r\n\x1a\n': return None
    w = int.from_bytes(b[16:20], 'big'); h = int.from_bytes(b[20:24], 'big')
    return [w, h]
sample = sorted(imgs)[:8] + sorted(imgs, key=lambda f: -os.path.getsize(os.path.join(APPDIR, f)))[:8]
for rel in sample:
    A('img_sample %s bytes=%d dims=%s' % (rel, os.path.getsize(os.path.join(APPDIR, rel)), png_dims(os.path.join(APPDIR, rel))))
assets = sorted(f for f in files if f.startswith('assets/'))
A('assets=%s' % json.dumps([{'path': a, 'bytes': os.path.getsize(os.path.join(APPDIR, a)), 'md5': md5b(open(os.path.join(APPDIR, a), 'rb').read())} for a in assets], ensure_ascii=False))
libs = sorted(f for f in files if f.endswith('.so'))
A('libs=%s' % json.dumps([{'path': l, 'bytes': os.path.getsize(os.path.join(APPDIR, l)), 'sha256': sha256(os.path.join(APPDIR, l)), 'md5': md5b(open(os.path.join(APPDIR, l), 'rb').read())} for l in libs], ensure_ascii=False))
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

atoms = {}
for p in sorted(glob.glob(os.path.join(APPDIR, '*.js.bin'))):
    rel = os.path.basename(p)
    b = open(p, 'rb').read(); i = 0
    ver, i = leb(b, i); cnt, i = leb(b, i)
    A_all = []; A_wide = []
    for _ in range(cnt):
        h, i = leb(b, i); ln = h >> 1; w = h & 1
        if w:
            s = b[i:i + 2 * ln].decode('utf-16le', 'replace'); i += 2 * ln; A_wide.append(clean(s))
        else:
            s = b[i:i + ln].decode('utf-8', 'replace'); i += ln
        A_all.append(clean(s))
    atoms[rel] = {'version': ver, 'atom_count': cnt, 'table_end': i, 'file_size': len(b), 'atoms': A_all, 'wide': A_wide}
json.dump(atoms, open(os.path.join(OUT, 'atom_tables.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# ---------- 3) dependency graph ----------
names = set(atoms.keys())
edges = []; unresolved = []
for f, v in atoms.items():
    for a in v['atoms']:
        if a.startswith('./') and (a.endswith('.js') or a.endswith('.vue')):
            t = a[2:] + '.bin'
            if t in names: edges.append((f, t))
            else: unresolved.append([f, a])
uedges = sorted(set(edges))
indeg = {f: 0 for f in names}; outdeg = {f: 0 for f in names}
for s, t in uedges:
    outdeg[s] += 1; indeg[t] += 1
dep = {'nodes': sorted(names), 'node_count': len(names), 'edge_count': len(uedges), 'unresolved': unresolved,
       'edges': [list(e) for e in uedges],
       'indegree': dict(sorted(indeg.items(), key=lambda kv: (-kv[1], kv[0]))),
       'outdegree': dict(sorted(outdeg.items(), key=lambda kv: (-kv[1], kv[0]))),
       'roots_indeg0': sorted(f for f in names if indeg[f] == 0),
       'leaves_outdeg0': sorted(f for f in names if outdeg[f] == 0)}
json.dump(dep, open(os.path.join(OUT, 'depgraph.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 4) pages (from app.js.bin) + .vue / src markers ----------
app_atoms = atoms['app.js.bin']['atoms']
page_hits = []
for idx, a in enumerate(app_atoms):
    if a.startswith('pages/') and (a.endswith('.js') or a.endswith('.vue')):
        nxt = app_atoms[idx + 1] if idx + 1 < len(app_atoms) else ''
        prev = app_atoms[idx - 1] if idx > 0 else ''
        base = os.path.splitext(os.path.basename(a))[0]
        cand = base + '.js.bin'
        v = atoms.get(cand)
        page_hits.append({'page_path': a, 'atom_index': idx, 'prev_atom': prev, 'next_atom': nxt,
                          'entry': cand if v else None, 'entry_exists': bool(v),
                          'entry_atom_count': v['atom_count'] if v else None,
                          'entry_wide_count': len(v['wide']) if v else None,
                          'entry_bytes': v['file_size'] if v else None})
region = [{'i': j, 'atom': app_atoms[j]} for j in range(max(0, 185), min(len(app_atoms), 232))]
all_vue = sorted({a for v in atoms.values() for a in v['atoms'] if a.endswith('.vue')})
pages_doc = {'page_count': len(page_hits), 'pages': page_hits,
             'app_js_pages_region': region, 'all_vue_marks': all_vue,
             'app_js_direct_requires': sorted([a for a in app_atoms if a.startswith('./')])}
json.dump(pages_doc, open(os.path.join(OUT, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 5) UI strings ----------
ui = {f: v['wide'] for f, v in atoms.items() if v['wide']}
uniq = []; seen = set()
for lst in ui.values():
    for s in lst:
        if s not in seen: seen.add(s); uniq.append(s)
json.dump({'wide_total': sum(len(v) for v in ui.values()), 'wide_unique': len(uniq),
           'modules_with_wide': len(ui), 'by_module': ui, 'unique': uniq},
          open(os.path.join(OUT, 'ui_strings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 6) images / assets audit ----------
disk_imgs = {'images/' + os.path.relpath(p, os.path.join(APPDIR, 'images')).replace(os.sep, '/')
             for p in glob.glob(os.path.join(APPDIR, 'images', '**', '*'), recursive=True) if os.path.isfile(p)}
disk_assets = {'assets/' + os.path.relpath(p, os.path.join(APPDIR, 'assets')).replace(os.sep, '/')
               for p in glob.glob(os.path.join(APPDIR, 'assets', '**', '*'), recursive=True) if os.path.isfile(p)}
img_re = re.compile(r'(?:^|[("\'])/?(images/[0-9a-f]{32}\.(?:png|jpg|jpeg|gif|webp))')
asset_re = re.compile(r'/?(assets/[A-Za-z0-9_./-]+\.(?:mp3|png|jpg|jpeg|gif|wav|ogg))')
ref_imgs = collections.defaultdict(set); ref_assets = collections.defaultdict(set)
for f, v in atoms.items():
    for a in v['atoms']:
        for mm in img_re.finditer(a):
            ref_imgs[mm.group(1)].add(f)
        for mm in asset_re.finditer(a):
            ref_assets[mm.group(1)].add(f)
img_audit = {'disk_images': len(disk_imgs), 'referenced_images': len(ref_imgs),
             'missing_refs': sorted(set(ref_imgs) - disk_imgs),
             'unreferenced_images': len(disk_imgs - set(ref_imgs)),
             'unreferenced_sample': sorted(disk_imgs - set(ref_imgs))[:15],
             'disk_assets': len(disk_assets), 'referenced_assets': len(ref_assets),
             'assets_refs': {k: sorted(v) for k, v in sorted(ref_assets.items())},
             'missing_asset_refs': sorted(set(ref_assets) - disk_assets),
             'unreferenced_assets': sorted(disk_assets - set(ref_assets)),
             'refs_by_module': {f: len({mm.group(1) for a in v['atoms'] for mm in img_re.finditer(a)}) for f, v in atoms.items() if any(img_re.search(a) for a in v['atoms'])},
             'top_referenced_modules': sorted(((len(rs), k) for k, rs in ref_imgs.items()), reverse=True)[:10]}
json.dump(img_audit, open(os.path.join(OUT, 'img_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 7) keyword matrix ----------
KWS = ['$falcon', '$app', '$service_proxy', '$page', '$npage', '$nextTick', '$set', '$emit', '$log', 'logSpy', 'rlogs',
       'jsapi', 'require', 'module.exports', 'exports', 'globalManager', 'getGlobalManager', 'getVerifyManager', 'verify',
       'Verify', 'startVerify', 'startMockVerify', 'verifyStateChanged', 'unloginPageBackButtonClicked', 'setVerifyState',
       'getUserCenterManager', 'getWifiManager', 'getSystemInfoManager', 'getLogManager', 'getButtonEventManager',
       'getBatteryInfoManager', 'getBrightnessManager', 'getPinManager', 'getSoundPlayerManager', 'getDeviceName',
       'navTo', 'navigateTo', 'redirectTo', 'switchTab', 'reLaunch', 'navigateBack', 'setSupportBack', 'setSupportTopPanel',
       'launchMode', 'inAnimation', 'outAnimation', 'multi-instance', 'none', 'on', 'off', 'emit',
       'getStorage', 'setStorage', 'localStorage', 'storage', 'EventBus', 'eventBus',
       'http', 'https', 'request', 'fetch', 'XMLHttpRequest', 'WebSocket', 'EventSource', 'requestIMAppShow',
       'record', 'startRecord', 'stopRecord', 'soundPlayer', 'play', 'playFile', 'pause', 'stop', 'autoPlay',
       'tts', 'TTS', 'asr', 'ASR', 'evaluate', 'score', 'deviceName', 'getDeviceName',
       'onLoad', 'onShow', 'onHide', 'onUnload', 'onLaunch', 'onDestroy', 'onReady', 'onError', 'created', 'mounted',
       'beforeDestroy', 'updated', 'beforeVueInstantiate', 'onNewOptions', 'pageShowing', 'pageHidden',
       'render', 'staticRenderFns', '_scopeId', '__file', 'data-v-', 'Vue', 'vue', 'Component', 'mixins', 'methods', 'computed', 'watch',
       'success', 'fail', 'complete', 'callback', 'showToast', 'feedWatchdog', 'closeBootLogo', 'setCurrentAppId',
       'currentVerifyState', 'setCurrentVerifyState', 'startToVerify', 'retryVerify', 'verifyingTimeout', 'navToHome',
       'handleIsLoginChanged', 'isLoginChanged', 'internetConnectChanged', 'powerButtonLongPress', 'onHomeStart',
       'fileExists', 'writeToFile', 'getTime', 'getWifiQual', 'setAdbEnable', 'openAdbInterfaceCalled',
       'pages/index/index', 'pages/mock/mock', 'Verify_HelloWorld', 'Verify_ConfigWifi', 'Verify_SwitchWifi', 'Verify_Login',
       'Verify_Verifying', 'Verify_VerifySuccess', 'Verify_VerifyFailed', 'Verify_NetworkFailed', 'Verify_Guide', 'Verify_Finished',
       'Verify_LearningSegmentWriting', 'Verify_LearningSegmentTimeout']
kw = {}
for k in KWS:
    kv = sorted(f for f, v in atoms.items() if k in v['atoms'])
    kw[k] = kv
open(os.path.join(OUT, 'kw_matrix.txt'), 'w', encoding='utf-8').write('\n'.join('%s (%d): %s' % (k, len(v), ', '.join(v)) for k, v in kw.items()) + '\n')

# ---------- 8) hooks / rendering / scopes ----------
HOOKS = ['beforeVueInstantiate', 'onNewOptions', 'onShow', 'onHide', 'onLoad', 'onUnload', 'onLaunch', 'onDestroy', 'onReady', 'onError',
         'created', 'mounted', 'beforeDestroy', 'beforeCreate', 'beforeMount', 'updated', 'destroyed', 'activated', 'deactivated',
         'pageShowing', 'pageHidden', 'render', 'staticRenderFns', 'watch', 'computed', 'methods', 'mixins', '_scopeId', '__file', 'data-v-']
hook_counts = {h: sorted(f for f, v in atoms.items() if h in v['atoms']) for h in HOOKS}
scope_ids = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('data-v-')})
vue_files = sorted({a for v in atoms.values() for a in v['atoms'] if a.endswith('.vue')})
themes = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('theme-') and a not in ('theme-container', 'theme-item') and len(a) > 6})
json.dump({'hook_modules': hook_counts, 'hook_counts': {k: len(v) for k, v in hook_counts.items()},
           'scope_ids': scope_ids, 'vue_files': vue_files, 'themes': themes},
          open(os.path.join(OUT, 'hooks.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 9) JS-side endpoint / path / bridge candidates ----------
urls = sorted({a for v in atoms.values() for a in v['atoms'] if re.match(r'^https?://', a)})
paths = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('/') and len(a) > 2 and '/' in a[1:] and not a.startswith('//')
                and not a.startswith('/images/') and not a.endswith(('.png', '.jpg', '.gif', '.js', '.mp3', '.vue')) and re.match(r'^/[A-Za-z0-9_\-./]+$', a)})
falcon_urls = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('falcon://')})
proxy_like = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('$') or re.match(r'^[a-z][A-Za-z0-9]*Proxy$', a) or a.endswith('Manager')})
appid_atoms = sorted({a for v in atoms.values() for a in v['atoms'] if re.match(r'^[0-9]{16}$', a)})
device_paths = sorted({a for v in atoms.values() for a in v['atoms'] if re.match(r'^/(?:data|userdata|userdisk|dev|proc|sys|mnt|usr|etc)/', a)})
slash_atoms = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('/') and not a.startswith('//') and not a.startswith('/images/') and not a.endswith(('.png', '.jpg', '.gif', '.mp3'))})
http_containing = sorted({a for v in atoms.values() for a in v['atoms'] if 'http' in a and len(a) < 200})
json.dump({'urls': urls, 'slash_paths': paths, 'slash_atoms': slash_atoms, 'http_containing': http_containing, 'falcon_urls': falcon_urls, 'proxy_like': proxy_like,
           'appid_atoms_count': len(appid_atoms), 'appid_atoms': appid_atoms, 'device_paths': device_paths},
          open(os.path.join(OUT, 'api_candidates.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 10) stats ----------
stats = {
    'appid': m.get('appid'), 'appName': m.get('appName'), 'version': m.get('version'),
    'manifest_sha256': sha256(os.path.join(APPDIR, 'manifest.json')),
    'files_total': len(files), 'files_bytes': sum(os.path.getsize(os.path.join(APPDIR, f)) for f in files),
    'js_bin_total': len(atoms), 'js_bin_bytes': sum(v['file_size'] for v in atoms.values()),
    'atoms_total': sum(v['atom_count'] for v in atoms.values()),
    'atoms_wide_total': sum(len(v['wide']) for v in atoms.values()),
    'atoms_wide_unique': len(uniq), 'modules_with_wide': len(ui),
    'atoms_versions': dict(collections.Counter(v['version'] for v in atoms.values())),
    'dep_nodes': dep['node_count'], 'dep_edges': dep['edge_count'], 'dep_unresolved': len(unresolved),
    'dep_roots_indeg0': len(dep['roots_indeg0']), 'dep_leaves_outdeg0': len(dep['leaves_outdeg0']),
    'pages_count': len(page_hits), 'pages_exists': sum(1 for p in page_hits if p['entry_exists']),
    'hook_counts': {k: len(v) for k, v in hook_counts.items()},
    'scope_ids': len(scope_ids), 'vue_files_unique': len(vue_files), 'themes_unique': len(themes),
    'vue_files_with_src_prefix': sum(1 for a in vue_files if a.startswith('src/')),
    'cert_entries': len(cert), 'cert_matched': len((cert_keys & files_set) - set(bad)),
    'cert_mismatch': len(bad), 'cert_missing_on_disk': len(cert_keys - files_set), 'disk_not_in_cert': len(files_set - cert_keys),
    'images_disk': len(disk_imgs), 'images_referenced': len(ref_imgs), 'assets_disk': len(disk_assets), 'assets_referenced': len(ref_assets),
    'so_count': len(libs), 'so_bytes': sum(os.path.getsize(os.path.join(APPDIR, l)) for l in libs),
    'js_side_urls': len(urls), 'js_side_slash_paths': len(paths), 'falcon_urls': len(falcon_urls),
    'appid_atoms': len(appid_atoms), 'device_paths': len(device_paths),
}
json.dump(stats, open(os.path.join(OUT, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK files=%d js=%d atoms=%d wide=%d uniq=%d edges=%d nodes=%d roots=%d pages=%d so=%d' % (
    len(files), len(atoms), stats['atoms_total'], stats['atoms_wide_total'], len(uniq), dep['edge_count'], dep['node_count'], len(dep['roots_indeg0']), len(page_hits), len(libs)))
