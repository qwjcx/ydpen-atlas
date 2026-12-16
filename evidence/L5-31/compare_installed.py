#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compare the read-only device probe (device_probe.txt, recorded) with the preset amr audit."""
import os, json, re
HERE = os.path.dirname(os.path.abspath(__file__))
txt = open(os.path.join(HERE, 'device_probe.txt'), encoding='utf-8').read()
audit = json.load(open(os.path.join(HERE, 'app_audit.json'), encoding='utf-8'))
inst_md5 = dict(re.findall(r'^([A-Za-z0-9_\-]+\.js\.bin) ([0-9a-f]{32})$', txt, re.M))
loc = {j['module']: j for j in audit['members']['jsbins']}
one = lambda pat: (re.findall(pat, txt) or [None])[0]
res = {
 'installed_dir': 'a',
 'file_count': int(one(r'file_count=(\d+)')),
 'du_sb_bytes': int(one(r'bytes=(\d+)')),
 'manifest_md5': one(r'manifest_md5=([0-9a-f]+)'),
 'manifest_sha256': one(r'manifest_sha256=([0-9a-f]+)'),
 'manifest_matches_preset': one(r'manifest_md5=([0-9a-f]+)') == audit['manifest']['md5'],
 'png_count': int(one(r'png=(\d+)')),
 'js_bin_count_parsed': len(inst_md5),
 'js_bin_md5_match': sum(1 for k, j in loc.items() if inst_md5.get(k) == j['md5']),
 'js_bin_mismatch': [k for k, j in loc.items() if inst_md5.get(k) != j['md5']],
 'libs_dir': ('no_libs_dir' in txt),
 'data_files': int(one(r'data_files=(\d+)')),
 'data_bytes': int(one(r'data_bytes=(\d+)')),
 'miniapp_pid': int(one(r'miniapp_pid=(\d+)')),
 'jsbins_installed_md5': inst_md5,
}
json.dump(res, open(os.path.join(HERE, 'installed_compare.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in res.items() if k != 'jsbins_installed_md5'}, ensure_ascii=False))