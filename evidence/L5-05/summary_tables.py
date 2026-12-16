#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-05 summary_tables.py - 汇总模块表 / 钩子矩阵 / JSAPI 桥调用点 / UI 宽 atom / 资源引用。
用法: summary_tables.py <atoms.json> <pkg_root> <elf_report.json> <out_stats.json> <out_tables.txt>"""
import sys, json, os, re, collections, hashlib

at = json.load(open(sys.argv[1], encoding='utf-8'))
root = sys.argv[2]
elf = json.load(open(sys.argv[3], encoding='utf-8-sig'))
stats_out, tables_out = sys.argv[4], sys.argv[5]

dep = {}
for k, v in at.items():
    t = []
    for x in v['atoms']:
        if x.startswith('./'):
            nm = x[2:]; fn = nm + '.bin' if nm.endswith('.js') else nm
            if fn != k and fn in at: t.append(fn)
    dep[k] = sorted(set(t))
indeg = collections.Counter()
for k, t in dep.items():
    for x in t: indeg[x] += 1
mods = []
for k, v in sorted(at.items()):
    mods.append({'module': k, 'bytes': v['file_size'], 'sha256': v['sha256'], 'atoms': v['atom_count'],
                 'wide': len(v['wide']), 'out_degree': len(dep[k]), 'in_degree': indeg[k]})

hooks = ['beforeVueInstantiate','onNewOptions','onLoad','onUnload','onChangeLocale','onLaunch','onShow','onHide','onDestroy',
         'created','mounted','beforeCreate','beforeMount','beforeDestroy','render','staticRenderFns','watch','computed','methods','mixins',
         'pageShowing','pageHidden','loadRootPage','onRedo','onUpdate','initObserver']
hook_matrix = {}
for h in hooks:
    ms = sorted(k[:-7] for k, v in at.items() if h in v['atoms'])
    if ms: hook_matrix[h] = ms
bridge_keys = ['appStoreIndependent','getAppStoreManager','getAppStatus','getSystemAppList','deleteUpdatingApp','addUpdatingApp',
  'setAppUpdateIsReady','getAppUpdateIsReady','hasAppsUpdatting','setAppUpdate','getIsAppUpdate','reportAppList','onResetApp',
  'getOpenFromUpdatePage','setOpenFromUpdatePage','getNotUnInstallAppList','getRequestCloudAppList','getApolloAppManageList',
  'getAppStoreCategoryList','getAppStoreCategoryAppList','getAppStorePushUpdateInfo','getAppDownloadApplyList',
  'onRequestAppDownloadAuthority','onRequestDownloadApply','onRequestAppDownloadApplyList','onNoticeHomeIconChanged',
  'setAppUpdateSwitch','setCurrentPage','getCurrentPage','onNotifyCloudAppList','cloudAppsListInfo','bAppUpdateReady',
  'appStoreResetFinished','packageToken','pmToken','onOperationChanged','onOperationChangedByAppId','onAppStateChanged',
  'onControlNotify','onHasNewAppsPush','onAppApplyMsg','appDownloadAuthorityChanged','onHasPersonTutorNews','$service_proxy']
bridge = {}
for h in bridge_keys:
    ms = sorted(set(k[:-7] for k, v in at.items() if h in v['atoms']))
    if ms: bridge[h] = ms
events = {}
for h in ['EVT_DOWNLOAD_PERCENT_CHANGE','EVT_DOWNLOAD_DONE','EVT_DOWNLOAD_ERROR','EVT_DOWNLOAD_PAUSED','EVT_INSTALLING','EVT_INSTALL_SUCCESS','EVT_INSTALL_ERROR','DL_SUCCESS','DL_ERROR','DL_PAUSED','DL_ABORTED','DL_REASON_PAUSE_NETWORK_BROKEN','DL_REASON_PAUSE_INSUFFICIENT_SPACE']:
    ms = sorted(set(k[:-7] for k, v in at.items() if h in v['atoms']))
    if ms: events[h] = ms
widths = {k[:-7]: v['wide'] for k, v in sorted(at.items()) if v['wide']}

imgs = {}
for k, v in at.items():
    for a in v['atoms']:
        if a.startswith('images/') and a.endswith('.png'): imgs.setdefault(a, []).append(k[:-7])
disk_imgs = sorted('images/' + f for f in os.listdir(os.path.join(root, 'images')) if f.endswith('.png'))
id_atoms = collections.defaultdict(list)
for k, v in at.items():
    for a in v['atoms']:
        if re.fullmatch(r'8\d{15}', a): id_atoms[a].append(k[:-7])
src_modules = collections.defaultdict(list)
for k, v in at.items():
    for a in v['atoms']:
        if a.startswith('src/') and a.endswith(('.vue', '.js')): src_modules[a].append(k[:-7])
scope = {}
for k, v in at.items():
    s = set()
    for a in v['atoms']: s.update(re.findall(r'data-v-[0-9a-f]+', a))
    if s: scope[k[:-7]] = sorted(s)

elf_sum = {}
for p, r in elf.items():
    nm = os.path.basename(p)
    elf_sum[nm] = {'bytes': r['size'], 'sha256': r['sha256'], 'summary': r['summary'],
                   'soname': r['soname'], 'needed_count': len(r['needed']), 'needed_first12': r['needed'][:12],
                   'jsapi': r['jsapi']}
stats = {
  'js_modules': len(at), 'js_atoms_total': sum(v['atom_count'] for v in at.values()),
  'js_wide_total': sum(len(v['wide']) for v in at.values()), 'wide_modules': len([1 for v in at.values() if v['wide']]),
  'require_edges': sum(len(t) for t in dep.values()), 'roots': sorted(k for k in at if indeg[k] == 0),
  'modules': mods, 'hook_counts': {k: len(v) for k, v in hook_matrix.items()},
  'images_disk': len(disk_imgs), 'images_referenced_unique': len(imgs),
  'images_unreferenced': sorted(set(disk_imgs) - set(imgs)), 'images_missing_on_disk': sorted(set(imgs) - set(disk_imgs)),
  'appid_atoms_total': len(id_atoms), 'appid_atom_modules': sorted(set(m for v in id_atoms.values() for m in v)),
  'scope_id_modules': len(scope), 'scope_ids_unique': len(set(x for v in scope.values() for x in v)),
  'elf': elf_sum,
}
json.dump(stats, open(stats_out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'hooks': hook_matrix, 'bridge': bridge, 'events': events, 'wide_atoms_by_module': widths,
           'images_referenced': imgs, 'source_paths': src_modules, 'scope_ids': scope},
          open(os.path.join(os.path.dirname(stats_out), 'ui_bridge_matrix.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(widths, open(os.path.join(os.path.dirname(stats_out), 'ui_strings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

L = []
L.append('## module_table (module, bytes, sha256[:12], atoms, wide, out, in)')
for m in mods: L.append('%-40s %7d %s %4d %2d %2d %2d' % (m['module'], m['bytes'], m['sha256'][:12], m['atoms'], m['wide'], m['out_degree'], m['in_degree']))
L.append('')
L.append('## hooks (hook -> modules)')
for k, v in hook_matrix.items(): L.append('%-20s %2d : %s' % (k, len(v), ', '.join(v)))
L.append('')
L.append('## bridge atoms (key -> modules)')
for k, v in bridge.items(): L.append('%-32s %2d : %s' % (k, len(v), ', '.join(v)))
L.append('')
L.append('## events (event -> modules)')
for k, v in events.items(): L.append('%-32s %2d : %s' % (k, len(v), ', '.join(v)))
L.append('')
L.append('## wide atoms by module (total=%d)' % sum(len(v) for v in widths.values()))
for k, v in widths.items(): L.append('%s (%d): %s' % (k, len(v), ' | '.join(x.replace('\n', '\\n') for x in v)))
L.append('')
L.append('## images disk=%d referenced=%d unreferenced=%d missing=%d' % (len(disk_imgs), len(imgs), len(set(disk_imgs) - set(imgs)), len(set(imgs) - set(disk_imgs))))
for k in sorted(set(disk_imgs) - set(imgs)): L.append('unreferenced ' + k)
L.append('')
L.append('## appid atoms total=%d modules=%s' % (len(id_atoms), ','.join(sorted(set(m for v in id_atoms.values() for m in v)))))
L.append('## scope ids modules=%d unique=%d' % (len(scope), len(set(x for v in scope.values() for x in v))))
open(tables_out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('stats written; modules=%d atoms=%d edges=%d wide=%d edges_roots=%d' % (len(mods), stats['js_atoms_total'], stats['require_edges'], stats['js_wide_total'], len(stats['roots'])))
print('images', len(disk_imgs), len(imgs), 'unref', len(set(disk_imgs) - set(imgs)), 'scope', len(set(x for v in scope.values() for x in v)))