#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stats_atoms.py - L5-16: atom keyword -> module matrices and counts. Use: python stats_atoms.py <atom_tables.json> <out_dir>"""
import json,sys,os,re,collections
a=json.load(open(sys.argv[1],encoding='utf-8'))
od=sys.argv[2]
def mods(kw): return [fn for fn,v in a.items() if kw in v['atoms']]
def short(fn): return fn[:-7] if fn.endswith('.js.bin') else fn
hooks=['created','mounted','beforeCreate','beforeMount','beforeDestroy','beforeUpdate','updated','activated','deactivated','destroyed','render','staticRenderFns','_compiled','_withStripped','_scopeId','__file','__KEYFRAMES','watch','computed','methods','mixins','props','data','components','onLoad','onNewOptions','onShow','onHide','onUnload','onLaunch','onDestroy','beforeVueInstantiate','onChangeLocale','loadRootPage','isApolloFrame','useDefaultBasePageClass','$falcon','$app','$page','$root','$refs','$emit','$nextTick','$service_proxy','navTo','finish','launchMode','isSingleJsBundle','__pages','__AppClazz','__loadModuleDefault','Page','App','Service','$options']
lines=[]
for kw in hooks:
    mm=mods(kw)
    lines.append('%-24s %d  %s' % (kw, len(mm), ', '.join(short(x) for x in mm)))
open(os.path.join(od,'hooks_matrix.txt'),'w',encoding='utf-8').write('\n'.join(lines)+'\n')
print('\n'.join(lines))
# vue sources / scopeIds
src=set(); scope=set(); keyf=set()
for fn,v in a.items():
    for x in v['atoms']:
        if x.endswith('.vue'): src.add(x)
        m=re.search(r'data-v-[0-9a-f]{8}', x)
        if m: scope.add(m.group(0))
        if 'anim-in' in x or 'anim-out' in x: keyf.add(x)
vl=['vue source strings (%d):' % len(src)]
for s in sorted(src): vl.append('  '+s)
vl.append('scopeIds (%d): %s' % (len(scope), ', '.join(sorted(scope))))
vl.append('render modules: %s' % ', '.join(sorted(short(x) for x in mods('render'))))
vl.append('staticRenderFns modules: %s' % ', '.join(sorted(short(x) for x in mods('staticRenderFns'))))
comp=[x for x in a if '_compiled' in a[x]['atoms']]
vl.append('_compiled modules: %s' % ', '.join(sorted(short(x) for x in comp)))
open(os.path.join(od,'vue_stats.txt'),'w',encoding='utf-8').write('\n'.join(vl)+'\n')
print(); print('\n'.join(vl))
# native methods matrix
native=['queryScanTypeResult','queryFirstResult','querySubResult','startWebScoket','stopWebScoket','sendQuestion','requestOnlineTTS','clearTTSFiles','feedback','onScanTypeResultFinished','onFirstQueryResultFinished','onSubQueryResultFinished','onWebSocketResultFinished','onTtsResultFinished','onFeedbackFinished','OnGCCollect','getUniversalScanManager']
nl=['native API atom -> JS modules:']
for kw in native:
    mm=mods(kw)
    nl.append('%-32s %d  %s' % (kw, len(mm), ', '.join(short(x) for x in mm)))
open(os.path.join(od,'native_methods_matrix.txt'),'w',encoding='utf-8').write('\n'.join(nl)+'\n')
print(); print('\n'.join(nl))
# events / rlogs
ev=['rlogs','logSpy','scansearch_innerquestion_click','scansearch_','onScanTypeResultFinished','onFirstQueryResultFinished','onSubQueryResultFinished','onWebSocketResultFinished','onTtsResultFinished','onFeedbackFinished']
el=['events/log atoms -> JS modules:']
for kw in ev:
    mm=mods(kw)
    el.append('%-36s %d  %s' % (kw, len(mm), ', '.join(short(x) for x in mm)))
open(os.path.join(od,'events_matrix.txt'),'w',encoding='utf-8').write('\n'.join(el)+'\n')
print(); print('\n'.join(el))