#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stats.py - aggregate all computed numbers into stats.json.
Usage: python3 stats.py <bdir> <atom_tables.json> <depgraph.json> <pages.json> <hooks.json> <elf_report.json> <images_audit.json> <constant_audit.json> <zip_info.json> <out.json>"""
import sys, os, json, hashlib
bdir, atomf, depf, pagesf, hooksf, elff, imgf, constf, zipf, outp = sys.argv[1:11]
def J(p): return json.load(open(p, encoding='utf-8'))
a=J(atomf); g=J(depf); p=J(pagesf); h=J(hooksf); e=J(elff); im=J(imgf); c=J(constf); z=J(zipf)
sha=lambda p: hashlib.sha256(open(p,'rb').read()).hexdigest()
manifest=os.path.join(bdir,'manifest.json'); m=J(manifest)
wide=[s for v in a.values() for s in v['wide']]
out = dict(
  amr=dict(bytes=z['amr_bytes'], sha256=z['amr_sha256'], zip_members=z['members'], zip_file_members=z['file_members'],
           unpacked_files=z['file_members'], unpacked_bytes=z['uncompressed_bytes'], compressed_bytes=z['compressed_bytes'],
           compress_types=z['compress_types'], zip64=z['zip64'], member_dates=z['member_dates']),
  manifest=dict(bytes=os.path.getsize(manifest), sha256=sha(manifest), keys=list(m.keys()),
                appName=m['appName'], version=m['version'], appid=m['appid'], otaVersion=m.get('meta',{}).get('otaVersion'),
                addDesktop_true=sum(1 for v in m.get('props',{}).get('addDesktop',{}).values() if v is True),
                addDesktop_total=len(m.get('props',{}).get('addDesktop',{})),
                icons=len(m.get('props',{}).get('Icons',{}))),
  cert=dict(entries=len(m['cert']), size_sum=sum(v['size'] for v in m['cert'].values())),
  js=dict(js_bin=len(a), js_bin_bytes=sum(v['file_size'] for v in a.values()),
          atoms=sum(v['atom_count'] for v in a.values()), wide_atoms=len(wide),
          wide_unique=len(set(wide)), wide_modules=sum(1 for v in a.values() if v['wide']),
          dep_nodes=len(g['nodes']), dep_edges=g['edge_count'], dep_roots=len(g['roots']),
          dep_dangling=len(g['dangling'])),
  pages=dict(count=p['count'], entries_found=p['entries_found'], y06=sum(1 for pg in p['pages'] if 'Y06' in pg['name'] or 'y06' in pg['name']), y05=sum(1 for pg in p['pages'] if 'y05' in pg['name'])),
  hooks={k:v['count'] for k,v in h.items()},
  images=im,
  constant=dict(appids=c['constant_appid_count'], own=c['own_appid'], falcon_modules=len(c['falcon_by_module'])),
  elf={os.path.basename(k): dict(size=v['size'], sha256=v['sha256'], summary=v['summary'],
          needed=len(v['needed']), rpath=bool(v.get('rpath')), runpath=v.get('runpath', [])) for k,v in e.items()},
)
json.dump(out, open(outp,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1)[:2500])


