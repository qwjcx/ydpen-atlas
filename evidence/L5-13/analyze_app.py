#!/usr/bin/env python3
"""L5-13 全科知识点 (8001677746544702) 静态解剖：manifest/cert、QuickJS atom、依赖图、页面、UI 串、资源、端点、关键词。
用法: python3 analyze_app.py <解包目录> <输出目录>
"""
import sys, os, re, json, hashlib, collections, glob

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
A('appName=%s version=%s appid=%s icon=%s' % (m['appName'], m['version'], m['appid'], m['icon']))
A('top_keys=%s' % list(m.keys()))
A('quickjs=%s meta=%s' % (m['quickjs'], m.get('meta')))
A('props_keys=%s' % list(props.keys()))
add = props.get('addDesktop', {})
A('addDesktop=%d true=%s false=%s' % (len(add), [k for k, v in add.items() if v is True], [k for k, v in add.items() if v is False]))
A('supportUnInstall=%s supportCleanUp=%s AppTitle=%s' % (props.get('supportUnInstall'), props.get('supportCleanUp'), props.get('AppTitle')))
A('Icons_entries=%d Icons=%s' % (len(props.get('Icons', {})), json.dumps(props.get('Icons', {}), ensure_ascii=False)))
A('cert_entries=%d cert_size_sum=%d fields=%s' % (len(cert), sum(v['size'] for v in cert.values()), sorted({tuple(sorted(v.keys())) for v in cert.values()})))
A('cert_ext=%s' % dict(collections.Counter(os.path.splitext(k)[1] or '(noext)' for k in cert)))
A('cert_js=%d cert_png=%d cert_so=%d' % (sum(1 for k in cert if k.endswith('.js.bin')), sum(1 for k in cert if k.endswith('.png')), sum(1 for k in cert if k.endswith('.so'))))
A('files_on_disk=%d' % len(files))
A('in_cert_not_on_disk=%s' % sorted(cert_keys - files_set))
A('on_disk_not_in_cert=%s' % sorted(files_set - cert_keys))
A('size_md5_mismatch=%d %s' % (len(bad), bad[:10]))
A('cert_so_keys=%s' % sorted(k for k in cert if k.endswith('.so')))
for k in sorted(k for k in cert if k.endswith('.so')):
    A('cert_so %s size=%d md5=%s' % (k, cert[k]['size'], cert[k]['md5']))
groups = {
    'root_js_bin': sorted(glob.glob(os.path.join(APPDIR, '*.js.bin'))),
    'nested_js_bin': sorted(glob.glob(os.path.join(APPDIR, '*', '**', '*.js.bin'), recursive=True)),
    'images_png': sorted(glob.glob(os.path.join(APPDIR, 'images', '**', '*.png'), recursive=True)),
    'assets_png': sorted(glob.glob(os.path.join(APPDIR, 'assets', '**', '*.png'), recursive=True)),
    'libs_so': sorted(glob.glob(os.path.join(APPDIR, 'libs', '**', '*.so'), recursive=True)),
}
for g, lst in groups.items():
    A('%s=%d bytes=%d' % (g, len(lst), sum(os.path.getsize(p) for p in lst)))
for p in groups['libs_so']:
    A('SO %s size=%d sha256=%s md5=%s' % (os.path.relpath(p, APPDIR), os.path.getsize(p), sha256(p), md5(p)))
    d = md5(p); sz = os.path.getsize(p)
    hit = [k for k, v in cert.items() if v['md5'] == d and v['size'] == sz]
    A('disk_so_cert_md5_match %s -> %s' % (os.path.relpath(p, APPDIR), hit))
A('app_icon_bytes=%s' % os.path.getsize(os.path.join(APPDIR, m['icon'])))
A('manifest_bytes=%s sha256=%s md5=%s' % (os.path.getsize(os.path.join(APPDIR, 'manifest.json')), sha256(os.path.join(APPDIR, 'manifest.json')), md5(os.path.join(APPDIR, 'manifest.json'))))
A('all_files:')
for rel in sorted(files):
    A('  %s %d' % (rel, os.path.getsize(os.path.join(APPDIR, rel))))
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
BUILD_SRC = re.compile(r'(\.\./)+|yd-dictpen|/data1/')
masked = {'secret': 0, 'build_src': 0}
def scrub(a):
    if BUILD_SRC.search(a):
        masked['build_src'] += 1
        return '<build-src>/' + a.rsplit('/', 1)[-1]
    if SECRET_HEX.match(a) or SECRET_MIX.match(a):
        masked['secret'] += 1
        return a[:2] + '****'
    return a

atoms = {}
for p in groups['root_js_bin'] + groups['nested_js_bin']:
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
        name = nxt if (nxt and not nxt.startswith('pages/') and not nxt.startswith('./')) else None
        page_paths.append({'path': a, 'name_atom': name})
pages = []
for pp in page_paths:
    cand = (pp['name_atom'] or os.path.splitext(os.path.basename(pp['path']))[0]) + '.js.bin'
    v = atoms.get(cand)
    pages.append({'path': pp['path'], 'name_atom': pp['name_atom'], 'entry': cand if v else None,
                  'exists': bool(v), 'atom_count': v['atom_count'] if v else None,
                  'wide_count': len(v['wide']) if v else None, 'file_size': v['file_size'] if v else None,
                  'out_edges': outdeg.get(cand) if v else None})
