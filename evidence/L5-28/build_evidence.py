#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build audit artefacts from the extracted amr tree (Tier 0, read-only here).
Input : $PKG_RAW or raw/pkg ; atom_tables.json
Output: app_audit.txt, img_audit.json, ui_strings.json, hook_matrix.json,
        kw_matrix.txt, pages.json, stats.json"""
import os, json, hashlib, collections, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('PKG_RAW') or os.path.join(HERE, 'raw', 'pkg')
atoms = json.load(open(os.path.join(HERE, 'atom_tables.json'), encoding='utf-8'))
def rel(p): return os.path.relpath(p, ROOT).replace(os.sep, '/')
files = []
for dp, dn, fn in os.walk(ROOT):
    for f in fn:
        p = os.path.join(dp, f); files.append((rel(p), os.path.getsize(p), p))
files.sort()
by_ext = collections.Counter()
bytes_ext = collections.Counter()
for r, s, p in files:
    e = r.rsplit('.', 1)[-1] if '.' in r.rsplit('/', 1)[-1] else '(none)'
    by_ext[e] += 1; bytes_ext[e] += s
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
# ---- manifest / cert audit
man = json.load(open(os.path.join(ROOT, 'manifest.json'), encoding='utf-8'))
cert = man.get('cert') or {}
cert_items = list(cert.items()) if isinstance(cert, dict) else [(c.get('path'), c) for c in cert]
fmap = {r: p for r, s, p in files}
matched = 0; mismatched = []; missing_cert = []
for name, meta in cert_items:
    if name not in fmap: missing_cert.append(name); continue
    sz = os.path.getsize(fmap[name]); m = md5(fmap[name])
    if sz == meta.get('size') and m == meta.get('md5'): matched += 1
    else: mismatched.append({'path': name, 'cert_size': meta.get('size'), 'real_size': sz, 'cert_md5': meta.get('md5'), 'real_md5': m})
uncertified = sorted(set(fmap) - set(n for n, _ in cert_items))
lines = []
lines.append('preset amr: 8080212335092787.amr  size=14229799  sha256=20227bd6586d0db819d08f66ffdd63db942d953abb23856becedbaff9587e488')
lines.append('extracted pkg: %d files  %d bytes' % (len(files), sum(s for _, s, _ in files)))
lines.append('by extension: ' + ', '.join('%s=%d(%dB)' % (k, by_ext[k], bytes_ext[k]) for k in sorted(by_ext)))
top = collections.Counter()
for r, s, p in files:
    parts = r.split('/'); key = parts[0] if len(parts) > 1 else '(root)'
    top[key] += 1
lines.append('top-level counts: ' + ', '.join('%s=%d' % (k, v) for k, v in sorted(top.items())))
lines.append('')
lines.append('[manifest] top-level keys: ' + ', '.join(man.keys()))
for k in ('appName', 'version', 'appid', 'icon'):
    lines.append('  %s=%s' % (k, man.get(k)))
lines.append('  quickjs=' + json.dumps(man.get('quickjs'), ensure_ascii=False))
lines.append('  meta=' + json.dumps(man.get('meta'), ensure_ascii=False))
pr = man.get('props', {})
lines.append('  props.supportUnInstall=%s supportCleanUp=%s' % (pr.get('supportUnInstall'), pr.get('supportCleanUp')))
lines.append('  addDesktop=' + json.dumps(pr.get('addDesktop'), ensure_ascii=False))
lines.append('  Icons=%d keys: %s' % (len(pr.get('Icons', {})), ', '.join(pr.get('Icons', {}).keys())))
lines.append('  manifest.json bytes=%d md5=%s sha256=%s' % (os.path.getsize(fmap['manifest.json']), md5(fmap['manifest.json']), hashlib.sha256(open(fmap['manifest.json'],'rb').read()).hexdigest()))
lines.append('')
lines.append('[cert] type=%s entries=%d matched=%d mismatched=%d missing=%d' % (type(cert).__name__, len(cert_items), matched, len(mismatched), len(missing_cert)))
lines.append('  uncertified files (%d): %s' % (len(uncertified), ', '.join(uncertified)))
for m in mismatched[:20]: lines.append('  MISMATCH ' + json.dumps(m, ensure_ascii=False))
for m in missing_cert[:20]: lines.append('  MISSING ' + m)
lines.append('  cert size sum=%d' % sum(meta.get('size', 0) for _, meta in cert_items))
lines.append('')
lines.append('[js] js.bin=%d  atoms=%d  wide=%d  table_end_ok=%d' % (
    len(atoms), sum(v['atom_count'] for v in atoms.values()), sum(len(v['wide']) for v in atoms.values()),
    sum(1 for v in atoms.values() if v['table_end'] <= v['file_size'])))
lines.append('[native] ' + ', '.join('%s=%d' % (r, s) for r, s, p in files if r.endswith('.so')))
open(os.path.join(HERE, 'app_audit.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('\n'.join(lines[:12]))
# ---- images
disk = set(r for r, s, p in files if r.startswith('images/') and r.endswith('.png'))
refs = collections.defaultdict(set); reffed = set()
for m, v in atoms.items():
    for a in v['atoms']:
        for mm in re.finditer(r'images/([0-9a-f]{32})\.png', a):
            name = 'images/%s.png' % mm.group(1); refs[m].add(name); reffed.add(name)
asset_png = sorted(r for r, s, p in files if r.startswith('assets/') and r.endswith('.png'))
img = {'disk_images_png': len(disk), 'bytes': sum(os.path.getsize(fmap[r]) for r in disk),
       'referenced_unique': len(reffed), 'missing_on_disk': sorted(reffed - disk),
       'unreferenced_on_disk': sorted(disk - reffed),
       'modules_referencing': len(refs),
       'top_referencing': sorted(([len(v), k] for k, v in refs.items()), reverse=True)[:15],
       'assets_png': asset_png, 'app_icon_bytes': os.path.getsize(fmap['app_icon.png']) if 'app_icon.png' in fmap else None}
json.dump(img, open(os.path.join(HERE, 'img_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('images disk=%d referenced=%d missing=%d unreferenced=%d assets_png=%d' % (len(disk), len(reffed), len(img['missing_on_disk']), len(img['unreferenced_on_disk']), len(asset_png)))
# ---- ui strings
ui = {m: v['wide'] for m, v in atoms.items() if v['wide']}
json.dump(ui, open(os.path.join(HERE, 'ui_strings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ui wide modules=%d entries=%d' % (len(ui), sum(len(v) for v in ui.values())))
# ---- hooks
HOOKS = ['beforeVueInstantiate','onNewOptions','onLaunch','onShow','onHide','onLoad','onUnload','onDestroy','onChangeLocale','pageShowing','pageHidden','created','mounted','beforeDestroy','render','staticRenderFns','_scopeId','watch','computed','methods','mixins','$nextTick','$refs','$set','$emit','useDefaultBasePageClass','pageShowingStatusChanged','beforeRouteEnter','activated','deactivated','destroyed','beforeMount','updated']
hk = {}
for h in HOOKS:
    mods = sorted(m for m, v in atoms.items() if h in v['atoms'])
    hk[h] = {'count': len(mods), 'modules': mods}
json.dump(hk, open(os.path.join(HERE, 'hook_matrix.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('hooks: ' + ', '.join('%s=%d' % (h, hk[h]['count']) for h in HOOKS[:15]))
# ---- keyword matrix
KW = ['textbook','TextBook','getBookList','getBookInfo','getBookListAsync','getGradeList','selectUnit','selectBookFinished','selectUnitFinished','startDownload','pauseDownload','resumeUnzip','removeBook','removeAllBooks','updateBook','checkNeedImportBooks','launchImportBooks','getTextbookInitState','getBlockListByUnit','getBlockInfoByid','getWordInfoByKey','search','pay','getPriceInfo','getPayCode','getPayStatus','getBookPayInfo','modifyDataMigrationTag','checkNeedDataMigration','onDownloadProgress','onDownloadBookFinished','$falcon','$service_proxy','navTo','$jump','$page','$npage','$toast','$log','$dataDir','$appid','$onRequestTtsResult','$setupCamera','soundPlayer','mediaPlayerService','lookupServiceManager','parentrcontrolManager','wifiManager','storage','httpbridge','getHttpBridgeManager','fs','File','unzip','Zip','getBase64StringDataFromFile','LogManager','getLogManager','GlobalManager','getGlobalManager','usingTestUrl','isUsingTestMode','test','keyId','secretKey','appKey','appSecret','STREAM_TTS','requestTts']
kml = []
for k in KW:
    mods = sorted(m for m, v in atoms.items() if k in v['atoms'])
    kml.append('%-32s %3d  %s' % (k, len(mods), ', '.join(x.replace('.js.bin','') for x in mods)))
open(os.path.join(HERE, 'kw_matrix.txt'), 'w', encoding='utf-8').write('\n'.join(kml) + '\n')
print('kw matrix lines', len(kml))
# ---- pages (app.js.bin pages array) order) + token scan
app = atoms['app.js.bin']['atoms']
pages = []
try:
    i0 = app.index('pages/index/index.js'); i1 = app.index('pages') if 'pages' in app[i0:] else len(app)
    i1 = next(i for i in range(i0+1, len(app)) if app[i] == 'pages')
    seq = app[i0:i1]
    for i in range(0, len(seq) - 1, 2):
        pages.append({'route': seq[i], 'name': seq[i+1]})
except Exception as e:
    print('pages parse err', e)
json.dump({'pages': pages, 'count': len(pages)}, open(os.path.join(HERE, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('pages', len(pages), [p['name'] for p in pages])
# ---- stats
dg = json.load(open(os.path.join(HERE, 'depgraph.json'), encoding='utf-8'))
elf = json.load(open(os.path.join(HERE, 'elf_report.json'), encoding='utf-8'))
stats = {'amr': {'file': '8080212335092787.amr', 'size': 14229799, 'sha256': '20227bd6586d0db819d08f66ffdd63db942d953abb23856becedbaff9587e488' if False else '20227bd6586d0db819d08f66ffdd63db942d953abb23856becedbaff9587e488'},
 'pkg_files': len(files), 'pkg_bytes': sum(s for _, s, _ in files), 'by_ext': dict(by_ext), 'bytes_ext': dict(bytes_ext),
 'js_bin': len(atoms), 'atoms': sum(v['atom_count'] for v in atoms.values()), 'wide_atoms': sum(len(v['wide']) for v in atoms.values()),
 'require_edges': dg['edges'], 'require_nodes': dg['nodes'], 'require_roots': len(dg['roots']), 'unresolved': len(dg['unresolved']),
 'images_png': len(disk), 'images_bytes': img['bytes'], 'images_referenced': len(reffed), 'images_missing': len(img['missing_on_disk']), 'images_unreferenced': len(img['unreferenced_on_disk']),
 'assets_png': len(asset_png), 'assets_bytes': sum(os.path.getsize(fmap[r]) for r in asset_png),
 'cert_entries': len(cert_items), 'cert_matched': matched, 'cert_mismatched': len(mismatched), 'cert_missing': len(missing_cert), 'uncertified': len(uncertified),
 'so': {k: {'size': v['size'], 'sha256': v['sha256'], 'summary': v['summary'], 'soname': v['soname'], 'needed': len(v['needed'])} for k, v in elf.items()},
 'manifest': {'appName': man.get('appName'), 'version': man.get('version'), 'appid': man.get('appid'), 'otaVersion': man.get('meta', {}).get('otaVersion'), 'quickjs': man.get('quickjs')}}
json.dump(stats, open(os.path.join(HERE, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('stats written')
