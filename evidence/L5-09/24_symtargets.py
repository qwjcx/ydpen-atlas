#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""24_symtargets.py <raw .so> <out_json> — 提取签名相关符号的 st_value/st_size（供反汇编核对）。"""
import sys, json, importlib.util
spec = importlib.util.spec_from_file_location('e', __file__.replace('24_symtargets.py', '03_elf.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
r = m.parse(sys.argv[1])
want = ['getHardwareCloudDiskSignKey', 'getHardwareCloudDiskSignSecretkey', 'getHardwareCloudDiskSignApolloKey', 'getHardwareCloudDiskSignApolloSecretkey', 'fillHttpCommonParams', 'signParams', 'signPostParams', 'getCloudDiskBaseUrl', 'formatCloudDiskUrl', 'sortKeysByTime']
out = []
for s in r['dynsym']:
    if s['shndx'] == 0 or not s['name']: continue
    if any(w in s['name'] for w in want): out.append({'name': s['name'], 'value': s['value'], 'size': s['size']})
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for x in out: print('0x%x %d %s' % (x['value'], x['size'], x['name'][:120]))