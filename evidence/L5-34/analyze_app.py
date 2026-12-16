#!/usr/bin/env python3
"""L5-34 设置 (8080272425914438) static anatomy from preset .amr unpack dir.
Usage: python3 analyze_app.py <unpacked_dir> [out_dir]
Outputs (repo-relative paths only; no absolute paths / build paths / secrets):
  app_audit.txt stats.json atom_tables.json depgraph.json pages.json
  ui_strings.json hooks.json img_audit.json kw_matrix.txt api_candidates.json
"""
import sys, os, json, hashlib, collections, re, glob

APPDIR = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()

SECRET_HEX = re.compile(r'^[0-9a-fA-F]{24,}$')
SECRET_MIX = re.compile(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])[A-Za-z0-9+/=_-]{20,}$')

def clean(a):
    if re.match(r'^[A-Za-z]:[\\/]', a):
        return '<abs-path>'
    a = re.sub(r'^(?:\.\./)+[^/]+/', '<src>/', a)
    a = re.sub(r'/(?:data\d+/[^\s"\']*|(?:home|root|Users)/[^\s"\']*)', '<build-path>', a)
    if SECRET_HEX.match(a) or SECRET_MIX.match(a):
        return a[:2] + '****'
    return a

# ---------- 1) files / manifest / cert audit ----------
files = []
for root, ds, fs in os.walk(APPDIR):
    for f in fs:
        rel = os.path.relpath(os.path.join(root, f), APPDIR).replace(os.sep, '/')
        files.append(rel)
files.sort()
m = json.load(open(os.path.join(APPDIR, 'manifest.json'), encoding='utf-8'))
cert = m.get('cert', {})
files_set = set(files); cert_keys = set(cert)
bad = []
for rel in sorted(cert_keys & files_set):
    p = os.path.join(APPDIR, rel)
    if os.path.getsize(p) != cert[rel]['size'] or md5(p) != cert[rel]['md5']:
        bad.append(rel)

def ext_of(k):
    base = k.rsplit('/', 1)[-1]
    return base.rsplit('.', 1)[-1] if '.' in base else '(noext)'

def is_image(f):
    return f.startswith('images/') or f.startswith('assets/images/') or f == 'app_icon.png'

lines = []; A = lines.append
A('appName=%s version=%s appid=%s icon=%s' % (m.get('appName'), m.get('version'), m.get('appid'), m.get('icon')))
A('top_keys=%s' % list(m.keys()))
A('quickjs=%s meta=%s' % (json.dumps(m.get('quickjs'), ensure_ascii=False), json.dumps(m.get('meta'), ensure_ascii=False)))
A('props_keys=%s' % list(m.get('props', {}).keys()))
A('props=%s' % json.dumps(m.get('props', {}), ensure_ascii=False, sort_keys=True))
A('cert_entries=%d cert_size_sum=%d fields=%s' % (len(cert), sum(v['size'] for v in cert.values()),
  sorted({tuple(sorted(v.keys())) for v in cert.values()})))
A('cert_ext=%s' % json.dumps(dict(collections.Counter(ext_of(k) for k in cert)), sort_keys=True))
A('files_total=%d bytes_total=%d' % (len(files), sum(os.path.getsize(os.path.join(APPDIR, f)) for f in files)))
A('ext_on_disk=%s' % json.dumps(dict(collections.Counter(ext_of(f) for f in files)), sort_keys=True))
A('ext_bytes_on_disk=%s' % json.dumps(dict(sorted((e, sum(os.path.getsize(os.path.join(APPDIR, f)) for f in files if ext_of(f) == e)) for e in set(ext_of(f) for f in files))), sort_keys=True))
A('top_dirs=%s' % json.dumps(dict(collections.Counter(f.split('/')[0] if '/' in f else '.' for f in files)), sort_keys=True))
A('in_cert_not_on_disk=%s' % sorted(cert_keys - files_set))
A('on_disk_not_in_cert=%s' % sorted(files_set - cert_keys))
A('size_md5_mismatch=%d %s' % (len(bad), bad))
A('so_in_cert=%s' % sorted(k for k in cert if k.endswith('.so')))
A('so_on_disk=%s' % sorted(f for f in files if f.endswith('.so')))
A('manifest_bytes=%d manifest_sha256=%s manifest_md5=%s' % (
  os.path.getsize(os.path.join(APPDIR, 'manifest.json')), sha256(os.path.join(APPDIR, 'manifest.json')), md5(os.path.join(APPDIR, 'manifest.json'))))
