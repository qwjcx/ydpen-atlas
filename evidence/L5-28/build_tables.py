#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Derived tables: JSAPI method table, bridge usage, Constant appid pairs, navigation literals."""
import os, re, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
at = json.load(open(os.path.join(HERE, 'atom_tables.json'), encoding='utf-8'))
elf = json.load(open(os.path.join(HERE, 'elf_report.json'), encoding='utf-8'))
def mods_with(atom): return sorted(m for m, v in at.items() if atom in v['atoms'])
# --- JSAPI method table (libjsapi classes) + init exports
jsapi = {}
for lib, v in elf.items():
    for cls, methods in v.get('jsapi', {}).items():
        rows = []
        for mm in methods:
            rows.append({'method': mm, 'js_modules': mods_with(mm)})
        jsapi[cls] = rows
init_exports = [s for lib, v in elf.items() for s in v.get('exported_named', []) if 'module_init' in s['name'] or 'custom_init' in s['name'] or s['name'].endswith('_proxys')]
json.dump({'classes': jsapi, 'init_exports': init_exports},
          open(os.path.join(HERE, 'jsapi_methods.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for cls, rows in jsapi.items():
    cb = [r for r in rows if re.match(r'^on[A-Z]', r['method'])]
    print(cls, 'total', len(rows), 'callbacks', len(cb), 'callable', len(rows) - len(cb))
    hit = [r['method'] for r in rows if r['js_modules']]
    print('  with JS atom hit', len(hit), hit)
# --- bridge usage
wrapper = at.get('textbookManager-2352741a.js.bin', {}).get('atoms', [])
bridge = {
 'wrapper_module': 'textbookManager-2352741a.js.bin',
 'wrapper_atoms': wrapper,
 'getTextbookManager_modules': [m for m in mods_with('getTextbookManager')],
 'textbook_atom_modules': mods_with('textbook'),
 'service_proxy_modules': [m for m, v in at.items() if any('service_proxy' in a for a in v['atoms'])],
 'jsapi_atom_modules': mods_with('jsapi'),
}
json.dump(bridge, open(os.path.join(HERE, 'bridge_table.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('getTextbookManager modules', len(bridge['getTextbookManager_modules']), 'textbook atom modules', len(bridge['textbook_atom_modules']), 'service_proxy', len(bridge['service_proxy_modules']))
# --- Constant pairs
c = at['Constant-84bdf75f.js.bin']['atoms']
pairs = []
for i, a in enumerate(c):
    if re.fullmatch(r'\d{16}', a) and i + 1 < len(c): pairs.append({'appid': a, 'name': c[i + 1]})
json.dump({'count': len(pairs), 'pairs': pairs}, open(os.path.join(HERE, 'constant_appids.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('constant appid pairs', len(pairs))
# --- navigation literals
nav = {}
for m, v in at.items():
    a = v['atoms']; hits = []
    for i, x in enumerate(a):
        if x.startswith('falcon://') or x in ('navTo', 'navBack', '$npage', '$page', 'launchMode'):
            hits.append({'atom': x, 'ctx': a[max(0, i - 6):i + 8]})
    if hits: nav[m] = hits
json.dump(nav, open(os.path.join(HERE, 'nav_targets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('nav modules', len(nav))
