#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cert_so_check.py — manifest cert 中 .so 条目与 amr 包内文件对账。
用法: python cert_so_check.py <manifest.json> <libs 解包根>
"""
import json, sys, os, hashlib
m = json.load(open(sys.argv[1], encoding='utf-8'))
root = sys.argv[2]
c = m['cert']
for k, v in c.items():
    if k.endswith('.so'):
        p = os.path.join(root, k.replace('/', os.sep))
        ok = os.path.exists(p) and os.path.getsize(p) == v['size'] and hashlib.md5(open(p,'rb').read()).hexdigest() == v['md5']
        print(k, v, 'on_disk_match=%s' % ok)
print('cert entries', len(c), 'sum', sum(v['size'] for v in c.values()))
