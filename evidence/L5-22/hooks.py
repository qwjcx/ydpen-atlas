#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hooks.py — 从 atom_tables.json 计算生命周期钩子矩阵（模块级）与页面入口钩子。"""
import os, json, collections

HERE = os.path.dirname(os.path.abspath(__file__))
at = json.load(open(os.path.join(HERE, 'atom_tables.json'), encoding='utf-8'))
pages = json.load(open(os.path.join(HERE, 'pages.json'), encoding='utf-8'))['pages']
HOOKS = ['onLaunch', 'beforeVueInstantiate', 'onNewOptions', 'onLoad', 'onShow', 'onHide', 'onUnload', 'onDestroy',
         'created', 'mounted', 'beforeDestroy', 'beforeCreate', 'beforeMount', 'updated', 'activated', 'deactivated',
         'pageShowing', 'pageHidden', 'watch', 'computed', 'methods', 'mixins', 'render', 'staticRenderFns']
counts = {h: [f for f, v in at.items() if h in v['atoms']] for h in HOOKS}
page_hooks = []
for p in pages:
    v = at.get(p['entry'], {})
    page_hooks.append({'entry': p['entry'], 'path': p['path'], 'hooks': [h for h in HOOKS if h in v.get('atoms', [])]})
out = {'counts': {h: len(v) for h, v in counts.items()}, 'modules': counts, 'pages': page_hooks}
json.dump(out, open(os.path.join(HERE, 'hook_matrix.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out['counts'], ensure_ascii=False))
print('pages', len(page_hooks))
