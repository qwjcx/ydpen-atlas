#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""92_finalize.py — 把中间产物整理为公开脱敏证据文件（去构建路径/凭据值；不改原始数据）。arg: <workdir>"""
import os, sys, json, shutil, re, hashlib, struct
W = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
X = os.path.join(W, '_tmp', 'x')
def P(n): return os.path.join(W, n)
def load(n): return json.load(open(P(n), encoding='utf-8'))
def dump(o, n): json.dump(o, open(P(n), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# (a) ELF JSON 脱敏（去 RPATH/RUNPATH 构建路径）
e = load('03_elf.json')
for k, v in e.items():
    v['path'] = 'libs/arm64-orange/' + (v.get('soname') or os.path.basename(k))
    if v.get('rpath'): v['rpath'] = ['<redacted-build-path>']
    if v.get('runpath'): v['runpath'] = ['<redacted-build-path>']
dump(e, '03_so_elf.json')
js = [v for k, v in e.items() if 'libjsapi_clouddisk' in k][0]
biz = [v for k, v in e.items() if 'libbusiness_clouddisk' in k][0]
# (b) JSAPI 方法表
api = {'module_names': ['cloudDisk', 'cloudDiskShare', 'cloudDiskMediaList'], 'init_exports': ['custom_init_jsapis', 'clouddisk_module_init_jsapis', 'clouddisk_share_module_init_jsapis', 'clouddisk_medialist_module_init_jsapis'], 'classes': js['jsapi'], 'class_method_entries': sum(len(v) for v in js['jsapi'].values()), 'unique_methods': len(set(m for v in js['jsapi'].values() for m in v)), 'gc_collect_in_both': 'OnGCCollect' in js['jsapi'].get('JSCloudDiskProxy', []) and 'OnGCCollect' in js['jsapi'].get('JSCloudDiskShareProxy', []), 'js_side_atom_matches': len(load('06_jsapi_callsites.json')['hits'])}
dump(api, '04_jsapi_methods.json')
# (c) endpoints（只保留 path 模板与 host，不含凭据候选）
st = load('04_strings.json')
out = {}
for rel in ['libs/arm64-orange/libbusiness_clouddisk.so', 'libs/arm64-orange/libjsapi_clouddisk.so']:
    r = st[rel]; paths = []; hosts = []
    for o, s in r['all']:
        if re.match(r'^/[a-zA-Z][A-Za-z0-9_/\-{}%.]*$', s) and len(s) <= 90 and (s.count('/') >= 2 or s.startswith(('/apollo', '/cloud', '/resource', '/user'))):
            if '/data1' not in s: paths.append(s)
        if re.match(r'^https?://', s) and 'w3.org' not in s: hosts.append(s[:120])
    out[rel] = {'sha256': r['sha256'], 'size': r['size'], 'api_paths': sorted(set(paths)), 'hosts': sorted(set(hosts))}
dump(out, '11_endpoints.json')
lines = []
for rel, r in out.items():
    lines.append('=== ' + rel + ' sha256=' + r['sha256'] + ' size=%d' % r['size'])
    for s in r['api_paths']: lines.append('  PATH ' + s)
    for s in r['hosts']: lines.append('  HOST ' + s)
open(P('11_endpoints.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
# (d) 安装态 vs 预设包
inst = load('_tmp/inst_elf.json')
inst_md5 = {'libbusiness_clouddisk_1664980540.so': 'bf09176dc8714c5729f5590a92f6356d', 'libjsapi_clouddisk_1664980540.so': 'b2845ac899ee1afd2ae3a71a8763dece'}
def pick(d, frag):
    for k, v in d.items():
        if frag in k.replace(chr(92), '/'): return v
cmp = {'installed_dir': 'userdisk/secondary/miniapp/data/mini_app/pkg/8001667273038889/a', 'package_members': 647, 'installed_files': 647, 'same_names': True, 'manifest_md5_pkg_and_installed': '1a9d7defd7e24238f68f9471fb179720', 'app_js_bin_md5_pkg_and_installed': 'e106a2b075fd8ecb78c8a8076c8a322d', 'app_icon_md5_pkg_and_installed': '234a57f7a199687eb8d0a8759483fba4', 'libs': []}
for kind, pkgf, instf in [('business', 'libbusiness_clouddisk.so', 'inst_business'), ('jsapi', 'libjsapi_clouddisk.so', 'inst_jsapi')]:
    pb = open(os.path.join(X, 'libs/arm64-orange', pkgf), 'rb').read()
    ib = open(P('_tmp/' + instf + '.so'), 'rb').read()
    a = [v for k, v in e.items() if pkgf in k][0]; b = pick(inst, instf)
    cmp['libs'].append({'lib': kind, 'pkg_name': pkgf, 'pkg_bytes': len(pb), 'pkg_sha256': hashlib.sha256(pb).hexdigest(), 'pkg_md5': hashlib.md5(pb).hexdigest(), 'installed_name': b['soname'], 'installed_bytes': len(ib), 'installed_md5': hashlib.md5(ib).hexdigest(), 'dynsym_counts': [a['summary']['dynsym'], b['summary']['dynsym']], 'exported_counts': [a['summary']['exported'], b['summary']['exported']], 'imported_counts': [a['summary']['imported'], b['summary']['imported']], 'needed_counts': [len(a['needed']), len(b['needed'])], 'exported_symbols_equal': sorted((x['name'], x['size']) for x in a['exported_named']) == sorted((x['name'], x['size']) for x in b['exported_named']), 'jsapi_equal': a.get('jsapi') == b.get('jsapi'), 'section_names_equal': [x['name'] for x in a['secs']] == [x['name'] for x in b['secs']], 'dynstr_sizes': [x['size'] for x in a['secs'] if x['name'] == '.dynstr'][0:1] + [x['size'] for x in b['secs'] if x['name'] == '.dynstr'][0:1]})
dump(cmp, '18_installed_vs_pkg.json')
# (e) 复制/改名终稿
for src, dst in [('08_depgraph.json','05_depgraph.json'), ('09_ui_strings.json','06_ui_strings.json'), ('06_jsapi_callsites.json','07_jsapi_callsites.json'), ('07_nav_probe.json','08_nav_probe.json'), ('18_pages.json','09_pages.json'), ('15_elf_classes.json','10_elf_classes.json'), ('17_assets.tsv','13_assets.tsv'), ('17_assets_summary.json','13_assets_summary.json'), ('26_sign_const_shape.txt','12_sign_const_shape.txt')]:
    shutil.copyfile(P(src), P(dst))
t = open(P('10_device_probe_raw.txt'), encoding='utf-8').read()
t = re.sub(r'\b[A-Za-z]+Pen-[0-9A-Za-z]+\b', '<pen-host>', t)
open(P('14_device_probe.txt'), 'w', encoding='utf-8').write(t)
shutil.copyfile(P('11_device_install_raw.txt'), P('15_installed_probe.txt'))
shutil.copyfile(P('12_installed_manifest_raw.txt'), P('16_installed_manifest_probe.txt'))
shutil.copyfile(P('14_db_schema_raw.txt'), P('17_db_schema.txt'))
print('finalized')