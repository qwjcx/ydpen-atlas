#!/usr/bin/env python3
"""L5-14 背诵 (8001678699362882) 的 .amr 容器审计（只读 ZIP 元数据）。
用法: python3 amr_audit.py <路径.amr> <输出目录>
"""
import sys, os, json, hashlib, zipfile, collections

AMR, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

z = zipfile.ZipFile(AMR)
infos = z.infolist()
names = [i.filename for i in infos]
m = json.loads(z.read('manifest.json').decode('utf-8'))
cert = m['cert']
bad = []
for k in cert:
    if k not in names:
        bad.append([k, 'missing'])
        continue
    info = z.getinfo(k)
    data = z.read(k)
    if info.file_size != cert[k]['size'] or hashlib.md5(data).hexdigest() != cert[k]['md5']:
        bad.append([k, 'mismatch'])
lines = [
    'file=%s' % os.path.basename(AMR),
    'size=%d' % os.path.getsize(AMR),
    'sha256=%s' % sha256(AMR),
    'zip_members=%d' % len(infos),
    'zip_uncompressed_sum=%d' % sum(i.file_size for i in infos),
    'zip_compressed_sum=%d' % sum(i.compress_size for i in infos),
    'zip_comment_len=%d' % len(z.comment),
    'zip_dup_names=%d' % (len(names) - len(set(names))),
    'zip_methods=%s' % dict(collections.Counter(i.compress_type for i in infos)),
    'zip_dates=%s' % sorted({('%04d-%02d-%02d' % i.date_time[:3]) for i in infos}),
    'zip_zip64=%s' % any(i.file_size > 0xffffffff for i in infos),
    'zip_topdirs=%s' % dict(collections.Counter(n.split('/')[0] if '/' in n else '(root)' for n in names)),
    'zip_exts=%s' % dict(collections.Counter(os.path.splitext(n)[1] or '(noext)' for n in names)),
    'manifest_len=%d' % z.getinfo('manifest.json').file_size,
    'manifest_sha256=%s' % hashlib.sha256(z.read('manifest.json')).hexdigest(),
    'manifest_md5=%s' % hashlib.md5(z.read('manifest.json')).hexdigest(),
    'manifest_top_keys=%s' % list(m.keys()),
    'manifest_appid=%s appName=%s version=%s' % (m['appid'], m['appName'], m['version']),
    'manifest_quickjs=%s meta=%s' % (json.dumps(m['quickjs']), json.dumps(m.get('meta'))),
    'manifest_props=%s' % json.dumps(m.get('props'), ensure_ascii=False),
    'cert_entries=%d' % len(cert),
    'cert_size_sum=%d' % sum(v['size'] for v in cert.values()),
    'cert_verify_bad=%d %s' % (len(bad), bad[:5]),
    'manifest_not_in_cert=%s' % ('manifest.json' not in cert),
    'testzip_bad_member=%s' % z.testzip(),
]
open(os.path.join(OUT, 'amr_audit.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('OK', len(infos), len(bad))