for rel in files:
    if is_image(rel):
        continue
    p = os.path.join(APPDIR, rel)
    A('FILE %s size=%d sha256=%s md5=%s' % (rel, os.path.getsize(p), sha256(p), md5(p)))
img_files = [f for f in files if is_image(f)]
img_summary = {}
for grp in ('images/', 'assets/images/', '.'):
    g = [f for f in img_files if (f.startswith(grp) if grp != '.' else '/' not in f)]
    if g:
        img_summary[grp] = {'count': len(g), 'bytes': sum(os.path.getsize(os.path.join(APPDIR, f)) for f in g),
                            'ext': dict(collections.Counter(ext_of(f) for f in g))}
A('image_like_files=%d bytes=%d groups=%s' % (len(img_files), sum(os.path.getsize(os.path.join(APPDIR, f)) for f in img_files), json.dumps(img_summary, sort_keys=True)))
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

jsfiles = [f for f in files if f.endswith('.js.bin')]
atoms = {}; parse_errors = []
for rel in jsfiles:
    p = os.path.join(APPDIR, rel)
    b = open(p, 'rb').read(); i = 0
    try:
        ver, i = leb(b, i); cnt, i = leb(b, i)
        al = []; wide = []
        for _ in range(cnt):
            h, i = leb(b, i); ln = h >> 1; w = h & 1
            if w:
                s = b[i:i + 2 * ln].decode('utf-16le', 'replace'); i += 2 * ln; wide.append(clean(s))
            else:
                s = b[i:i + ln].decode('utf-8', 'replace'); i += ln
            al.append(clean(s))
        atoms[rel] = {'version': ver, 'count': cnt, 'size': len(b), 'atoms': al, 'wide': wide}
    except Exception as e:
        parse_errors.append([rel, str(e)])
json.dump({'parse_errors': parse_errors, 'files': atoms}, open(os.path.join(OUT, 'atom_tables.json'), 'w', encoding='utf-8'), ensure_ascii=False)
allat = {}; atom_files = {}
for f, v in atoms.items():
    for a in v['atoms']:
        atom_files.setdefault(a, set()).add(f)

# ---------- 3) dependency graph ----------
names = set(atoms.keys())
edges = []; unresolved = []; req_atoms = set()
for f, v in atoms.items():
    for a in v['atoms']:
        if (a.startswith('./') or a.startswith('../')) and (a.endswith('.js') or a.endswith('.vue')):
            req_atoms.add(a)
            t = os.path.normpath(os.path.join(os.path.dirname(f), a)).replace(os.sep, '/') + '.bin'
            if t in names: edges.append((f, t))
            else: unresolved.append([f, a])
uedges = sorted(set(edges))
indeg = {f: 0 for f in names}; outdeg = {f: 0 for f in names}
for s, t in uedges:
    outdeg[s] += 1; indeg[t] += 1
require_targets = sorted({os.path.normpath(os.path.join(os.path.dirname(f), a)).replace(os.sep, '/') + '.bin'
                          for f, v in atoms.items() for a in v['atoms']
                          if (a.startswith('./') or a.startswith('../')) and (a.endswith('.js') or a.endswith('.vue'))})
