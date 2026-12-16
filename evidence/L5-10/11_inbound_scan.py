#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""11_inbound_scan.py <rootfs_x> <out_json> — 39 个预设 .amr 内对 8001670668055425 / 'record-service' 的引用扫描（只读）。
只扫描 .js.bin/.json/.so 成员（<=60MB/成员），输出命中 appid 与成员名；不复制任何固件内容。"""
import os, sys, zipfile, json
root = sys.argv[1]; outp = sys.argv[2]
bases = [os.path.join(root, 'etc/miniapp/resources/presetpkgs'),
         os.path.join(root, 'oem/secondary/etc/miniapp/resources/presetpkgs')]
needles = [b'8001670668055425', b'record-service']
out = []; total = 0
for base in bases:
    if not os.path.isdir(base): continue
    for fn in sorted(os.listdir(base)):
        if not fn.endswith('.amr'): continue
        total += 1
        z = zipfile.ZipFile(os.path.join(base, fn))
        hits = {}
        for i in z.infolist():
            n = i.filename
            if not (n.endswith('.js.bin') or n.endswith('.json') or n.endswith('.so')): continue
            if i.file_size > 60000000: continue
            b = z.read(i)
            for nd in needles:
                if nd in b: hits.setdefault(nd.decode(), []).append(n)
        if hits:
            out.append({'appid': fn[:-4], 'hits': hits})
json.dump({'root': 'rootfs_x (server, read-only)', 'amr_total': total, 'hit_apps': len(out),
           'apps_with_record_service_literal': sorted(a['appid'] for a in out if 'record-service' in a['hits']),
           'apps_with_appid_literal_only': sorted(a['appid'] for a in out if 'record-service' not in a['hits']),
           'apps': out}, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('amr_total', total, 'hit_apps', len(out))
print('record-service literal apps', [a['appid'] for a in out if 'record-service' in a['hits']])
