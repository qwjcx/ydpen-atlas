#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""05_bridge.py <atoms.json> <out_json> — JS 侧桥名/模块名/页面入口 atom 共现（静态）。"""
import sys, json, re, collections
d = json.load(open(sys.argv[1], encoding='utf-8'))
kws = ['requireNative', 'require(', '$falcon', 'JSCloudDiskProxy', 'JSCloudDiskShareProxy', 'clouddisk', 'cloudDisk', 'cloudDiskService', 'jsapi', 'register', 'native', 'loadModule', 'import']
res = {'kw': {}, 'modules': {}}
for kw in kws:
    hits = []
    for k, v in d.items():
        got = [a for a in v['atoms'] if kw in a]
        if got: hits.append({'file': k, 'atoms': got[:12], 'count': len(got)})
    res['kw'][kw] = hits
for k, v in d.items():
    res['modules'][k] = {'atoms': v['atom_count'], 'wide': len(v['wide']), 'version': v['version']}
json.dump(res, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for kw in kws:
    print('=== KW', kw, 'files', len(res['kw'][kw]))
    for h in res['kw'][kw][:14]: print('   %-55s %s' % (h['file'], h['atoms'][:8]))
for k in ['services/cloudDiskService.js.bin','cloudDiskManager-4a661aa1.js.bin','cloudDiskServiceManager-1f975544.js.bin','cloudDiskShareManager-35afca5c.js.bin','globalManager-842ef7f6.js.bin','cloudDiskCommonUtils-1eb70079.js.bin','systemInfoManager-7da3fe4d.js.bin','wifiManager-bb9a0645.js.bin','providers/mediaPlayerListProvider.js.bin']:
    print('=====', k, d[k]['atom_count']); print(' | '.join(d[k]['atoms'][:140]))