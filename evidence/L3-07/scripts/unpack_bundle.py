#!/usr/bin/env python3
# unpack_bundle.py -- decode the ASCII bundle produced by:
#   python3 netlib_scan.py --root <rootfs_x> --bundle > bundle.json
# Usage: python3 unpack_bundle.py bundle.json <outdir>
import base64, gzip, json, os, sys

def main():
    src, outdir = sys.argv[1], sys.argv[2]
    bundle = json.load(open(src, encoding='ascii'))
    os.makedirs(outdir, exist_ok=True)
    for name, b64 in bundle.items():
        data = gzip.decompress(base64.b64decode(b64))
        open(os.path.join(outdir, name), 'wb').write(data)
        print(name, len(data))

if __name__ == '__main__':
    main()
