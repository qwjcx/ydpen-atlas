#!/usr/bin/env python3
"""Unpack a preset .amr (ZIP) into a scratch directory (Tier 0; never keep raw inside evidence/).
Usage: python3 unpack_amr.py <preset.amr> <scratch_dir>
Prints sha256/bytes of the .amr and member/file counts of the unpacked tree.
"""
import sys, os, zipfile, hashlib

src, dst = sys.argv[1], sys.argv[2]
h = hashlib.sha256()
with open(src, 'rb') as f:
    for c in iter(lambda: f.read(1 << 20), b''):
        h.update(c)
os.makedirs(dst, exist_ok=True)
with zipfile.ZipFile(src) as z:
    names = z.namelist()
    z.extractall(dst)
files = sum(len(fs) for _, _, fs in os.walk(dst))
print('amr_sha256=%s amr_bytes=%d zip_members=%d unpacked_files=%d' % (h.hexdigest(), os.path.getsize(src), len(names), files))
