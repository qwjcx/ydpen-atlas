#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""app_audit.py - AMR archive + manifest/cert reconciliation (no absolute paths in output).
Usage: python app_audit.py <app.amr> <unpack_dir> <out.json>"""
import sys, os, json, hashlib, zipfile, collections

amr, out_dir, out_json = sys.argv[1], sys.argv[2], sys.argv[3]

def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
def md5(p): return hashlib.md5(open(p,'rb').read()).hexdigest()

z = zipfile.ZipFile(amr)
infos = z.infolist()
if not os.path.isdir(out_dir) or not os.listdir(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    z.extractall(out_dir)
rep = {}
rep['amr'] = {'bytes': os.path.getsize(amr), 'sha256': sha(amr), 'members': len(infos),
              'uncompressed_bytes': sum(i.file_size for i in infos),
              'all_deflate': all(i.compress_type == 8 for i in infos),
              'zip64_any': any(i.file_size > 0xFFFFFFFF for i in infos),
              'comment_len': len(z.comment),
              'dup_names': len(infos) - len(set(i.filename for i in infos)),
              'abs_or_dotdot': sum(1 for i in infos if i.filename.startswith('/') or '..' in i.filename.split('/')),
              'backslash_any': any('\\' in i.filename for i in infos),
              'testzip': z.testzip()}

m = json.load(open(os.path.join(out_dir, 'manifest.json'), encoding='utf-8'))
top = {}
for k, v in m.items():
    if k == 'cert': top[k] = {'entries': len(v)}
    elif k == 'props':
        top[k] = v
    else:
        top[k] = v
rep['manifest'] = {'top_keys': list(m.keys()), 'fields': top,
                   'cert_entries': len(m.get('cert', {}))}
cert = m.get('cert', {})
ok = 0; bad = []; missing = []
for k, v in cert.items():
    p = os.path.join(out_dir, k)
    if not os.path.exists(p):
        missing.append(k); continue
    d = open(p, 'rb').read()
    if len(d) == v.get('size') and hashlib.md5(d).hexdigest() == v.get('md5'): ok += 1
    else: bad.append(k)
on_disk = set()
for r, ds, fs in os.walk(out_dir):
    for f in fs:
        on_disk.add(os.path.relpath(os.path.join(r, f), out_dir).replace(os.sep, '/'))
rep['cert_check'] = {'ok': ok, 'bad': bad, 'missing': missing,
                     'cert_ext': dict(collections.Counter(os.path.splitext(k)[1] for k in cert)),
                     'disk_files': len(on_disk),
                     'disk_not_in_cert': sorted(on_disk - set(cert)),
                     'cert_not_on_disk': sorted(set(cert) - on_disk)}
cls = collections.Counter(); cls_bytes = collections.Counter()
for k in on_disk:
    e = '.js.bin' if k.endswith('.js.bin') else os.path.splitext(k)[1]
    cls[e] += 1
    cls_bytes[e] += os.path.getsize(os.path.join(out_dir, k))
rep['files'] = {'count': len(on_disk), 'bytes': sum(cls_bytes.values()),
                'by_class': {k: {'count': cls[k], 'bytes': cls_bytes[k]} for k in sorted(cls)}}
rep['hashes'] = {}
for k in sorted(on_disk):
    if k.endswith('.png'): continue
    rep['hashes'][k] = {'bytes': os.path.getsize(os.path.join(out_dir, k)), 'md5': md5(os.path.join(out_dir, k)), 'sha256': sha(os.path.join(out_dir, k))}
# png integrity: magic + size list
png_bad = []
for k in sorted(on_disk):
    if k.endswith('.png'):
        p = os.path.join(out_dir, k)
        if open(p, 'rb').read(8) != b'\x89PNG\r\n\x1a\n': png_bad.append(k)
rep['png_bad_magic'] = png_bad
json.dump(rep, open(out_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('amr bytes=%d sha256=%s members=%d uncompressed=%d all_deflate=%s testzip=%s' % (rep['amr']['bytes'], rep['amr']['sha256'], rep['amr']['members'], rep['amr']['uncompressed_bytes'], rep['amr']['all_deflate'], rep['amr']['testzip']))
print('manifest top_keys=%s' % list(m.keys()))
print('manifest appName=%s version=%s appid=%s quickjs=%s meta=%s' % (m.get('appName'), m.get('version'), m.get('appid'), m.get('quickjs'), m.get('meta')))
print('props=%s' % json.dumps(m.get('props'), ensure_ascii=False))
print('cert entries=%d ext=%s ok=%d bad=%d missing=%d' % (len(cert), rep['cert_check']['cert_ext'], ok, len(bad), len(missing)))
print('disk files=%d bytes=%d by_class=%s' % (rep['files']['count'], rep['files']['bytes'], {k:v['count'] for k,v in rep['files']['by_class'].items()}))
print('not_in_cert=%s' % rep['cert_check']['disk_not_in_cert'])
for k, v in rep['hashes'].items():
    print('  %-46s %8d md5=%s sha256=%s' % (k, v['bytes'], v['md5'], v['sha256'][:16]))
