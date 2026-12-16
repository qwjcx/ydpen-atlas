#!/usr/bin/env python3
"""Recompute uid/gid distribution of the recovery ramdisk newc cpio (replay).
Reads <fw_dump>/recovery.img, extracts the gzip ramdisk (pos 9980928, size 55272426),
parses newc cpio headers and prints ownership counts + every non-(0,0) entry.
Usage: python probe_cpio_ownership.py [--fw <fw_dump>] [--out <txt>]
"""
import os, sys, gzip, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); BUCKET = os.path.dirname(HERE)
DEFAULT_FW = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(BUCKET))), 'fw_dump')
RAM_POS, RAM_SIZE = 9980928, 55272426

def parse_newc(raw):
    off = 0; out = []
    while raw[off:off+6] in (b'070701', b'070702'):
        hdr = raw[off:off+110]
        f = [int(hdr[6+i*8:6+(i+1)*8], 16) for i in range(13)]
        ino, mode, uid, gid, nlink, mtime, filesize, dmaj, dmin, rmaj, rmin, namesize, chk = f
        name = raw[off+110:off+110+namesize-1].decode('utf-8', 'replace')
        dataoff = (off + 110 + namesize + 3) & ~3
        if name == 'TRAILER!!!': break
        out.append({'name': name, 'mode': mode, 'uid': uid, 'gid': gid, 'size': filesize})
        off = (dataoff + filesize + 3) & ~3
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fw', default=DEFAULT_FW)
    ap.add_argument('--out', default=os.path.join(BUCKET, '09_cpio_ownership.txt'))
    a = ap.parse_args()
    img = open(os.path.join(a.fw, 'recovery.img'), 'rb').read()
    raw = gzip.decompress(img[RAM_POS:RAM_POS + RAM_SIZE])
    ms = parse_newc(raw)
    from collections import Counter
    dist = Counter((m['uid'], m['gid']) for m in ms)
    uid0 = sum(1 for m in ms if m['uid'] == 0); gid0 = sum(1 for m in ms if m['gid'] == 0)
    both0 = sum(1 for m in ms if m['uid'] == 0 and m['gid'] == 0)
    nonzero = [m for m in ms if m['uid'] != 0 or m['gid'] != 0]
    L = []
    L.append('# L1-03 09 recovery ramdisk newc cpio 的 uid/gid 真实分布（replay）')
    L.append('# 来源: fw_dump/recovery.img ramdisk pos=%d size=%d -> gzip -> newc cpio' % (RAM_POS, RAM_SIZE))
    L.append('# 解析口径: newc 头 13 个 8-hex 字段中的第 3、4 个 (ino, mode, uid, gid, ...); 不含 TRAILER!!!')
    L.append('')
    L.append('total_entries = %d' % len(ms))
    L.append('uid == 0   : %d / %d' % (uid0, len(ms)))
    L.append('gid == 0   : %d / %d' % (gid0, len(ms)))
    L.append('uid=0,gid=0: %d / %d' % (both0, len(ms)))
    L.append('non-(0,0)  : %d' % len(nonzero))
    L.append('')
    L.append('## (uid,gid) 分布')
    for (u, g), c in sorted(dist.items(), key=lambda kv: (-kv[1], kv[0])):
        L.append('  uid=%-5d gid=%-5d count=%d' % (u, g, c))
    L.append('')
    L.append('## 非 (0,0) 条目清单（name | mode | uid | gid | size）')
    for m in nonzero:
        L.append('  %s | %o | %d | %d | %d' % (m['name'], m['mode'], m['uid'], m['gid'], m['size']))
    L.append('')
    L.append('## 逐类（mode & 0170000）非 (0,0) 计数')
    tc = Counter(m['mode'] & 0o170000 for m in nonzero)
    for t, c in sorted(tc.items()): L.append('  type=%o count=%d' % (t, c))
    txt = '\n'.join(L) + '\n'
    open(a.out, 'w', encoding='utf-8', newline='\n').write(txt)
    print(txt)

if __name__ == '__main__': main()
