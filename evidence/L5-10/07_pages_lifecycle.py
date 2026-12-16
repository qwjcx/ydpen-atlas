#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""07_pages_lifecycle.py <02_atoms.json> <out_json> — 页面路由、生命周期钩子、渲染与 UI 字面量、服务模块 atom 全表。"""
import sys, json, re
atoms = json.load(open(sys.argv[1], encoding='utf-8'))
outp = sys.argv[2]
app = atoms['app.js.bin']['atoms']
pages = [a for a in app if re.match(r'^pages/.+\.(js|vue)$', a)]
APP_HOOKS = ['onLaunch', 'onShow', 'onHide', 'onDestroy', 'onError', 'onNewOptions']
PAGE_HOOKS = ['onLoad', 'onShow', 'onHide', 'onUnload', 'onNewOptions']
VUE = ['render', 'staticRenderFns', '_scopeId', '_withStripped', 'created', 'mounted', 'beforeDestroy', 'updated', 'methods', 'computed', 'watch']
SERVICE = ['onCreate', 'onNewOptions', 'onDestroy', 'onConnected', 'onDisconnected', 'onCommand', 'sendMessage', 'hasConnection', 'hasProvider', 'finish']
FRAMEWORK = ['$falcon', 'Page', 'App', 'Service', '$service_proxy', 'navTo', 'navToApp', 'navToPage', '$app', '$page', 'setRootComponent', 'getApp']
def hits(names, a): return [x for x in names if x in a]
mods = {}
for f, v in atoms.items():
    A = v['atoms']
    mods[f] = {'atom_count': v['atom_count'], 'wide_count': len(v['wide']), 'table_end': v['table_end'], 'file_size': v['file_size'],
               'has_falcon': '$falcon' in A, 'hooks': {'app': hits(APP_HOOKS, A), 'page': hits(PAGE_HOOKS, A), 'vue': hits(VUE, A), 'service': hits(SERVICE, A)},
               'framework_atoms': hits(FRAMEWORK, A)}
svc = atoms['services/record-service.js.bin']['atoms']
actions_set = set(['startRecord','stopRecord','isContinueSaved','saveAudioFileName','setThresholdScore','setAccent','startCapt','stopCapt','wordScore','badwordsSent','getCaptServiceState','getServiceState','getModelLoadState','setUseYDOnlineCAPT','closeOnlineasr','getShortAsrOneTime','queryResourceDetail','setSpeechParam','setSpeechAsrTransParam','setSpeechXunfeiAsrTransParam','setUseYDOnlineASR','breakStreamResult','startSpeech','stopSpeech','startSpeechService','stopSpeechService','startSpeechAsrTrans','startAsrTrans','startSpeechXunfeiAsrTrans','sendSpeechTextData','writelogtofile','getLongServiceState','getAsrTransServiceState','getShortServiceState','speechFeedback','setPoemReciteAccent','setPoemReciteAppKeyAndSecret','startPoemRecite','stopPoemRecite','resetSelfWkpCount','startRemoteWkp','stopRemoteWkp','setSpeechInfo'])
events = [a for a in svc if a not in actions_set and (a.endswith('Changed') or a.endswith('Result') or a.endswith('Status') or a == 'selfWkpCount')]
actions = ['startRecord','stopRecord','isContinueSaved','saveAudioFileName','setThresholdScore','setAccent','startCapt','stopCapt','wordScore','badwordsSent',
           'getCaptServiceState','getServiceState','getModelLoadState','setUseYDOnlineCAPT','closeOnlineasr','getShortAsrOneTime','queryResourceDetail',
           'setSpeechParam','setSpeechAsrTransParam','setSpeechXunfeiAsrTransParam','setUseYDOnlineASR','breakStreamResult','startSpeech','stopSpeech',
           'startSpeechService','stopSpeechService','startSpeechAsrTrans','startAsrTrans','startSpeechXunfeiAsrTrans','sendSpeechTextData',
           'writelogtofile','getLongServiceState','getAsrTransServiceState','getShortServiceState','speechFeedback',
           'setPoemReciteAccent','setPoemReciteAppKeyAndSecret','startPoemRecite','stopPoemRecite','resetSelfWkpCount','startRemoteWkp','stopRemoteWkp','setSpeechInfo']
ui_literals = [a for a in sum([v['atoms'] for v in atoms.values()], []) if re.search(r'[A-Za-z]{2,}\s+[A-Za-z]', a) and not a.startswith('pages/') and not a.startswith('src/')]
res = {
 'modules': mods,
 'pages': pages,
 'page_count': len(pages),
 'routes': [{'route': p, 'basename': p.split('/')[-1].split('.')[0]} for p in pages],
 'page_module_map_inferred': {'pages/index/index.js': 'index.js.bin', 'pages/page/page.vue': 'page.js.bin'},
 'app_js_pages_block_atoms': [a for a in app if a in ('pages/index/index.js', 'pages/page/page.vue', 'record-service', 'record_service', '2.8.10', '4.8.6', 'isSingleJsBundle', '__AppClazz', '__loadModuleDefault', '__pages')],
 'service_module': {'file': 'services/record-service.js.bin', 'atoms': svc,
                    'events': events, 'actions_present': [x for x in actions if x in svc], 'actions_absent': [x for x in actions if x not in svc],
                    'manager_getters': [x for x in svc if x.startswith('get') and x.endswith('Manager')],
                    'log_literals': [a for a in svc if ('record' in a or 'record-service' in a) and ' ' in a]},
 'ui': {'wide_atoms_total': sum(len(v['wide']) for v in atoms.values()),
        'literal_strings_with_spaces': ui_literals,
        'style_literals': [a for a in atoms['page.js.bin']['atoms'] if a.startswith('#') or a.endswith('px')],
        'scope_ids': sorted(set(a for f in atoms for a in atoms[f]['atoms'] if a.startswith('data-v-'))),
        'template_origin_files': sorted(set(a for f in atoms for a in atoms[f]['atoms'] if a.startswith('src/'))),
        'render_modules': [f for f, v in atoms.items() if 'render' in v['atoms'] and 'staticRenderFns' in v['atoms']]},
 'app_service_proxy_atom_present': any('$service_proxy' in v['atoms'] for v in atoms.values()),
}
json.dump(res, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('pages', pages)
print('modules', {k: (v['atom_count'], v['hooks']) for k, v in mods.items()})
print('service events', len(events), events)
print('actions present', len(res['service_module']['actions_present']), 'absent', res['service_module']['actions_absent'])
print('ui wide', res['ui']['wide_atoms_total'], 'literals', ui_literals, 'scope', res['ui']['scope_ids'], 'render', res['ui']['render_modules'])
print('app_service_proxy_atom_present', res['app_service_proxy_atom_present'])