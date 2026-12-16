#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zip_inspect.py — .amr（ZIP 容器）结构审计。
用法: python zip_inspect.py <.amr 路径>   # 输出 zip_audit.txt 到本脚本目录
"""
import sys, os, zipfile, hashlib, collections

HERE = os.path.dirname(os.path.abspath(__file__))
AMR = sys.argv[1]
z = zipfile.ZipFile(AMR)
infos = z.infolist()
names = [i.filename for i in infos]
ext = collections.Counter()
for i in infos:
    b = i.filename.rsplit('/', 1)[-1]
    ext[b.rsplit('.', 1)[-1] if '.' in b else '(noext)'] += 1
topdirs = collections.Counter(i.filename.split('/', 1)[0] if '/' in i.filename else '(root)' for i in infos)
h = hashlib.sha256(open(AMR, 'rb').read()).hexdigest()
lines = [
 'amr_bytes=%d' % os.path.getsize(AMR),
 'amr_sha256=%s' % h,
 'members=%d' % len(infos),
 'duplicate_names=%d' % (len(names) - len(set(names))),
 'dir_entries=%d' % sum(1 for i in infos if i.is_dir()),
 'compression_types=%s' % dict(collections.Counter(i.compress_type for i in infos)),
 'zip64=%s' % any(i.file_size > 0xFFFFFFFF for i in infos),
 'dates=%s' % sorted(set('%04d-%02d-%02d' % i.date_time[:3] for i in infos)),
 'comment_len=%d' % len(z.comment),
 'backslash_names=%d' % sum(1 for n in names if chr(92) in n),
 'abs_or_dotdot=%d' % sum(1 for n in names if n.startswith('/') or '..' in n.split('/')),
 'uncompressed_bytes=%d' % sum(i.file_size for i in infos),
 'compressed_bytes=%d' % sum(i.compress_size for i in infos),
 'ext=%s' % dict(ext),
 'topdirs=%s' % dict(topdirs),
]
open(os.path.join(HERE, 'zip_audit.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
