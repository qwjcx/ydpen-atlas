#!/usr/bin/env python3
"""L5-33 拼读 JSAPI / service-proxy / token / cross-app id extraction from atom_tables.json.
Usage: python3 extract_api.py <evidence_dir_with_atom_tables.json>
Writes jsapi_usage.json and cross_app_ids.json (no network, no raw binaries)."""
import json, sys, os, re, collections
ev = sys.argv[1]
at = json.load(open(os.path.join(ev, 'atom_tables.json'), encoding='utf-8'))

GETTER_RE = re.compile(r'^get[A-Z][A-Za-z0-9]*Manager$')
TOKEN_RE = re.compile(r'[A-Za-z0-9_]+Token$')
APPID_RE = re.compile(r'(8001|8002|8080)\d{12}')

def ctx_of(al, idx, before=1, after=5):
    return al[max(0, idx - before): idx + after]

out = {'modules': {}, 'getters_all': [], 'proxies_all': [], 'tokens_all': [], 'appid_ids_all': []}
getters_all = set(); proxies_all = collections.defaultdict(set); tokens_all = collections.defaultdict(set); ids_all = set()
for f, v in at.items():
    al = v['atoms']; A = set(al)
    getters = sorted(a for a in A if GETTER_RE.match(a))
    # service proxy: atom '$service_proxy' -> following atoms give the service literal; also 'service_proxy' keyword
    sp_ctx = []
    for i, a in enumerate(al):
        if a == '$service_proxy':
            sp_ctx.append({'i': i, 'ctx': ctx_of(al, i, 1, 6)})
    # service literal preceded by 'pm' proxy or standalone known service names
    tokens = sorted(T for T in A if TOKEN_RE.match(T))
    ids = sorted(a for a in A if APPID_RE.fullmatch(a))
    rec = {'atoms': v['atom_count'], 'bytes': v['file_size'],
           'getters': getters, 'service_proxy_ctx': sp_ctx,
           'tokens': tokens, 'appids': ids,
           'has_falcon': '$falcon' in A, 'has_service_proxy': '$service_proxy' in A,
           'uses_on': 'on' in A, 'uses_off': 'off' in A, 'uses_offAll': 'offAll' in A,
           'uses_emit': '$emit' in A, 'uses_finish': ('finish' in A and '$app' in A),
           'nav_like': sorted(a for a in A if a in ('navTo','navigateTo','redirectTo','switchTab','reLaunch','navigateBack','finishApp','$app','showSystemWordSpellPage'))}
    out['modules'][f] = rec
    getters_all.update(getters); tokens_all[f] = tokens; ids_all.update(ids)

out['getters_all'] = sorted(getters_all)
out['tokens_all'] = {k: v for k, v in tokens_all.items() if v}
out['appid_ids_all'] = sorted(ids_all)
# documented spellManager + services/spell atom dumps (small modules; used for the call-chain table)
for f in ('spellManager-3114ff1a.js.bin', 'services/spell.js.bin', 'globalManager-3d6cf71e.js.bin'):
    if f in at:
        out.setdefault('manager_atoms', {})[f] = at[f]['atoms']

# cross-app id constants: Constant module carries structured (id, name) pairs
pairs = []
const_name = next((f for f in at if f.startswith('Constant-')), None)
if const_name:
    ca = at[const_name]['atoms']
    for i, a in enumerate(ca):
        if APPID_RE.fullmatch(a) and i + 1 < len(ca):
            pairs.append({'appid': a, 'name': ca[i + 1], 'i': i})
seen = set(); pairs_u = []
for p in pairs:
    if p['appid'] in seen: continue
    seen.add(p['appid']); pairs_u.append(p)
json.dump({'source_module': const_name, 'pair_count': len(pairs_u), 'pairs': pairs_u,
           'distinct_ids_all_modules': len(ids_all),
           'method': 'Constant-*.js.bin atom table: 16-digit appid atom immediately followed by its name atom (structured registry pair, not adjacency heuristic)'},
          open(os.path.join(ev, 'cross_app_ids.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# service-proxy summary: literal service names adjacent to $service_proxy / 'service_proxy'
proxy_literals = collections.defaultdict(set)
for f, rec in out['modules'].items():
    for c in rec['service_proxy_ctx']:
        seq = c['ctx']
        for a in seq:
            if a in ('pm', 'spell', 'logmanager', 'brightness', 'buttonEvent', 'systemInfo', 'soundPlayer', 'record', 'mediaplayer'):
                proxy_literals[f].add(a)
out['proxy_literals_by_module'] = {k: sorted(v) for k, v in proxy_literals.items()}
json.dump(out, open(os.path.join(ev, 'jsapi_usage.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('modules', len(out['modules']), 'getters', out['getters_all'], 'pairs', len(pairs_u), 'ids', len(ids_all))
for f, rec in out['modules'].items():
    print(' ', f, 'getters=', rec['getters'], 'tokens=', rec['tokens'], 'proxy=', rec['service_proxy_ctx'][:2], 'nav=', rec['nav_like'])
print('const pairs head', pairs_u[:8])
