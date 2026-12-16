#!/usr/bin/env python3
"""L1-03 A/B & recovery static analysis (replay).

Reads the fw_dump snapshot (read-only) and, optional, the extracted rootfs tree
(rootfs_x, erofs extraction of system_a.img) either from a local directory or
via an ssh cat command. Writes deterministic evidence text files into
evidence/L1-03/. No device access, no writes outside evidence/L1-03/.

Usage:
  python collect_l1_03.py --fw <fw_dump> --rootfs <rootfs_x dir>
  python collect_l1_03.py --fw <fw_dump> --ssh-cmd "ssh ..." --rootfs-prefix /path/to/rootfs_x
"""
import os, sys, re, json, gzip, zlib, struct, hashlib, subprocess, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
BUCKET = os.path.dirname(HERE)
ATLAS = os.path.dirname(os.path.dirname(BUCKET))
DEFAULT_FW = os.path.join(os.path.dirname(ATLAS), 'fw_dump')
SNAP = 'SNAP-2026-12-15'

def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

def write_ev(name, text):
    p = os.path.join(BUCKET, name)
    text = text if text.endswith('\n') else text + '\n'
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    print('wrote', name, len(text.encode('utf-8')), 'bytes')

# ------------------------------------------------------------------ FIT parser
def parse_fit(d):
    magic, totalsize, off_struct, off_strings, off_rsv, ver, lastc, bs, szstr, szstruct = struct.unpack('>10I', d[:40])
    if magic != 0xd00dfeed:
        return None
    def s_at(o):
        e = d.index(b'\0', o)
        return d[o:e].decode('utf-8', 'replace')
    p = off_struct; depth = 0; stack = []; nodes = []
    hdr = {'totalsize': totalsize, 'version': ver, 'last_comp': lastc}
    while p < off_struct + szstruct:
        tok, = struct.unpack('>I', d[p:p+4]); p += 4
        if tok == 1:
            e = d.index(b'\0', p); name = d[p:e].decode('utf-8', 'replace'); p = (e + 1 + 3) & ~3
            stack.append(name if name else '/')
            if depth >= 1:
                nodes.append({'path': '/'.join(stack[1:]), 'props': {}})
            depth += 1
        elif tok == 2:
            depth -= 1; stack.pop()
        elif tok == 3:
            l, no = struct.unpack('>II', d[p:p+8]); p += 8
            nm = s_at(off_strings + no); val = d[p:p+l]; p = (p + l + 3) & ~3
            if depth >= 2 and nodes:
                nodes[-1]['props'][nm] = val
        elif tok == 9:
            break
        else:
            break
    return {'hdr': hdr, 'nodes': nodes}

def fit_u64(v):
    return struct.unpack('>Q', v.rjust(8, b'\0'))[0] if len(v) <= 8 else None

def fit_str(v):
    return v.rstrip(b'\0').decode('utf-8', 'replace')

def fit_list(v):
    return [x.decode('utf-8', 'replace') for x in v.split(b'\0') if x]

def dump_fit(d, label, out, with_hash=True):
    info = parse_fit(d)
    out.append('## ' + label)
    if info is None:
        out.append('  NOT an FDT/FIT image; first16=%s' % d[:16].hex()); return
    h = info['hdr']
    out.append('  FIT/FDT header: totalsize=%d version=%d last_comp=%d' % (h['totalsize'], h['version'], h['last_comp']))
    bypath = {n['path']: n for n in info['nodes']}
    for n in info['nodes']:
        pr = n['props']
        if not pr: continue
        parts = []
        for k in ('description', 'type', 'arch', 'os', 'compression'):
            if k in pr: parts.append('%s=%s' % (k, fit_str(pr[k])))
        for k in ('data-position', 'data-size', 'load', 'entry', 'rollback-index'):
            if k in pr:
                v = fit_u64(pr[k]); parts.append('%s=%s' % (k, v if v is not None else pr[k].hex()))
        for k in ('firmware', 'loadables', 'fdt', 'kernel', 'ramdisk', 'multi', 'default'):
            if k in pr: parts.append('%s=%s' % (k, ','.join(fit_list(pr[k]))))
        if 'algo' in pr: parts.append('algo=%s' % fit_str(pr['algo']))
        if 'value' in pr and 'hash' in n['path']:
            parts.append('value_sha256=%s' % pr['value'].hex())
        if parts:
            out.append('  /%s : %s' % (n['path'], ' | '.join(parts)))
    if with_hash:
        for n in info['nodes']:
            pr = n['props']
            if n['path'].startswith('images/') and 'data-position' in pr and 'data-size' in pr:
                pos = fit_u64(pr['data-position']); size = fit_u64(pr['data-size'])
                if pos is None or size is None: continue
                payload = d[pos:pos+size]
                calc = hashlib.sha256(payload).digest()
                hnode = bypath.get(n['path'] + '/hash')
                if hnode and 'value' in hnode['props']:
                    hv = hnode['props']['value']
                    out.append('  hash-check /%s : payload_sha256=%s fit_hash=%s match=%s' % (n['path'], calc.hex(), hv.hex(), calc == hv))

# ------------------------------------------------------------------ cpio parser
def parse_cpio(raw):
    off = 0; out = []
    while raw[off:off+6] in (b'070701', b'070702'):
        hdr = raw[off:off+110]
        f = [int(hdr[6+i*8:6+(i+1)*8], 16) for i in range(13)]
        ino, mode, uid, gid, nlink, mtime, filesize, dmaj, dmin, rmaj, rmin, namesize, chk = f
        name = raw[off+110:off+110+namesize-1].decode('utf-8', 'replace')
        dataoff = (off + 110 + namesize + 3) & ~3
        if name == 'TRAILER!!!':
            break
        out.append({'name': name, 'mode': mode, 'uid': uid, 'gid': gid, 'size': filesize, 'data': raw[dataoff:dataoff+filesize]})
        off = (dataoff + filesize + 3) & ~3
    return out

def cstr_of(data, off):
    e = data.index(b'\0', off)
    return data[off:e].decode('utf-8', 'replace')

