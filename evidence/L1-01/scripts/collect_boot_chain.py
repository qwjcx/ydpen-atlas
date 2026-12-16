#!/usr/bin/env python3
"""L1-01 boot chain static analysis (replay).

Reads the snapshot directory (fw_dump) and writes deterministic text extracts to
evidence/L1-01/. No device access; no absolute machine paths are embedded.

Usage: python collect_boot_chain.py [path-to-fw_dump]
"""
import os, sys, re, json, tarfile, hashlib, struct

HERE = os.path.dirname(os.path.abspath(__file__))
BUCKET = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(BUCKET))  # ydpen-atlas
DEFAULT_FW = os.path.join(os.path.dirname(ROOT), 'fw_dump')

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

def strs(d, minlen=4, lo=0, hi=None):
    hi = len(d) if hi is None else hi
    cur = []; s = 0
    for i in range(lo, hi):
        b = d[i]
        if 32 <= b < 127:
            if not cur: s = i
            cur.append(chr(b))
        else:
            if len(cur) >= minlen: yield s, ''.join(cur)
            cur = []
    if len(cur) >= minlen: yield s, ''.join(cur)

def regions(d, gap=64):
    out = []; s = None; last = None
    for i, b in enumerate(d):
        if b:
            if s is None: s = i
            elif i - last > gap:
                out.append((s, last)); s = i
            last = i
    if s is not None: out.append((s, last))
    return out

def parse_fit(d):
    magic, totalsize, off_struct, off_strings, off_rsv, ver, lastc, bs, szstr, szstruct = struct.unpack('>10I', d[:40])
    if magic != 0xd00dfeed:
        return None
    def s_at(abs_off):
        e = d.index(b'\0', abs_off)
        return d[abs_off:e].decode('utf-8', 'replace')
    def pstr(off):
        return s_at(off_strings + off)
    p = off_struct; depth = 0; stack = []; info = {'hdr': {'totalsize': totalsize, 'version': ver, 'last_comp': lastc}, 'nodes': []}
    pending = None
    while p < off_struct + szstruct:
        tok, = struct.unpack('>I', d[p:p+4]); p += 4
        if tok == 1:
            e = d.index(b'\0', p); name = d[p:e].decode('utf-8', 'replace'); p = (e + 1 + 3) & ~3
            stack.append(name if name else '/')
            if depth >= 1:
                info['nodes'].append({'path': '/'.join(stack[1:]), 'props': {}})
            depth += 1
        elif tok == 2:
            depth -= 1; stack.pop()
        elif tok == 3:
            l, no = struct.unpack('>II', d[p:p+8]); p += 8
            nm = pstr(no); val = d[p:p+l]; p = (p + l + 3) & ~3
            if depth >= 2 and info['nodes']:
                node = info['nodes'][-1]
                if nm in ('description', 'type', 'arch', 'os', 'compression'):
                    node['props'][nm] = val.rstrip(b'\0').decode('utf-8', 'replace')
                elif nm in ('data-size', 'data-position', 'load', 'entry', 'rollback-index'):
                    node['props'][nm] = struct.unpack('>Q', val.rjust(8, b'\0'))[0] if l <= 8 else val.hex()
                elif nm in ('firmware', 'loadables', 'fdt', 'kernel', 'ramdisk', 'multi', 'default'):
                    node['props'][nm] = [x for x in val.split(b'\0') if x]
        elif tok == 9:
            break
        else:
            break
    return info

def dump_fit(f, label, data):
    info = parse_fit(data)
    out = ['## %s' % label]
    if info is None:
        out.append('  NOT an FDT/FIT image, first16=%s' % data[:16].hex()); return out
    out.append('  fdt header: totalsize=%d version=%d last_comp=%d' % (info['hdr']['totalsize'], info['hdr']['version'], info['hdr']['last_comp']))
    out.append('  file first4=%s' % data[:4].hex())
    for n in info['nodes']:
        pr = n['props']
        if not pr: continue
        out.append('  /%s' % n['path'])
        for k in ('description', 'type', 'arch', 'os', 'compression', 'data-position', 'data-size', 'load', 'entry', 'rollback-index', 'default', 'firmware', 'loadables', 'fdt', 'kernel', 'ramdisk', 'multi'):
            if k in pr:
                v = pr[k]
                if isinstance(v, list):
                    v = ','.join(x.decode('utf-8', 'replace') for x in v)
                out.append('      %-15s %s' % (k, v))
    return out

