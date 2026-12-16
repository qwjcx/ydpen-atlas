#!/usr/bin/env python3
# L5-20 HiEcho (8001712908385557) static anatomy: manifest/cert, QuickJS atom tables, dep graph, pages, UI strings, assets, keywords.
# usage: python3 analyze_app.py <unpacked_dir> <out_dir>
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
A('appName=%s version=%s appid=%s icon=%s' % (m['appName'], m['version'], m['appid'], m['icon']))
A('top_keys=%s' % list(m.keys()))
A('quickjs=%s meta=%s' % (m['quickjs'], m.get('meta')))
A('props_keys=%s' % list(props.keys()))
add = props.get('addDesktop', {})
A('addDesktop=%d true=%s false=%s' % (len(add), [k for k, v in add.items() if v is True], [k for k, v in add.items() if v is False]))
A('supportUnInstall=%s Icons=%s' % (props.get('supportUnInstall'), json.dumps(props.get('Icons'), ensure_ascii=False)))
A('cert_entries=%d cert_size_sum=%d fields=%s' % (len(cert), sum(v['size'] for v in cert.values()), sorted({tuple(sorted(v.keys())) for v in cert.values()})))
def ext_of(k):
    base = k.rsplit('/', 1)[-1]
    return base.rsplit('.', 1)[-1] if '.' in base else '(noext)'
A('cert_ext=%s' % dict(collections.Counter(ext_of(k) for k in cert)))
A('files_on_disk=%d' % len(files))
A('in_cert_not_on_disk=%s' % sorted(cert_keys - files_set))
A('on_disk_not_in_cert=%s' % sorted(files_set - cert_keys))
A('size_md5_mismatch=%d %s' % (len(bad), bad[:5]))
for k in sorted(k for k in cert if k.endswith('.so')):
    A('cert_so %s size=%d md5=%s' % (k, cert[k]['size'], cert[k]['md5']))
groups = {
    'root_js_bin': sorted(glob.glob(os.path.join(APPDIR, '*.js.bin'))),
    'images': sorted(p for p in glob.glob(os.path.join(APPDIR, 'images', '**', '*'), recursive=True) if os.path.isfile(p)),
    'assets': sorted(p for p in glob.glob(os.path.join(APPDIR, 'assets', '**', '*'), recursive=True) if os.path.isfile(p)),
    'libs_so': sorted(glob.glob(os.path.join(APPDIR, 'libs', '**', '*.so'), recursive=True)),
}
for g, lst in groups.items():
    A('%s=%d bytes=%d' % (g, len(lst), sum(os.path.getsize(p) for p in lst)))
for p in groups['libs_so']:
    A('SO %s size=%d sha256=%s md5=%s' % (os.path.relpath(p, APPDIR).replace(os.sep, '/'), os.path.getsize(p), sha256(p), md5(p)))