dep = {'nodes': sorted(names), 'node_count': len(names), 'edge_count': len(edges), 'edge_unique': len(uedges),
       'unresolved_count': len(unresolved), 'unresolved': unresolved[:50],
       'edges': [list(e) for e in uedges], 'require_target_atoms': sorted(req_atoms),
       'require_targets_count': len(require_targets),
       'indegree': dict(sorted(indeg.items(), key=lambda kv: (-kv[1], kv[0]))),
       'outdegree': dict(sorted(outdeg.items(), key=lambda kv: (-kv[1], kv[0]))),
       'roots_indeg0': sorted(f for f in names if indeg[f] == 0),
       'top_indegree': sorted(((k, v) for k, v in indeg.items() if v > 0), key=lambda kv: (-kv[1], kv[0]))[:25],
       'top_outdegree': sorted(((k, v) for k, v in outdeg.items() if v > 0), key=lambda kv: (-kv[1], kv[0]))[:25]}
json.dump(dep, open(os.path.join(OUT, 'depgraph.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 4) pages from app.js.bin ----------
app_atoms = atoms['app.js.bin']['atoms']
pages = []
for i, a in enumerate(app_atoms):
    if a.startswith('pages/') and (a.endswith('.js') or a.endswith('.vue')):
        nxt = app_atoms[i + 1] if i + 1 < len(app_atoms) else ''
        name = nxt if (nxt and not nxt.startswith('pages/') and len(nxt) < 40) else None
        base = os.path.splitext(os.path.basename(a))[0]
        cands = sorted(f for f in jsfiles if f == base + '.js.bin' or f.startswith(base + '-'))
        pages.append({'path': a, 'name_atom': name, 'atom_index': i, 'dir': '/'.join(a.split('/')[:-1]),
                      'compiled_candidates': cands})
all_pages_atoms = sorted(a for a in atom_files if a.startswith('pages/') and (a.endswith('.js') or a.endswith('.vue')))
json.dump({'page_count_app_js': len(pages), 'page_paths_all_modules': len(all_pages_atoms),
           'app_js_atoms_total': len(app_atoms), 'pages': pages,
           'app_js_lifecycle_indices': {t: [i for i, x in enumerate(app_atoms) if x == t] for t in ['onLaunch', 'onShow', 'onHide', 'onDestroy', 'App', 'pages', 'window']},
           'pages_region_atoms': app_atoms[684:716]},
          open(os.path.join(OUT, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 5) UI strings ----------
ui = {f: v['wide'] for f, v in atoms.items() if v['wide']}
uniq = []; seen = set()
for lst in ui.values():
    for s in lst:
        if s not in seen: seen.add(s); uniq.append(s)
json.dump({'wide_total': sum(len(v) for v in ui.values()), 'wide_unique': len(uniq), 'by_module': ui, 'unique': uniq},
          open(os.path.join(OUT, 'ui_strings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 6) hooks / rendering ----------
HOOKS = ['beforeVueInstantiate', 'onNewOptions', 'onShow', 'onHide', 'onLoad', 'onUnload', 'onLaunch', 'onDestroy', 'onReady',
         'created', 'mounted', 'beforeDestroy', 'beforeCreate', 'beforeMount', 'updated', 'destroyed',
         'pageShowing', 'pageHidden', 'render', 'staticRenderFns', 'watch', 'computed', 'methods', 'mixins', '_scopeId', '__file', 'data-v-']
hook_counts = {h: sorted(f for f, v in atoms.items() if h in v['atoms'] or any(x.startswith(h) for x in v['atoms'] if h == 'data-v-')) for h in HOOKS}
scope_ids = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('data-v-')})
vue_files = sorted({a for v in atoms.values() for a in v['atoms'] if a.endswith('.vue')})
themes = sorted({a for v in atoms.values() for a in v['atoms'] if re.match(r'^theme-[a-z0-9-]+$', a)})
apollo_files = sorted(f for f in atoms if 'Apollo' in f)
lifecycle_logs = sorted({a.strip() for v in atoms.values() for a in v['atoms'] if 'pageShowing' in a or 'pageHidden' in a})
json.dump({'hook_modules': hook_counts, 'scope_id_count': len(scope_ids), 'scope_ids': scope_ids,
           'vue_markers_count': len(vue_files), 'vue_markers': vue_files, 'themes_count': len(themes), 'themes': themes,
           'apollo_named_modules_count': len(apollo_files), 'apollo_named_modules': apollo_files,
           'lifecycle_log_strings': lifecycle_logs,
           'app_js_hooks': [t for t in ['onLaunch', 'onShow', 'onHide', 'onDestroy'] if t in app_atoms]},
          open(os.path.join(OUT, 'hooks.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 7) image audit ----------
disk_imgs = {'images/' + os.path.relpath(p, os.path.join(APPDIR, 'images')).replace(os.sep, '/')
             for p in glob.glob(os.path.join(APPDIR, 'images', '**', '*'), recursive=True) if os.path.isfile(p)}
disk_imgs |= {f for f in files if f.startswith('assets/') and f.endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp'))}
ref = collections.defaultdict(set)
IMGRE = re.compile(r'(?:assets/images|images)/[A-Za-z0-9_./-]+\.(?:png|jpg|jpeg|gif|webp)')
for f, v in atoms.items():
    for a in v['atoms']:
        for mm in IMGRE.findall(a):
            ref[mm].add(f)
norm_ref = ref
ref_keys = set(norm_ref)
# disk assets are stored under assets/images/...; atoms may reference images/...
missing = sorted(k for k in ref_keys if k not in disk_imgs)
unref = sorted(disk_imgs - ref_keys)
td_prefixes = {a for a in atom_files if a.startswith('/assets/images/td_images')}
composed = []
for f in unref:
    if f.startswith('assets/images/td_images/'):
        base = os.path.basename(f)
        hits = sorted(atom_files.get(base, []))
        if hits and any(any(p in atoms[h]['atoms'] for p in td_prefixes) for h in hits):
            composed.append({'file': f, 'basename_atom': base, 'atom_in_modules': hits})
composed_set = {c['file'] for c in composed}
true_unref = sorted(f for f in unref if f not in composed_set)
disk_groups_clean = {k: v for k, v in img_summary.items() if k != '.'}
json.dump({'disk_images': len(disk_imgs), 'disk_images_bytes': sum(os.path.getsize(os.path.join(APPDIR, f)) for f in disk_imgs),
           'disk_groups': disk_groups_clean, 'app_icon_png': {'bytes': os.path.getsize(os.path.join(APPDIR, 'app_icon.png'))} if os.path.exists(os.path.join(APPDIR, 'app_icon.png')) else None,
           'referenced_images_direct': len(ref_keys), 'missing_refs_count': len(missing), 'missing_refs': missing[:50],
           'unreferenced_literal_count': len(unref), 'composed_prefix_candidates_count': len(composed),
           'composed_prefix_candidates': composed, 'composed_prefixes': sorted(td_prefixes),
           'unreferenced_after_composed_count': len(true_unref), 'unreferenced_after_composed': true_unref,
           'refs_by_module_count': len({f for fs in norm_ref.values() for f in fs}),
           'top_referenced': sorted(((len(fs), k) for k, fs in norm_ref.items()), reverse=True)[:15]},
          open(os.path.join(OUT, 'img_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 8) keyword matrix ----------
KWS = ['setAdbEnable', 'getAdbEnable', 'setOtgMode', 'getOtgMode', 'adb', 'getProxy', '$service_proxy', 'jsapi', '$falcon',
       'require', 'module.exports', 'exports', '$npage', 'navTo', 'navigateTo', 'redirectTo', 'falcon://',
       'localStorage', 'getStorage', 'setStorage', 'EventBus', '$emit', '$on',
       'http', 'https', 'request', 'fetch', 'XMLHttpRequest', 'WebSocket',
       'getBrightness', 'setBrightness', 'brightness', 'getWifiManager', 'wifi', 'openWifi', 'getBluetoothManager', 'bluetooth',
       'getVolumeManager', 'volume', 'getOtaManager', 'ota', 'getPinManager', 'pin', 'getResourceManager', 'resource',
       'getSettingsManager', 'getLogManager', 'logmanager', 'getUploadLogManager', 'uploadapplog', 'getBatteryInfoManager', 'batteryInfo',
       'getSystemInfoManager', 'systemInfo', 'getHeadSetManager', 'headSetInfo', 'getSoundPlayerManager', 'soundPlayer',
       'getGsensorManager', 'gsensor', 'getAlarmManager', 'getTelManager', 'tel', 'getParentControlManager', 'getAppStoreManager',
       'getLearningCenterManager', 'getUserCenterManager', 'userCenterCommon',
       'onLaunch', 'onShow', 'onHide', 'onLoad', 'onUnload', 'onDestroy', 'created', 'mounted', 'beforeDestroy', 'pageShowing', 'pageHidden',
       'render', 'staticRenderFns', '_scopeId', '__file', 'data-v-', 'Vue', 'mixins', 'watch', 'computed',
       'updateDicts', 'downloadDictionary', 'removeDictionary', 'getLocalDictionarys', 'getOnlineDictList', 'getDictionaryPublisher',
       'startSpeedTest', 'stopSpeedTest', 'getEnvValue', 'setEnvValue', 'getAllEnv', 'setIsDetectTestEnv', 'isDetectTestEnv',
       'startAlwaysScreenOn', 'stopAlwaysScreenOn', 'syncGetDateTime', 'clearSystemCache', 'getAppDataStorageInfo', 'mockTheme',
       'USE_TEST_URL', 'USE_TEST_URL_SETTINGS', 'USE_TEST_URL_APPSTORE', 'USE_AI_BOOKCENTER_TEST_URL']
kw = {}
for k in KWS:
    hit = sorted(f for f, v in atoms.items() if k in v['atoms'])
    kw[k] = hit
open(os.path.join(OUT, 'kw_matrix.txt'), 'w', encoding='utf-8').write(
    '\n'.join('%s (%d): %s' % (k, len(v), ', '.join(v)) for k, v in kw.items()) + '\n')

# ---------- 9) API / endpoint candidates ----------
urls = sorted({a for a in atom_files if re.match(r'^https?://', a)})
falcon = sorted(a for a in atom_files if a.startswith('falcon://'))
falcon_full = sorted(a for a in atom_files if a.startswith('falcon://') and len(a) > len('falcon://'))
paths = sorted(a for a in atom_files if a.startswith('/') and len(a) > 2 and '/' in a[1:] and not a.startswith('//')
               and not a.startswith('/images/') and not a.endswith(('.png', '.jpg', '.gif', '.js')) and re.match(r'^/[A-Za-z0-9_\-./]+$', a))
appids = sorted(a for a in atom_files if re.match(r'^[0-9]{16}$', a))
managers = sorted(a for a in atom_files if re.match(r'^get[A-Z][A-Za-z0-9]*Manager$', a))
manager_files = {k: sorted(atom_files[k]) for k in managers}
# $service_proxy service literals: names seen in atoms immediately after $service_proxy or in settings managers
svc_candidates = ['systemInfo', 'batteryInfo', 'brightness', 'headSetInfo', 'soundPlayer', 'wifi', 'ota', 'bluetooth', 'resource',
                  'volume', 'logmanager', 'settings', 'uploadapplog', 'userCenterCommon', 'global', 'tel', 'gsensor', 'pin', 'parentControl']
svc_present = {s: sorted(atom_files.get(s, [])) for s in svc_candidates}
proxy_ctx = []
for f, v in atoms.items():
    al = v['atoms']
    for i, a in enumerate(al):
        if a in ('$service_proxy', 'getProxy'):
            proxy_ctx.append({'module': f, 'i': i, 'atom': a, 'ctx': al[max(0, i - 6):i + 10]})
test_flags = sorted(a for a in atom_files if ('TEST_URL' in a or '_test_url' in a or a in ('USE_TEST_URL',)) and len(a) < 80)
def token_ctx(tok, limit=6, win=10):
    out = []
    for f, v in atoms.items():
        al = v['atoms']
        for i, a in enumerate(al):
            if a == tok:
                out.append({'module': f, 'i': i, 'ctx': al[max(0, i - win):i + win + 1]})
                if len(out) >= limit: return out
    return out
tokens_ctx = {t: token_ctx(t, limit=4, win=10) for t in
              ['setAdbEnable', 'getAdbEnable', 'setOtgMode', 'tryOpenAdbClicked', 'getBrightness', 'setBrightness',
               'getWifiManager', 'getBluetoothManager', 'getVolumeManager', 'getSettingsManager', 'getUploadLogManager',
               'getLocalDictionarys', 'getOnlineDictList', 'updateDicts', 'startSpeedTest', 'getEnvValue', 'setEnvValue']}
json.dump({'urls': urls, 'falcon_prefix': 'falcon://' in atom_files, 'falcon_routes': falcon_full, 'domains': [],
           'paths': paths, 'appid_literals_count': len(appids), 'appids': appids, 'manager_getters': manager_files,
           'service_literals_present': svc_present, 'proxy_context': proxy_ctx[:80], 'test_url_env_flags': test_flags,
           'token_contexts': tokens_ctx, 'unique_atoms': len(atom_files)},
          open(os.path.join(OUT, 'api_candidates.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 10) stats ----------
stats = {
    'appid': m.get('appid'), 'appName': m.get('appName'), 'version': m.get('version'), 'manifest_sha256': sha256(os.path.join(APPDIR, 'manifest.json')),
    'files_total': len(files), 'bytes_total': sum(os.path.getsize(os.path.join(APPDIR, f)) for f in files),
    'files_js_bin': len(atoms), 'js_bin_bytes': sum(v['size'] for v in atoms.values()),
    'js_bin_nested': sorted(f for f in atoms if '/' in f),
    'atoms_total': sum(v['count'] for v in atoms.values()), 'atoms_unique': len(atom_files),
    'atoms_wide_total': sum(len(v['wide']) for v in atoms.values()), 'atoms_wide_unique': len(uniq),
    'atoms_versions': dict(collections.Counter(v['version'] for v in atoms.values())),
    'dep_nodes': dep['node_count'], 'dep_edges': dep['edge_count'], 'dep_edges_unique': dep['edge_unique'],
    'dep_unresolved': dep['unresolved_count'], 'dep_roots': len(dep['roots_indeg0']), 'require_target_atoms': len(req_atoms),
    'pages_count': len(pages), 'pages_all_modules': len(all_pages_atoms),
    'hooks': {k: len(v) for k, v in hook_counts.items()},
    'scope_ids': len(scope_ids), 'vue_markers': len(vue_files), 'themes': len(themes),
    'cert_entries': len(cert), 'cert_matched': len(cert_keys & files_set) - len(bad), 'cert_mismatch': len(bad),
    'cert_missing_on_disk': len(cert_keys - files_set), 'disk_not_in_cert': len(files_set - cert_keys),
    'disk_images': len(disk_imgs), 'disk_images_bytes': sum(os.path.getsize(os.path.join(APPDIR, f)) for f in disk_imgs),
    'images_referenced_direct': len(ref_keys), 'images_missing_refs': len(missing), 'images_composed_candidates': len(composed),
    'images_unreferenced_after_composed': len(true_unref),
    'so_count': len([f for f in files if f.endswith('.so')]),
    'so': [{'path': f, 'bytes': os.path.getsize(os.path.join(APPDIR, f)), 'sha256': sha256(os.path.join(APPDIR, f)), 'md5': md5(os.path.join(APPDIR, f))}
           for f in files if f.endswith('.so')],
    'urls_count': len(urls), 'falcon_routes': len(falcon_full), 'paths_count': len(paths), 'appid_literals': len(appids),
    'top_files_by_bytes': sorted(((f, os.path.getsize(os.path.join(APPDIR, f))) for f in files), key=lambda kv: -kv[1])[:15],
    'largest_js_bin': sorted(((f, v['size'], v['count']) for f, v in atoms.items()), key=lambda kv: -kv[1])[:15],
}
json.dump(stats, open(os.path.join(OUT, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK files=%d js=%d atoms=%d wide=%d edges=%d roots=%d pages=%d so=%d imgs=%d' % (
    len(files), len(atoms), stats['atoms_total'], stats['atoms_wide_total'], dep['edge_count'], len(dep['roots_indeg0']), len(pages), stats['so_count'], len(disk_imgs)))
