#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""07_nav_probe.py <atoms.json> <out_json> — 跨应用导航（falcon://）、jsapi 访问形态、页面生命周期 atom。"""
import sys, json, re
d = json.load(open(sys.argv[1], encoding='utf-8'))
res = {'falcon_uris': {}, 'nav_atoms': {}, 'jsapi_ctx': {}, 'lifecycle': {}}
for k, v in d.items():
    a = v['atoms']
    uri = sorted(set(s for s in a if 'falcon://' in s))
    if uri: res['falcon_uris'][k] = uri
    nav = [s for s in a if s in ('navTo','navBack','redirectTo','navigateTo','launchMode','closedOnLogin','multi-instance','switchTab','reLaunch')]
    if nav: res['nav_atoms'][k] = sorted(set(nav))
    for i, s in enumerate(a):
        if s == 'jsapi': res['jsapi_ctx'].setdefault(k, []).append(a[max(0,i-6):i+10])
    hooks = [s for s in a if s in ('onLoad','onShow','onHide','onUnload','onReady','onNewOptions','created','mounted','beforeVueInstantiate')]
    if hooks: res['lifecycle'][k] = sorted(set(hooks))
json.dump(res, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('--- falcon uris'); [print('  ', k, v) for k, v in res['falcon_uris'].items()]
print('--- nav atoms files', len(res['nav_atoms'])); [print('  ', k, v) for k, v in list(res['nav_atoms'].items())[:40]]
print('--- jsapi ctx'); [print('  ', k, c) for k, cc in res['jsapi_ctx'].items() for c in cc]
print('--- lifecycle files', len(res['lifecycle'])); [print('  ', k, v) for k, v in res['lifecycle'].items() if any(h in ('onLaunch','beforeVueInstantiate','onUnload','onNewOptions') for h in v)][:40]