A('app_icon_bytes=%s' % os.path.getsize(os.path.join(APPDIR, m['icon'])))
A('manifest_bytes=%s sha256=%s md5=%s' % (os.path.getsize(os.path.join(APPDIR, 'manifest.json')), sha256(os.path.join(APPDIR, 'manifest.json')), md5(os.path.join(APPDIR, 'manifest.json'))))
open(os.path.join(OUT, 'app_audit.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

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
for p in groups['root_js_bin']:
    rel = os.path.relpath(p, APPDIR).replace(os.sep, '/')
    b = open(p, 'rb').read(); i = 0
    ver, i = leb(b, i); cnt, i = leb(b, i)
    A_all = []; A_wide = []
    for _ in range(cnt):
        h, i = leb(b, i); ln = h >> 1; w = h & 1
        if w:
            s = b[i:i + 2 * ln].decode('utf-16le', 'replace'); i += 2 * ln; A_wide.append(scrub(s))
        else:
            s = b[i:i + ln].decode('utf-8', 'replace'); i += ln
        A_all.append(scrub(s))
    atoms[rel] = {'version': ver, 'atom_count': cnt, 'table_end': i, 'file_size': len(b), 'atoms': A_all, 'wide': A_wide}
json.dump(atoms, open(os.path.join(OUT, 'atom_tables.json'), 'w', encoding='utf-8'), ensure_ascii=False)

names = set(atoms.keys())
edges = []; unresolved = []
for f, v in atoms.items():
    for a in v['atoms']:
        if a.startswith('./') and a.endswith('.js'):
            t = a[2:] + '.bin'
            if t in names: edges.append([f, t])
            else: unresolved.append([f, a])
indeg = {f: 0 for f in names}; outdeg = {f: 0 for f in names}
uedges = sorted({tuple(e) for e in edges})
for s, t in uedges:
    outdeg[s] += 1; indeg[t] += 1
dep = {
    'nodes': sorted(names), 'node_count': len(names), 'edge_count': len(edges), 'edge_unique': len(uedges),
    'unresolved': unresolved,
    'edges': [list(e) for e in uedges],
    'indegree': dict(sorted(indeg.items(), key=lambda kv: (-kv[1], kv[0]))),
    'outdegree': dict(sorted(outdeg.items(), key=lambda kv: (-kv[1], kv[0]))),
    'roots_indeg0': sorted(f for f in names if indeg[f] == 0),
}
json.dump(dep, open(os.path.join(OUT, 'depgraph.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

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

ui = {f: v['wide'] for f, v in atoms.items() if v['wide']}
uniq = []
seen = set()
for lst in ui.values():
    for s in lst:
        if s not in seen: seen.add(s); uniq.append(s)
json.dump({'wide_total': sum(len(v) for v in ui.values()), 'wide_unique': len(uniq), 'by_module': ui, 'unique': uniq},
          open(os.path.join(OUT, 'ui_strings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

disk_imgs = {'images/' + os.path.relpath(p, os.path.join(APPDIR, 'images')).replace(os.sep, '/') for p in groups['images']}
disk_assets = {'assets/' + os.path.relpath(p, os.path.join(APPDIR, 'assets')).replace(os.sep, '/') for p in groups['assets']}
ref_imgs = set(); ref_assets = set(); ref_by = collections.defaultdict(list); asset_refs_all = collections.Counter()
for f, v in atoms.items():
    for a in v['atoms']:
        if a.startswith('images/') and (a.endswith('.png') or a.endswith('.gif')):
            ref_imgs.add(a); ref_by[a].append(f)
        elif a.startswith('assets/'):
            asset_refs_all[a] += 1
            if a.endswith(('.png', '.gif', '.mp3', '.wav')):
                ref_assets.add(a)
disk_all_assets = disk_assets | {k for k in cert if k.startswith('assets/')}
imgmods = [f for f, v in atoms.items() if any(a.startswith('images/') for a in v['atoms']) and v['atom_count'] < 14]
img_audit = {
    'disk_images': len(disk_imgs), 'disk_assets': len(disk_assets),
    'referenced_images': len(ref_imgs), 'referenced_assets_static': len(ref_assets),
    'missing_refs': sorted(ref_imgs - disk_imgs), 'unreferenced_images': len(disk_imgs - ref_imgs),
    'unreferenced_images_sample': sorted(disk_imgs - ref_imgs)[:40],
    'assets_static_refs': sorted(ref_assets), 'assets_refs_missing_on_disk': sorted(ref_assets - disk_all_assets),
    'assets_unreferenced_static_count': len(disk_assets - ref_assets),
    'image_stub_modules': sorted(imgmods),
    'top_referenced': sorted(((len(v), k) for k, v in ref_by.items()), reverse=True)[:10],
    'disk_assets_list': sorted(disk_assets),
    'refs_by_module': {f: sorted({a for a in v['atoms'] if a.startswith('images/') and a.endswith(('.png', '.gif'))}) for f, v in atoms.items() if any(a.startswith('images/') for a in v['atoms'])},
}
json.dump(img_audit, open(os.path.join(OUT, 'img_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

KWS = ['$falcon', 'jsapi', '$service_proxy', 'navTo', 'storage', 'soundPlayer', 'logManager', 'globalManager',
       'soundPlayerManager', 'userCenterManager', 'lookupServiceManager', 'Record', 'request', 'http', 'https', 'sse',
       'stream', 'fetch', 'EventSource', 'WebSocket', 'upload', 'record', 'startRecord', 'stopRecord', 'asr', 'tts', 'TTS',
       'onLoad', 'onUnload', 'onShow', 'onHide', 'onDestroy', 'onLaunch', 'created', 'mounted', 'beforeDestroy',
       'beforeVueInstantiate', 'pageShowing', 'pageHidden', 'render', 'staticRenderFns', '_scopeId', '__file', 'themes',
       'launchMode', 'multi-instance', '$emit', '$set', 'mixins', 'computed', 'watch', 'data-v-', 'components',
       'provide', 'inject', 'vuex', 'store', 'getStorage', 'setStorage', 'getSystemInfoManager', 'getUserCenterManager',
       'getSNInfo', 'getHttpBridgeManager', 'HttpBridge', 'baseUrl', 'secretKey', 'keyId', 'appId', 'camera', '$setupCamera',
       'ocr', 'translate', 'IELTS', 'ielts', 'Teach', 'teach', 'Role', 'role', 'Apollo', 'apollo', 'Scene', 'scene',
       'TalkView', 'FreeTalk', 'Report', 'report', 'simulator', 'Subtitle', 'subtitle', 'echo', 'Echo', 'HiEcho', 'hiecho']
kw_lines = []
for k in KWS:
    hit = [f for f, v in atoms.items() if k in v['atoms']]
    kw_lines.append('%s (%d): %s' % (k, len(hit), ', '.join(sorted(hit))))
open(os.path.join(OUT, 'kw_matrix.txt'), 'w', encoding='utf-8').write('\n'.join(kw_lines) + '\n')

HOOKS = ['beforeVueInstantiate', 'onNewOptions', 'onShow', 'onHide', 'onLoad', 'onUnload', 'onLaunch', 'onDestroy',
         'created', 'mounted', 'beforeDestroy', 'pageShowing', 'pageHidden', 'render', 'staticRenderFns', 'watch',
         'computed', 'methods', 'mixins', '_scopeId', '__file', 'themes', 'launchMode', 'activated', 'deactivated',
         'beforeCreate', 'beforeMount', 'updated', 'beforeUpdate', 'destroyed', 'errorCaptured', 'backpressed']
hook_counts = {h: sum(1 for f, v in atoms.items() if h in v['atoms']) for h in HOOKS}
scope_ids = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('data-v-')})
vue_files = sorted({a for v in atoms.values() for a in v['atoms'] if a.endswith('.vue')})
themes = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('theme-')})
fx = itertools = None
f_falcon = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('falcon://')})
falcon_targets = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('falcon://') or a.startswith('/') and len(a) < 80})
svc = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('falcon://') and '/mediaPlayerService' in a or 'Service' in a})
stats = {
    'appid': m['appid'], 'appName': m['appName'], 'version': m['version'],
    'manifest_sha256': sha256(os.path.join(APPDIR, 'manifest.json')),
    'files_total': len(files), 'js_bin_total': len(atoms),
    'js_bin_root': len(groups['root_js_bin']),
    'js_bin_bytes': sum(v['file_size'] for v in atoms.values()),
    'atoms_total': sum(v['atom_count'] for v in atoms.values()),
    'atoms_wide_total': sum(len(v['wide']) for v in atoms.values()),
    'atoms_wide_unique': len(uniq), 'atoms_versions': dict(collections.Counter(v['version'] for v in atoms.values())),
    'dep_nodes': dep['node_count'], 'dep_edges': dep['edge_unique'], 'dep_unresolved': len(unresolved),
    'dep_roots_indeg0': len(dep['roots_indeg0']), 'dep_zero_out': sum(1 for f in names if outdeg[f] == 0),
    'pages_count': len(pages), 'pages_exists': sum(1 for p in pages if p['exists']),
    'hook_counts': hook_counts, 'scope_ids': len(scope_ids), 'vue_files_unique': len(vue_files),
    'themes': themes, 'falcon_urls': f_falcon,
    'indegree_top': list(dep['indegree'].items())[:12],
    'outdegree_top': list(dep['outdegree'].items())[:12],
    'module_summary': {f: {'atoms': v['atom_count'], 'wide': len(v['wide']), 'size': v['file_size'], 'indeg': indeg[f], 'outdeg': outdeg[f]} for f, v in atoms.items()},
    'apps_assets': sorted(os.path.relpath(p, APPDIR).replace(os.sep, '/') for p in groups['assets']),
    'icons_prop': props.get('Icons'),
}
json.dump(stats, open(os.path.join(OUT, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK files=%d js=%d atoms=%d wide=%d wide_unique=%d edges=%d nodes=%d roots=%d pages=%d' % (len(files), len(atoms), stats['atoms_total'], stats['atoms_wide_total'], len(uniq), dep['edge_unique'], dep['node_count'], len(dep['roots_indeg0']), len(pages)))
