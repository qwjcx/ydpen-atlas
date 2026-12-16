import os, sys, zipfile, struct, collections
base = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ROOTFS_X', 'rootfs_x')
zp = os.path.join(base, 'oem/YoudaoDictPen/output/nmt/llmModel/model.npz')
zf = zipfile.ZipFile(zp)
c = collections.Counter()
for zi in zf.infolist():
    with zf.open(zi) as f:
        b = f.read(12)
    c[(b[:6].hex(), b[6], b[7], struct.unpack('<H', b[8:10])[0])] += 1
print('entries:', sum(c.values()))
for k, v in c.items():
    print('magic=%s version=%d.%d header_len=%d -> %d entries' % (k[0], k[1], k[2], k[3], v))
