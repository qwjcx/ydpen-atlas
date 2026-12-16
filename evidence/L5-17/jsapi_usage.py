#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-17 jsapi_usage.py — JS 侧 JSAPI 词法使用面（atom 精确命中）。
用法: python jsapi_usage.py <atom_tables.json> <L4-01/core_members.tsv> <L5-00/jsapi_usage.json> <L4-02 raw classified.json> <out.txt>
口径: 仅统计 atom 串与词表成员的精确相等；是词法下界，不等于运行期调用。
"""
import json, sys, os, re, collections

atoms = json.load(open(sys.argv[1], encoding='utf-8'))
core_tsv, vocab_json, sec_json, out = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
vocab = json.load(open(vocab_json, encoding='utf-8'))['vocab']
core_mod = {c: v['module'] for c, v in vocab['core_module_map'].items()}
sec_mod = vocab['sec_module_map']
sec_cls = json.load(open(sec_json, encoding='utf-8'))

per = {}
for rel, v in atoms.items():
    per[rel] = set(s for k, s in v['atoms'])

core_members = collections.defaultdict(set)
for line in open(core_tsv, encoding='utf-8').read().splitlines()[1:]:
    if not line.strip():
        continue
    c = line.split('\t')
    if c[1] == 'lifecycle':
        continue
    core_members[c[0]].add(c[2])
sec_members = {}
for cls, mod in sec_mod.items():
    sec_members[cls] = set(((sec_cls.get(cls) or {}).get('jq_methods') or []))

name2cls = collections.defaultdict(set)
for cls, ms in list(core_members.items()) + list(sec_members.items()):
    for m in ms:
        name2cls[m].add(cls)
camel = lambda s: bool(re.search(r'[a-z][A-Z]', s))

L = []
L.append('# L5-17 JSAPI usage (lexical atom hits)')
L.append('files=%d atoms=%d' % (len(per), sum(len(v) for v in per.values())))
L.append('')

def module_hits(mods):
    rows = []
    for cls, mod in mods:
        hit = sorted(rel for rel, s in per.items() if mod in s)
        if hit:
            rows.append((cls, mod, hit))
    return rows

L.append('## 1. module literal hits (atom == registered module name)')
L.append('### core 16 modules')
for cls, mod, hit in module_hits([(c, core_mod[c]) for c in core_mod]):
    L.append('  %-28s module=%-14s files(%d): %s' % (cls, mod, len(hit), ', '.join(hit)))
L.append('### secondary 10 modules')
for cls, mod, hit in module_hits([(c, sec_mod[c]) for c in sec_mod]):
    L.append('  %-28s module=%-14s files(%d): %s' % (cls, mod, len(hit), ', '.join(hit)))
L.append('')

L.append('## 2. class-qualified unique-camel member hits')
L.append('class | module | vocab_members | hit_members | files')
for cls, mod in [(c, core_mod[c]) for c in core_mod] + [(c, sec_mod[c]) for c in sec_mod]:
    ms = (core_members.get(cls) or sec_members.get(cls) or set())
    um = sorted(m for m in ms if camel(m) and len(name2cls[m]) == 1)
    rows = []
    for m in um:
        fs = sorted(rel for rel in per if m in per[rel])
        if fs:
            rows.append((m, fs))
    if rows:
        L.append('  %s | %s | vocab=%d | hits=%d | %s' % (
            cls, mod, len(ms), len(rows),
            '; '.join('%s: %s' % (m, ','.join(f)) for m, f in rows)))
L.append('')

L.append('## 3. raw member-name hits (any member, not class-qualified; lower bound)')
for cls, mod in [(c, core_mod[c]) for c in core_mod] + [(c, sec_mod[c]) for c in sec_mod]:
    ms = (core_members.get(cls) or sec_members.get(cls) or set())
    rows = []
    for m in sorted(ms):
        fs = sorted(rel for rel in per if m in per[rel])
        if fs:
            rows.append((m, fs))
    if rows:
        L.append('  %s(%s): %s' % (cls, mod, '; '.join('%s: %s' % (m, ','.join(f)) for m, f in rows)))
L.append('')

L.append('## 4. known non-JSAPI framework atom usage ($falcon/$service_proxy/pm/wifi service/etc.)')
for a in ['$falcon', 'navTo', 'falcon://', '$service_proxy', 'pm', 'userCenter', '$store', '$toast', '$log', 'showToast', 'getEntranceExamSprint', 'soundPlayer', 'logmanager', 'wifi', '$nextTick', 'setTimeout']:
    fs = sorted(rel for rel in per if a in per[rel])
    L.append('  %-24s files(%d): %s' % (a, len(fs), ', '.join(fs)))

open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('\n'.join(L))
