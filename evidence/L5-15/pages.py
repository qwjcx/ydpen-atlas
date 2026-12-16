#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pages.py - extract the app pages table from app.js.bin atom sequence.
In app.js.bin the 29 route atoms are followed (except the first) by a name atom,
then the aggregate atom "pages". Entry module = <name>.js.bin.
Usage: python3 pages.py <atom_tables.json> <pages.json>"""
import json, sys, os
a = json.load(open(sys.argv[1], encoding='utf-8'))
at = a['app.js.bin']['atoms']; kinds = a['app.js.bin'].get('atom_kinds') or ['A']*len(at)
routes = [i for i,s in enumerate(at) if (s.startswith('pages/') or s.startswith('components/')) and (s.endswith('.js') or s.endswith('.vue'))]
pages = []
for n,i in enumerate(routes):
    p = at[i]
    nxt = at[i+1] if i+1 < len(at) else ''
    if nxt.startswith('pages/') or nxt.startswith('components/') or nxt == 'pages' or not nxt:
        name = os.path.splitext(os.path.basename(p))[0]
        has_name_atom = False
    else:
        name = nxt; has_name_atom = True
    pages.append(dict(idx=len(pages)+1, path=p, name=name, has_name_atom=has_name_atom,
                      entry=(name + '.js.bin') if (name + '.js.bin') in a else None,
                      atom_index=i, name_atom_kind=(kinds[i+1] if has_name_atom and i+1<len(kinds) else None)))
# pages terminator
pages_atom_idx = at.index('pages') if 'pages' in at else None
out = dict(pages=pages, count=len(pages), pages_atom_index=pages_atom_idx,
           page_path_atoms=len(routes),
           entries_found=sum(1 for p in pages if p['entry']),
           entries_missing=[p['name'] for p in pages if not p['entry']])
json.dump(out, open(sys.argv[2],'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
