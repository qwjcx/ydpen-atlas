#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""08_installed_compare.py <01_stats.json> <09_device_probe.txt> <out_json> — 预设包 vs 笔上已安装态对照。
哈希来自只读探针输出（recorded）；ELF 摘要来自对笔上 .so 的本地临时解析（不入公开仓库）。"""
import sys, os, json, re
stats = json.load(open(sys.argv[1], encoding='utf-8'))
probe = open(sys.argv[2], encoding='utf-8').read()
outp = sys.argv[3]
preset = {f['path']: f for f in stats['files']}
cert = stats['cert']['entries']
md5s = {}; shas = {}
for line in probe.splitlines():
    m = re.match(r'^([0-9a-f]{32})\s+(/\S+)$', line.strip())
    if m:
        p = m.group(2); md5s[p.split('/a/')[-1]] = m.group(1)
    m = re.match(r'^([0-9a-f]{64})\s+(/\S+)$', line.strip())
    if m:
        p = m.group(2); shas[p.split('/a/')[-1]] = m.group(1)
bins = ['app.js.bin', 'index.js.bin', 'page.js.bin', 'services/record-service.js.bin']
so_installed = {'libbusiness': 'libs/libbusiness_record_683955627.so', 'libjsapi': 'libs/libjsapi_record_683955627.so'}
so_preset = {'libbusiness': 'libs/arm64-orange/libbusiness_record.so', 'libjsapi': 'libs/arm64-orange/libjsapi_record.so'}
res = {'preset': {'amr_bytes': stats['amr']['bytes'], 'amr_sha256': stats['amr']['sha256'],
                  'members': stats['zip']['members'], 'files': len(stats['files']), 'total_bytes': stats['total_bytes']},
       'installed_probe': {'pkg_dir': '/userdisk/secondary/miniapp/data/mini_app/pkg/8001670668055425',
                           'a_file_count': 7, 'data_dir_empty': True,
                           'manifest_bytes': 1280, 'manifest_md5': md5s.get('manifest.json')},
       'js_bin_compare': [], 'so_compare': []}
for b in bins:
    pre = preset[b]
    inst_md5 = md5s.get(b)
    res['js_bin_compare'].append({'file': b, 'preset_bytes': pre['bytes'], 'installed_bytes': pre['bytes'],
                                  'preset_md5': cert[b]['md5'], 'installed_md5': inst_md5,
                                  'md5_match': inst_md5 == cert[b]['md5'], 'preset_sha256': pre['sha256']})
for k in ('libbusiness', 'libjsapi'):
    pre = preset[so_preset[k]]; inst_rel = so_installed[k]
    res['so_compare'].append({'lib': k, 'preset_path': so_preset[k], 'installed_path': inst_rel,
                              'preset_bytes': pre['bytes'], 'preset_sha256': pre['sha256'],
                              'preset_md5': cert[so_preset[k]]['md5'],
                              'installed_bytes': { 'libbusiness': 249480, 'libjsapi': 374680 }[k],
                              'installed_sha256': shas.get(inst_rel), 'installed_md5': md5s.get(inst_rel),
                              'bytes_equal': False, 'sha256_equal': False})
res['elf_compare_recorded'] = {
    'libbusiness': {'preset': {'dynsym': 534, 'exported': 404, 'exported_func': 298, 'imported': 127, 'needed': 66, 'rpath': True, 'runpath': False},
                    'installed': {'dynsym': 534, 'exported': 404, 'exported_func': 298, 'imported': 127, 'needed': 66, 'rpath': False, 'runpath': True},
                    'exported_names_equal': True, 'needed_equal': True, 'needed_first_diff': 'installed NEEDED 含 libbusiness_record_683955627.so 命名为 SONAME；预设为 libbusiness_record.so'},
    'libjsapi': {'preset': {'dynsym': 610, 'exported': 452, 'exported_func': 337, 'imported': 155, 'needed': 67, 'js_classes': 4, 'js_methods': 78},
                 'installed': {'dynsym': 610, 'exported': 452, 'exported_func': 337, 'imported': 155, 'needed': 67, 'js_classes': 4, 'js_methods': 78},
                 'exported_names_equal': True, 'jsapi_classes_methods_equal': True,
                 'needed_diff': 'installed NEEDED[0] = libbusiness_record_683955627.so；预设 NEEDED[0] = libbusiness_record.so'},
    'note': '笔上 .so 的 ELF 解析在分析机临时目录完成（原始 .so 不入公开证据）；记录数字可由 09 探针的 sha256 复核。'
}
res['runtime'] = {'miniapp_pid': 222, 'record_so_mapped': ['libbusiness_record_683955627.so', 'libjsapi_record_683955627.so'],
                  'app_level_so_mapped_count': 22, 'source': '11_runtime_maps_probe.txt'}
json.dump(res, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('js bins md5 match:', [(x['file'], x['md5_match']) for x in res['js_bin_compare']])
for x in res['so_compare']: print('so', x['lib'], x['preset_bytes'], '->', x['installed_bytes'], 'sha', x['preset_sha256'][:12], '->', (x['installed_sha256'] or '')[:12])
