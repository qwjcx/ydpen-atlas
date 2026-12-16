#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pages_table.py - enrich the app pages table with module statistics.
Usage: python3 pages_table.py <unpacked_dir> <atom_tables.json> <depgraph.json> <pages.json> <pages_table.json>"""
import sys, os, json
bdir, atomf, depf, pagesf, outp = sys.argv[1:6]
a = json.load(open(atomf, encoding='utf-8'))
g = json.load(open(depf, encoding='utf-8'))
p = json.load(open(pagesf, encoding='utf-8'))
rows = []
for pg in p['pages']:
    e = pg['entry']; v = a.get(e)
    if not v:
        rows.append(dict(pg, missing=True)); continue
    rows.append(dict(idx=pg['idx'], path=pg['path'], name=pg['name'], entry=e,
                     route_kind=('vue' if pg['path'].endswith('.vue') else 'js'),
                     atom_count=v['atom_count'], wide_count=len(v['wide']),
                     bytes=v['file_size'], outdeg=g['outdeg'].get(e, 0),
                     indeg=g['indeg'].get(e, 0),
                     deps=[d[:-7] for d in g['edges'].get(e, [])],
                     wide_samples=v['wide'][:8]))
out = dict(count=p['count'], rows=rows,
           indeg_zero=sum(1 for r in rows if r.get('indeg') == 0),
           theme_y06_pages=sum(1 for r in rows if 'Y06' in r['name'] or 'y06' in r['name'] or 'Y06' in r['path'] or 'y06' in r['path']),
           theme_y05_pages=sum(1 for r in rows if 'y05' in r['name'] or 'y05' in r['path']))
json.dump(out, open(outp,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
for r in rows:
    print('%2d %-56s -> %-32s atoms=%-4d wide=%-2d out=%-2d %s' % (r['idx'], r['path'], r['name'], r['atom_count'], r['wide_count'], r['outdeg'], ' | '.join(r['wide_samples'][:3])))
print('count', out['count'], 'indeg_zero', out['indeg_zero'], 'y06', out['theme_y06_pages'], 'y05', out['theme_y05_pages'])
