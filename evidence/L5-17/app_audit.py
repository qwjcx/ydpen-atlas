#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-17 app_audit.py — 53中高考(8001689142645268) 已安装树 manifest/cert/文件对账。
用法: python app_audit.py <app_root>
<app_root> = 从笔上 a/ 目录只读导出后的目录（manifest.json + *.js.bin + libs/ + images/）。
"""
import json, sys, os, hashlib, collections

root = sys.argv[1]
m = json.load(open(os.path.join(root, 'manifest.json'), encoding='utf-8'))
print('# L5-17 app_audit (replay)')
print('top_keys', list(m.keys()))
for k in ['appName', 'version', 'appid', 'icon', 'quickjs', 'meta']:
    print(k, '=', json.dumps(m.get(k), ensure_ascii=False))
props = m.get('props', {})
print('props_keys', list(props.keys()))
print('supportUnInstall =', props.get('supportUnInstall'))
print('supportCleanUp =', props.get('supportCleanUp'))
print('addDesktop =', json.dumps(props.get('addDesktop'), ensure_ascii=False))
cert = m.get('cert', {})
print('cert_entries =', len(cert))
print('cert_size_sum =', sum(v['size'] for v in cert.values()))
ext = collections.Counter(os.path.splitext(k)[1] or os.path.splitext(k)[0] for k in cert)
print('cert_ext =', dict(ext))

files = []
for r, ds, fs in os.walk(root):
    for f in fs:
        files.append(os.path.relpath(os.path.join(r, f), root).replace(os.sep, '/'))
files = sorted(files)
print('files_total =', len(files))
grp = collections.Counter()
gb = collections.Counter()
for f in files:
    g = f.split('/')[0] if '/' in f else 'root'
    grp[g] += 1
    gb[g] += os.path.getsize(os.path.join(root, f.replace('/', os.sep)))
print('groups =', dict(grp))
print('group_bytes =', dict(gb))
print('total_bytes =', sum(gb.values()))
js = [f for f in files if f.endswith('.js.bin')]
png = [f for f in files if f.endswith('.png')]
so = [f for f in files if f.endswith('.so')]
print('js_bin =', len(js), 'js_bin_bytes =', sum(os.path.getsize(os.path.join(root, f)) for f in js))
print('png =', len(png), 'images_dir_png =', len([f for f in files if f.startswith('images/') and f.endswith('.png')]))
print('so =', len(so), 'so_bytes =', sum(os.path.getsize(os.path.join(root, f)) for f in so))

missing = sorted(set(cert) - set(files))
extra = sorted(set(files) - set(cert))
print('cert_not_on_disk =', len(missing), missing)
print('disk_not_in_cert =', len(extra), extra)

ok = bad = 0
badlist = []
for rel in sorted(set(cert) & set(files)):
    p = os.path.join(root, rel.replace('/', os.sep))
    d = open(p, 'rb').read()
    v = cert[rel]
    if len(d) == v['size'] and hashlib.md5(d).hexdigest() == v['md5']:
        ok += 1
    else:
        bad += 1
        badlist.append((rel, len(d), v['size']))
print('cert_common =', ok + bad, 'cert_match =', ok, 'cert_mismatch =', bad, badlist[:10])
print('cert_so_declared:')
for k in sorted(cert):
    if k.endswith('.so'):
        print('  declared', k, 'size=%d' % cert[k]['size'], 'md5=' + cert[k]['md5'])
print('installed_so:')
for f in so:
    d = open(os.path.join(root, f), 'rb').read()
    print('  installed', f, 'size=%d' % len(d), 'md5=' + hashlib.md5(d).hexdigest(), 'sha256=' + hashlib.sha256(d).hexdigest())
print('')
print('sha256 (non-image files):')
for f in files:
    if f.startswith('images/'):
        continue
    d = open(os.path.join(root, f), 'rb').read()
    print('  %-52s %8d %s' % (f, len(d), hashlib.sha256(d).hexdigest()))
print('')
print('image files (name,size):')
for f in files:
    if f.startswith('images/'):
        print('  %s %d' % (f, os.path.getsize(os.path.join(root, f))))
