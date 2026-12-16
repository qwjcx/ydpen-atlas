#!/usr/bin/env python3
"""L5-33: compare preset .amr libs against the device-installed libs (same ELF parser output).
Usage: python3 compare_installed.py <preset_elf_report.json> <device_elf_report.json> <out.json>
Both inputs are elf_dump.py outputs (JSON, relative names, no RPATH strings)."""
import json, sys, os

pre = json.load(open(sys.argv[1], encoding='utf-8'))
dev = json.load(open(sys.argv[2], encoding='utf-8'))
out = {'method': 'match preset lib basename stem to the device file that starts with the same stem; compare hashes, symbol-name sets, needed lists', 'libs': {}}
for k in sorted(pre):
    stem = os.path.basename(k)[:-3]
    dk = next((d for d in dev if os.path.basename(d).startswith(stem)), None)
    if not dk: continue
    a, b = pre[k], dev[dk]
    an = {x['name'] for x in a['exported_named']}
    bn = {x['name'] for x in b['exported_named']}
    rec = {
        'preset': {'path': k, 'size': a['size'], 'sha256': a['sha256'], 'md5': a['md5']},
        'device': {'path': dk, 'size': b['size'], 'sha256': b['sha256'], 'md5': b['md5']},
        'same_sha256': a['sha256'] == b['sha256'],
        'summary_preset': a['summary'], 'summary_device': b['summary'],
        'summary_equal': a['summary'] == b['summary'],
        'exported_names_equal': an == bn, 'exported_only_preset': len(an - bn), 'exported_only_device': len(bn - an),
        'imported_equal': a['imported'] == b['imported'],
        'needed_equal': a['needed'] == b['needed'],
        'needed_only_preset': sorted(set(a['needed']) - set(b['needed'])),
        'needed_only_device': sorted(set(b['needed']) - set(a['needed'])),
        'sections_equal_count': len(a['sections']) == len(b['sections']),
        'symtab_count': [a['symtab_count'], b['symtab_count']],
        'classes_equal': a['classes'] == b['classes'],
    }
    out['libs'][k] = rec
json.dump(out, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, v in out['libs'].items():
    print(k, '->', v['device']['path'], 'same_sha256', v['same_sha256'], 'sizes', v['preset']['size'], v['device']['size'],
          'summary_equal', v['summary_equal'], 'exported_equal', v['exported_names_equal'], 'needed_equal', v['needed_equal'],
          'needed_only_device', v['needed_only_device'])
