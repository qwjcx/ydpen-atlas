# -*- coding: utf-8 -*-
"""Audit image references: atoms -> images/*.png and assets/**/*.png vs disk.
Output: img_audit.json
"""
import os, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
RA = os.path.join(HERE, 'raw', 'a')
d = json.load(open(os.path.join(HERE, 'atom_tables.json'), encoding='utf-8'))
refs = collections.defaultdict(set)
for k, v in d.items():
    for a in v['atoms']:
        if a.startswith('images/') or a.startswith('assets/'):
            refs[a].add(k)
disk = set()
for dp, dn, fn in os.walk(RA):
    for f in fn:
        rel = os.path.relpath(os.path.join(dp, f), RA).replace(os.sep, '/')
        if rel.endswith('.png'):
            disk.add(rel)
refset = set(refs)
out = {
    'referenced_unique': len(refset),
    'disk_png': len(disk),
    'missing': sorted(refset - disk),
    'unreferenced': sorted(disk - refset),
    'top_referenced': sorted(((len(v), k) for k, v in refs.items()), reverse=True)[:15],
}
json.dump(out, open(os.path.join(HERE, 'img_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('referenced=%d disk=%d missing=%d unreferenced=%d' % (
    len(refset), len(disk), len(out['missing']), len(out['unreferenced'])))
