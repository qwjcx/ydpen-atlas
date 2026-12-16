import sys, os, json, base64
HERE = sys.argv[1]
raw = open(os.path.join(HERE, 'srv_elf_payload.b64'), 'rb').read().replace(b'\r', b'').replace(b'\n', b'')
p = json.loads(base64.b64decode(raw).decode('utf-8'))
json.dump(p['elf_report'], open(os.path.join(HERE, 'elf_report.json'), 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(p['jsapi_methods'], open(os.path.join(HERE, 'jsapi_methods.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'business_classes': p['business_classes'], 'business_plain': p['business_plain']}, open(os.path.join(HERE, 'business_classes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(HERE, 'so_strings_filtered.txt'), 'w', encoding='utf-8').write(p['so_strings_filtered'])
os.remove(os.path.join(HERE, 'srv_elf_payload.b64'))
for k,v in p['elf_report'].items():
    print(k, v['size'], v['sha256'][:12], 'dynsym', v['dynsym_count'], 'exp', v['exported_count'], 'func', v['exported_func'], 'obj', v['exported_object'], 'imp', v['imported_count'], 'needed', v['needed_count'], 'secs', len(v['sections']), 'soname', v['soname'], 'rpath_kind', v['rpath_kind'], 'rpath_build', v['rpath_contains_build_path'], 'symtab', v['has_symtab'])
print('js classes:', list(p['jsapi_methods']['classes'].keys()))
for c, v in p['jsapi_methods']['classes'].items(): print(' ', c, 'func', v['total_func'], 'js', v['js_facing_count'], 'other', v['other_count'])
print('plain exports:', p['jsapi_methods']['plain_exports'][:30])
print('business classes:', len(p['business_classes']))
for c in sorted(p['business_classes'], key=lambda k: -p['business_classes'][k]['count'])[:40]: print('  ', c, p['business_classes'][c]['count'])
print('strings len', len(p['so_strings_filtered']))
