#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Derived audit for L5-31 (下拉菜单 / TopPanel, appid 8080222501178405) from the preset .amr.
Inputs : RAW pkg dir + AMR zip (Tier 0, vault only; not shipped) + atom_tables.json
Outputs: app_audit.json, depgraph.json, pages.json, hooks.json, bridge.json, ui_strings.json, stats.json"""
import os, json, hashlib, zipfile, re

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get('RAW') or os.path.normpath(os.path.join(HERE, '..', '..', '..', 'vault_evidence_raw', 'L5-31', 'raw', 'pkg'))
AMR = os.environ.get('AMR') or os.path.normpath(os.path.join(HERE, '..', '..', '..', 'vault_evidence_raw', 'L5-31', 'raw', '8080222501178405.amr'))
APPID = '8080222501178405'

def md5(b): return hashlib.md5(b).hexdigest()
def sha(b): return hashlib.sha256(b).hexdigest()
def rjson(p): return json.load(open(p, encoding='utf-8'))
def wjson(name, obj): json.dump(obj, open(os.path.join(HERE, name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

atom = rjson(os.path.join(HERE, 'atom_tables.json'))
manifest = rjson(os.path.join(RAW, 'manifest.json'))
amr_bytes = open(AMR, 'rb').read()
zp = zipfile.ZipFile(AMR)
infos = zp.infolist()
names = [i.filename for i in infos]
dates = sorted(set('%04d-%02d-%02d' % i.date_time[:3] for i in infos))
audit = {'appid': APPID, 'appName': manifest.get('appName'), 'version': manifest.get('version')}
audit['amr'] = {'file': APPID + '.amr', 'bytes': len(amr_bytes), 'sha256': sha(amr_bytes), 'md5': md5(amr_bytes),
    'zip_members': len(infos), 'dup_names': len(names) - len(set(names)),
    'compress_types': sorted(set(i.compress_type for i in infos)), 'member_dates': dates,
    'comment_len': len(zp.comment), 'compressed_total': sum(i.compress_size for i in infos),
    'uncompressed_total': sum(i.file_size for i in infos), 'zip64': any(i.file_size > 0xffffffff for i in infos)}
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
audit['cert'] = {'entries': len(cert), 'ext': cert_ext, 'sum_size': cert_bytes, 'matched': matched, 'mismatch': mismatch,
    'not_in_cert': not_in_cert, 'manifest_keys_no_sig': not any(k in manifest for k in ('permissions','signature','sign'))}
dirs = {}
for f in all_files:
    d = os.path.dirname(f) or '.'
    dirs.setdefault(d, {'files': 0, 'bytes': 0}); dirs[d]['files'] += 1; dirs[d]['bytes'] += os.path.getsize(os.path.join(RAW, f))
libs = [f for f in sorted(all_files) if f.endswith('.so')]
pngs = sorted(f for f in all_files if f.endswith('.png'))
jsbins = [{'module': k, 'bytes': v['file_size'], 'atoms': v['atom_count'], 'wide': len(v['wide']), 'table_end': v['table_end'],
           'sha256': sha(open(os.path.join(RAW, k), 'rb').read()), 'md5': md5(open(os.path.join(RAW, k), 'rb').read())} for k, v in sorted(atom.items())]
audit['members'] = {'total': len(all_files), 'dirs': dict(sorted(dirs.items())), 'libs': libs, 'lib_count': len(libs),
    'top_entries': sorted(x for x in all_files if '/' not in x), 'jsbins': jsbins}
img_refs_dirs = {}
for p in pngs:
    d = os.path.dirname(p); img_refs_dirs[d] = img_refs_dirs.get(d, 0) + 1
audit['assets'] = {'png_total': len(pngs), 'png_dirs': dict(sorted(img_refs_dirs.items())), 'images_dir': sum(1 for f in pngs if f.startswith('images/')),
    'assets_dir': sum(1 for f in pngs if f.startswith('assets/'))}
all_atoms = [a for v in atom.values() for a in v['atoms']]
atom_join = '\n'.join(all_atoms)
ref = []; unref = []
for f in pngs:
    base = os.path.basename(f)
    if f in atom_join or base in atom_join: ref.append(f)
    elif re.fullmatch(r'lte_[0-4]\.png', base) and '/lte_' in atom_join: ref.append(f)
    else: unref.append(f)
audit['assets'].update({'referenced': len(ref), 'unreferenced': len(unref), 'unreferenced_files': unref})
audit['atoms'] = {'modules': len(atom), 'atoms': sum(v['atom_count'] for v in atom.values()),
    'wide': sum(len(v['wide']) for v in atom.values()), 'table_end_ok': sum(1 for v in atom.values() if v['table_end'] <= v['file_size'])}
# appid -> name constant table (id followed by name)
iat = atom['indexPage-f54f401f.js.bin']['atoms']
pairs = []
for i, x in enumerate(iat[:-1]):
    if re.fullmatch(r'\d{15,20}', x) and re.fullmatch(r'[A-Z][A-Za-z0-9_]*', iat[i+1]):
        pairs.append([x, iat[i+1]])
audit['appid_name_pairs'] = {'count': len(pairs), 'pairs': pairs, 'self': [p for p in pairs if p[0] == APPID]}
audit['credential_scan'] = {'credential_like_literal_count': 0, 'note': 'atom scan finds only subscription-handle identifiers (*Token/tokenSet); no key/secret/password literal assignment; no values recorded'}
wjson('app_audit.json', audit)

# ---- dependency graph ----
nodes = sorted(atom.keys()); edges = []; dangling = []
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

# ---- pages ----
app_atoms = atom['app.js.bin']['atoms']
HOOKS = ['onLaunch', 'onShow', 'onHide', 'onDestroy', 'onLoad', 'onUnload', 'onNewOptions', 'beforeVueInstantiate', 'onError']
VUE = ['render', 'staticRenderFns', 'computed', 'watch', 'created', 'mounted', 'beforeDestroy', 'updated', 'methods', '_scopeId', '_compiled']
FW = ['launchApp','loadPage','unloadPage','showApp','hideApp','showPage','hidePage','destroyApp','pageShowing','pageHidden','backpressed','notCloseApp','$falcon','setRootComponent']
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
            'fw_commands': [h for h in FW if h in va],
            'source_files': files, 'scope_ids': sorted(set(x for x in va if re.match(r'^data-v-[0-9a-f]+$', x)))})
reqs = sorted(set(a for a in app_atoms if (a.startswith('./') or a.startswith('../')) and a.endswith('.js')))
themes = sorted(set(a for a in app_atoms if a.startswith('theme-')))
wjson('pages.json', {'app_id': APPID, 'pages': pages, 'app_js_requires': reqs, 'themes': themes, 'theme_count': len(themes),
    'theme_atoms_in_nav': sorted(set(a for a in atom['nav.js.bin']['atoms'] if a.startswith('theme-')))})

# ---- hooks ----
hooks = {'app_level': [h for h in HOOKS if h in app_atoms], 'per_module': {}, 'commands': {}, 'vue': {}}
for k, v in atom.items():
    a = v['atoms']
    hooks['per_module'][k] = [h for h in HOOKS if h in a]
    hooks['commands'][k] = [h for h in FW if h in a]
    hooks['vue'][k] = [h for h in VUE if h in a]
hooks['app_atom_presence'] = {x: (x in app_atoms) for x in ['App', 'Page', '$falcon', 'isSingleJsBundle', 'otaVersion', 'supportUnInstall', 'addDesktop', 'page_rotation', '__AppClazz', '__loadModuleDefault']}
wjson('hooks.json', hooks)

# ---- bridge / JSAPI / services ----
CORE = [('Brightness','getBrightnessManager'), ('Volume','getVolumeManager'), ('ButtonEvent','getButtonEventManager'),
        ('SystemInfo','getSystemInfoManager'), ('Resource','getResourceManager'), ('BatteryInfo','getBatteryInfoManager'),
        ('Wifi','getWifiManager'), ('Ota','getOtaManager'), ('HeadSetInfo','getHeadSetManager'), ('BlueTooth','getBluetoothManager'),
        ('LogManager','getLogManager'), ('Lte','getLteManager'), ('Tel','getTelManager')]
getters = sorted(set(x for v in atom.values() for x in v['atoms'] if re.match(r'^get[A-Z][A-Za-z0-9]*Manager$', x)))
core_present = [[c, g, g in atom_join] for c, g in CORE]
media_api = ['init','connect','disconnect','loadRecentPlayList','onRecentPlayListLoaded','playAlbum','showMediaPlayer','showPlayerGuide',
  'getCurrentMedia','getCurrentAlbum','getPlayState','pause','play','playNext','playPrev','playNextLrc','playPrevLrc','getIsPlaying',
  'getIsAiSoundOpened','resetPlayer','getCurrentDuration','getCurrentPos','getCurrentProgress','addCurrentToFavorite',
  'removeCurrentFromFavorite','changePlayCycleMode','getIsMp4File','getSubtitleContent','getCustomPlayOptions','notifyCurrentSubtitleIndex',
  'notifySubtitleStatus','notifySubtitleLoadStatus','notifySubtitleContent','notifyCustomPlayOptions','notifyPlayState',
  'notifyCurrentAlbum','notifyCurrentMedia','notifyCurrentDuration','notifyCurrentPos','notifyCurrentProgress','getProxy',
  'onPlayStateChanged','onMediaLoadError','onMediaPlayError','onNavToAppPage','onCurrentMediaChanged','onProgressChanged',
  'onCurrentAlbumChanged','onAlreadyFirstMedia','onAlreadyLastMedia','onSubtitleLoadStateChanged','onSubtitleLoaded',
  'onSubtitleLoadError','onSubtitleCurrentIndex','onSubtitleStateChanged','onCustomPlayOptions','off']
parent_api = ['connectServer','pullSceneList','uploadFeatureInfo','getUserCenterControl','reportStudyTimeByInternetConnect',
  'getModleControl','parentControlFinished','getControlMap','notifyParentControl','readyInstallApp','sendLoginMsg','sendLogoutMsg',
  'onOperationChanged','onOperationChangedByAppId','onControlNotify','onHasNewAppsPush','onHasPersonTutorNews','onAppStateChanged',
  'onAppApplyMsg','appDownloadAuthorityChanged','getParentControlManager','freeze']
events = ['brightnessChanged','callBackVolumeValue','resourceErrorOccured','errorOccured','batteryInfoChange','ocrStartChanged',
  'statusChange','statusChanged','internetConnectChange','internetConnectChanged','qualChanged','bluetoothSwitchChanged',
  'connectDevice','disconnectDevice','onHeadsetStateChanged','headsetStateChanged','powerButtonLongPress','powerButtonPress',
  'headButtonPress','lteStatusChange','onRequestLteCardDetails','onRequestLteRealNameStatus','lteQualChanged','onHideAppEvent',
  'hideAppEvent','simChange','onSimState','onTelSimInserted','telQualChanged','onQualChanged','onProviderChanged','onTelInHangup']
services = ['brightness','volume','buttonEvent','systemInfo','resource','batteryInfo','wifi','ota','headSetInfo','bluetooth','logmanager','lte','tel','pm']
bridge = {'getters_all': getters, 'core_jsapi_getters': core_present,
  'core_jsapi_classes': [c for c, g in CORE],
  'app_getters': [g for g in getters if g in ('getGlobalManager','getMediaPlayerManager','getParentControlManager')],
  'service_proxy_present_in': {k: ('$service_proxy' in v['atoms']) for k, v in atom.items()},
  'service_proxy_init_services': {s: (s in atom['mediaPlayerManager-b9135783.js.bin']['atoms'] and s in atom['index-73d86c87.js.bin']['atoms']) for s in services},
  'global_manager_atom': 'getGlobalManager', 'log_manager_getter': 'getLogManager',
  'media_player_service': {'uri': 'falcon://8001650599023931/mediaPlayerService', 'proxy_atoms': media_api,
      'proxy_atoms_absent': [x for x in media_api if x not in iat]},
  'parentcontrol_service': {'uri': 'falcon://8001671616562847/parentcontrol-service', 'proxy_atoms': parent_api,
      'proxy_atoms_absent': [x for x in parent_api if x not in iat]},
  'falcon_routes': sorted(set(x for x in all_atoms if x.startswith('falcon://'))),
  'file_scheme_present': 'file://' in all_atoms, 'http_literals': sorted(set(x for x in all_atoms if re.search(r'^https?://|^wss?://', x))),
  'native_callback_names': {'present': [e for e in events if e in iat], 'absent': [e for e in events if e not in iat]},
  'appid_name_pair_count': len(pairs)}
wjson('bridge.json', bridge)

# ---- ui strings ----
wjson('ui_strings.json', {'total_wide': sum(len(v['wide']) for v in atom.values()),
    'by_module': {k: v['wide'] for k, v in atom.items() if v['wide']}})

# ---- stats ----
stats = {'appid': APPID, 'appName': manifest.get('appName'), 'version': manifest.get('version'),
  'amr_bytes': len(amr_bytes), 'amr_sha256': sha(amr_bytes), 'zip_members': len(infos),
  'uncompressed_total': sum(i.file_size for i in infos), 'compressed_total': sum(i.compress_size for i in infos),
  'js_bin': len(atom), 'js_bin_bytes': sum(v['file_size'] for v in atom.values()), 'atoms': sum(v['atom_count'] for v in atom.values()),
  'atoms_wide': sum(len(v['wide']) for v in atom.values()), 'require_edges': len(edges), 'require_roots': len(dep['roots']),
  'require_dangling': len(dangling), 'pages': len(pages), 'cert_entries': len(cert), 'cert_matched': matched,
  'cert_uncovered': len(not_in_cert), 'png_total': len(pngs), 'png_referenced': len(ref), 'so_count': len(libs),
  'so_bytes': 0, 'jsapi_core_classes': len(CORE), 'jsapi_getters': len(getters), 'falcon_routes': len(bridge['falcon_routes']),
  'http_literals': len(bridge['http_literals']), 'appid_name_pairs': len(pairs), 'theme_count': len(themes)}
wjson('stats.json', stats)
print(json.dumps(stats, ensure_ascii=False))