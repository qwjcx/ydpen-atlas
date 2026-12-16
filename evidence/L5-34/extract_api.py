#!/usr/bin/env python3
"""L5-34 JSAPI usage extraction: intersect app QuickJS atoms with L4 JSAPI tables.
Usage: python3 extract_api.py [evidence_dir]
Inputs: atom_tables.json, api_candidates.json, native_jsapi.json (same dir);
        ../L4-01/core_members.tsv, ../L4-02/raw/methods_elf_jsapi.json
Outputs: jsapi_usage.json, cross_app_ids.json
"""
import os, sys, json, re, collections

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else HERE
at = json.load(open(os.path.join(OUT, 'atom_tables.json'), encoding='utf-8'))['files']
apis = json.load(open(os.path.join(OUT, 'api_candidates.json'), encoding='utf-8'))
atom_files = collections.defaultdict(set)
for f, v in at.items():
    for a in v['atoms']:
        atom_files[a].add(f)

# ---- load JSAPI member tables from L4-01 / L4-02 ----
classes = collections.OrderedDict()
core_path = os.path.join(HERE, '..', 'L4-01', 'core_members.tsv')
with open(core_path, encoding='utf-8') as fh:
    header = fh.readline().rstrip('\n').split('\t')
    idx = {k: i for i, k in enumerate(header)}
    for line in fh:
        p = line.rstrip('\n').split('\t')
        if len(p) < len(header): continue
        cls, kind, member = p[idx['class']], p[idx['kind']], p[idx['member']]
        if kind == 'other': continue
        d = classes.setdefault(cls, {'source': 'L4-01 core_members.tsv', 'methods': {}})
        d['methods'][member] = kind
sec_path = os.path.join(HERE, '..', 'L4-02', 'raw', 'methods_elf_jsapi.json')
sec = json.load(open(sec_path, encoding='utf-8'))
for key, val in sec.items():
    for cls, members in val.get('classes', {}).items():
        d = classes.setdefault(cls, {'source': 'L4-02 methods_elf_jsapi.json', 'methods': {}})
        for m in members:
            d['methods'].setdefault(m, 'method')
nat_path = os.path.join(OUT, 'native_jsapi.json')
if os.path.isfile(nat_path):
    nat = json.load(open(nat_path, encoding='utf-8'))
    for fn, api in nat.get('preset', {}).items():
        for cls, members in api.items():
            d = classes.setdefault(cls, {'source': 'L5-34 native_jsapi.json (' + fn + ')', 'methods': {}})
            for m in members:
                d['methods'].setdefault(m, 'native-export')

COMMON = {'get','set','open','close','start','stop','play','pause','resume','reset','clear','read','write','on','off','emit','call','init','save','load','add','remove','show','hide','update','send','copy','exit','quit','run','put','post','getAll','setAll','has','is','size','check','test','download','upload','print','log','destroy','create','reload','refresh','finish','cancel','confirm','back','next','prev','focus','blur','enable','disable','bind','unbind','connect','disconnect','select','search','filter','sort','value','name','data','type','state','status','result','error','progress','list','info','version','theme','page','openPage','closePage'}

usage = {}; class_hits = 0; method_hits = 0; strong_method_hits = 0
for cls, d in classes.items():
    present = {}
    for m, kind in d['methods'].items():
        fs = atom_files.get(m)
        if not fs: continue
        weak = (len(m) < 5) or (m in COMMON)
        present[m] = {'kind': kind, 'weak_common_name': weak, 'modules': sorted(fs)}
    if present:
        class_hits += 1; method_hits += len(present)
        strong_method_hits += sum(1 for v in present.values() if not v['weak_common_name'])
    usage[cls] = {'source': d['source'], 'methods_total': len(d['methods']), 'present_count': len(present),
                  'strong_present_count': sum(1 for v in present.values() if not v['weak_common_name']),
                  'present': dict(sorted(present.items()))}

def class_block(cls):
    if cls not in classes: return None
    return {'all_methods': sorted(classes[cls]['methods'].keys()),
            'hits': usage.get(cls, {}).get('present', {}),
            'hits_count': usage.get(cls, {}).get('present_count', 0)}

def files_for(tok):
    return sorted(atom_files.get(tok, []))

