# L2-07 replay: count /rockchip-test entries and key file hashes from inventory.json
# usage: python evidence/L2-07/scripts/stats_inventory.py  (cwd = project root)
import json
d = json.load(open('inventory.json', encoding='utf-8'))
items = d['items']
rt = [it for it in items if it['p'].startswith('rockchip-test/')]
files = [it for it in rt if it['t'] == 'f']
sh = [it for it in files if it['p'].endswith('.sh')]
print('rockchip-test entries:', len(rt), 'files:', len(files), 'links:', len(rt) - len(files),
      'bytes:', sum(it.get('s', 0) or 0 for it in files))
print('sh files:', len(sh), 'bytes:', sum(it.get('s', 0) or 0 for it in sh))
print('npu models bytes:', sum(it.get('s', 0) or 0 for it in files if it['p'].endswith('.rknn')))
print('non-sh:', [it['p'] for it in files if not it['p'].endswith('.sh')])
keys = ['etc/debug.cfg', 'etc/init.d/S99_run_test_scripts', 'etc/init.d/S99-auto-reboot',
        'usr/bin/factory_and_clear', 'usr/bin/factory_reset', 'usr/bin/factory_clear',
        'usr/bin/ota_mgr', 'usr/bin/ota_download', 'usr/lib/firmware/bes2600_factory.txt']
by = {it['p']: it for it in items}
for k in keys:
    it = by.get(k)
    print(k, '->', (it['t'], it.get('s'), it.get('m'), it.get('h')) if it else 'MISSING')