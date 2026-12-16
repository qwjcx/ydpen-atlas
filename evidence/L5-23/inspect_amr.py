#!/usr/bin/env python3
"""L5-23 语文写作 amr 容器/manifest 原始检查（只读）。
用法: python3 inspect_amr.py <amr路径> [out.txt]
amr 可经 fetch_amr.sh 从快照服务器复取；本脚本不落盘任何成员原文。
"""
import zipfile, json, hashlib, collections, sys, os

P = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '8001733817189797.amr')
z = zipfile.ZipFile(P)
infos = z.infolist()
L = []
A = L.append
B = open(P, 'rb').read()
A('amr_bytes=%d' % len(B))
A('amr_sha256=%s' % hashlib.sha256(B).hexdigest())
A('amr_md5=%s' % hashlib.md5(B).hexdigest())
A('zip_comment_len=%d' % len(z.comment))
A('members=%d unique=%d' % (len(infos), len({i.filename for i in infos})))
A('total_uncompressed=%d total_compressed=%d' % (sum(i.file_size for i in infos), sum(i.compress_size for i in infos)))
A('compress_types=%s' % dict(collections.Counter(i.compress_type for i in infos)))
A('zip64=%s' % any(i.file_size >= 0xffffffff for i in infos))
A('dates=%s' % collections.Counter('%04d-%02d-%02d' % (i.date_time[0], i.date_time[1], i.date_time[2]) for i in infos).most_common(5))
A('dirs=%d' % sum(1 for i in infos if i.filename.endswith('/')))
ext = collections.Counter()
for i in infos:
    n = i.filename
    if n.endswith('/'): continue
    base = n.rsplit('/', 1)[-1]
    ext[('js.bin' if base.endswith('.js.bin') else (base.rsplit('.', 1)[-1].lower() if '.' in base else '(noext)'))] += 1
A('ext_counts=%s' % dict(ext))
A('top_dirs=%s' % dict(collections.Counter(i.filename.split('/')[0] for i in infos)))
for i in sorted(infos, key=lambda x: -x.file_size)[:20]:
    A('LARGEST %-75s %10d' % (i.filename, i.file_size))
m = json.loads(z.read('manifest.json').decode('utf-8'))
A('---MANIFEST---')
A('top_keys=%s' % list(m.keys()))
for k in ('appName', 'version', 'appid', 'icon', 'quickjs', 'meta'):
    A('%s=%s' % (k, json.dumps(m.get(k), ensure_ascii=False)))
pr = m.get('props', {})
A('props_keys=%s' % list(pr.keys()))
A('props=%s' % json.dumps({k: v for k, v in pr.items() if k != 'cert'}, ensure_ascii=False)[:4000])
c = m.get('cert', {})
A('cert_entries=%d cert_size_sum=%d' % (len(c), sum(v['size'] for v in c.values())))
A('cert_fields=%s' % sorted({tuple(sorted(v.keys())) for v in c.values()}))
A('cert_ext=%s' % dict(collections.Counter(('js.bin' if k.endswith('.js.bin') else (k.rsplit('.', 1)[-1].lower() if '.' in k.rsplit('/', 1)[-1] else '(noext)')) for k in c)))
A('cert_so_keys=%s' % sorted(k for k in c if k.endswith('.so')))
names = set(i.filename for i in infos if not i.filename.endswith('/'))
A('cert_not_on_disk=%s' % sorted(set(c) - names))
A('disk_not_in_cert=%s' % sorted(names - set(c)))
bad = []
for k, v in c.items():
    if k not in names: continue
    b = z.read(k)
    if len(b) != v['size'] or hashlib.md5(b).hexdigest() != v['md5']: bad.append(k)
A('cert_mismatch=%d %s' % (len(bad), bad[:10]))
for k in sorted(k for k in c if k.endswith('.so')):
    A('CERT_SO %s size=%d md5=%s' % (k, c[k]['size'], c[k]['md5']))
for i in infos:
    if i.filename.endswith('.so') or i.filename == 'manifest.json' or i.filename == m.get('icon'):
        b = z.read(i)
        A('MEMBER %-70s %10d sha256=%s md5=%s' % (i.filename, len(b), hashlib.sha256(b).hexdigest(), hashlib.md5(b).hexdigest()))
A('---NON-ROOT JS.BIN---')
for n in sorted(names):
    if n.endswith('.js.bin') and '/' in n: A('JS ' + n)
A('---DIRS---')
d = collections.Counter()
for i in infos:
    parts = i.filename.split('/')
    d['/'.join(parts[:-1])] += 1
for k, v in d.most_common(40): A('DIR %-50s %d' % (k, v))
out = '\n'.join(L) + '\n'
if len(sys.argv) > 2:
    open(sys.argv[2], 'w', encoding='utf-8').write(out)
print(out[:12000])
