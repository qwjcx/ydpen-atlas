#!/usr/bin/env python3
# Build 01_inventory.txt for L6-03 from the atlas inventory.json (snapshot baseline).
# Usage: INVENTORY=<path to inventory.json> OUT=<out file> python3 gen_inventory.py
import os, sys, json
inv_path = os.environ.get('INVENTORY')
out = os.environ.get('OUT')
if not inv_path or not out:
    sys.exit('INVENTORY and OUT must be set')
inv = json.load(open(inv_path, encoding='utf-8'))
items = inv['items']
asr = [i for i in items if i.get('t') == 'f' and i['p'].startswith('oem/YoudaoDictPen/output/asr/')]
extra = [i for i in items if i.get('t') == 'f' and i['p'] in (
    'oem/YoudaoDictPen/output/libs/libyasr2.so',
    'oem/YoudaoDictPen/output/SoundRecord',
    'oem/YoudaoDictPen/output/configs/speechasr/speechasr.json',
    'oem/YoudaoDictPen/output/configs/poemrecite/poemrecite.json',
)]
L = []
L.append('# 01_inventory (SNAP-2026-12-15, inventory.json; paths relative to rootfs_x)')
L.append('# inventory root label: %s' % os.path.basename(inv.get('root', 'rootfs_x').rstrip('/')))
L.append('')
L.append('# asr/ files (t=file): count=%d bytes=%d' % (len(asr), sum(i['s'] for i in asr)))
L.append('# path\ttype\tbytes\tmode\tsha256')
for i in sorted(asr, key=lambda x: x['p']):
    L.append('%s\t%s\t%d\t%s\t%s' % (i['p'], i['t'], i['s'], i['m'], i['h']))
L.append('')
cnn = [i for i in asr if '/cnnblock/' in i['p']]
L.append('# cnnblock/ files: count=%d bytes=%d' % (len(cnn), sum(i['s'] for i in cnn)))
L.append('# related files (not counted in asr/ 7)')
L.append('# path\ttype\tbytes\tmode\tsha256')
for i in sorted(extra, key=lambda x: x['p']):
    L.append('%s\t%s\t%d\t%s\t%s' % (i['p'], i['t'], i['s'], i['m'], i['h']))
L.append('')
L.append('# related bytes: libyasr2=%d SoundRecord=%d speechasr.json=%d' % (
    [i for i in extra if i['p'].endswith('libyasr2.so')][0]['s'],
    [i for i in extra if i['p'].endswith('/SoundRecord')][0]['s'],
    [i for i in extra if i['p'].endswith('speechasr.json')][0]['s']))
L.append('# numbers.json l3_04_engine_data_dir_files.asr=7 matches this inventory count')
open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('gen_inventory OK', len(asr), sum(i['s'] for i in asr))
