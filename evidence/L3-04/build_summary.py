import json, csv, os, re
base = os.path.dirname(os.path.abspath(__file__))
ident = json.load(open(os.path.join(base, 'libs_identify.json'), encoding='utf-8'))
meta = json.load(open(os.path.join(base, 'engines_elf_meta.json'), encoding='utf-8'))
so = [r for r in ident if r['name'].endswith('.so') or '.so.' in r['name']]
api = list(csv.DictReader(open(os.path.join(base, 'public_api.tsv'), encoding='utf-8'), delimiter='\t'))
api_counts = {}
for r in api: api_counts[r['engine']] = api_counts.get(r['engine'], 0) + 1
libs = {}
for lib, v in meta.items():
    short = lib.replace('.so','').replace('lib','',1)
    libs[lib] = {'size': v['size'], 'sha256': v['sha256'], 'dynsym_total': v['dynsym']['total'],
                 'dynsym_defined': v['dynsym']['named_defined'], 'dynsym_undef': v['dynsym']['named_undef'],
                 'groups': v['group_count'], 'public_api_rows': api_counts.get(short, 0)}
summary = {
 'snapshot': 'SNAP-2026-12-15',
 'dir': 'oem/YoudaoDictPen/output/libs',
 'dir_entries': len(ident),
 'dir_files': sum(1 for r in ident if r['type']=='file'),
 'dir_links': sum(1 for r in ident if r['type']=='link'),
 'so_entries': len(so),
 'so_files': sum(1 for r in so if r['type']=='file'),
 'so_links': sum(1 for r in so if r['type']=='link'),
 'unique_soname': len(set(r.get('soname','') for r in so)),
 'unique_sha256_so': len(set(r.get('sha256') for r in so)),
 'engine_libs': len(libs),
 'engine_bytes': sum(v['size'] for v in libs.values()),
 'engine_dynsym_total': sum(v['dynsym_total'] for v in libs.values()),
 'engine_defined_total': sum(v['dynsym_defined'] for v in libs.values()),
 'engine_undef_total': sum(v['dynsym_undef'] for v in libs.values()),
 'public_api_rows': sum(api_counts.values()),
 'libs': libs,
}
json.dump(summary, open(os.path.join(base,'engine_summary.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps({k:v for k,v in summary.items() if k!='libs'}, ensure_ascii=False, indent=1))
