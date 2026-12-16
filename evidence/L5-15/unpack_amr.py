#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""unpack_amr.py - verify an .amr (ZIP) and extract to a scratch dir; print ZIP metadata.
Usage: python3 unpack_amr.py <amr> <outdir> [--json out.json]
Scratch dir is NOT part of the evidence bundle."""
import sys, os, json, hashlib, zipfile

def main():
    amr, out = sys.argv[1], sys.argv[2]
    jout = sys.argv[sys.argv.index('--json')+1] if '--json' in sys.argv else None
    raw = open(amr,'rb').read()
    z = zipfile.ZipFile(amr)
    infos = z.infolist()
    dirs = [i for i in infos if i.is_dir()]
    files = [i for i in infos if not i.is_dir()]
    comments = [i.filename for i in infos if i.comment]
    meta = {
        'amr_bytes': len(raw),
        'amr_sha256': hashlib.sha256(raw).hexdigest(),
        'members': len(infos),
        'file_members': len(files),
        'dir_members': len(dirs),
        'uncompressed_bytes': sum(i.file_size for i in infos),
        'compressed_bytes': sum(i.compress_size for i in infos),
        'compress_types': sorted(set(i.compress_type for i in infos)),
        'zip64': any(i.file_size > 0xFFFFFFFF for i in infos),
        'member_comments': len(comments),
        'zip_comment_bytes': len(z.comment),
        'duplicate_names': len(infos) - len(set(i.filename for i in infos)),
        'member_dates': sorted(set('%04d-%02d-%02d' % i.date_time[:3] for i in infos)),
        'files': [{'name': i.filename, 'size': i.file_size, 'csize': i.compress_size, 'crc': format(i.CRC,'08x')} for i in infos],
    }
    os.makedirs(out, exist_ok=True)
    z.extractall(out)
    print(json.dumps({k:v for k,v in meta.items() if k!='files'}, ensure_ascii=False, indent=1))
    if jout:
        json.dump(meta, open(jout,'w',encoding='utf-8'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