json.dump({'page_count': len(pages), 'pages': pages}, open(os.path.join(OUT, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 5) UI strings ----------
ui = {f: v['wide'] for f, v in atoms.items() if v['wide']}
uniq = []
seen = set()
for lst in ui.values():
    for s in lst:
        if s not in seen: seen.add(s); uniq.append(s)
json.dump({'wide_total': sum(len(v) for v in ui.values()), 'wide_unique': len(uniq), 'by_module': ui, 'unique': uniq},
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
KWS = ['$falcon', 'jsapi', '$service_proxy', 'navTo', 'storage', 'soundPlayer', 'multidisciplinaryStudy', 'multidisciplinary-study',
       'MultidisciplinaryStudy', 'getTextbookManager', 'getGlobalManager', 'getLogManager', 'getWifiManager', 'getUserCenterManager',
       'userCenterManager', 'getButtonEventManager', 'mediaPlayerService', 'parentcontrol-service', 'httpbridge', 'requestData',
       'setTimeout', 'setStorage', 'getStorage', 'pageShowing', 'pageHidden', 'onLoad', 'onUnload', 'onNewOptions', 'created',
       'mounted', 'beforeDestroy', 'watch', 'computed', 'mixins', 'render', 'staticRenderFns', '_scopeId', '__file', 'themes',
       'launchMode', '$emit', '$set', 'theme-y03', 'theme-coco', 'theme-almond', 'theme-x3s', 'theme-popcorn', 'theme-y07', 'theme-y02-1',
       'coco_platform', 'almond_platform', 'x3s_platform', 'apollo_platform', 'wifi', 'download', 'unzip', 'sqlite', 'video', 'pdf']
kw_lines = []
for k in KWS:
    hit = [f for f, v in atoms.items() if k in v['atoms']]
    kw_lines.append('%s (%d): %s' % (k, len(hit), ', '.join(sorted(hit))))
open(os.path.join(OUT, 'kw_matrix.txt'), 'w', encoding='utf-8').write('\n'.join(kw_lines) + '\n')

# ---------- 8) endpoints / urls from JS atoms ----------
URLRE = re.compile(r'^https?://[^\s]+$')
urls = collections.defaultdict(list)
for f, v in atoms.items():
    for a in v['atoms']:
        if URLRE.match(a):
            urls[a].append(f)
ep = {'url_count': len(urls), 'urls': {u: sorted(set(fs)) for u, fs in sorted(urls.items())}}
json.dump(ep, open(os.path.join(OUT, 'endpoints_js.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 9) hooks / styling summary ----------
HOOKS = ['beforeVueInstantiate', 'onNewOptions', 'onShow', 'onHide', 'onLoad', 'onUnload', 'onLaunch', 'onDestroy',
         'created', 'mounted', 'beforeDestroy', 'pageShowing', 'pageHidden', 'render', 'staticRenderFns', 'watch',
         'computed', 'methods', 'mixins', '_scopeId', '__file', 'themes', 'launchMode']
hook_counts = {h: sum(1 for f, v in atoms.items() if h in v['atoms']) for h in HOOKS}
hook_mods = {h: sorted(f for f, v in atoms.items() if h in v['atoms']) for h in HOOKS}
scope_ids = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('data-v-')})
vue_files = sorted({a for v in atoms.values() for a in v['atoms'] if a.endswith('.vue')})
mods = {}
for f, v in atoms.items():
    mods[f] = {'atoms': v['atom_count'], 'wide': len(v['wide']), 'bytes': v['file_size'], 'out': outdeg[f], 'in': indeg[f]}
stats = {
    'appid': m['appid'], 'appName': m['appName'], 'version': m['version'],
    'manifest_sha256': sha256(os.path.join(APPDIR, 'manifest.json')),
    'files_total': len(files), 'js_bin_total': len(atoms),
    'js_bin_root': len(groups['root_js_bin']), 'js_bin_nested': len(groups['nested_js_bin']),
    'js_bin_bytes': sum(v['file_size'] for v in atoms.values()),
    'atoms_total': sum(v['atom_count'] for v in atoms.values()),
    'atoms_wide_total': sum(len(v['wide']) for v in atoms.values()),
    'atoms_wide_unique': len(uniq), 'atoms_versions': dict(collections.Counter(v['version'] for v in atoms.values())),
    'masked': masked,
    'edges': len(edges), 'edge_unique': len({tuple(e) for e in edges}), 'unresolved': len(unresolved),
    'pages': len(pages), 'images_disk': len(disk_imgs), 'assets_disk': len(disk_assets),
    'images_referenced': len(ref_imgs), 'assets_referenced_static': len(ref_assets),
    'cert_entries': len(cert), 'cert_matched': len(cert_keys & files_set) - len(bad), 'cert_mismatch': len(bad),
    'hook_counts': hook_counts, 'hook_mods': hook_mods, 'scope_id_count': len(scope_ids), 'vue_file_count': len(vue_files),
    'modules': mods, 'vue_files': vue_files, 'scope_ids': scope_ids,
    'libs': [{'rel': os.path.relpath(p, APPDIR), 'size': os.path.getsize(p), 'sha256': sha256(p)} for p in groups['libs_so']],
}
json.dump(stats, open(os.path.join(OUT, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK', stats['files_total'], stats['atoms_total'], stats['edges'], stats['pages'], masked)