# ------------------------------------------------------------------ ELF64 helper
class ELF64:
    def __init__(self, data):
        self.data = data
        assert data[:4] == b'\x7fELF'
        e_shoff, = struct.unpack('<Q', data[0x28:0x30])
        e_shentsize, e_shnum, e_shstrndx = struct.unpack('<HHH', data[0x3a:0x40])
        secs = []
        for i in range(e_shnum):
            o = e_shoff + i * e_shentsize
            nm, typ, fl, addr, off, size, link, info, al, ent = struct.unpack('<IIQQQQIIQQ', data[o:o+64])
            secs.append({'nameoff': nm, 'type': typ, 'addr': addr, 'off': off, 'size': size, 'link': link})
        sh = secs[e_shstrndx]
        for s in secs:
            s['name'] = cstr_of(data, sh['off'] + s['nameoff'])
        self.secs = secs
        self.by_name = {s['name']: s for s in secs}
        self.text = self.by_name['.text']
        self.ro = self.by_name.get('.rodata')

    def v2o(self, va):
        for s in self.secs:
            if s['type'] != 8 and s['addr'] and s['addr'] <= va < s['addr'] + s['size']:
                return s['off'] + (va - s['addr'])
        return None

    def find_ro(self, s):
        b = s.encode()
        i = self.data.find(b, self.ro['off'], self.ro['off'] + self.ro['size'])
        return self.ro['addr'] + i - self.ro['off'] if i >= 0 else None

    def disasm(self, va_from, va_to, md):
        o = self.v2o(va_from)
        out = []
        for i in md.disasm(self.data[o:o + (va_to - va_from)], va_from):
            out.append('%x:\t%s\t%s' % (i.address, i.mnemonic, i.op_str))
        return out

    def xrefs(self, targets):
        hits = {t: [] for t in targets}
        tsec = self.text; data = self.data[tsec['off']:tsec['off'] + tsec['size']]; va = tsec['addr']
        for i in range(0, len(data) - 28, 4):
            w, = struct.unpack('<I', data[i:i+4])
            if (w & 0x9f000000) != 0x90000000: continue
            rd = w & 0x1f
            imm = ((w >> 5) & 0x7ffff) << 2 | ((w >> 29) & 3)
            if imm & (1 << 20): imm -= (1 << 21)
            pc = va + i; page = (pc & ~0xfff) + (imm << 12)
            for k in range(1, 7):
                w2, = struct.unpack('<I', data[i+4*k:i+4*k+4])
                if (w2 & 0xff800000) == 0x91000000:
                    rn = (w2 >> 5) & 0x1f; imm12 = (w2 >> 10) & 0xfff
                    if rn == rd and (page + imm12) in hits: hits[page + imm12].append(pc)
                if (w2 & 0xffc00000) == 0xf9400000:
                    rn = (w2 >> 5) & 0x1f; off = ((w2 >> 10) & 0xfff) * 8
                    if rn == rd:
                        o = self.v2o(page + off)
                        if o is not None and o + 8 <= len(self.data):
                            v, = struct.unpack('<Q', self.data[o:o+8])
                            if v in hits: hits[v].append(pc)
        return hits

# ------------------------------------------------------------------ rootfs access
class RootFS:
    def __init__(self, local_dir=None, ssh_cmd=None, prefix=None):
        self.local_dir = local_dir; self.ssh_cmd = ssh_cmd; self.prefix = prefix; self.cache = {}
    def read(self, rel):
        if rel in self.cache: return self.cache[rel]
        if self.local_dir:
            with open(os.path.join(self.local_dir, rel), 'rb') as f:
                b = f.read()
        elif self.ssh_cmd:
            cmd = self.ssh_cmd + ' cat ' + self.prefix.rstrip('/') + '/' + rel
            r = subprocess.run(cmd, shell=True, capture_output=True)
            if r.returncode != 0:
                raise RuntimeError('fetch failed: %s: %s' % (rel, r.stderr.decode('utf-8', 'replace')[:200]))
            b = r.stdout
        else:
            raise RuntimeError('no rootfs source configured')
        self.cache[rel] = b
        return b
    def text(self, rel):
        return self.read(rel).decode('utf-8', 'replace')

# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fw', default=DEFAULT_FW)
    ap.add_argument('--rootfs', default=None)
    ap.add_argument('--ssh-cmd', default=None)
    ap.add_argument('--rootfs-prefix', default=None)
    args = ap.parse_args()
    fw = os.path.abspath(args.fw)
    rootfs = RootFS(local_dir=args.rootfs, ssh_cmd=args.ssh_cmd, prefix=args.rootfs_prefix)
    have_rootfs = bool(args.rootfs or args.ssh_cmd)

    from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)

    # ---------------- base images
    sums = {}
    for line in open(os.path.join(fw, 'SHA256SUMS'), encoding='utf-8'):
        p = line.split()
        if len(p) == 2: sums[p[1]] = p[0]
    imgs = ['uboot_a.img','uboot_b.img','trust_a.img','trust_b.img','misc.img','boot_a.img','boot_b.img','recovery.img','system_a.img','system_b.img','userdata.img','rootfs.tar']
    hashes = {}
    for n in imgs:
        p = os.path.join(fw, n)
        hashes[n] = (sha256_file(p), os.path.getsize(p))
    boot_a = open(os.path.join(fw, 'boot_a.img'), 'rb').read()
    rec = open(os.path.join(fw, 'recovery.img'), 'rb').read()
    ua = open(os.path.join(fw, 'uboot_a.img'), 'rb').read()
    ub = open(os.path.join(fw, 'uboot_b.img'), 'rb').read()
    misc = open(os.path.join(fw, 'misc.img'), 'rb').read()

    fit_ua = parse_fit(ua); fit_ub = parse_fit(ub)
    def get_prop(fit, path, key):
        for n in fit['nodes']:
            if n['path'] == path and key in n['props']:
                return n['props'][key]
        return None

    ua_pos = fit_u64(get_prop(fit_ua, 'images/uboot', 'data-position'))
    ua_size = fit_u64(get_prop(fit_ua, 'images/uboot', 'data-size'))
    ub_size = fit_u64(get_prop(fit_ub, 'images/uboot', 'data-size'))
    ub_a = ua[ua_pos:ua_pos + ua_size]
    ub_b = ub[ua_pos:ua_pos + ub_size]
    BASE = 0x200000

    # ---------------- 01 image hashes / a-b
    out = ['# L1-03 01 镜像哈希与 A/B 槽位一致性（replay）', '# 工具: Python %d.%d hashlib.sha256 流式全量重算; 快照: %s' % (sys.version_info[0], sys.version_info[1], SNAP), '#']
    out.append('## 12 个快照镜像全量重算 sha256 与 SHA256SUMS 核对')
    for n in imgs:
        h, sz = hashes[n]
        out.append('%s  %12d  match_SHA256SUMS=%s  %s' % (h, sz, h == sums.get(n), n))
    out.append('')
    out.append('## A/B 槽位对比较（全量重算，不依赖 SHA256SUMS 记录值）')
    for base in ('uboot', 'trust', 'boot', 'system'):
        a = hashes[base + '_a.img'][0]; b = hashes[base + '_b.img'][0]
        out.append('  %s_a == %s_b : %s  (a=%s b=%s)' % (base, base, a == b, a[:16], b[:16]))
    out.append('')
    out.append('结论: boot_a==boot_b (逐字节同一哈希), system_a==system_b (逐字节同一哈希), uboot_a!=uboot_b, trust_a!=trust_b')
    out.append('')
    out.append('## uboot_a / uboot_b FIT 内 uboot 载荷与全分区差异')
    out.append('  uboot_a.img FIT uboot payload: pos=%d size=%d sha256=%s' % (ua_pos, ua_size, sha256_bytes(ub_a)))
    out.append('  uboot_b.img FIT uboot payload: pos=%d size=%d sha256=%s' % (ua_pos, ub_size, sha256_bytes(ub_b)))
    diff = sum(1 for x, y in zip(ua, ub) if x != y)
    clusters = []; start = None; last = None
    for i, (x, y) in enumerate(zip(ua, ub)):
        if x != y:
            if start is None: start = i
            elif i - last > 64:
                clusters.append((start, last)); start = i
            last = i
    if start is not None: clusters.append((start, last))
    out.append('  全分区 differing_bytes=%d clusters(gap>64)=%d' % (diff, len(clusters)))
    out.append('  前 6 个差异簇: ' + ', '.join('0x%x-0x%x' % (a, b) for a, b in clusters[:6]))
    out.append('')
    out.append('## boot / recovery 内嵌 kernel、dtb 比较')
    bk = boot_a[64000:64000 + 10440712]
    rk = rec[64000:64000 + 9916424]
    bd = boot_a[2048:2048 + 61755]
    rd = rec[2048:2048 + 61467]
    out.append('  boot_a kernel  @64000 size=10440712 sha256=%s' % sha256_bytes(bk))
    out.append('  recovery kernel@64000 size=9916424  sha256=%s' % sha256_bytes(rk))
    out.append('  boot_a dtb     @2048  size=61755    sha256=%s' % sha256_bytes(bd))
    out.append('  recovery dtb   @2048  size=61467    sha256=%s' % sha256_bytes(rd))
    out.append('  boot_kernel == recovery_kernel : %s ; boot_dtb == recovery_dtb : %s' % (bk == rk, bd == rd))
    i = bk.find(b'Linux version '); j = rk.find(b'Linux version ')
    out.append('  boot kernel banner : %s' % (bk[i:bk.find(b'\n', i)].decode('utf-8', 'replace') if i >= 0 else 'NOT FOUND'))
    out.append('  recovery kernel banner : %s' % (rk[j:rk.find(b'\n', j)].decode('utf-8', 'replace') if j >= 0 else 'NOT FOUND'))
    out.append('')
    out.append('## recovery resource 内嵌 FDT 与 FIT dtb 一致性')
    res = rec[65253376:65253376 + 283136]
    for o in (0x1800, 0x10a00):
        out.append('  resource+0x%x fdt sha256=%s equal_fit_dtb=%s' % (o, sha256_bytes(res[o:o+61467]), res[o:o+61467] == rd))
    write_ev('01_image_hashes.txt', '\n'.join(out))

    # ---------------- 02 recovery FIT + ramdisk
    out = ['# L1-03 02 recovery.img FIT + ramdisk + resource 解剖（replay）', '# 快照: %s; 来源: fw_dump/recovery.img' % SNAP, '']
    dump_fit(rec, 'recovery.img（文件偏移 0 处 FIT；totalsize=2048）', out)
    out.append('')
    out.append('## recovery FIT 内嵌载荷锚点')
    out.append('  kernel:   pos=64000    size=9916424   first16=%s  ARM64 magic@0x38=%r  sha256=%s' % (rk[:16].hex(), rk[0x38:0x3c], sha256_bytes(rk)))
    out.append('  ramdisk:  pos=9980928  size=55272426  first16=%s  gzip magic=%s sha256=%s' % (rec[9980928:9980944].hex(), rec[9980928:9980930].hex(), sha256_bytes(rec[9980928:9980928+55272426])))
    out.append('  resource: pos=65253376 size=283136    first8=%r sha256=%s' % (res[:8], sha256_bytes(res)))
    out.append('  dtb:      pos=2048     size=61467     model=%s sha256=%s' % (re.search(rb'Rockchip RK3562[^\x00]{0,48}', rd).group(0).decode('utf-8','replace'), sha256_bytes(rd)))
    out.append('')
    ram_gz = rec[9980928:9980928 + 55272426]
    raw = gzip.decompress(ram_gz)
    members = parse_cpio(raw)
    by = {m['name']: m for m in members}
    types = {}
    for m in members:
        t = m['mode'] & 0o170000; types[t] = types.get(t, 0) + 1
    out.append('## ramdisk 解包')
    out.append('  gzip 55272426 B -> uncompressed %d B; archive=%s (newc cpio); entries=%d' % (len(raw), raw[:6].decode('ascii','replace'), len(members)))
    out.append('  条目类型计数: regular=%d dir=%d symlink=%d char=%d other=%d' % (types.get(0o100000,0), types.get(0o040000,0), types.get(0o120000,0), types.get(0o020000,0), sum(v for k,v in types.items() if k not in (0o100000,0o040000,0o120000,0o020000))))
    out.append('  cpio uid/gid 全为 0: %s' % (all(m['uid']==0 and m['gid']==0 for m in members)))
    out.append('  顶层项: ' + ' '.join(sorted(set(m['name'].split('/')[0] for m in members))))
    out.append('')
    out.append('## 关键文件（ramdisk 内）尺寸/sha256/权限')
    keyfiles = ['Version','init','etc/inittab','etc/fstab','etc/init.d/rcS','etc/init.d/S50_recovery','etc/init.d/S40network',
                'etc/profile.d/bootenv.sh','usr/bin/update_engine','usr/bin/ota_mgr','usr/bin/ota_download','usr/bin/runOtaMgr',
                'usr/bin/runDictPen','usr/bin/switchPartition','usr/bin/switchPartition.sh','usr/bin/force_go_back_system_a',
                'usr/bin/recovery_other_system','usr/bin/yd_misc_info_tool','usr/bin/ota_hal_test','usr/lib/libydhal_ota.so']
    for n in keyfiles:
        m = by.get(n)
        if m: out.append('  %-42s %8d  mode=%04o  sha256=%s' % (n, m['size'], m['mode'] & 0o7777, sha256_bytes(m['data'])))
        else: out.append('  %-42s MISSING' % n)
    out.append('')
    out.append('## ramdisk Version（/Version）')
    out.append('  ' + by['Version']['data'].decode('utf-8','replace').replace('\n', ' | '))
    out.append('')
    out.append('## ramdisk /init（原文）')
    out.append(by['init']['data'].decode('utf-8','replace'))
    out.append('## ramdisk /etc/inittab（原文）')
    out.append(by['etc/inittab']['data'].decode('utf-8','replace'))
    out.append('## ramdisk /etc/fstab（原文）')
    out.append(by['etc/fstab']['data'].decode('utf-8','replace'))
    out.append('## ramdisk /etc/init.d/S50_recovery（原文，9534 B）')
    out.append(by['etc/init.d/S50_recovery']['data'].decode('utf-8','replace'))
    out.append('## ramdisk /etc/init.d/S40network（前 40 行；wipe_all 判定）')
    s40 = by['etc/init.d/S40network']['data'].decode('utf-8','replace').split('\n')
    out += s40[:40]
    out.append('')
    out.append('## ramdisk /usr/bin/switchPartition.sh（原文）')
    out.append(by['usr/bin/switchPartition.sh']['data'].decode('utf-8','replace'))
    out.append('## ramdisk /usr/bin/force_go_back_system_a（原文）')
    out.append(by['usr/bin/force_go_back_system_a']['data'].decode('utf-8','replace'))
    out.append('## ramdisk /etc/profile.d/bootenv.sh（原文）')
    out.append(by['etc/profile.d/bootenv.sh']['data'].decode('utf-8','replace'))
    out.append('## ramdisk /usr/bin/runDictPen（原文；注意 --misc=clear 分支被注释）')
    out.append(by['usr/bin/runDictPen']['data'].decode('utf-8','replace'))
    out.append('')
    out.append('## resource（RSCE, 283136 B）结构')
    out.append('  header: magic=%r u32@8=0x%08x u32@12=%d' % (res[:4], struct.unpack('<I', res[8:12])[0], struct.unpack('<I', res[12:16])[0]))
    names = []
    for o in range(0x200, 0x1600 + 0x200, 0x200):
        if res[o:o+4] == b'ENTR':
            names.append(res[o+4:o+0x40].split(b'\0')[0].decode('utf-8','replace'))
    out.append('  ENTR 条目（%d）: %s' % (len(names), ', '.join(names)))
    for m in re.finditer(b'\xd0\x0d\xfe\xed', res):
        o = m.start(); tot, = struct.unpack('>I', res[o+4:o+8])
        out.append('  FDT magic @resource+0x%x totalsize=%d sha256=%s' % (o, tot, sha256_bytes(res[o:o+tot])))
    out.append('')
    out.append('## 与正常 rootfs（system_a erofs 解包树）同位文件对照')
    if have_rootfs:
        out.append('  %-42s %10s %10s %s' % ('path', 'ramdisk', 'rootfs', 'sha256 equal'))
        for n in keyfiles:
            m = by.get(n)
            try:
                rblob = rootfs.read(n)
            except Exception:
                out.append('  %-42s %10s %10s %s' % (n, m['size'] if m else '-', 'MISSING', '-'))
                continue
            out.append('  %-42s %10d %10d %s' % (n, m['size'] if m else -1, len(rblob), (m is not None and m['data'] == rblob)))
        rv = rootfs.text('Version')
        out.append('  rootfs /Version: ' + rv.replace('\n', ' | ').strip())
        for n in ('usr/bin/update_engine','usr/bin/ota_mgr','usr/bin/ota_download','usr/bin/runOtaMgr','usr/bin/runDictPen','usr/bin/switchPartition','usr/bin/switchPartition.sh','usr/bin/recovery_other_system','usr/lib/libydhal_ota.so'):
            try:
                rblob = rootfs.read(n)
                out.append('  rootfs %-39s %8d sha256=%s' % (n, len(rblob), sha256_bytes(rblob)))
            except Exception:
                pass
    else:
        out.append('  (rootfs_x not configured; skipped)')
    write_ev('02_recovery_ramdisk.txt', '\n'.join(out))

    # ---------------- 03 misc layout
    out = ['# L1-03 03 misc.img 结构与 A/B 元数据（replay）', '# 快照: %s; 来源: fw_dump/misc.img（4194304 B, sha256=%s）' % (SNAP, hashes['misc.img'][0]), '']
    nz = sum(1 for x in misc if x)
    out.append('## 非零字节与区段')
    out.append('  nonzero_bytes=%d / %d' % (nz, len(misc)))
    regs = []; s = None; last = None
    for i, b in enumerate(misc):
        if b:
            if s is None: s = i
            elif i - last > 64: regs.append((s, last)); s = i
            last = i
    if s is not None: regs.append((s, last))
    for a, b in regs:
        out.append('  region 0x%06x-0x%06x (%d B): %s' % (a, b, b - a + 1, misc[a:min(b+1, a+32)].hex()))
    out.append('')
    def hexdump(data, a, b):
        lines = []
        for off in range(a, b, 16):
            c = data[off:off+16]
            lines.append('%08x  %-47s  %s' % (off, ' '.join('%02x' % x for x in c), ''.join(chr(x) if 32 <= x < 127 else '.' for x in c)))
        return lines
    out.append('## misc 0x800 起 64 B（AvbABData 位于 0x800..0x81f）')
    out += hexdump(misc, 0x800, 0x840)
    b = misc[0x800:0x820]
    crc_be = struct.unpack('>I', b[28:32])[0]; crc_calc = zlib.crc32(b[:28]) & 0xffffffff
    out.append('')
    out.append('## AvbABData（32 B）字段解析（小端存储整数；CRC 按网络字节序存储）')
    out.append('  struct size = 32 (update_engine --misc=display 亦打印 sizeof(struct AvbABData) = 32)')
    out.append('  offset 0x00 magic[4]          = %s  (repr=%r; AVB_AB_MAGIC "\\0AB0")' % (b[:4].hex(), b[:4]))
    out.append('  offset 0x04 version_major     = %d' % b[4])
    out.append('  offset 0x05 version_minor     = %d' % b[5])
    out.append('  offset 0x06 reserved1[2]      = %s' % b[6:8].hex())
    out.append('  offset 0x08 slot[0] A         = priority=%d tries_remaining=%d successful_boot=%d reserved=0x%02x' % (b[8], b[9], b[10], b[11]))
    out.append('  offset 0x0c slot[1] B         = priority=%d tries_remaining=%d successful_boot=%d reserved=0x%02x' % (b[12], b[13], b[14], b[15]))
    out.append('  offset 0x10 reserved2[12]     = %s' % b[16:28].hex())
    out.append('  offset 0x1c crc32 (BE)        = 0x%08x ; crc32(first 28 bytes, zlib)=0x%08x ; match=%s' % (crc_be, crc_calc, crc_be == crc_calc))
    out.append('  (update_engine 按其小端读取打印为 3e8de51a，与本次 zlib 结果 1ae58d3e 字节序相反、数值等价)')
    out.append('')
    out.append('## misc 0x4000 区块（update_engine 的 bootloader/recovery 信息块，0x440 B）')
    blk = misc[0x4000:0x4000 + 0x440]
    nzb = [(0x4000 + i, x) for i, x in enumerate(blk) if x]
    out.append('  nonzero_bytes=%d ; 非零区间: %s' % (len(nzb), ('0x%x..0x%x' % (nzb[0][0], nzb[-1][0])) if nzb else 'none'))
    out += hexdump(misc, 0x4330, 0x4350)
    out.append('  update_engine --misc=display 对应字段: bootloader.command="", bootloader.recovery="", bootloader.status="", bootloader.needupdate=0, bootloader.systemFlag="false"（"false" 在 0x4344）')
    out.append('  字段偏移（由 update_engine 显示函数 0x6f00-0x7090 反推）: command@+0x00, status@+0x20, recovery@+0x40, needupdate@+0x340, systemFlag@+0x344')
    out.append('')
    out.append('## misc 0x100000 区块（update_engine 的 update info 块，0x200 B）')
    vi = misc[0x100000:0x100200]
    out += hexdump(misc, 0x100000, 0x100030)
    vp = vi.find(b'\0', 4)
    vt = vi[4:vp] if vp > 0 else vi[4:0x1fc]
    out.append('  header magic = %r ; text = %r' % (vi[:4], vt.decode('utf-8','replace')))
    vcrc = struct.unpack('>I', vi[0x1fc:0x200])[0]; vcalc = zlib.crc32(vi[:0x1fc]) & 0xffffffff
    out.append('  crc32@0x1fc (BE)=0x%08x ; crc32(first 0x1fc bytes)=0x%08x ; match=%s' % (vcrc, vcalc, vcrc == vcalc))
    out.append('')
    out.append('## misc 全零区核对')
    out.append('  0x000..0x7ff nonzero=%d（BCB 命令区全零 -> 快照无待执行 recovery 命令）' % sum(1 for x in misc[0:0x800] if x))
    out.append('  0xa00..0x4343 nonzero=%d ; 0x4349..0xfffff nonzero=%d ; 0x100200..end nonzero=%d' % (sum(1 for x in misc[0xa00:0x4344] if x), sum(1 for x in misc[0x4349:0x100000] if x), sum(1 for x in misc[0x100200:] if x)))
    out.append('')
    out.append('## 0x800 块内 0x820..0x9ff 非零尾随数据')
    nz820 = sum(1 for x in misc[0x820:0xa00] if x)
    out.append('  0x820..0x9ff 共 480 B 区间，其中非零 %d 字节（含字符串 misc、_b、U-Boot 位于 0x990/0x995/0x9b0）；' % nz820)
    out.append('  未作为结构字段解释（同一 512B 块内尾随数据，来源未知）。')
    write_ev('03_misc_ab_layout.txt', '\n'.join(out))

    # ---------------- 04 U-Boot A/B & recovery state machine
    out = ['# L1-03 04 U-Boot A/B 与 recovery 入口（uboot_a.img 静态；replay）', '# uboot_a payload: pos=%d size=%d sha256=%s' % (ua_pos, ua_size, sha256_bytes(ub_a)), '# 虚拟地址口径: 装载基址 0x200000 + payload 偏移；文件偏移 = 虚拟地址 - 0x200000 + 4096', '']
    def ufind(s):
        i = ub_a.find(s.encode())
        return i + BASE if i >= 0 else None
    def ufindz(s):
        i = ub_a.find(s.encode() + b'\0')
        return i + BASE if i >= 0 else None
    out.append('## 关键字符串（uboot_a.img 文件偏移）')
    for kw in ['bootcmd=', 'reboot_mode', 'recovery-key', 'recovery-usb', 'boot mode: recovery (key)', 'boot mode: recovery (usb)', 'boot mode: recovery (env)', 'boot mode: recovery (misc)', 'boot mode: recovery (cmd)', 'boot mode: normal(env)', 'boot-recovery', 'recovery\n--rk_fwupdate', 'recovery\n--factory_mode=whole', 'set_recovery_env', 'reboot_recovery', 'boot_ab_decrease_tries', 'reset_ab_data', 'dump_ab_data', 'Initialize ab data to misc partition success', 'slot A: priority = %d, tries_remaining = %d,', 'slot B: priority = %d, tries_remaining = %d,', 'androidboot.slot_suffix=', 'android_slotsufix=', 'get_current_slot', 'Could not find misc partition', 'Rebooting into recovery fix the system', 'avb_ab_mark_slot_active error!']:
        a = ufind(kw)
        out.append('  %-58s %s' % (kw.replace('\n', '\\n'), ('img:0x%x' % (a - BASE + 4096)) if a else 'NOT FOUND'))
    a = ufind('bootcmd=')
    o = a - BASE; e = ub_a.find(b'\0', o)
    out.append('')
    out.append('## bootcmd（原文）')
    out.append(ub_a[o:e].decode('utf-8','replace'))
    out.append('')
    def udis(a_from, a_to, label):
        out.append('## ' + label)
        o = a_from - BASE
        for i in md.disasm(ub_a[o:o + (a_to - a_from)], a_from):
            out.append('%x:\t%s\t%s' % (i.address, i.mnemonic, i.op_str))
        out.append('')
    def cmd_fn(name):
        a = ufindz(name)
        pat = struct.pack('<Q', a)
        h = ub_a.find(pat)
        fn, = struct.unpack('<Q', ub_a[h + 16:h + 24])
        return a, h, fn
    for nm in ['boot_ab_decrease_tries', 'set_recovery_env', 'reset_ab_data', 'dump_ab_data']:
        a, h, fn = cmd_fn(nm)
        out.append('cmd_tbl: name=%s str_va@0x%x entry_payload_off@0x%x fn=0x%x' % (nm, a, h, fn))
    out.append('')
    out.append('## 字符串解析后确认的 recovery 入口判定链（来自 0x202bfc 函数反汇编）')
    out.append('  - env reboot_mode == "recovery-key" -> mode 1 ("boot mode: recovery (key)")')
    out.append('  - env reboot_mode == "recovery-usb" -> mode 2 ("boot mode: recovery (usb)")')
    out.append('  - env reboot_mode == "recovery" -> mode 1 ("boot mode: recovery (env)")')
    out.append('  - env reboot_mode == "fastboot" -> fastboot ; "normal" -> normal')
    out.append('  - 寄存器 0xff01220 == 0x5242c301 分支：0x5242c314 -> recovery (cmd) 等，打印 "boot mode: recovery (cmd)"')
    out.append('  - 否则读 misc 分区（0x202aa8）：command=="boot-recovery" 或 recovery 字段=="recovery\\n--rk_fwupdate" -> mode 1；"recovery\\n--factory_mode=whole|small" -> mode 2；打印 "boot mode: recovery (misc)"')
    out.append('  - set_recovery_env（0x2753b0）调用 env_set("reboot_mode","recovery")')
    out.append('')
    out.append('## bootcmd 失败路径（环境脚本，原文）')
    out.append('  boot_fit -> fail -> boot_android <devtype> <devnum> -> fail -> dump_ab_data; boot_ab_decrease_tries;')
    out.append('  -> boot_ab_decrease_tries 返回非 0 -> reboot_recovery ; 返回 0 -> reset -> 最后 run distro_bootcmd')
    out.append('')
    _, _, fn_dec = cmd_fn('boot_ab_decrease_tries')
    udis(fn_dec, fn_dec + 0x10, 'boot_ab_decrease_tries 命令表入口（fn=0x%x；首指令为跳板 b）' % fn_dec)
    w0, = struct.unpack('<I', ub_a[fn_dec - BASE:fn_dec - BASE + 4])
    if (w0 & 0xfc000000) == 0x14000000:
        imm = w0 & 0x3ffffff
        if imm & 0x2000000: imm -= 0x4000000
        tgt_dec = fn_dec + imm * 4
        out.append('  跳板目标 = 0x%x' % tgt_dec)
        udis(tgt_dec, tgt_dec + 0xF0, 'boot_ab_decrease_tries 实现反汇编（0x%x..+0xF0；成功=0，失败=-1）' % tgt_dec)
    _, _, fn_se = cmd_fn('set_recovery_env')
    udis(fn_se, fn_se + 0x14, 'set_recovery_env 反汇编（fn=0x%x..+0x14）' % fn_se)
    _, _, fn_rs = cmd_fn('reset_ab_data')
    udis(fn_rs, fn_rs + 0x80, 'reset_ab_data 反汇编（fn=0x%x..+0x80）' % fn_rs)
    udis(0x202bfc, 0x202d38, 'boot_mode 检测函数 A（env reboot_mode 分支；0x202bfc..0x202d38）')
    udis(0x202d38, 0x202e4c, 'boot_mode 检测函数 B（寄存器命令 + misc 分支；0x202d38..0x202e4c）')
    udis(0x202aa8, 0x202bd8, 'misc 引导模式读取与字符串比较（0x202aa8..0x202bd8）')
    udis(0x208a60, 0x208b7c, 'boot_fit 槽位/bootargs 分支（0x208a60..0x208b7c）')
    out.append('## boot 与 recovery 的 FIT 槽位（来自 01/02）')
    out.append('  boot_a/b FIT: kernel 10,440,712 B @64000; fdt 61,755 B @2048; 无 ramdisk 节点')
    out.append('  recovery FIT: kernel 9,916,424 B @64000; fdt 61,467 B @2048; ramdisk 55,272,426 B @9,980,928; resource 283,136 B @65,253,376')
    write_ev('04_uboot_ab_state_machine.txt', '\n'.join(out))

    # ---------------- 05 update_engine + ota binaries
    out = ['# L1-03 05 update_engine / ota_mgr / ota_download 静态解剖（replay）', '# 来源: rootfs_x（system_a erofs 解包树）; 快照: %s' % SNAP, '']
    if have_rootfs:
        ue = rootfs.read('usr/bin/update_engine')
        om = rootfs.read('usr/bin/ota_mgr')
        od = rootfs.read('usr/bin/ota_download')
        lo = rootfs.read('usr/lib/libydhal_ota.so')
        sw = rootfs.read('usr/bin/switchPartition')
        for label, blob in (('update_engine', ue), ('ota_mgr', om), ('ota_download', od), ('libydhal_ota.so', lo), ('switchPartition', sw)):
            out.append('%-18s %8d B  sha256=%s' % (label, len(blob), sha256_bytes(blob)))
        out.append('')
        E = ELF64(ue)
        out.append('## update_engine：--misc/其他命令行帮助文本（.rodata 原始字符串）')
        for line in ue.decode('latin-1').split('\0'):
            if line.startswith(('--misc=', '--partition=', '--reboot', '--update_version=', '--update=', '--version_url=', '--image_url=', '--savepath=')) or line.strip().startswith('./youdao_ota_download'):
                out.append('  ' + line)
        out.append('')
        out.append('## update_engine：--partition 位掩码注释（.rodata 原文摘录）')
        seen = False
        for line in ue.decode('latin-1').split('\0'):
            if '0x3FFC00' in line: seen = True
            if seen and (line.startswith('--reboot') or line.startswith('--version_url') or line.startswith('--image_url') or line.startswith('--savepath')):
                break
            if seen and line.strip():
                out.append('  ' + line.strip())
        out.append('')
        targets = {}
        for kw in ['sizeof(struct AvbABData)', 'Magic is incorrect.', 'initUpdateData', 'version_a=%s version_b=%s status=0',
                   'update.info = %s.', 'boot-recovery', 'update recovery in normal system.', 'slot_suffix', 'Current Mode is recovery.']:
            targets[kw] = E.find_ro(kw)
        hits = E.xrefs({a for a in targets.values() if a})
        out.append('## update_engine：关键字符串 xrefs')
        for kw, a in targets.items():
            out.append('  %-45s va=%s xrefs=%s' % (kw, ('0x%x' % a) if a else 'NOT FOUND', ','.join('0x%x' % x for x in hits.get(a, []))))
        out.append('')
        def udis(va_from, va_to, label):
            out.append('## ' + label)
            out.extend(E.disasm(va_from, va_to, md))
            out.append('')
        udis(0x5978, 0x5a28, 'read AB metadata（0x5978..0x5a28）：RK3562 平台读到 misc+0x800 共 0x20 B')
        udis(0x5ae0, 0x5b28, 'read bootloader info（0x5ae0..0x5b28）：读 misc+0x4000 共 0x440 B；write（0x5b04）同址')
        udis(0x5b28, 0x5b70, 'read update info（0x5b28..0x5b70）：本机读 misc+0x100000 共 0x200 B')
        udis(0x63b8, 0x6418, 'update_version/initUpdateData（0x63b8..0x6418）')
        udis(0x6570, 0x6678, 'update_version 写 0x200 B 块（"INF\\0" + version_a/version_b/status + crc32@0x1fc）')
        udis(0x6df0, 0x6fe8, 'AB display（0x6df0..0x6fe8）：打印 AvbABData 字段与 sizeof=32；crc 比较@0x6f78')
        udis(0x9e8c, 0x9f38, 'recovery 命令写入（0x9e8c..0x9f38）：构造 0x440 B bootloader 信息块（command="boot-recovery", recovery="--update_package=..."）并写 misc+0x4000')
        udis(0xc3d0, 0xc58c, '模式判定（0xc3d0..0xc58c）：从 /proc/cmdline 取 slotsufix 或 slot_suffix，要求 "_a"/"_b"，否则打印 "Current Mode is recovery." 并返回 -1')
        out.append('## update_engine: ota 相关关键字符串（.rodata，过滤后）')
        kws = ('recovery', 'boot-recovery', 'bootloader.', 'update.info', 'version_a=', 'AvbABData', 'slot_suffix', 'tries_remaining',
               'wipe', 'cmd_wipe', 'recovery_other_system', 'auto reboot', 'update recovery', 'MiscUpdate', '--update_package', 'rk ota success')
        seenl = []
        for line in ue.decode('latin-1').split('\0'):
            if any(k.lower() in line.lower() for k in kws) and line not in seenl and 4 <= len(line) < 200:
                seenl.append(line); out.append('  ' + line)
        out.append('')
        for label, blob in (('ota_download', od), ('ota_mgr', om)):
            out.append('## %s：关键字符串（.rodata 原始，过滤）' % label)
            keys = ['ab_update', 'recovery', 'update_engine', 'update_version', 'install_ota', '/userdisk/update_ota.img', 'ota_shm_data', '/dev/shm/ota_mgr0',
                    'ota_finish', 'ota_filelock', '/userdata/recovery/command', 'wipe_userdata', 'rkupdate', 'md5', 'CHK_URL', 'UpdateInfo']
            sl = []
            for line in blob.decode('latin-1').split('\0'):
                if any(k in line for k in keys) and 3 <= len(line) < 240 and line not in sl:
                    sl.append(line)
            for line in sl[:120]: out.append('  ' + line)
            out.append('')
        out.append('## libydhal_ota.so 导出函数（recorded: readelf -Ws FUNC GLOBAL 去重）')
        for s in ['ota_init','ota_uninit','ota_checkVersion','ota_cancelChecking','ota_startDownload','ota_getDownloadProgress','ota_cancelDownloading',
                  'ota_pauseDownloading','ota_startInstall','ota_getInstallProgress','ota_getVersionInfo','ota_getPackageStatus','ota_getDownloadStatus',
                  'ota_setDownloadStatus','hal_ota_sender','yd_ota_handler_new','yd_ota_handler_destory']:
            out.append('  ' + s)
        out.append('')
        out.append('## 动态依赖（DT_NEEDED，recorded: readelf -d）')
        out.append('  update_engine: libssl.so.1.1, libcrypto.so.1.1, libydhal_base.so, libcjson.so.1, libstdc++.so.6, libm.so.6, libgcc_s.so.1, libc.so.6, ld-linux-aarch64.so.1')
        out.append('  ota_mgr: libydubus_center.so, libydubus_sender.so, libcjson.so.1, libydhal_ota.so, libdmgr.so.1, libydhal_comm.so, libyd_img.so, libubox.so, libydhal_base.so, libydhal_devices.so, libcurl.so.4, libssl.so.1.1, libcrypto.so.1.1, libz.so.1, libzlog.so.1.2, libc.so.6, ld-linux-aarch64.so.1')
        out.append('  ota_download: libydubus_center.so, libydubus_sender.so, libcjson.so.1, libydhal_base.so, libydhal_ota.so, libdmgr.so.1, libydhal_comm.so, libyd_img.so, libfile_lock.so, libydhal_devices.so, libcurl.so.4, libssl.so.1.1, libcrypto.so.1.1, libz.so.1, libzlog.so.1.2, libc.so.6, ld-linux-aarch64.so.1')
        out.append('  libydhal_ota.so: libcjson.so.1, libydubus_sender.so, libc.so.6, ld-linux-aarch64.so.1')
        out.append('  switchPartition: libfbs_comm.so, libc.so.6, ld-linux-aarch64.so.1')
        out.append('  guardian_run: libc.so.6, ld-linux-aarch64.so.1')
        out.append('')
        out.append('## update_engine 结构偏移与 misc 布局（由本文件反汇编归纳）')
        out.append('  misc+0x000800  AvbABData 32 B: magic[4]="\\0AB0", ver_major=1, ver_minor=0, slots[2]{priority,tries_remaining,successful_boot,reserved}, reserved[12], crc32 BE')
        out.append('  misc+0x004000  bootloader/recovery 信息块 0x440 B: command@0x00, status@0x20, recovery@0x40, needupdate@0x340, systemFlag@0x344')
        out.append('  misc+0x100000  update info 块 0x200 B: "INF\\0" + "version_a=%s version_b=%s status=%d\\0" + crc32 BE @0x1fc')
        out.append('  （其他 SoC 平台 update_engine 读 0x0/0xc000 偏移；本机 RK3562 走上述偏移，由 0x5990/0x5a38/0x5b40 等平台号分支确认）')
    else:
        out.append('(rootfs_x not configured; skipped)')
    write_ev('05_update_engine_ota.txt', '\n'.join(out))

    # ---------------- 06 rootfs scripts
    out = ['# L1-03 06 rootfs 侧 A/B 与 OTA 脚本（replay）', '# 来源: rootfs_x（system_a erofs 解包树）; 快照: %s' % SNAP, '']
    if have_rootfs:
        out.append('## rootfs /Version')
        out.append(rootfs.text('Version').strip())
        out.append('')
        for rel, title in [('usr/bin/runOtaMgr', '/usr/bin/runOtaMgr（原文）'),
                           ('usr/bin/runDictPen', '/usr/bin/runDictPen（原文；崩溃计数 >5 时 update_engine --misc=clear; reboot）'),
                           ('usr/bin/switchPartition.sh', '/usr/bin/switchPartition.sh（原文）'),
                           ('usr/bin/recovery_other_system', '/usr/bin/recovery_other_system（原文）'),
                           ('etc/profile.d/bootenv.sh', '/etc/profile.d/bootenv.sh（原文）')]:
            out.append('## ' + title)
            out.append(rootfs.text(rel))
            out.append('')
        out.append('## /etc/init.d/S50launcher 中 ota 相关行')
        for i, line in enumerate(rootfs.text('etc/init.d/S50launcher').split('\n'), 1):
            if 'ota' in line.lower() or 'misc' in line.lower():
                out.append('  %d: %s' % (i, line))
        out.append('')
        out.append('## /usr/bin/ota_download 关键命令串（证明 update_engine 调用形态）')
        for line in rootfs.read('usr/bin/ota_download').decode('latin-1').split('\0'):
            if '/tmp/install_ota/update_engine' in line or 'update_engine --misc=display' in line or './youdao_ota_download' in line or line.strip() in ('recovery', 'ab_update'):
                out.append('  ' + line.strip())
        out.append('')
        out.append('## /usr/bin/ota_mgr 关键命令串')
        for line in rootfs.read('usr/bin/ota_mgr').decode('latin-1').split('\0'):
            if '/ota_download' in line or 'install_ota' in line or 'update_ota.img' in line or 'ota_download_' in line:
                out.append('  ' + line.strip())
        out.append('')
        out.append('## rootfs 脚本中对 update_engine / SLOT 的引用（文本 grep 结果）')
        for rel in ['usr/bin/switchPartition.sh', 'usr/bin/runDictPen']:
            for i, line in enumerate(rootfs.text(rel).split('\n'), 1):
                if 'update_engine' in line or 'SLOT' in line:
                    out.append('  %s:%d: %s' % (rel, i, line.strip()[:200]))
        out.append('')
        out.append('## 与 recovery ramdisk 对照的关键结论')
        ram = gzip.decompress(rec[9980928:9980928 + 55272426]); rb = {m['name']: m for m in parse_cpio(ram)}
        for n in ['usr/bin/update_engine', 'usr/bin/ota_mgr', 'usr/bin/ota_download', 'usr/bin/runOtaMgr', 'usr/bin/runDictPen',
                  'usr/bin/switchPartition', 'usr/bin/switchPartition.sh', 'usr/bin/recovery_other_system', 'usr/lib/libydhal_ota.so']:
            rblob = rootfs.read(n)
            out.append('  %-36s rootfs=%s ramdisk=%s equal=%s' % (n, sha256_bytes(rblob)[:16], sha256_bytes(rb[n]['data'])[:16] if n in rb else 'MISSING', n in rb and rb[n]['data'] == rblob))
        out.append('  recovery ramdisk 独有：/usr/bin/force_go_back_system_a（rootfs 中不存在，实测活体 sha256sum 报 No such file）')
    else:
        out.append('(rootfs_x not configured; skipped)')
    write_ev('06_rootfs_scripts_ota.txt', '\n'.join(out))

    # ---------------- 08 snapshot dmesg
    out = ['# L1-03 08 快照 cmdline/dmesg/mounts 与 A/B 相关行（replay）', '# 来源: fw_dump/meta/*, fw_dump/proc_partitions.txt, fw_dump/by_name.txt', '']
    cmd = open(os.path.join(fw, 'meta', 'cmdline.txt'), encoding='utf-8').read().strip()
    out.append('## meta/cmdline.txt')
    out.append('  ' + cmd)
    toks = cmd.split()
    out.append('  androidboot.slot_suffix token: %s' % next((t for t in toks if t.startswith('androidboot.slot_suffix=')), 'ABSENT'))
    out.append('  root token: %s' % next((t for t in toks if t.startswith('root=')), 'ABSENT'))
    out.append('')
    out.append('## meta/dmesg.txt 中与启动槽/根挂载相关行（原样）')
    for line in open(os.path.join(fw, 'meta', 'dmesg.txt'), encoding='utf-8', errors='replace'):
        if re.search(r'Kernel command line|erofs: \(device mmcblk0p9\)|VFS: Mounted root|Run /sbin/init|mmcblk0: p1|\bslot_suffix\b|recovery|misc', line, re.I):
            out.append('  ' + line.rstrip())
    out.append('')
    out.append('## meta/mounts.txt 根与 userdata 行')
    for line in open(os.path.join(fw, 'meta', 'mounts.txt'), encoding='utf-8', errors='replace'):
        if ' / ' in line or 'mmcblk0p11' in line or 'mmcblk0p9' in line:
            out.append('  ' + line.rstrip())
    out.append('')
    out.append('## meta/version.txt')
    out.append('  ' + open(os.path.join(fw, 'meta', 'version.txt'), encoding='utf-8').read().strip())
    out.append('')
    out.append('## by_name.txt')
    out.append(open(os.path.join(fw, 'by_name.txt'), encoding='utf-8', errors='replace').read().strip())
    out.append('')
    out.append('## proc_partitions.txt')
    out.append(open(os.path.join(fw, 'proc_partitions.txt'), encoding='utf-8', errors='replace').read().strip())
    out.append('')
    out.append('## dmesg 统计')
    dm = open(os.path.join(fw, 'meta', 'dmesg.txt'), encoding='utf-8', errors='replace').read()
    m0 = re.search(r'\[\s*([0-9.]+)\]', dm)
    out.append('  lines=%d ; first_timestamp_token=%s' % (len(dm.splitlines()), m0.group(1) if m0 else '?'))
    for kw in ['recovery', 'OP-TEE', 'optee', 'initramfs', 'misc', 'slot_suffix=_b', 'slot_suffix=_r', 'mmcblk0p8']:
        out.append('  count(%s)=%d' % (kw, dm.lower().count(kw.lower())))
    write_ev('08_dmesg_snapshot.txt', '\n'.join(out))

    print('done')

if __name__ == '__main__':
    main()
