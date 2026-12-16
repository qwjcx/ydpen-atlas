#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""18_pages.py <atoms.json> <elf.json> <out_json> — 页面路由表（app.js.bin pages 原子序列）、主题变体、生命周期 atom。"""
import sys, json, re
d = json.load(open(sys.argv[1], encoding='utf-8'))
elf = json.load(open(sys.argv[2], encoding='utf-8'))
js = [v for k, v in elf.items() if 'libjsapi_clouddisk' in k][0]
methods = sorted(set(m for ms in js['jsapi'].values() for m in ms))
app = d['app.js.bin']['atoms']
nodes = set(k[:-7] for k in d)  # 去 .bin → 去 .js? 保持全名
names = set(k[:-7] for k in d) | set(k[:-11] for k in d)
pages = []
for i, s in enumerate(app):
    if s.startswith('pages/') and (s.endswith('.js') or s.endswith('.vue')):
        nm = None
        if i + 1 < len(app) and not app[i+1].startswith('pages'):
            c = app[i+1]
            if c in names and c not in ('pages',): nm = c
        if nm is None: nm = s.split('/')[-1].rsplit('.', 1)[0]
        pages.append({'route': s, 'module': nm})
res = {'routes': pages, 'modules': {}}
for p in pages:
    k = p['module'] + '.js.bin'
    if k not in d:
        p['missing_module_file'] = True; continue
    a = d[k]['atoms']
    refs = sorted(set(x[2:-3] for x in a if x.startswith('./') and x.endswith('.js')))
    themes = sorted(set(x for x in a if x.startswith('theme-')))
    hooks = sorted(set(x for x in a if x in ('Page','onLoad','onShow','onHide','onUnload','onNewOptions','mounted','created','onReady')))
    jm = [x for x in sorted(set(methods)) if x in a]
    res['modules'][p['module']] = {'atoms': d[k]['atom_count'], 'wide': len(d[k]['wide']), 'refs': refs, 'themes': themes, 'hooks': hooks, 'jsapi_atoms': jm}
json.dump(res, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('routes', len(pages))
for p in pages: print('  %-58s -> %s' % (p['route'], p['module']))
for nm, v in res['modules'].items(): print('=== %s atoms=%d wide=%d hooks=%s themes=%s' % (nm, v['atoms'], v['wide'], v['hooks'], v['themes'])); print('    refs:', ', '.join(r for r in v['refs'] if not r.startswith(('Button','ToolButton','BaseToolIcon')))[:600]); print('    jsapi_atoms:', len(v['jsapi_atoms']))