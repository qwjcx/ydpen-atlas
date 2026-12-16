#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""06_jsapi.py <03_elf.json> <02_atoms.json> <out_json> — JSAPI 类/方法全表 + JS 侧 atom 共现 + 业务层导出分组。"""
import sys, json, collections
elf = json.load(open(sys.argv[1], encoding='utf-8'))
atoms = json.load(open(sys.argv[2], encoding='utf-8'))
outp = sys.argv[3]
j = elf['libjsapi_record.so']
b = elf['libbusiness_record.so']
all_atoms = set(); per_file = {}
for f, v in atoms.items():
    s = set(v['atoms']); per_file[f] = s; all_atoms |= s
LIFE = {'OnGCCollect', 'initObserver'}
class_module = {'JSCaptProxy': 'capt', 'JSPoemReciteProxy': 'poemRecite', 'JSRecordProxy': 'record', 'JSSpeechProxy': 'speech'}
init_fn = {'JSCaptProxy': 'capt_module_init_jsapis', 'JSPoemReciteProxy': 'poemRecite_module_init_jsapis',
           'JSRecordProxy': 'record_module_init_jsapis', 'JSSpeechProxy': 'speech_module_init_jsapis'}
classes = {}
for cls, ms in j['jsapi'].items():
    api = [m for m in ms if m not in LIFE]
    hits = [m for m in ms if m in all_atoms]
    hit_files = {f: sorted(set(ms) & per_file[f]) for f in per_file if set(ms) & per_file[f]}
    classes[cls] = {'module': class_module.get(cls), 'init_jsapis': init_fn.get(cls),
                    'method_count_total': len(ms), 'lifecycle_members': sorted(set(ms) & LIFE),
                    'api_method_count': len(api), 'methods': ms,
                    'js_atom_matches': hits, 'js_atom_match_files': hit_files}

def comps(name, want=3):
    if not name.startswith('_ZN'): return None
    i = 3; out = []
    while i < len(name) and len(out) < want:
        if name[i] == 'N': return None
        j = i
        while j < len(name) and name[j].isdigit(): j += 1
        if j == i: break
        ln = int(name[i:j]); out.append(name[j:j+ln]); i = j + ln
    return out if out else None

cls_cnt = collections.Counter(); cls_members = collections.defaultdict(set)
exp_func = [s for s in b['exported_named'] if s['type'] == 'FUNC']
for s in exp_func:
    c = comps(s['name'])
    if c:
        top = '::'.join(c[:2])
        cls_cnt[top] += 1
        if len(c) > 2: cls_members[top].add(c[2])
res = {
 'lib': 'libjsapi_record.so', 'sha256': j['sha256'], 'size': j['size'],
 'class_count': len(classes), 'method_entries_total': sum(v['method_count_total'] for v in classes.values()),
 'lifecycle_member_entries_total': sum(len(v['lifecycle_members']) for v in classes.values()),
 'api_method_entries_total': sum(v['api_method_count'] for v in classes.values()),
 'lifecycle_members': sorted(LIFE), 'classes': classes,
 'module_names_in_js_atoms': sorted(set(['record', 'capt', 'speech', 'poemRecite']) & all_atoms),
 'manager_getters_in_js_atoms': sorted(a for a in all_atoms if a.startswith('get') and a.endswith('Manager')),
 'native_exports': {'init_symbols': sorted(x for x in [s['name'] for s in j['exported_named']] if x.endswith('_init_jsapis') or x == 'custom_init_jsapis'),
                    'quickjs_imports_present': sorted(set(j['imported']) & {'JS_NewCModule','JS_AddModuleExport','JS_SetModuleExport'})},
 'business': {'lib': 'libbusiness_record.so', 'sha256': b['sha256'], 'size': b['size'],
              'summary': b['summary'],
              'exported_func_total': len(exp_func),
              'exported_func_by_class': dict(cls_cnt.most_common()),
              'exported_func_members_by_class': {k: sorted(v) for k, v in sorted(cls_members.items())}},
 'caveat': 'JS atom 共现只证明名字出现，不证明调用；JS 字节码未反编译。'
}
json.dump(res, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('classes', len(classes), 'entries', res['method_entries_total'], 'lifecycle entries', res['lifecycle_member_entries_total'], 'api entries', res['api_method_entries_total'])
for c, v in classes.items(): print(' ', c, v['module'], v['method_count_total'], 'api', v['api_method_count'], 'atom hits', len(v['js_atom_matches']))
print('init symbols', res['native_exports']['init_symbols'])
print('business exported funcs', len(exp_func), 'by class', dict(cls_cnt.most_common(12)))
for k, v in sorted(cls_members.items()): print('  ', k, len(v), sorted(v)[:14])
