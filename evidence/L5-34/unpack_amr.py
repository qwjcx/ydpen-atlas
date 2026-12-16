#!/usr/bin/env python3
"""Unpack preset .amr (ZIP) into a scratch dir outside the public evidence tree.
Usage: python3 unpack_amr.py <preset.amr> <scratch_dir>
Prints sha256/bytes/member counts; does not write the raw archive into evidence/.
"""
import sys, os, zipfile, hashlib

src, dst = sys.argv[1], sys.argv[2]
b = open(src, 'rb').read()
print('amr=%s bytes=%d sha256=%s' % (os.path.basename(src), len(b), hashlib.sha256(b).hexdigest()))
os.makedirs(dst, exist_ok=True)
with zipfile.ZipFile(src) as z:
    names = z.namelist()
    z.extractall(dst)
    print('members=%d files=%d dirs=%d comment_len=%d' % (len(names), sum(1 for n in names if not n.endswith('/')),
          sum(1 for n in names if n.endswith('/')), len(z.comment)))
total = 0
for root, ds, fs in os.walk(dst):
    for f in fs:
        total += os.path.getsize(os.path.join(root, f))
print('unpacked_bytes=%d' % total)
