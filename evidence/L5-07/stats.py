#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stats.py - aggregate counts/hashes for L5-07 evidence package."""
import json,sys,os,hashlib
ev=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.abspath(__file__))
L=lambda n: json.load(open(os.path.join(ev,n),encoding='utf-8'))
atoms=L('atom_tables.json'); audit=L('app_audit.json'); dep=L('depgraph.json'); imgs=L('img_audit.json')
elf=L('elf_report.json'); elfi=L('elf_report_installed.json'); api=L('so_api.json'); ui=L('ui_strings.json'); diff=L('elf_diff.json')
a=list(elf.values())[0]; b=list(elfi.values())[0]
cjk=lambda m: len(ui.get(m,{}).get('cjk',[]))
out={
 'modules': len(atoms),
 'atoms_total': sum(v['atom_count'] for v in atoms.values()),
 'atoms_per_module': {k.replace('.js.bin',''): v['atom_count'] for k,v in atoms.items()},
 'wide_atoms_total': sum(len(v['wide']) for v in atoms.values()),
 'wide_cjk_total': sum(cjk(m) for m in ui),
 'wide_cjk_per_module': {k.replace('.js.bin',''): v['cjk'] for k,v in ui.items()},
 'dep_nodes': len(dep['nodes']), 'dep_edges': dep['edge_count'], 'dep_roots': dep['roots'],
 'images_disk': imgs['disk_count'], 'images_bytes': imgs['disk_bytes'], 'images_referenced': imgs['ref_unique'],
 'files_total': audit['files']['count'], 'files_bytes': audit['files']['bytes'],
 'file_classes': {k:v['count'] for k,v in audit['files']['by_class'].items()},
 'cert_entries': audit['manifest']['cert_entries'], 'cert_ok': audit['cert_check']['ok'],
 'cert_bad': len(audit['cert_check']['bad']), 'cert_missing': len(audit['cert_check']['missing']),
 'amr_bytes': audit['amr']['bytes'], 'amr_sha256': audit['amr']['sha256'], 'amr_members': audit['amr']['members'],
 'so_preset_bytes': a['size'], 'so_preset_sha256': a['sha256'],
 'so_preset_summary': a['summary'],
 'so_installed_bytes': b['size'], 'so_installed_sha256': b['sha256'],
 'so_installed_summary': b['summary'],
 'so_size_delta': diff['size_delta_installed_minus_preset'],
 'so_callback_methods': [m['name'] for m in api['elf_report.json']['js_callback_methods']],
 'constant_16digit_appids': len(set(s for s in atoms['Constant-2d727919.js.bin']['atoms'] if len(s)==16 and s.isdigit())),
}
json.dump(out, open(os.path.join(ev,'stats.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
