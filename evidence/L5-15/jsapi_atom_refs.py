#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""jsapi_atom_refs.py - exact atom -> module references for JSDictationProxy methods.
Usage: python3 jsapi_atom_refs.py <atom_tables.json> <jsapi_table.json> <jsapi_atom_refs.json>"""
import json, sys
a = json.load(open(sys.argv[1], encoding='utf-8'))
j = json.load(open(sys.argv[2], encoding='utf-8'))
js = j.get('libjsapi_dictation.so') or next(iter(j.values()))
methods = sorted(set(js['sync'] + js['async'] + js['callbacks_signals'] + js['internal']))
refs = {m: sorted(k[:-7] for k,v in a.items() if m in v['atoms']) for m in methods}
out = dict(total=len(methods), with_atom=sum(1 for v in refs.values() if v), refs=refs)
json.dump(out, open(sys.argv[3],'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('methods', out['total'], 'with JS atom', out['with_atom'])
for m in methods:
    if refs[m]: print(m, len(refs[m]), ', '.join(refs[m]))
