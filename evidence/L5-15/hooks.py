#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hooks.py - exact-atom lifecycle/option inventory across all js.bin modules.
Usage: python3 hooks.py <atom_tables.json> <hooks.json>"""
import json, sys
a = json.load(open(sys.argv[1], encoding='utf-8'))
names = ['App','Page','beforeVueInstantiate','onNewOptions','onShow','onHide','onLoad','onUnload','onLaunch',
         'onDestroy','pageShowing','pageHidden','created','mounted','beforeDestroy','render',
         'staticRenderFns','_scopeId','watch','computed','methods','mixins','__file','launchMode',
         '__AppClazz','__loadModuleDefault','__pages','loadRootPage','useDefaultBasePageClass']
out = {}
for h in names:
    ms = sorted(k for k,v in a.items() if h in v['atoms'])
    out[h] = dict(count=len(ms), modules=[m[:-7] for m in ms])
json.dump(out, open(sys.argv[2],'w',encoding='utf-8'), ensure_ascii=False, indent=1)
for h in names:
    print('%-24s %3d %s' % (h, out[h]['count'], ', '.join(out[h]['modules']) if out[h]['count'] <= 14 else ''))
