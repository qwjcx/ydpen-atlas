#!/usr/bin/env python3
"""L5-36 zip container inspection + local extraction (Tier 0 stays in private vault).
Usage: python unpack_amr.py <amr_path> <out_dir> <report_json>
"""
import sys, os, json, hashlib, zipfile, collections, datetime

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

def main():
    amr, outdir, rep = sys.argv[1], sys.argv[2], sys.argv[3]
    info = {'amr_bytes': os.path.getsize(amr), 'amr_sha256': sha256_file(amr)}
    z = zipfile.ZipFile(amr)
    infos = z.infolist()
    names = [i.filename for i in infos]
    info['member_count'] = len(infos)
    info['duplicate_names'] = len(names) - len(set(names))
    info['comment_bytes'] = len(z.comment)
    info['compress_types'] = dict(collections.Counter(str(i.compress_type) for i in infos))
    dates = sorted({('%04d-%02d-%02d' % i.date_time[:3]) for i in infos})
    info['member_dates'] = dates[:5] + (['...'] if len(dates) > 5 else [])
    info['zip64_members'] = sum(1 for i in infos if i.file_size >= (1 << 32))
    info['file_size_sum'] = sum(i.file_size for i in infos)
    info['compress_size_sum'] = sum(i.compress_size for i in infos)
    info['has_dirs'] = sum(1 for i in infos if i.is_dir())
    info['first_bad_member'] = z.testzip()
    os.makedirs(outdir, exist_ok=True)
    for i in infos:
        # defensive: refuse absolute or traversal names
        n = i.filename.replace('\\', '/')
        if n.startswith('/') or '..' in n.split('/'):
            raise SystemExit('unsafe member name: ' + i.filename)
    z.extractall(outdir)
    # ext counts
    def ext(n):
        b = n.rsplit('/', 1)[-1]
        return b.rsplit('.', 1)[-1] if '.' in b else '(noext)'
    extc = collections.Counter(ext(i.filename) for i in infos if not i.is_dir())
    info['ext_counts'] = dict(sorted(extc.items()))
    # top-level dirs
    top = collections.Counter((i.filename.split('/')[0] + '/') if '/' in i.filename else '.' for i in infos if not i.is_dir())
    info['top_level'] = dict(sorted(top.items()))
    # largest members
    info['largest_members'] = [{'name': i.filename, 'size': i.file_size} for i in sorted(infos, key=lambda x: -x.file_size)[:12]]
    json.dump(info, open(rep, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('OK members=%d files=%d bytes=%d sha=%s' % (len(infos), info['file_size_sum'], info['amr_bytes'], info['amr_sha256'][:16]))

main()
