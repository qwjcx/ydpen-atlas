#!/usr/bin/env python3
"""L5-23 语文写作 (8001733817189797) 预设 amr 静态解剖：atom 表 / 依赖图 / pages / 钩子 / UI 串 / 资源 / 关键词矩阵。
用法: python3 analyze_app.py <amr路径> <输出目录> [raw_atoms.json]
amr 只在内存中读取（zipfile），不落盘成员；输出均为派生 JSON/TXT。
"""
import sys, os, json, hashlib, collections, re, zipfile

AMR, OUT = sys.argv[1], sys.argv[2]
RAW_ATOMS = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(OUT, exist_ok=True)
z = zipfile.ZipFile(AMR)
infos = [i for i in z.infolist() if not i.filename.endswith('/')]
names_all = [i.filename for i in infos]
m = json.loads(z.read('manifest.json').decode('utf-8'))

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
CRED_LIKE = re.compile(r'^[A-Za-z0-9@#$%^&*!~+_-]{8,32}$')
def scrub(a):
    if SECRET_HEX.match(a) or SECRET_MIX.match(a): return a[:2] + '****'
    if CRED_LIKE.match(a) and '@' in a and not any(c in a for c in './:'): return '[REDACTED-CRED]'
    return a

atoms = {}; raw_atoms = {}
for i in infos:
    rel = i.filename
    if not rel.endswith('.js.bin'): continue
    b = z.read(i); k = 0
    try:
        ver, k = leb(b, k); cnt, k = leb(b, k)
    except Exception as e:
        atoms[rel] = {'version': None, 'atom_count': 0, 'parse_error': str(e), 'file_size': len(b), 'atoms': [], 'wide': []}
        continue
    A_all = []; A_wide = []
    for _ in range(cnt):
        h, k = leb(b, k); ln = h >> 1; w = h & 1
        if w:
            s = b[k:k + 2 * ln].decode('utf-16le', 'replace'); k += 2 * ln; A_wide.append(scrub(s))
        else:
            s = b[k:k + ln].decode('utf-8', 'replace'); k += ln
        A_all.append(scrub(s))
    atoms[rel] = {'version': ver, 'atom_count': cnt, 'table_end': k, 'file_size': len(b),
                  'atoms': A_all, 'wide': A_wide}
    raw_atoms[rel] = {'version': ver, 'atom_count': cnt, 'table_end': k, 'atoms': A_all, 'wide': A_wide}
json.dump(atoms, open(os.path.join(OUT, 'atom_tables.json'), 'w', encoding='utf-8'), ensure_ascii=False)
if RAW_ATOMS:
    os.makedirs(os.path.dirname(os.path.abspath(RAW_ATOMS)), exist_ok=True)
    json.dump(raw_atoms, open(RAW_ATOMS, 'w', encoding='utf-8'), ensure_ascii=False)

# ---- dep graph ----
mods = set(atoms.keys())
edges = []; unresolved = []
for f, v in atoms.items():
    for a in v['atoms']:
        if (a.startswith('./') or a.startswith('../')) and (a.endswith('.js') or a.endswith('.vue')):
            # normalize from root-level module namespace
            parts = [p for p in a.split('/') if p not in ('.', '')]
            while parts and parts[0] == '..': parts.pop(0)
            cand = parts[-1]
            if not cand.endswith('.js'): continue
            t = cand[:-3] + '.js.bin'
            if t in mods: edges.append([f, t])
            else: unresolved.append([f, a])
indeg = {f: 0 for f in mods}; outdeg = {f: 0 for f in mods}
uedges = sorted({tuple(e) for e in edges})
for s, t in uedges:
    outdeg[s] += 1; indeg[t] += 1
dep = {'nodes': sorted(mods), 'node_count': len(mods), 'edge_count': len(edges), 'edge_unique': len(uedges),
       'unresolved_count': len(unresolved), 'unresolved': unresolved[:100],
       'edges': [list(e) for e in uedges],
       'indegree': dict(sorted(indeg.items(), key=lambda kv: (-kv[1], kv[0]))),
       'outdegree': dict(sorted(outdeg.items(), key=lambda kv: (-kv[1], kv[0]))),
       'roots_indeg0': sorted(f for f in mods if indeg[f] == 0)}
