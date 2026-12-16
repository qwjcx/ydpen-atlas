#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-17 finalize.py — 汇总计数与哈希为 stats.json。
用法: python finalize.py <app_root> <atom_tables.json> <depgraph.json> <elf_report.json> <out_stats.json>
"""
import json, sys, os, hashlib, collections, re

root, atoms_p, dep_p, elf_p, out = sys.argv[1:6]
A = json.load(open(atoms_p, encoding='utf-8'))
D = json.load(open(dep_p, encoding='utf-8'))
E = json.load(open(elf_p, encoding='utf-8'))
m = json.load(open(os.path.join(root, 'manifest.json'), encoding='utf-8'))
files = []
for r, ds, fs in os.walk(root):
    for f in fs:
        files.append(os.path.relpath(os.path.join(r, f), root).replace(os.sep, '/'))
files = sorted(files)
js = [f for f in files if f.endswith('.js.bin')]
so = [f for f in files if f.endswith('.so')]
cert = m['cert']
stats = {
 'appid': m['appid'], 'appName': m['appName'], 'version': m['version'], 'otaVersion': m['meta']['otaVersion'],
 'files_total': len(files),
 'js_bin': len(js),
 'js_bin_bytes': sum(os.path.getsize(os.path.join(root, f)) for f in js),
 'atoms_total': sum(v['atom_count'] for v in A.values()),
 'wide_atoms_total': sum(sum(1 for k, s in v['atoms'] if k == 'W') for v in A.values()),
 'images_dir_png': len([f for f in files if f.startswith('images/') and f.endswith('.png')]),
 'png_total': len([f for f in files if f.endswith('.png')]),
 'so': len(so),
 'so_bytes': sum(os.path.getsize(os.path.join(root, f)) for f in so),
 'total_bytes': sum(os.path.getsize(os.path.join(root, f)) for f in files),
 'cert_entries': len(cert),
 'cert_size_sum': sum(v['size'] for v in cert.values()),
 'cert_common': len(set(cert) & set(files)),
 'cert_match': 0, 'cert_mismatch': 0,
 'dep_nodes': D['node_count'], 'dep_edges': D['edge_count'], 'dep_roots': len(D['roots']),
 'dep_unresolved': D['unresolved_count'],
 'pages': 5,
 'elf': {k: {'size': v['size'], 'sha256': v['sha256'], 'dynsym_named': v['dynsym_named'],
             'dynsym_defined': v['dynsym_defined'], 'dynsym_undefined': v['dynsym_undefined'],
             'needed_count': v['needed_count']} for k, v in E.items()},
}
ok = 0
for rel in sorted(set(cert) & set(files)):
    d = open(os.path.join(root, rel.replace('/', os.sep)), 'rb').read()
    v = cert[rel]
    if len(d) == v['size'] and hashlib.md5(d).hexdigest() == v['md5']:
        ok += 1
stats['cert_match'] = ok
stats['cert_mismatch'] = len(set(cert) & set(files)) - ok
stats['manifest_sha256'] = hashlib.sha256(open(os.path.join(root, 'manifest.json'), 'rb').read()).hexdigest()
json.dump(stats, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(stats, ensure_ascii=False, indent=1))
