#!/usr/bin/env python3
"""L5-30 跟读 (8080212693101341) static anatomy from preset .amr unpack dir.
Usage: python3 analyze_app.py <unpacked_dir> <out_dir>
Emits manifest/cert audit, QuickJS atom tables, dep graph, pages, UI strings,
resource audit, keyword matrix, hooks and endpoint/API candidates.
All outputs are relative-path only; no absolute build paths are written.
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

# 1) manifest / cert / file audit
m = json.load(open(os.path.join(APPDIR, 'manifest.json'), encoding='utf-8'))
props = m.get('props', {})
cert = m['cert']
files = []
for root, ds, fs in os.walk(APPDIR):
    for f in fs:
        files.append(os.path.relpath(os.path.join(root, f), APPDIR).replace(os.sep, '/'))
files_set = set(files); cert_keys = set(cert)
bad = []
for rel in sorted(cert_keys & files_set):
    if os.path.getsize(os.path.join(APPDIR, rel)) != cert[rel]['size'] or md5(os.path.join(APPDIR, rel)) != cert[rel]['md5']:
        bad.append(rel)
lines = []; A = lines.append
A('appName=%s version=%s appid=%s icon=%s' % (m.get('appName'), m.get('version'), m.get('appid'), m.get('icon')))
A('top_keys=%s' % list(m.keys()))
A('quickjs=%s meta=%s' % (json.dumps(m.get('quickjs'), ensure_ascii=False), json.dumps(m.get('meta'), ensure_ascii=False)))
A('props_keys=%s' % list(props.keys()))
A('props=%s' % json.dumps(props, ensure_ascii=False, sort_keys=True))
A('cert_entries=%d cert_size_sum=%d fields=%s' % (len(cert), sum(v['size'] for v in cert.values()), sorted({tuple(sorted(v.keys())) for v in cert.values()})))
def ext_of(k):
    base = k.rsplit('/', 1)[-1]
    return base.rsplit('.', 1)[-1] if '.' in base else '(noext)'
A('cert_ext=%s' % json.dumps(dict(collections.Counter(ext_of(k) for k in cert)), sort_keys=True))
A('files_on_disk=%d' % len(files))
A('in_cert_not_on_disk=%s' % sorted(cert_keys - files_set))
A('on_disk_not_in_cert=%s' % sorted(files_set - cert_keys))
A('size_md5_mismatch=%d %s' % (len(bad), bad[:10]))
A('so_in_cert=%s' % sorted(k for k in cert if k.endswith('.so')))
A('so_on_disk=%s' % sorted(f for f in files if f.endswith('.so')))
for rel in sorted(files):
    if not rel.startswith('images/'):
        A('FILE %s size=%d sha256=%s md5=%s' % (rel, os.path.getsize(os.path.join(APPDIR, rel)), sha256(os.path.join(APPDIR, rel)), md5(os.path.join(APPDIR, rel))))
imgs = [f for f in files if f.startswith('images/')]
A('images_count=%d images_bytes=%d' % (len(imgs), sum(os.path.getsize(os.path.join(APPDIR, f)) for f in imgs)))
A('images_ext=%s' % json.dumps(dict(collections.Counter(ext_of(f) for f in imgs)), sort_keys=True))
A('extra_files_not_in_cert=%s' % sorted(files_set - cert_keys))
A('manifest_sha256=%s manifest_md5=%s manifest_bytes=%d' % (sha256(os.path.join(APPDIR, 'manifest.json')), md5(os.path.join(APPDIR, 'manifest.json')), os.path.getsize(os.path.join(APPDIR, 'manifest.json'))))
open(os.path.join(OUT, 'app_audit.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

# 2) QuickJS atom tables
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

# replace any local absolute path shapes in strings just in case
def clean(a):
    a = scrub(a)
    a = re.sub(r'[A-Za-z]:[\\/][^\s"\']+', '<abs-path>', a)
    a = re.sub(r'/(?:home|root|Users)/[^\s"\']+', '<abs-path>', a)
    return a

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

# 3) dependency graph: atoms './xxx.js' matching a same-dir module
names = set(atoms.keys())
edges = []; unresolved = []
for f, v in atoms.items():
    for a in v['atoms']:
        if a.startswith('./') and (a.endswith('.js') or a.endswith('.vue')):
            t = a[2:] + '.bin'
            if t in names: edges.append([f, t])
            else: unresolved.append([f, a])
uedges = sorted({tuple(e) for e in edges})
indeg = {f: 0 for f in names}; outdeg = {f: 0 for f in names}
for s, t in uedges:
    outdeg[s] += 1; indeg[t] += 1
dep = {'nodes': sorted(names), 'node_count': len(names), 'edge_count': len(edges), 'edge_unique': len(uedges),
       'unresolved': unresolved, 'edges': [list(e) for e in uedges],
       'indegree': dict(sorted(indeg.items(), key=lambda kv: (-kv[1], kv[0]))),
       'outdegree': dict(sorted(outdeg.items(), key=lambda kv: (-kv[1], kv[0]))),
       'roots_indeg0': sorted(f for f in names if indeg[f] == 0)}
json.dump(dep, open(os.path.join(OUT, 'depgraph.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 4) pages (app.js.bin atoms containing pages/ routing strings) + region dump
app_atoms = atoms['app.js.bin']['atoms']
page_paths = []
for idx, a in enumerate(app_atoms):
    if a.startswith('pages/') and (a.endswith('.js') or a.endswith('.vue')):
        nxt = app_atoms[idx + 1] if idx + 1 < len(app_atoms) else ''
        page_paths.append({'path': a, 'name_atom': nxt if (nxt and len(nxt) < 40 and not nxt.startswith('pages/')) else None, 'atom_index': idx})
# dump app.js.bin atoms around pages region (for route understanding)
region = []
for i, a in enumerate(app_atoms):
    if a == 'pages' or a.startswith('pages/'):
        start = max(0, i - 3); end = min(len(app_atoms), i + 30)
        region = [{'i': j, 'atom': app_atoms[j]} for j in range(start, end)]
        break
pages = []
for pp in page_paths:
    base = os.path.splitext(os.path.basename(pp['path']))[0]
    cand = (pp['name_atom'] or base) + '.js.bin'
    v = atoms.get(cand)
    pages.append({'path': pp['path'], 'name_atom': pp['name_atom'], 'atom_index': pp['atom_index'], 'entry': cand if v else None,
                  'exists': bool(v), 'atom_count': v['atom_count'] if v else None,
                  'wide_count': len(v['wide']) if v else None, 'file_size': v['file_size'] if v else None})
json.dump({'page_count': len(pages), 'pages': pages, 'app_js_pages_region': region},
          open(os.path.join(OUT, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 5) UI strings
ui = {f: v['wide'] for f, v in atoms.items() if v['wide']}
uniq = []; seen = set()
for lst in ui.values():
    for s in lst:
        if s not in seen: seen.add(s); uniq.append(s)
json.dump({'wide_total': sum(len(v) for v in ui.values()), 'wide_unique': len(uniq), 'by_module': ui, 'unique': uniq},
          open(os.path.join(OUT, 'ui_strings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 6) images / resources audit
disk_imgs = {'images/' + os.path.relpath(p, os.path.join(APPDIR, 'images')).replace(os.sep, '/') for p in glob.glob(os.path.join(APPDIR, 'images', '**', '*'), recursive=True) if os.path.isfile(p)}
ref_imgs = set(); ref_by = collections.defaultdict(list)
for f, v in atoms.items():
    for a in v['atoms']:
        if (a.startswith('images/') or a.startswith('/images/')) and a.endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
            k = a.lstrip('/')
            ref_imgs.add(k); ref_by[k].append(f)
img_audit = {'disk_images': len(disk_imgs), 'referenced_images': len(ref_imgs),
             'missing_refs': sorted(ref_imgs - disk_imgs), 'unreferenced_images': len(disk_imgs - ref_imgs),
             'unreferenced_images_sample': sorted(disk_imgs - ref_imgs)[:20],
             'top_referenced': sorted(((len(v), k) for k, v in ref_by.items()), reverse=True)[:15],
             'refs_by_module': {f: sorted({a for a in v['atoms'] if (a.startswith('images/') or a.startswith('/images/')) and a.endswith(('.png','.jpg','.jpeg','.gif','.webp'))}) for f, v in atoms.items() if any(a.startswith('images/') or a.startswith('/images/') for a in v['atoms'])}}
json.dump(img_audit, open(os.path.join(OUT, 'img_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 7) keyword matrix (JSAPI / lifecycle / rendering / storage / network)
KWS = ['$falcon', 'jsapi', '$service_proxy', 'require', 'module.exports', 'exports', 'globalManager', 'soundPlayer',
       'soundPlayerManager', 'systemInfoManager', 'navTo', 'navigateTo', 'redirectTo', 'switchTab', 'reLaunch', 'navigateBack',
       'getStorage', 'setStorage', 'localStorage', 'storage', 'EventBus', 'eventBus', '$emit', '$on',
       'http', 'https', 'request', 'fetch', 'XMLHttpRequest', 'WebSocket', 'EventSource',
       'record', 'startRecord', 'stopRecord', 'soundRecord', 'audio', 'Audio', 'play', 'pause', 'stop',
       'streamTTS', 'zhiyunTTS', 'tts', 'TTS', 'asr', 'ASR', 'recognize', 'evaluate', 'score', 'pronounce',
       'camera', 'takePic', 'ocr', 'translate', 'dictionary', 'lookup', 'word', 'sentence',
       'onLoad', 'onShow', 'onHide', 'onUnload', 'onLaunch', 'onDestroy', 'onReady', 'created', 'mounted', 'beforeDestroy',
       'beforeVueInstantiate', 'onNewOptions', 'pageShowing', 'pageHidden',
       'render', 'staticRenderFns', '_scopeId', '__file', 'data-v-', 'Vue', 'vue', 'Component', 'mixins', 'methods', 'computed', 'watch',
       'success', 'fail', 'complete', 'callback', 'getSystemInfo', 'getDeviceInfo', 'getNetworkType', 'exitApp', 'quit',
       'pages/index/index', 'pages/index/hIndex', 'pages/index/simulator', 'QuitConfirmDialog', 'SentenceFinishedDialog', 'FollowFinishedDialog']
kw = {}
for k in KWS:
    hit = sorted(f for f, v in atoms.items() if k in v['atoms'])
    kw[k] = hit
open(os.path.join(OUT, 'kw_matrix.txt'), 'w', encoding='utf-8').write('\n'.join('%s (%d): %s' % (k, len(v), ', '.join(v)) for k, v in kw.items()) + '\n')

# 8) hooks / rendering
HOOKS = ['beforeVueInstantiate', 'onNewOptions', 'onShow', 'onHide', 'onLoad', 'onUnload', 'onLaunch', 'onDestroy', 'onReady',
         'created', 'mounted', 'beforeDestroy', 'beforeCreate', 'beforeMount', 'updated', 'destroyed',
         'pageShowing', 'pageHidden', 'render', 'staticRenderFns', 'watch', 'computed', 'methods', 'mixins', '_scopeId', '__file', 'data-v-', 'themes', 'themeName']
hook_counts = {h: sorted(f for f, v in atoms.items() if h in v['atoms']) for h in HOOKS}
scope_ids = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('data-v-')})
vue_files = sorted({a for v in atoms.values() for a in v['atoms'] if a.endswith('.vue')})
json.dump({'hook_modules': hook_counts, 'scope_ids': scope_ids, 'vue_files': vue_files},
          open(os.path.join(OUT, 'hooks.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 9) endpoint / service / API candidate atoms
urls = sorted({a for v in atoms.values() for a in v['atoms'] if re.match(r'^https?://', a)})
paths = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('/') and len(a) > 2 and '/' in a[1:] and not a.startswith('//') and not a.startswith('/images/') and not a.endswith(('.png','.jpg','.gif','.js')) and re.match(r'^/[A-Za-z0-9_\-./]+$', a)})
domains = sorted({a for v in atoms.values() for a in v['atoms'] if re.match(r'^[a-z0-9.\-]+\.(com|cn|net|org)(:[0-9]+)?$', a)})
proxy_like = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('$') or re.match(r'^[a-z][A-Za-z0-9]*Proxy$', a) or a.endswith('Manager')})
# $falcon require-style atoms: names near '$falcon'
falcon_ctx = []
for f, v in atoms.items():
    al = v['atoms']
    for i, a in enumerate(al):
        if a in ('$falcon', 'jsapi', '$service_proxy') or a.startswith('jsapi'):
            falcon_ctx.append({'module': f, 'i': i, 'ctx': al[max(0,i-3):i+6]})
json.dump({'urls': urls, 'paths': paths, 'domains': domains, 'proxy_like': proxy_like,
           'falcon_ctx': falcon_ctx[:120]},
          open(os.path.join(OUT, 'api_candidates.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 10) stats
stats = {
    'appid': m.get('appid'), 'appName': m.get('appName'), 'version': m.get('version'),
    'manifest_sha256': sha256(os.path.join(APPDIR, 'manifest.json')),
    'files_total': len(files), 'js_bin_total': len(atoms),
    'js_bin_bytes': sum(v['file_size'] for v in atoms.values()),
    'atoms_total': sum(v['atom_count'] for v in atoms.values()),
    'atoms_wide_total': sum(len(v['wide']) for v in atoms.values()),
    'atoms_wide_unique': len(uniq),
    'atoms_versions': dict(collections.Counter(v['version'] for v in atoms.values())),
    'dep_nodes': dep['node_count'], 'dep_edges': dep['edge_unique'], 'dep_unresolved': len(unresolved),
    'dep_roots_indeg0': len(dep['roots_indeg0']),
    'pages_count': len(pages), 'pages_exists': sum(1 for p in pages if p['exists']),
    'hook_counts': {k: len(v) for k, v in hook_counts.items()},
    'scope_ids': len(scope_ids), 'vue_files_unique': len(vue_files),
    'cert_entries': len(cert), 'cert_matched': len(cert_keys & files_set) - len(bad),
    'cert_mismatch': len(bad), 'cert_missing_on_disk': len(cert_keys - files_set),
    'disk_not_in_cert': len(files_set - cert_keys),
    'images_disk': len(disk_imgs), 'images_referenced': len(ref_imgs),
    'so_count': len([f for f in files if f.endswith('.so')]),
    'urls_count': len(urls), 'paths_count': len(paths),
}
json.dump(stats, open(os.path.join(OUT, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK files=%d js=%d atoms=%d wide=%d edges=%d nodes=%d pages=%d so=%d' % (
    len(files), len(atoms), stats['atoms_total'], stats['atoms_wide_total'], dep['edge_unique'], dep['node_count'], len(pages), stats['so_count']))