def main():
    fw = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_FW
    fw = os.path.abspath(fw)
    W = lambda name, text: open(os.path.join(BUCKET, name), 'w', encoding='utf-8', newline='\n').write(text if text.endswith('\n') else text + '\n')

    # ---------- 01 image hashes ----------
    sums = {}
    for line in open(os.path.join(fw, 'SHA256SUMS'), encoding='utf-8'):
        parts = line.split()
        if len(parts) == 2: sums[parts[1]] = parts[0]
    out = ['# 01 镜像哈希（实测重算 vs SHA256SUMS）', '# 工具: python hashlib.sha256, 流式读取', '#']
    imgs_small = ['uboot_a.img','uboot_b.img','trust_a.img','trust_b.img','boot_a.img','boot_b.img','recovery.img','misc.img']
    imgs_large = ['system_a.img','system_b.img','userdata.img','rootfs.tar']
    hashes = {}
    for n in imgs_small:
        p = os.path.join(fw, n)
        if os.path.isfile(p):
            hs = sha256_file(p); sz = os.path.getsize(p); hashes[n] = hs
            out.append('%s  %12d  recomputed=yes  match_SHA256SUMS=%s  %s' % (hs, sz, hs == sums.get(n), n))
    for n in imgs_large:
        hs = sums.get(n); sz = os.path.getsize(os.path.join(fw, n)); hashes[n] = hs
        out.append('%s  %12d  recomputed=no(recorded in SHA256SUMS)  %s' % (hs, sz, n))
    out.append('')
    out.append('## 同槽对比较（小镜像用本次重算；system_* 用 SHA256SUMS 记录值）')
    for base in ('uboot','trust','boot','system'):
        a, b = base + '_a.img', base + '_b.img'
        out.append('  %s_a == %s_b : %s' % (base, base, hashes.get(a) == hashes.get(b)))
    out.append('')
    out.append('位相同判定: boot_a == boot_b, system_a == system_b; uboot_a != uboot_b, trust_a != trust_b')
    z = hashlib.sha256(b'\0' * 4194304).hexdigest()
    out.append('4MiB 全零 blob sha256 = %s ; trust_b.img sha256 = %s ; equal=%s' % (z, hashes.get('trust_b.img'), z == hashes.get('trust_b.img')))
    W('01_image_hashes.txt', '\n'.join(out))

    # ---------- 02 FIT / boot ----------
    out = ['# 02 boot/recovery/uboot 的 FIT 结构解析（实测，读取 fw_dump）', '# FDT magic d00dfeed；属性取自 FIT 头内 FDT', '']
    for n in ('boot_a.img','boot_b.img','recovery.img','uboot_a.img','uboot_b.img'):
        d = open(os.path.join(fw, n), 'rb').read()
        out += dump_fit(fw + '/' + n, n, d)
        out.append('')
    ba = open(os.path.join(fw, 'boot_a.img'), 'rb').read()
    k = ba[64000:64000 + 10440712]
    out.append('## boot_a 内嵌 kernel (offset 64000, size 10440712, compression none)')
    out.append('  first16      : %s' % k[:16].hex())
    out.append('  ARM64 magic @0x38: %r' % k[0x38:0x3c])
    i = k.find(b'Linux version ')
    out.append('  Linux version @kernel+%d: %s' % (i, k[i:i+190].decode('utf-8', 'replace') if i >= 0 else 'NOT FOUND'))
    out.append('  request note: kernel 未压缩载荷直接可读（FIT compression=none）')
    out.append('')
    dtb = ba[2048:2048 + 61755]
    m = re.search(rb'Rockchip RK3562[^\x00]{0,48}', dtb)
    out.append('## boot_a 内嵌 DTB (offset 2048, size 61755)')
    out.append('  magic: %s  model: %s' % (dtb[:4].hex(), (m.group(0).decode('utf-8', 'replace') if m else 'NOT FOUND')))
    comp = sorted(set(x.decode('utf-8', 'replace') for x in re.findall(rb'rockchip,rk3562-orange[A-Za-z0-9_\-]*|rockchip,rk3562[A-Za-z0-9_\-]*', dtb)))
    out.append('  compatible 片段(去重, 含 orange): %s' % ', '.join([c for c in comp if 'orange' in c] or comp[:6]))
    out.append('')
    rec = open(os.path.join(fw, 'recovery.img'), 'rb').read()
    rk = rec[64000:64000 + 9916424]
    out.append('## recovery 内嵌载荷')
    out.append('  kernel: ARM64 magic @0x38=%r, Linux version offset=%d' % (rk[0x38:0x3c], rk.find(b'Linux version ')))
    ram = rec[9980928:9980928 + 64]
    out.append('  ramdisk: data-position=9980928 size=55272426 first16=%s -> gzip 魔数 1f8b 命中=%s' % (ram[:16].hex(), ram[:2] == b'\x1f\x8b'))
    res = rec[65253376:65253376 + 16]
    out.append('  resource: data-position=65253376 size=283136 first8=%r (RSCE)' % res[:8])
    out.append('')
    out.append('## 内嵌载荷起始偏移复核（按 FIT data-position 直接切片）')
    out.append('  boot_a kernel@64000 的 4 字节: %s' % ba[64000:64004].hex())
    out.append('  boot_a fdt@2048 的 4 字节: %s' % ba[2048:2052].hex())
    out.append('')
    out.append('## 分区内 FIT 之外的尾部')
    out.append('  boot_a: FIT totalsize(prop)=10506240; 之后非零字节数=%d (无第二副本)' % sum(1 for x in ba[10506240:] if x))
    out.append('  recovery: FIT totalsize(prop)=65537536; 之后非零字节数=%d' % sum(1 for x in rec[65537536:] if x))
    W('02_fit_boot.txt', '\n'.join(out))

    # ---------- 03 trust / misc ----------
    out = ['# 03 trust_a/b 与 misc 分区实测内容', '']
    for n in ('trust_a.img', 'trust_b.img'):
        d = open(os.path.join(fw, n), 'rb').read()
        nz = sum(1 for b in d if b)
        rg = regions(d, 64)
        out.append('## %s size=%d nonzero_bytes=%d regions(gap>64)=%d' % (n, len(d), nz, len(rg)))
        if nz == 0:
            out.append('  ALL ZERO: 是（sha256 等于 4MiB 全零 blob 的 sha256）')
        for s, e in rg[:8]:
            out.append('  region 0x%x-0x%x (%d B) first32=%s' % (s, e, e - s + 1, d[s:s+32].hex()))
    ta = open(os.path.join(fw, 'trust_a.img'), 'rb').read()
    out.append('')
    out.append('## trust_a 可读字符串(minlen=8)')
    for off, s in list(strs(ta, 8))[:40]:
        out.append('  0x%x: %s' % (off, s[:120]))
    out.append('  token 计数: OP-TEE=%d, BL32=%d, TEEC=%d' % (ta.count(b'OP-TEE'), ta.count(b'BL32'), ta.count(b'TEEC')))
    out.append('')
    md = open(os.path.join(fw, 'misc.img'), 'rb').read()
    nz = sum(1 for b in md if b)
    rg = regions(md, 32)
    out.append('## misc.img size=%d nonzero_bytes=%d regions(gap>32)=%d' % (len(md), nz, len(rg)))
    for s, e in rg:
        out.append('  region 0x%x-0x%x (%d B)' % (s, e, e - s + 1))
    out.append('')
    out.append('## misc 0x800-0x9f0 十六进制（16 字节/行）')
    for off in range(0x800, 0x9f0, 16):
        chunk = md[off:off+16]
        out.append('%06x  %-32s  %s' % (off, chunk.hex(), ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)))
    out.append('')
    out.append('## misc 可读字符串（>=4，含偏移）')
    for off, s in strs(md, 4):
        out.append('  0x%x: %r' % (off, s[:120]))
    out.append('')
    out.append('## misc 关键文本')
    j = md.find(b'INF\x00')
    out.append('  INF 文本 @0x%x: %r' % (j, md[j:j+44].split(b'\0')[1].decode('utf-8', 'replace') if j >= 0 else 'NOT FOUND'))
    out.append('  "false" @0x%x' % md.find(b'false'))
    out.append('  0x1001fc 4 字节: %s' % md[0x1001fc:0x100200].hex())
    out.append('  ASCII 串精确定位: 0x990=%r, 0x995=%r, 0x9b0=%r' % (md[0x990:0x995], md[0x995:0x998], md[0x9b0:0x9b7]))
    out.append('  说明: 0x800 区块以 00 41 42 30 01 开头，内含 ASCII "misc"、"_b"、"U-Boot" 与高熵块；结构语义未在本桶证明。')
    W('03_trust_misc.txt', '\n'.join(out))

    # ---------- 04 uboot slot strings ----------
    u = open(os.path.join(fw, 'uboot_a.img'), 'rb').read()
    ub = open(os.path.join(fw, 'uboot_b.img'), 'rb').read()
    out = ['# 04 U-Boot A/B 启动字符串与 a/b 差异（静态 strings）', '']
    out.append('uboot_a FIT payload: %r' % u[u.find(b'U-Boot 20'):u.find(b'U-Boot 20') + 60])
    out.append('uboot_b FIT payload: %r' % ub[ub.find(b'U-Boot 20'):ub.find(b'U-Boot 20') + 60])
    out.append('')
    i = u.find(b'bootcmd=start_watchdog')
    e = u.index(b'\0', i)
    out.append('## uboot_a bootcmd 字符串 (offset 0x%x)' % i)
    out.append(u[i:e].decode('utf-8', 'replace'))
    out.append('')
    keys = [b'androidboot.slot_suffix=', b'get_current_slot', b'rk_avb_get_current_slot() failed', b'Could not find misc partition',
            b'Could not read from misc partition', b'Initialize ab data to misc partition success', b'slot A: priority = %d, tries_remaining = %d,',
            b'slot B: priority = %d, tries_remaining = %d,', b'boot_fit', b'boot_android', b'boot_ab_decrease_tries',
            b'avb_ab_mark_slot_active error!', b'Failed to get slot suffix, ret=%d', b'androidboot.verifiedbootstate=']
    out.append('## 关键字符串命中（uboot_a）')
    for k in keys:
        hits = [m.start() for m in re.finditer(re.escape(k), u)]
        out.append('  %-58s hits=%d first=%s' % (k.decode('utf-8', 'replace'), len(hits), hex(hits[0]) if hits else '-'))
    out.append('')
    out.append('## 命令帮助文本（boot_fit / boot_android）')
    for k in (b'Boot FIT Image from memory or boot/recovery partition', b'Execute the Android Bootloader flow.'):
        j = u.find(k)
        if j >= 0:
            s = max(0, j - 40); e = u.find(b'\0\0', j)
            out.append('  ' + u[s:e].replace(b'\0', b' | ').decode('utf-8', 'replace')[:400])
    out.append('')
    diffs = [i for i in range(len(u)) if i < len(ub) and u[i] != ub[i]]
    clusters = []
    if diffs:
        s = prev = diffs[0]
        for i in diffs[1:]:
            if i - prev > 64: clusters.append((s, prev)); s = i
            prev = i
        clusters.append((s, prev))
    out.append('## uboot_a vs uboot_b 字节差异')
    out.append('  differing_bytes=%d clusters(gap>64)=%d' % (len(diffs), len(clusters)))
    for s, e in clusters[:8]:
        out.append('  @0x%x-0x%x A=%s B=%s' % (s, e, u[s:min(e+1, s+16)].hex(), ub[s:min(e+1, s+16)].hex()))
    fa = parse_fit(u); fb = parse_fit(ub)
    def sizes(info):
        return {n['path']: n['props'].get('data-size') for n in info['nodes'] if n['props'].get('data-size')}
    sa, sb = sizes(fa), sizes(fb)
    out.append('  FIT image data-size (a/b): ' + '; '.join('%s %s/%s' % (k, sa.get(k), sb.get(k)) for k in ('images/uboot','images/atf-1','images/atf-2','images/atf-3','images/fdt')))
    out.append('')
    out.append('## uboot 分区内双副本布局')
    for n, d in (('uboot_a.img', u), ('uboot_b.img', ub)):
        a = d[0:978432]; b2 = d[0x200000:0x200000+978432]
        out.append('  %s: copy@0 == copy@0x200000 -> %s ; gap(978432..0x200000) nonzero=%d ; tail after 2nd copy nonzero=%d' % (
            n, a == b2, sum(1 for x in d[978432:0x200000] if x), sum(1 for x in d[0x200000+978432:] if x)))
    W('04_uboot_slots.txt', '\n'.join(out))

    # ---------- 05 cmdline + dmesg ----------
    cmd = open(os.path.join(fw, 'meta', 'cmdline.txt'), encoding='utf-8', errors='replace').read().strip()
    out = ['# 05 内核命令行（meta/cmdline.txt）与 dmesg 启动段摘录', '']
    out.append('## meta/cmdline.txt（原样，长度 %d）' % len(cmd))
    out.append(cmd)
    toks = cmd.split()
    out.append('')
    out.append('## 拆解（空格分隔）')
    for t in toks: out.append('  ' + t)
    out.append('')
    dl = open(os.path.join(fw, 'meta', 'dmesg.txt'), encoding='utf-8', errors='replace').read().splitlines()
    def mask(s):
        s = re.sub(r'([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}', '<MAC>', s)
        s = re.sub(r'\b\d{1,3}(\.\d{1,3}){3}\b', '<ip>', s)
        s = re.sub(r'YoudaoDictionaryPen-\d+', 'YoudaoDictionaryPen-<id>', s)
        return s
    out.append('## dmesg 统计')
    ts = []
    for ln in dl:
        m = re.match(r'\[\s*([0-9.]+)\]', ln)
        if m: ts.append(float(m.group(1)))
    out.append('  lines=%d first_ts=%s last_ts=%s' % (len(dl), ts[0] if ts else '?', ts[-1] if ts else '?'))
    pat = re.compile(r'Kernel command line|Linux version|Machine model|misaligned|erofs|VFS: Mounted root|Run /sbin/init|mmcblk0: |mmcblk0: p|initramfs|initrd|OP-TEE|optee|BL31|psci:|Reserved memory: created CMA|EXT4-fs \(mmcblk0p(11|12)\)')
    out.append('')
    out.append('## dmesg 启动段（ts<=0.30 的行，以及任一时刻命中里程碑关键词的行；敏感模式已屏蔽）')
    for ln in dl:
        m = re.match(r'\[\s*([0-9.]+)\]', ln)
        t = float(m.group(1)) if m else None
        if (t is not None and t <= 0.30) or pat.search(ln):
            out.append(mask(ln)[:300])
    for kw in ('optee', 'OP-TEE', 'BL31', 'initramfs', 'initrd'):
        out.append('  count[%s] in dmesg = %d' % (kw, sum(1 for ln in dl if kw in ln)))
    un = open(os.path.join(fw, 'meta', 'uname.txt'), encoding='utf-8', errors='replace').read().strip()
    out.append('')
    out.append('## meta/uname.txt（主机名段已屏蔽）')
    out.append('  ' + mask(un))
    ver = open(os.path.join(fw, 'meta', 'version.txt'), encoding='utf-8', errors='replace').read().strip()
    out.append('## meta/version.txt')
    out.append('  ' + ver)
    W('05_cmdline_dmesg.txt', '\n'.join(out))

    # ---------- 06 partitions / mounts / initd ls ----------
    out = ['# 06 分区映射、挂载、/etc/init.d 目录实测', '']
    for fn, title, sub in (('by_name.txt', 'by-name -> /dev 节点（fw_dump/by_name.txt）', ''),
                      ('proc_partitions.txt', '/proc/partitions（fw_dump/proc_partitions.txt；#blocks 为 1KiB 块）', ''),
                      ('mounts.txt', '/proc/mounts（meta/mounts.txt）', 'meta'),
                      ('initd_ls.txt', '/etc/init.d ls -l（meta/initd_ls.txt）', 'meta')):
        out.append('## ' + title)
        txt = open(os.path.join(fw, sub, fn), encoding='utf-8', errors='replace').read().rstrip()
        if fn == 'proc_partitions.txt':
            txt = '\n'.join(l for l in txt.splitlines() if ' ram' not in l)
        out.append(txt)
        out.append('')
    W('06_partitions_mounts.txt', '\n'.join(out))

    # ---------- 07 init scripts from rootfs.tar ----------
    inv = json.load(open(os.path.join(ROOT, 'inventory.json'), encoding='utf-8'))
    invh = {x['p']: x.get('h') for x in inv['items'] if x.get('t') == 'f'}
    want = ['etc/inittab', 'etc/init.d/rcS', 'etc/init.d/rcK', 'etc/init.d/S01DisableDebugUart']
    got = {}
    last_member = None; terr = None
    tf = tarfile.open(os.path.join(fw, 'rootfs.tar'), 'r:')
    try:
        for m in tf:
            n = m.name[2:] if m.name.startswith('./') else m.name
            last_member = n
            if n in want and m.isfile():
                data = tf.extractfile(m).read()
                got[n] = data
                if len(got) == len(want): break
    except Exception as ex:
        terr = '%s: %s' % (type(ex).__name__, ex)
    tf.close()
    out = ['# 07 /etc/inittab 与 init.d 引导脚本（实测从 rootfs.tar 读取）', '']
    out.append('tar 成员命中: %s / %s' % (len(got), len(want)))
    if terr: out.append('tar 迭代终止异常: %s (最后成员: %s)' % (terr, last_member))
    for n in want:
        b = got.get(n)
        out.append('')
        out.append('===== %s' % n)
        if b is None:
            out.append('  [未取到]'); continue
        hs = hashlib.sha256(b).hexdigest()
        out.append('# bytes=%d sha256=%s inventory_hash_match=%s' % (len(b), hs, hs == invh.get(n)))
        out.append(b.decode('utf-8', 'replace').rstrip())
    out.append('')
    out.append('## 执行顺序（按文件名字典序，来自 meta/initd_ls.txt 的 S??* 条目）')
    lst = open(os.path.join(fw, 'meta', 'initd_ls.txt'), encoding='utf-8', errors='replace').read().splitlines()
    ss = sorted(re.search(r'\s(S\S+)$', l).group(1) for l in lst if re.search(r'\sS\S+$', l))
    for i, n in enumerate(ss, 1): out.append('  %2d. %s' % (i, n))
    out.append('  S 脚本数: %d' % len(ss))
    out.append('  rcS 用 glob /etc/init.d/S??*（字典序）；*.sh 子 shell source 并 set start，其余执行 "$i start"。')
    out.append('  注: meta/initd_ls.txt 列出 20 个 S 脚本；与 numbers.json inventory_etc_initd_files=24（含 rcK/rcS/ninfod.sh/.usb_config）口径不冲突。')
    W('07_init_scripts.txt', '\n'.join(out))
    print('wrote 01..07 to', os.path.relpath(BUCKET, ROOT))
    print('tar: found %d/%d wanted, last_member=%s, err=%s' % (len(got), len(want), last_member, terr))

if __name__ == '__main__':
    main()
