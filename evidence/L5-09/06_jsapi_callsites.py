#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""06_jsapi_callsites.py <atoms.json> <elf.json> <out_json> — JS atom 与 .so JSAPI 方法名共现；native 桥调用点（静态）。"""
import sys, json, re, collections
atoms = json.load(open(sys.argv[1], encoding='utf-8'))
elf = json.load(open(sys.argv[2], encoding='utf-8'))
js = [v for k, v in elf.items() if 'libjsapi_clouddisk' in k][0]
methods = {}
for cls, ms in js['jsapi'].items():
    for m in ms: methods.setdefault(m, []).append(cls)
res = {'jsapi_methods': len(methods), 'hits': {}, 'unmatched_files': []}
for m in sorted(methods):
    hs = []
    for k, v in atoms.items():
        if m in v['atoms']: hs.append(k)
    if hs: res['hits'][m] = hs
hitfiles = collections.Counter()
for m, hs in res['hits'].items():
    for h in hs: hitfiles[h] += 1
res['files_by_hits'] = hitfiles.most_common()
# atoms adjacent to jsapi / $falcon usage in a few entry modules
def ctx(fname, kw):
    out = []
    a = atoms[fname]['atoms']
    for i, s in enumerate(a):
        if kw in s: out.append(a[max(0,i-4):i+8])
    return out
res['ctx_falcon'] = {k: ctx(k, '$falcon')[:4] for k in atoms if any('$falcon' in a for a in atoms[k]['atoms']) and k in ('services/cloudDiskService.js.bin','cloudDiskServiceManager-1f975544.js.bin','cloudDiskCommonUtils-1eb70079.js.bin','userCenterManager-35f48c24.js.bin','downloadTaskPage-ccd2b3ed.js.bin','myCloudDiskOnlineAndLocalPage-a9e81b0c.js.bin','mediaPlayerManager-acf96db9.js.bin')}
res['jsapi_atoms'] = {k: [a for a in atoms[k]['atoms'] if a in ('jsapi','nativeOn','$service_proxy','Service','packageToken','execSel')] for k in atoms if any(a in atoms[k]['atoms'] for a in ('jsapi','$service_proxy'))}
json.dump(res, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('JSAPI methods', len(methods), 'matched in JS atoms', len(res['hits']))
for m, hs in sorted(res['hits'].items(), key=lambda x: -len(x[1]))[:60]: print('  %-52s %d %s' % (m, len(hs), [h[:-7] for h in hs][:4]))
print('--- files by hits'); [print('  ', k, n) for k, n in hitfiles.most_common(25)]
print('--- ctx_falcon'); [print('  ', k, '::', c) for k, cc in res['ctx_falcon'].items() for c in cc]
print('--- jsapi/service atoms'); [print('  ', k, v) for k, v in res['jsapi_atoms'].items() if any(x in ('jsapi','$service_proxy') for x in v)]