json.dump(dep, open(os.path.join(OUT, 'depgraph.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- pages ----
app_atoms = atoms['app.js.bin']['atoms']
page_paths = []
for idx, a in enumerate(app_atoms):
    if a.startswith('pages/') and (a.endswith('.js') or a.endswith('.vue')):
        nxt = app_atoms[idx + 1] if idx + 1 < len(app_atoms) else ''
        name = nxt if (nxt and not nxt.startswith('pages/')) else None
        page_paths.append({'path': a, 'next_atom': nxt[:60] if nxt else None, 'name_atom': name})
pages = []
for pp in page_paths:
    cand = (pp['name_atom'] or os.path.splitext(os.path.basename(pp['path']))[0]) + '.js.bin'
    v = atoms.get(cand)
    pages.append({'path': pp['path'], 'name_atom': pp['name_atom'], 'entry': cand if v else None,
                  'exists': bool(v), 'atom_count': v['atom_count'] if v else None,
                  'wide_count': len(v['wide']) if v else None, 'file_size': v['file_size'] if v else None})
json.dump({'page_count': len(pages), 'pages': pages}, open(os.path.join(OUT, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- all atoms starting pages/ (for detection) ----
all_page_atoms = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('pages/') and (a.endswith('.js') or a.endswith('.vue'))})

# ---- UI wide strings ----
ui = {f: v['wide'] for f, v in atoms.items() if v['wide']}
uniq = []; seen = set()
for lst in ui.values():
    for s in lst:
        if s not in seen: seen.add(s); uniq.append(s)
json.dump({'wide_total': sum(len(v) for v in ui.values()), 'wide_unique': len(uniq), 'by_module': ui, 'unique': uniq},
          open(os.path.join(OUT, 'ui_strings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- resources ----
disk_imgs = {n for n in names_all if n.startswith('images/')}
disk_assets = {n for n in names_all if n.startswith('assets/')}
disk_other = sorted(n for n in names_all if not (n.endswith('.js.bin') or n.startswith('images/') or n.startswith('assets/') or n.startswith('libs/')))
ref_imgs = set(); ref_assets = set(); ref_by = collections.defaultdict(list); asset_refs_all = collections.Counter()
for f, v in atoms.items():
    for a in v['atoms']:
        if a.startswith('images/') and a.endswith(('.png', '.gif', '.jpg')):
            ref_imgs.add(a); ref_by[a].append(f)
        elif a.startswith('assets/'):
            asset_refs_all[a] += 1
            if a.endswith(('.png', '.gif', '.mp3', '.wav')): ref_assets.add(a)
imgmods = [f for f, v in atoms.items() if any(a.startswith('images/') for a in v['atoms']) and v['atom_count'] < 14]
img_audit = {
    'disk_images': len(disk_imgs), 'disk_assets': len(disk_assets), 'disk_images_bytes': sum(i.file_size for i in infos if i.filename.startswith('images/')),
    'disk_assets_bytes': sum(i.file_size for i in infos if i.filename.startswith('assets/')),
    'disk_assets_list': sorted(disk_assets),
    'referenced_images': len(ref_imgs), 'referenced_images_in_disk': len(ref_imgs & disk_imgs),
    'missing_image_refs': sorted(ref_imgs - disk_imgs), 'unreferenced_images': len(disk_imgs - ref_imgs),
    'unreferenced_images_sample': sorted(disk_imgs - ref_imgs)[:30],
    'referenced_assets_static': sorted(ref_assets), 'assets_refs_missing_on_disk': sorted(ref_assets - disk_assets),
    'assets_unreferenced_static_count': len(disk_assets - ref_assets),
    'image_stub_modules': sorted(imgmods),
    'top_referenced_images': sorted(((len(v), k) for k, v in ref_by.items()), reverse=True)[:15],
    'refs_by_module_count': {f: len({a for a in v['atoms'] if a.startswith('images/')}) for f, v in atoms.items() if any(a.startswith('images/') for a in v['atoms'])},
    'disk_other': disk_other,
}
json.dump(img_audit, open(os.path.join(OUT, 'img_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- hooks ----
HOOKS = ['beforeVueInstantiate', 'onNewOptions', 'onShow', 'onHide', 'onLoad', 'onUnload', 'onLaunch', 'onDestroy',
         'onReady', 'onPullDownRefresh', 'onReachBottom', 'onShareAppMessage', 'onPageScroll', 'onResize',
         'created', 'mounted', 'beforeDestroy', 'destroyed', 'beforeCreate', 'beforeMount', 'updated', 'beforeUpdate',
         'activated', 'deactivated', 'errorCaptured', 'pageShowing', 'pageHidden', 'render', 'staticRenderFns',
         'watch', 'computed', 'methods', 'mixins', '_scopeId', '_compiled', '_withStripped', '__file', 'themes',
         'launchMode', 'loadOptions', 'Page', 'App', '__AppClazz', '__loadModuleDefault', '__pages',
         '$falcon', 'components', 'props', 'data']
hook_matrix = {}
for h in HOOKS:
    hit = [f for f, v in atoms.items() if h in v['atoms']]
    hook_matrix[h] = {'count': len(hit), 'modules': hit}
json.dump(hook_matrix, open(os.path.join(OUT, 'hook_matrix.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- keyword matrix ----
KWS = ['$falcon', 'jsapi', '$service_proxy', 'navTo', '$jump', 'storage', 'getStorage', 'setStorage', 'removeStorage',
       'http', 'request', 'fetch', 'EventSource', 'WebSocket', 'XMLHttpRequest', 'axios', 'stream', 'sse',
       'created', 'mounted', 'beforeDestroy', 'onLoad', 'onShow', 'onHide', 'onUnload', 'onDestroy', 'onLaunch',
       'pageShowing', 'pageHidden', 'beforeVueInstantiate', 'render', 'staticRenderFns', '_scopeId', '__file',
       'themes', 'launchMode', 'mixins', 'computed', 'watch', 'data-v-', 'components', 'provide', 'inject', 'vuex', 'store',
       'i18n', 'chinese_article', 'chinesearticle', 'ChineseArticle', 'essay', 'composition', 'writing', 'zuowen',
       'ocr', 'OCR', 'camera', 'takePic', 'record', 'startRecord', 'stopRecord', 'translate', '$emit', '$set',
       'soundPlayer', 'recordManager', 'systemInfoManager', 'globalManager', 'logManager', 'userCenter',
       'appStoreManager', 'parentrcontrolManager', 'buttonEventManager', 'helperMode', 'wordCardHandler',
       'uploadFile', 'upload', 'base64', 'File', 'audio', 'voice', 'tts', 'TTS', 'asr', 'ASR', 'zhiyun', 'youdao']
kw_lines = []
for k in KWS:
    hit = [f for f, v in atoms.items() if k in v['atoms']]
    kw_lines.append('%s (%d): %s' % (k, len(hit), ', '.join(sorted(hit))))
open(os.path.join(OUT, 'kw_matrix.txt'), 'w', encoding='utf-8').write('\n'.join(kw_lines) + '\n')

# ---- module roles ----
scope_ids = sorted({a for v in atoms.values() for a in v['atoms'] if a.startswith('data-v-')})
vue_files = sorted({a for v in atoms.values() for a in v['atoms'] if a.endswith('.vue')})
versions = dict(collections.Counter(v.get('version') for v in atoms.values()))
stats = {
    'appid': m['appid'], 'appName': m['appName'], 'version': m['version'],
    'manifest_sha256': hashlib.sha256(z.read('manifest.json')).hexdigest(),
    'files_total': len(infos), 'js_bin_total': len(atoms), 'js_bin_bytes': sum(v['file_size'] for v in atoms.values()),
    'atoms_total': sum(v['atom_count'] for v in atoms.values()),
    'atoms_wide_total': sum(len(v['wide']) for v in atoms.values()), 'atoms_wide_unique': len(uniq),
    'atom_table_versions': versions,
    'dep_nodes': dep['node_count'], 'dep_edges': dep['edge_unique'], 'dep_unresolved': len(unresolved),
    'dep_roots_indeg0': dep['roots_indeg0'],
    'pages_count': len(pages), 'pages_exists': sum(1 for p in pages if p['exists']),
    'all_page_path_atoms': all_page_atoms,
    'scope_ids': len(scope_ids), 'vue_files_unique': len(vue_files),
    'hook_counts': {k: v['count'] for k, v in hook_matrix.items()},
    'module_atom_counts': {f: atoms[f]['atom_count'] for f in sorted(atoms)},
    'module_wide_counts': {f: len(atoms[f]['wide']) for f in sorted(atoms)},
    'module_sizes': {f: atoms[f]['file_size'] for f in sorted(atoms)},
    'modules_with_scopeId': sorted(f for f, v in atoms.items() if any(a.startswith('data-v-') for a in v['atoms'])),
    'modules_with_render': sorted(f for f, v in atoms.items() if 'render' in v['atoms']),
}
json.dump(stats, open(os.path.join(OUT, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK files=%d js=%d atoms=%d wide=%d edges=%d nodes=%d roots=%d pages=%d scanerrs=%s' % (
    len(infos), len(atoms), stats['atoms_total'], stats['atoms_wide_total'], dep['edge_unique'], dep['node_count'], len(dep['roots_indeg0']), len(pages), versions))
