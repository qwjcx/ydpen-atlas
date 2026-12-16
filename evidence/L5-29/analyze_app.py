#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Derived audit for L5-29 (英语写作, appid 8080212680903142) from the preset .amr.
Inputs : RAW pkg dir + AMR zip (Tier 0, vault only; not shipped) + atom_tables.json + elf_report.json
Outputs: app_audit.json, depgraph.json, pages.json, hooks.json, bridge.json, ui_strings.json, stats.json
"""
import os, json, hashlib, zipfile, re

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get('RAW') or os.path.normpath(os.path.join(HERE, '..', '..', '..', 'vault_evidence_raw', 'L5-29', 'raw', 'pkg'))
AMR = os.environ.get('AMR') or os.path.normpath(os.path.join(HERE, '..', '..', '..', 'vault_evidence_raw', 'L5-29', 'raw', '8080212680903142.amr'))
APPID = '8080212680903142'

def md5(b): return hashlib.md5(b).hexdigest()
def sha(b): return hashlib.sha256(b).hexdigest()
def rjson(p): return json.load(open(p, encoding='utf-8'))
def wjson(name, obj): json.dump(obj, open(os.path.join(HERE, name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

atom = rjson(os.path.join(HERE, 'atom_tables.json'))
elf = rjson(os.path.join(HERE, 'elf_report.json'))
manifest = rjson(os.path.join(RAW, 'manifest.json'))
amr_bytes = open(AMR, 'rb').read()

zp = zipfile.ZipFile(AMR)
infos = zp.infolist()
names = [i.filename for i in infos]
dates = sorted(set('%04d-%02d-%02d' % i.date_time[:3] for i in infos))
# zip64 extra detection
def is_zip64(i):
    return any(x[:2] == (1,) and len(x) >= 20 for x in [i.extra]) or i.file_size > 0xffffffff
audit = {'appid': APPID, 'appName': manifest.get('appName'), 'version': manifest.get('version')}
audit['amr'] = {'file': APPID + '.amr', 'bytes': len(amr_bytes), 'sha256': sha(amr_bytes), 'md5': md5(amr_bytes),
    'zip_members': len(infos), 'dup_names': len(names) - len(set(names)),
    'compress_types': sorted(set(i.compress_type for i in infos)),
    'member_dates': dates, 'comment_len': len(zp.comment) if hasattr(zp, 'comment') else 0,
    'compressed_total': sum(i.compress_size for i in infos),
    'uncompressed_total': sum(i.file_size for i in infos),
    'zip64': any(i.file_size > 0xffffffff for i in infos)}

mf_bytes = open(os.path.join(RAW, 'manifest.json'), 'rb').read()
audit['manifest'] = {'bytes': len(mf_bytes), 'sha256': sha(mf_bytes), 'md5': md5(mf_bytes), 'top_keys': list(manifest.keys()),
    'appName': manifest.get('appName'), 'version': manifest.get('version'), 'appid': manifest.get('appid'), 'icon': manifest.get('icon'),
    'quickjs': manifest.get('quickjs'), 'meta': manifest.get('meta'), 'props': manifest.get('props')}

cert = manifest['cert']
cert_ext = {}; cert_bytes = 0; matched = 0; mismatch = []
for rel, c in cert.items():
    ext = rel.split('.')[-1]; cert_ext[ext] = cert_ext.get(ext, 0) + 1
    cert_bytes += c.get('size', 0)
    fp = os.path.join(RAW, rel)
    if os.path.isfile(fp):
        b = open(fp, 'rb').read()
        if len(b) == c.get('size') and md5(b) == c.get('md5'): matched += 1
        else: mismatch.append(rel)
    else: mismatch.append(rel)
all_files = []
for dp, dn, fn in os.walk(RAW):
    for f in fn: all_files.append(os.path.relpath(os.path.join(dp, f), RAW).replace(os.sep, '/'))
not_in_cert = sorted(set(all_files) - set(cert.keys()))
cert_out = {'entries': len(cert), 'ext': cert_ext, 'sum_size': cert_bytes, 'matched': matched, 'mismatch': mismatch, 'not_in_cert': not_in_cert}
# verify manifest top-level keys exactly
cert_out['manifest_keys_no_sig'] = not any(k in manifest for k in ('permissions','signature','sign'))
audit['cert'] = cert_out

dirs = {}
for f in all_files:
    d = os.path.dirname(f) or '.'
    dirs.setdefault(d, {'files': 0, 'bytes': 0})
    dirs[d]['files'] += 1; dirs[d]['bytes'] += os.path.getsize(os.path.join(RAW, f))
libs = []
for f in sorted(x for x in all_files if x.endswith('.so')):
    b = open(os.path.join(RAW, f), 'rb').read()
    libs.append({'path': f, 'bytes': len(b), 'md5': md5(b), 'sha256': sha(b)})
iconb = open(os.path.join(RAW, manifest.get('icon', 'app_icon.png')), 'rb').read()
audit['members'] = {'total': len(all_files), 'dirs': dict(sorted(dirs.items())), 'libs': libs,
    'icon': {'path': manifest.get('icon'), 'bytes': len(iconb), 'md5': md5(iconb)},
    'jsbins': [{'module': k, 'bytes': v['file_size'], 'atoms': v['atom_count'], 'wide': len(v['wide']), 'table_end': v['table_end'],
                'sha256': sha(open(os.path.join(RAW, k), 'rb').read())} for k, v in sorted(atom.items())]}

# assets audit
pngs = sorted(f for f in all_files if f.endswith('.png'))
all_atoms = [a for v in atom.values() for a in v['atoms']]
atom_join = '\n'.join(all_atoms)
ref = []; unref = []
for f in pngs:
    base = os.path.basename(f)
    if f in atom_join or ('images/' + base) in atom_join: ref.append(f)
    else: unref.append(f)
# missing refs: atoms mentioning images/<32hex>.png not on disk
ref_atoms = sorted(set(a for a in all_atoms if re.search(r'images/[0-9a-f]{32}\.png', a)))
missing = []
for a in ref_atoms:
    for m in re.findall(r'images/[0-9a-f]{32}\.png', a):
        if not os.path.isfile(os.path.join(RAW, m)): missing.append(m)
audit['assets'] = {'png_total': len(pngs), 'images_dir': sum(1 for f in pngs if f.startswith('images/')),
    'assets_dir': sum(1 for f in pngs if f.startswith('assets/')), 'root_icon': sum(1 for f in pngs if '/' not in f),
    'referenced': len(ref), 'unreferenced': len(unref), 'unreferenced_files': unref,
    'image_atoms': len(ref_atoms), 'missing_refs': sorted(set(missing))}
audit['atoms'] = {'modules': len(atom), 'atoms': sum(v['atom_count'] for v in atom.values()),
    'wide': sum(len(v['wide']) for v in atom.values()), 'table_end_ok': sum(1 for v in atom.values() if v['table_end'] <= v['file_size'])}

# dependency graph
nodes = sorted(atom.keys())
edges = []; dangling = []
for src, v in atom.items():
    for a in v['atoms']:
        if (a.startswith('./') or a.startswith('../')) and a.endswith('.js'):
            tgt = os.path.normpath(a.replace('../', '')).replace(os.sep, '/')
            tgt_bin = tgt + '.bin'
            if tgt_bin in nodes: edges.append([src, tgt_bin])
            else: dangling.append([src, a, tgt_bin])
edges = sorted(set((a, b) for a, b in edges))
indeg = {n: 0 for n in nodes}; outdeg = {n: 0 for n in nodes}
for a, b in edges: outdeg[a] += 1; indeg[b] += 1
dep = {'nodes': nodes, 'edges': [list(e) for e in edges], 'edge_count': len(edges),
       'roots': sorted(n for n in nodes if indeg[n] == 0), 'dangling': dangling,
       'outdeg': outdeg, 'indeg': indeg,
       'per_module': {k: {'bytes': v['file_size'], 'atoms': v['atom_count'], 'wide': len(v['wide'])} for k, v in sorted(atom.items())}}
wjson('depgraph.json', dep)

# pages
app_atoms = atom['app.js.bin']['atoms']
HOOKS = ['onLaunch', 'onShow', 'onHide', 'onDestroy', 'onLoad', 'onUnload', 'onNewOptions', 'beforeVueInstantiate', 'onError']
VUE = ['render', 'staticRenderFns', 'computed', 'watch', 'created', 'mounted', 'beforeDestroy', 'updated', 'methods', '_scopeId', '_compiled']
pages = []
for i, a in enumerate(app_atoms):
    if re.match(r'^pages/.*\.(js|vue)$', a):
        nxt = app_atoms[i+1] if i + 1 < len(app_atoms) else ''
        name = nxt if (nxt and not re.match(r'^pages/.*\.(js|vue)$', nxt) and re.match(r'^[A-Za-z][A-Za-z0-9_-]*$', nxt) and nxt not in ('pages','styles','lessPaths','themes')) else os.path.splitext(os.path.basename(a))[0]
        mod = name + '.js.bin'
        va = atom.get(mod, {}).get('atoms', [])
        files = sorted(set(x for x in va if (x.endswith('.vue') or x.endswith('.js')) and ('/' in x) and not x.startswith(('./','../'))))
        pages.append({'index': len(pages) + 1, 'route': a, 'name': name, 'entry_module': mod if mod in atom else None,
            'exists': mod in atom, 'atoms': atom.get(mod, {}).get('atom_count', 0), 'wide': len(atom.get(mod, {}).get('wide', [])),
            'bytes': atom.get(mod, {}).get('file_size', 0), 'outdeg': outdeg.get(mod, 0), 'indeg': indeg.get(mod, 0),
            'hooks_present': [h for h in HOOKS if h in va], 'vue_present': [h for h in VUE if h in va],
            'source_files': files, 'scope_ids': sorted(set(x for x in va if re.match(r'^data-v-[0-9a-f]+$', x)))})
reqs = sorted(set(a for a in app_atoms if (a.startswith('./') or a.startswith('../')) and a.endswith('.js')))
t0 = app_atoms.index('lessPaths') if 'lessPaths' in app_atoms else -1
t1 = app_atoms.index('themes') if 'themes' in app_atoms else -1
themes = [x for x in app_atoms[t0+1:t1] if x.startswith('theme-')] if 0 <= t0 < t1 else []
wjson('pages.json', {'app_id': APPID, 'pages': pages, 'app_js_requires': reqs, 'themes': themes, 'icon_themes': manifest.get('props', {}).get('Icons', {})})

# hooks summary
fw_cmds = ['launchApp','loadPage','unloadPage','showApp','hideApp','showPage','hidePage','destroyApp','newPageOptions','pageShowing','pageHidden','backpressed','notCloseApp']
hooks = {'app_level': [h for h in HOOKS if h in app_atoms],
         'per_module': {}, 'commands': {}, 'vue': {}}
for k, v in atom.items():
    a = v['atoms']
    hooks['per_module'][k] = {'hooks': [h for h in HOOKS if h in a], 'has_Page': 'Page' in a, 'has_App': 'App' in a,
        'has_falcon': '$falcon' in a, 'has_setRootComponent': 'setRootComponent' in a, 'cmds': [c for c in fw_cmds if c in a],
        'vue': [x for x in VUE if x in a], 'scope_ids': len(set(x for x in a if re.match(r'^data-v-[0-9a-f]+$', x)))}
for c in fw_cmds: hooks['commands'][c] = sorted(k for k, v in atom.items() if c in v['atoms'])
for x in VUE: hooks['vue'][x] = sorted(k for k, v in atom.items() if x in v['atoms'])
wjson('hooks.json', hooks)

# bridge / jsapi / nav
jsrep = elf.get('libjsapi_article.so', {}); bizrep = elf.get('libbusiness_article.so', {})
def mods_with(names):
    return {n: sorted(k for k, v in atom.items() if n in v['atoms']) for n in names}
bridge = {
 'native_jsapi': {'module_atom': 'article', 'class': jsrep.get('jsapi_class'), 'module_name_in_so': jsrep.get('jsapi_module'),
    'registration_imports': jsrep.get('jsapi_registration_imports'), 'errors': jsrep.get('jsapi_errors'),
    'methods_js_atoms': mods_with(jsrep.get('jsapi_methods', [])),
    'signals_js_atoms': mods_with(jsrep.get('jsapi_signals', [])),
    'methods_native_count': len(jsrep.get('jsapi_methods', [])), 'signals_native_count': len(jsrep.get('jsapi_signals', []))},
 'getters': mods_with(['getArticleManager','getLogManager','getSystemInfoManager','getButtonEventManager','getCameraManager','getGlobalManager','getThemeManager']),
 'jsapi_class_atoms': mods_with(['article','logmanager','systemInfo','buttonEvent','camera','soundPlayer','brightness','volume','wifi']),
 'camera_bridge': mods_with(['getCameraManager','getCameraList','hasCamera','firstCamera','getTakepictureRusult','onTakepictureFinish','onCameraChange','submitCameraContent','$setupCamera','AiCamera','EasayChecker','targetAppId','pictureArray']),
 'nav': mods_with(['$falcon','navTo','falcon://','Settings','/wifi','closedOnWifiConnected','showToast','showDialog','$toast']),
 'log_events': sorted(set(a for v in atom.values() for a in v['atoms'] if re.match(r'^(essay|photo|guide)_[a-z_]+', a))),
 'business_classes': bizrep.get('app_classes'),
 'business_unsigned_exports_sample_note': 'third-party/std/cpr/nlohmann symbols excluded from app_classes',
}
wjson('bridge.json', bridge)

# ui strings
wjson('ui_strings.json', {k: v['wide'] for k, v in sorted(atom.items())})

# stats
eps = rjson(os.path.join(HERE,'so_endpoints.json'))
eh = sorted(set(h for v in eps.values() for h in v.get('hosts',[])))
ep = sorted(set(x for v in eps.values() for x in v.get('paths',[])))
stats = {'appid': APPID, 'appName': manifest.get('appName'), 'version': manifest.get('version'),
  'amr_bytes': len(amr_bytes), 'amr_sha256': sha(amr_bytes), 'zip_members': len(infos),
  'uncompressed_total': sum(i.file_size for i in infos), 'compressed_total': sum(i.compress_size for i in infos),
  'jsbin_count': len(atom), 'jsbin_bytes': sum(v['file_size'] for v in atom.values()),
  'js_atoms': sum(v['atom_count'] for v in atom.values()), 'js_wide_atoms': sum(len(v['wide']) for v in atom.values()),
  'require_edges': len(edges), 'roots': len(dep['roots']), 'dangling': len(dangling), 'pages': len(pages),
  'cert_entries': len(cert), 'cert_matched': matched, 'cert_mismatch': len(mismatch),
  'png_total': len(pngs), 'png_referenced': len(ref), 'png_unreferenced': len(unref),
  'so_count': len(libs), 'so_bytes': sum(x['bytes'] for x in libs),
  'biz_exports': bizrep.get('exports_defined'), 'jsapi_exports': jsrep.get('exports_defined'),
  'jsapi_methods': len(jsrep.get('jsapi_methods', [])), 'jsapi_signals': len(jsrep.get('jsapi_signals', [])),
  'endpoint_hosts': len(eh), 'endpoint_paths': len(ep),
  'wide_strings_total': sum(len(v['wide']) for v in atom.values())}
wjson('stats.json', stats)
audit['stats_ref'] = 'stats.json'
wjson('app_audit.json', audit)
print('audit ok; pages=%d edges=%d dangling=%d' % (len(pages), len(edges), len(dangling)))
print('stats', json.dumps(stats, ensure_ascii=False))
print('assets: ref=%d unref=%d missing=%d; cert matched=%d/%d' % (len(ref), len(unref), len(set(missing)), matched, len(cert)))
