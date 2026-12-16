#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Derived evidence from the .amr + scrubbed atom table.
Inputs : raw/8001699004677776.amr, atom_tables.json, depgraph.json, elf_report.json
Outputs: app_audit.txt, img_audit.json, ui_strings.json, hook_matrix.json, kw_matrix.txt, stats.json
"""
import os, json, hashlib, zipfile, collections, re

HERE = os.path.dirname(os.path.abspath(__file__))
AMR = os.path.join(HERE, 'raw', '8001699004677776.amr')
z = zipfile.ZipFile(AMR)
names = z.namelist()
man = json.loads(z.read('manifest.json'))
cert = man['cert']

def md5b(b): return hashlib.md5(b).hexdigest()
def sha256b(b): return hashlib.sha256(b).hexdigest()

kinds = collections.Counter(n.rsplit('.', 1)[-1] for n in names)
bytes_by_kind = collections.Counter()
for n in names:
    bytes_by_kind[n.rsplit('.', 1)[-1]] += z.getinfo(n).file_size
total_uncompressed = sum(z.getinfo(n).file_size for n in names)
amr_bytes = open(AMR, 'rb').read()

cert_ok = 0; cert_bad = []; cert_missing = []
for k, v in cert.items():
    if k not in names:
        cert_missing.append(k); continue
    b = z.read(k)
    if len(b) == v['size'] and md5b(b) == v['md5']: cert_ok += 1
    else: cert_bad.append(k)
uncovered = [n for n in names if n not in cert]

lines = []
lines.append('AMR 8001699004677776.amr')
lines.append('  bytes=%d sha256=%s md5=%s' % (len(amr_bytes), sha256b(amr_bytes), md5b(amr_bytes)))
lines.append('  zip entries=%d  uncompressed_bytes=%d' % (len(names), total_uncompressed))
lines.append('  kinds: ' + ', '.join('%s=%d (%d B)' % (k, kinds[k], bytes_by_kind[k]) for k in sorted(kinds)))
lines.append('')
lines.append('manifest.json (sha256=%s, bytes=%d)' % (sha256b(z.read('manifest.json')), z.getinfo('manifest.json').file_size))
lines.append('  top-level keys: ' + ', '.join(man.keys()))
for k in ('appName', 'version', 'appid', 'icon', 'quickjs', 'meta'):
    lines.append('  %s = %s' % (k, json.dumps(man.get(k), ensure_ascii=False)))
lines.append('  props.supportUnInstall = %s' % man['props'].get('supportUnInstall'))
lines.append('  props.addDesktop = %d keys, all_false=%s' % (len(man['props'].get('addDesktop', {})), all(v is False for v in man['props'].get('addDesktop', {}).values())))
lines.append('  props.supportCleanUp = %s' % man['props'].get('supportCleanUp'))
lines.append('  no permissions/sign/signature/entry keys: %s' % all(k not in man for k in ('permissions', 'sign', 'signature', 'entry')))
lines.append('')
lines.append('cert (integrity manifest {size,md5}, NOT a signature)')
lines.append('  entries=%d size_sum=%d' % (len(cert), sum(v['size'] for v in cert.values())))
lines.append('  matched(size+md5)=%d mismatched=%d missing=%d' % (cert_ok, len(cert_bad), len(cert_missing)))
lines.append('  uncovered_by_cert (%d): %s' % (len(uncovered), ', '.join(uncovered)))
lines.append('  cert extension split: ' + ', '.join('%s=%d' % (e, c) for e, c in sorted(collections.Counter(k.rsplit('.', 1)[-1] for k in cert).items())))
lines.append('')
lines.append('native libs in package')
for n in sorted(n for n in names if n.endswith('.so')):
    b = z.read(n)
    lines.append('  %s size=%d sha256=%s md5=%s in_cert=%s' % (n, len(b), sha256b(b), md5b(b), n in cert))
lines.append('')
lines.append('icon')
ic = z.read(man['icon'])
lines.append('  %s size=%d md5=%s sha256=%s in_cert=%s' % (man['icon'], len(ic), md5b(ic), sha256b(ic), man['icon'] in cert))
open(os.path.join(HERE, 'app_audit.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

# atom table driven artifacts
at = json.load(open(os.path.join(HERE, 'atom_tables.json'), encoding='utf-8'))
dg = json.load(open(os.path.join(HERE, 'depgraph.json'), encoding='utf-8'))
elf = json.load(open(os.path.join(HERE, 'elf_report.json'), encoding='utf-8'))

# images
disk = sorted(n for n in names if n.startswith('images/') and n.endswith('.png'))
ref = collections.defaultdict(set)
for m, v in at.items():
    for a in v['atoms']:
        for mm in re.finditer(r'images/[0-9a-f]{32}\.png', a):
            ref[mm.group(0)].add(m)
missing = sorted(set(ref) - set(disk))
unref = sorted(set(disk) - set(ref))
img = {
    'disk_images': len(disk), 'disk_bytes': sum(z.getinfo(n).file_size for n in disk),
    'referenced_unique': len(set(ref) & set(disk)), 'missing': missing, 'unreferenced': unref,
    'modules_with_refs': len(set(m for v in ref.values() for m in v)),
    'top': sorted(([k, len(v), sorted(v)] for k, v in ref.items()), key=lambda x: -x[1])[:15],
    'refs': {k: sorted(v) for k, v in sorted(ref.items()) if k in set(disk)},
    'icon': {'file': man['icon'], 'bytes': len(ic), 'referenced_in_atoms': any(man['icon'] in v['atoms'] for v in at.values())},
}
json.dump(img, open(os.path.join(HERE, 'img_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ui strings (wide atoms)
ui = {m: v['wide'] for m, v in sorted(at.items()) if v['wide']}
json.dump({'total': sum(len(x) for x in ui.values()), 'modules': len(ui), 'strings_by_module': ui},
          open(os.path.join(HERE, 'ui_strings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# hook matrix
hooks = ['onLaunch', 'onShow', 'onHide', 'onLoad', 'onUnload', 'onDestroy', 'onNewOptions', 'beforeVueInstantiate',
         'pageShowing', 'pageHidden', 'created', 'mounted', 'beforeDestroy', 'render', 'staticRenderFns',
         'methods', 'computed', 'watch', 'mixins', 'loadOptions', '$falcon', 'Page', 'App', '__AppClazz',
         '__loadModuleDefault', '__pages', 'isSingleJsBundle', '__KEYFRAMES', '_scopeId', '_compiled', '_withStripped']
hm = {h: sorted(k for k, v in at.items() if h in v['atoms']) for h in hooks}
hm['_counts'] = {h: len(v) for h, v in hm.items() if h.startswith('_') is False and isinstance(v, list)}
hm['atom_counts'] = {k: v['atom_count'] for k, v in sorted(at.items())}
hm['wide_counts'] = {k: len(v['wide']) for k, v in sorted(at.items())}
json.dump(hm, open(os.path.join(HERE, 'hook_matrix.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# keyword matrix
cats = [
 ('native-bridge-ctor', r'^(aicamera|aicamerautils|camera|getAiCameraManager|getAiCameraUtilsManager|getCameraManager|hasCamera|firstCamera)$'),
 ('native-bridge-api', r'^(baseUrl|submitOcr|cropPicture|rotatePicture|getBase64StringDataFromFile|excuteCmd|takePicture|setTakepictureRusult|getTakepictureRusult|onTakepictureFinish|onTakepictureFinish|onTakePictureFinish|getLatestPicture|initPictureDir|setCameraOptions|setPreviewFormat|setPictureFormat|setPictureRotation|setCamerarotation|initObserver|OnGCCollect|getCameraList|cleanUp)$'),
 ('native-camera-proxy', r'^(JSYAiCameraProxy|JSYAiCameraUtilsProxy|Camera|AiCamera|CameraManager|resolutionConfigManager|aiCameraModule|aiCameraUtils)$'),
 ('navigation', r'^(navTo|\$jump|\$service_proxy|navToAppPage|jumpToAppPage|launchMode|multi-instance|inAnimation|outAnimation|closePage|finish|sendExitAppSignal)$'),
 ('service-endpoints', r'^(falcon://.*|.*points-service$|.*record-service$|.*parentcontrol-service$)$'),
 ('lifecycle', r'^(onLaunch|onShow|onHide|onLoad|onUnload|onDestroy|onNewOptions|beforeVueInstantiate|pageShowing|pageHidden|created|mounted|beforeDestroy|render|staticRenderFns)$'),
 ('feature-ids', r'^feature_[a-z_]+$'),
 ('http-bridge', r'^(httpbridge|HttpBridge|getHttpBridgeManager|httpBridge|baseUrl|method|url|timeout|useCookies|isOpenApi|stringify|POST|GET|params|fe log request: )$'),
 ('themes', r'^theme-.*$'),
]
km = []
for cname, pat in cats:
    rx = re.compile(pat)
    hit = collections.OrderedDict()
    for m, v in sorted(at.items()):
        found = sorted(set(a for a in v['atoms'] if rx.match(a)))
        if found: hit[m] = found
    km.append('== %s ==' % cname)
    for m, found in hit.items():
        km.append('  %s (%d): %s' % (m, len(found), ', '.join(found)))
    km.append('')
open(os.path.join(HERE, 'kw_matrix.txt'), 'w', encoding='utf-8').write('\n'.join(km) + '\n')

# stats
modstats = {}
for m, v in sorted(at.items()):
    modstats[m] = {'atoms': v['atom_count'], 'wide': len(v['wide']), 'file_size': v['file_size'],
                   'outdeg': dg['outdeg'].get(m, 0), 'indeg': dg['indeg'].get(m, 0)}
stats = {
    'appid': man['appid'], 'appName': man['appName'], 'version': man['version'], 'otaVersion': man['meta']['otaVersion'],
    'amr': {'file': '8001699004677776.amr', 'bytes': len(amr_bytes), 'sha256': sha256b(amr_bytes), 'md5': md5b(amr_bytes)},
    'zip_entries': len(names), 'kinds': dict(kinds), 'bytes_by_kind': dict(bytes_by_kind), 'uncompressed_bytes': total_uncompressed,
    'cert': {'entries': len(cert), 'matched': cert_ok, 'mismatched': len(cert_bad), 'missing': len(cert_missing),
             'uncovered': uncovered, 'size_sum': sum(v['size'] for v in cert.values())},
    'js': {'modules': len(at), 'atoms': sum(v['atom_count'] for v in at.values()), 'wide_atoms': sum(len(v['wide']) for v in at.values()),
           'js_bin_bytes': sum(v['file_size'] for v in at.values()), 'edges': dg['edges'], 'roots': dg['roots'], 'unresolved': dg['unresolved']},
    'images': {'disk': img['disk_images'], 'referenced': img['referenced_unique'], 'unreferenced': len(unref), 'bytes': img['disk_bytes'],
               'modules_with_refs': img['modules_with_refs']},
    'ui_wide': {'total': sum(len(v['wide']) for v in at.values()), 'modules': sum(1 for v in at.values() if v['wide'])},
    'modules': modstats,
    'native': {k: {'bytes': v['size'], 'sha256': v['sha256'], 'md5': v['md5'], 'soname': v['soname'], 'needed': len(v['needed']),
                    'dynsym': v['summary']['dynsym'], 'exported': v['summary']['exported'], 'exported_func': v['summary']['exported_func'],
                    'imported': v['summary']['imported'], 'js_classes': v['summary']['js_classes'], 'js_methods': v['summary']['js_methods'],
                    'jsapi': v['jsapi'], 'rpath_segments': v['rpath_segments']} for k, v in elf.items()},
}
json.dump(stats, open(os.path.join(HERE, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('audit ok=%d bad=%d missing=%d uncovered=%s' % (cert_ok, len(cert_bad), len(cert_missing), uncovered))
print('images disk=%d ref=%d missing=%d unref=%d' % (len(disk), img['referenced_unique'], len(missing), len(unref)))
print('ui wide total=%d' % sum(len(v['wide']) for v in at.values()))
print('modules=%d atoms=%d edges=%d' % (len(at), stats['js']['atoms'], dg['edges']))