tctx = apis.get('token_contexts', {})
adb = {
    'atoms_present': {t: files_for(t) for t in ['getAdbEnable', 'setAdbEnable', 'setOtgMode', 'getOtgMode', 'tryOpenAdbClicked']},
    'class_mapping': {
        'JSystemInfoProxy': [m for m in classes.get('JSystemInfoProxy', {}).get('methods', {}) if 'Adb' in m or 'adb' in m],
        'JSTelProxy': [m for m in classes.get('JSTelProxy', {}).get('methods', {}) if 'Otg' in m or 'otg' in m],
    },
    'hits': {c: usage.get(c, {}).get('present', {}) for c in ('JSystemInfoProxy', 'JSTelProxy') if c in usage},
    'contexts': {k: tctx.get(k) for k in ('setAdbEnable', 'getAdbEnable', 'setOtgMode', 'tryOpenAdbClicked') if k in tctx},
}
bright = {
    'class': class_block('JSBrightnessProxy'),
    'manager_getter': {k: v for k, v in apis.get('manager_getters', {}).items() if 'Brightness' in k},
    'atoms_present': {t: files_for(t) for t in ['getBrightness', 'setBrightness', 'brightnessValue', 'control_luminance_adjust']},
    'contexts': {k: tctx.get(k) for k in ('getBrightness', 'setBrightness') if k in tctx},
}
wifi = {
    'class': class_block('JSWifiProxy'),
    'manager_getter': {k: v for k, v in apis.get('manager_getters', {}).items() if 'Wifi' in k},
    'contexts': {k: tctx.get(k) for k in ('getWifiManager',) if k in tctx},
}
out = {
    'summary': {'classes_total': len(classes), 'classes_with_hits': class_hits, 'method_hits_total': method_hits,
                'strong_method_hits': strong_method_hits, 'unique_atoms': len(atom_files)},
    'caveat': 'Atom-name intersection is lexical only: common short names may be false positives (weak_common_name). Class names themselves are not present in JS atoms; a hit means a method-name atom exists in that module, not that it is invoked on that proxy.',
    'classes': usage,
    'adb_switch': adb, 'brightness': bright, 'wifi': wifi,
    'manager_getters': apis.get('manager_getters', {}),
    'service_literals_present': {k: v for k, v in apis.get('service_literals_present', {}).items() if v},
}
json.dump(out, open(os.path.join(OUT, 'jsapi_usage.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- cross app id literals ----
ids = apis.get('appids', [])
neigh = collections.defaultdict(collections.Counter)
for f, v in at.items():
    al = v['atoms']
    for i, a in enumerate(al):
        if re.match(r'^[0-9]{16}$', a):
            nxt = al[i + 1] if i + 1 < len(al) else ''
            if nxt and not re.match(r'^[0-9]{16}$', nxt) and len(nxt) < 48 and re.match(r'^[A-Za-z][A-Za-z0-9_-]*$', nxt):
                neigh[a][nxt] += 1
validated = {
    '8080272425914438': {'name': 'Settings', 'basis': 'self manifest appid; conflicts C-041'},
    '8080282263329158': {'name': 'UserCenter', 'basis': 'falcon://8080282263329158/userCenter + /unloggedPage; conflicts C-041'},
    '8001650599023931': {'name': 'MediaPlayer', 'basis': 'falcon://8001650599023931/mediaPlayerService; coverage L5-02'},
    '8001657592345846': {'name': 'AppStore', 'basis': 'falcon://8001657592345846/appStore; coverage L5-05'},
    '8001671616562847': {'name': 'ParentControl', 'basis': 'falcon://8001671616562847/parentcontrol-service; coverage L5-11'},
    '8001736586947101': {'name': 'YoudaoOpenEar', 'basis': 'falcon://8001736586947101/index; coverage L5-25'},
    '8001670662488112': {'name': 'LearningCenter', 'basis': 'falcon://8001670662488112/learningCenter (route suffix; inferred)'},
    '8001691980061853': {'name': 'AlarmService', 'basis': 'falcon://8001691980061853/alarm-service (route suffix; inferred)'},
}
rows = []
for i in ids:
    rows.append({'appid': i, 'neighbor_name_candidates': [{'name': n, 'count': c} for n, c in neigh[i].most_common(4)],
                 'validated': validated.get(i)})
json.dump({'appid_literals_count': len(ids), 'validated_count': sum(1 for r in rows if r['validated']),
           'note': 'neighbor_name_candidates is an atom-adjacency heuristic only; only validated entries may be quoted as names',
           'validated': validated, 'rows': rows},
          open(os.path.join(OUT, 'cross_app_ids.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK classes_with_hits=%d method_hits=%d strong=%d appids=%d' % (class_hits, method_hits, strong_method_hits, len(ids)))
