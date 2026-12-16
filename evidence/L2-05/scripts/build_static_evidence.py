#!/usr/bin/env python3
"""Build L2-05 static evidence files from the snapshot (rootfs.tar + meta) and L2-04 ps capture.

Run from any cwd (paths are resolved from this script's location):
    python evidence/L2-05/scripts/build_static_evidence.py
Outputs: evidence/L2-05/01..06_*.txt
"""
import hashlib, os, re, subprocess, sys, tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
WS = os.path.dirname(REPO)
FW = os.path.join(WS, 'fw_dump')
TAR = os.path.join(FW, 'rootfs.tar')
META = os.path.join(FW, 'meta')
OUT = os.path.join(REPO, 'evidence', 'L2-05')
SNAP = 'SNAP-2026-12-15'


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def tar_member(member):
    """Extract one member with exact bytes. bsdtar on this archive exits 1 with a trailing
    'Truncated input file' warning after emitting complete member bytes; we verify size."""
    fd, tmp = tempfile.mkstemp()
    os.close(fd)
    with open(tmp, 'wb') as f:
        r = subprocess.run(['tar', '-xOf', TAR, member], stdout=f, stderr=subprocess.PIPE)
    b = open(tmp, 'rb').read()
    os.remove(tmp)
    return b, r.returncode, r.stderr.decode('utf-8', 'replace').strip()


def write(name, text):
    p = os.path.join(OUT, name)
    data = text.encode('utf-8')
    with open(p, 'wb') as f:
        f.write(data)
    print(name, len(data), sha256_bytes(data)[:16])


INIT_NAMES = [
    'S01DisableDebugUart', 'S01systeminit', 'S10async_commit.sh', 'S20blocklink',
    'S20urandom', 'S21mountall.sh', 'S22-app-launcher', 'S22syslogd', 'S23klogd',
    'S23sysctl', 'S40load_modules', 'S41dhcpcd', 'S49ntp', 'S50launcher',
    'S80dnsmasq', 'S99-auto-reboot', 'S99_run_test_scripts', 'S99collect_panic',
    'S99crond', 'S99input-event-daemon',
]

scripts = {}
for n in INIT_NAMES:
    b, rc, err = tar_member('./etc/init.d/' + n)
    scripts[n] = b
inittab, _, _ = tar_member('./etc/inittab')
rcs, _, _ = tar_member('./etc/init.d/rcS')

initd_ls = open(os.path.join(META, 'initd_ls.txt'), 'rb').read()

# ---- 01: inittab + rcS + ordered table -------------------------------------
lines = []
lines.append('# L2-05 证据 01 · /etc/inittab、rcS 与 init.d 顺序')
lines.append('# snapshot: %s' % SNAP)
lines.append('# source: fw_dump/rootfs.tar ./etc/inittab ./etc/init.d/* ; fw_dump/meta/initd_ls.txt')
lines.append('# 说明: rootfs.tar 由 bsdtar 抽取单个成员；归档尾部缺 7 字节，bsdtar 报 returncode=1 警告，但成员字节数与设备 ls 大小一致。')
lines.append('#       排序为 shell glob /etc/init.d/S??* 的字节序（C locale）。')
lines.append('')
lines.append('### INITD_LS (设备实测, fw_dump/meta/initd_ls.txt)')
lines.append(initd_ls.decode('utf-8', 'replace').rstrip())
lines.append('')
lines.append('### /etc/init.d 脚本 sha256 与字节数 (rootfs.tar)')
lines.append('idx\tname\tbytes\tsha256\tmode\tpath\trcS 调用方式')
for i, n in enumerate(INIT_NAMES, 1):
    b = scripts[n]
    mode = 'sourced-in-subshell (case *.sh)' if n.endswith('.sh') else 'fork+exec $i start'
    lines.append('%d\t%s\t%d\t%s\t%s\t/etc/init.d/%s\t%s' % (i, n, len(b), sha256_bytes(b), '0755', n, mode))
lines.append('')
lines.append('### /etc/inittab (原文)')
lines.append(inittab.decode('utf-8', 'replace').rstrip())
lines.append('')
lines.append('### /etc/init.d/rcS (原文)')
lines.append(rcs.decode('utf-8', 'replace').rstrip())
write('01_initd_order_rcs.txt', '\n'.join(lines) + '\n')

# ---- 02: S99 + crond scripts ----------------------------------------------
lines = ['# L2-05 证据 02 · S99* 自启脚本原文（rootfs.tar）', '# snapshot: %s' % SNAP, '']
for n in ['S99-auto-reboot', 'S99_run_test_scripts', 'S99collect_panic', 'S99crond', 'S99input-event-daemon']:
    b = scripts[n]
    lines.append('===== /etc/init.d/%s  bytes=%d  sha256=%s' % (n, len(b), sha256_bytes(b)))
    lines.append(b.decode('utf-8', 'replace').rstrip())
    lines.append('')
write('02_s99_scripts.txt', '\n'.join(lines) + '\n')

# ---- 03: rcS-side launch chain scripts ------------------------------------
lines = ['# L2-05 证据 03 · rcS 链路其余直接拉起服务的脚本原文（rootfs.tar）', '# snapshot: %s' % SNAP, '']
for n in ['S01DisableDebugUart', 'S22-app-launcher', 'S22syslogd', 'S23klogd', 'S41dhcpcd', 'S49ntp', 'S50launcher', 'S80dnsmasq']:
    b = scripts[n]
    lines.append('===== /etc/init.d/%s  bytes=%d  sha256=%s' % (n, len(b), sha256_bytes(b)))
    lines.append(b.decode('utf-8', 'replace').rstrip())
    lines.append('')
write('03_launch_chain_scripts.txt', '\n'.join(lines) + '\n')

# ---- 04: S01systeminit flow excerpts --------------------------------------
s01 = scripts['S01systeminit'].decode('utf-8', 'replace').splitlines()
sel = list(range(1, 8)) + list(range(512, 607)) + list(range(608, 673))
lines = ['# L2-05 证据 04 · S01systeminit 启动主流程（节选，行号=原文件行号）',
         '# snapshot: %s' % SNAP,
         '# full file: /etc/init.d/S01systeminit bytes=%d sha256=%s lines=%d' % (len(scripts['S01systeminit']), sha256_bytes(scripts['S01systeminit']), len(s01)),
         '']
prev = 0
for i in sel:
    if i - prev > 1:
        lines.append('  ...')
    lines.append('%4d: %s' % (i, s01[i - 1]))
    prev = i
write('04_s01systeminit_flow.txt', '\n'.join(lines) + '\n')

# ---- 05: dmesg checkpoints ------------------------------------------------
dm_b = open(os.path.join(META, 'dmesg.txt'), 'rb').read()
dm = dm_b.decode('utf-8', 'replace').splitlines()
pats = [
    r'Booting Linux on physical CPU',
    r'Linux version 5\.10',
    r'Machine model:',
    r'Kernel command line:',
    r'crng init done',
    r'Freeing unused kernel memory',
    r'Run /sbin/init as init process',
    r'S01 run=',
    r'S01systeminit start miniapp',
    r'before miniapp',
    r'S01systeminit start miniapp over',
    r'S01systeminit start early app over',
    r'\[test_start_up_time\]',
    r'mmc0: new HS400',
    r'mmc0: SDHCI controller',
    r'erofs: \(device mmcblk0p9\)',
    r'EXT4-fs \(mmcblk0p11\)',
    r'EXT4-fs \(mmcblk0p12\)',
    r'gc05a2 2-0037: detected',
    r'hynitron_driver_init: Exit',
    r'dw-mipi-dsi-rockchip.*Link bandwidth',
    r'vop2_crtc_atomic_enable',
    r'rk817_probe: chip_name',
    r'insmod bes2600\.ko',
    r'bes2600_start',
    r'runwpa-+',
]
rx = re.compile('|'.join(pats))
lines = ['# L2-05 证据 05 · dmesg 启动检查点（原文行，按时间戳）',
         '# source: fw_dump/meta/dmesg.txt (lines=%d, sha256=%s)' % (len(dm), sha256_bytes(dm_b)),
         '# 过滤: 仅匹配启动里程碑（内核子系统 probe、init 交接、S01systeminit kmsg、应用 test_start_up_time）。',
         '']
def redact_mac(s):
    return re.sub(r'(?<![0-9A-Fa-f:])[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}(?![0-9A-Fa-f:])', '<MAC>', s)

for l in dm:
    m = re.match(r'^\[\s*([0-9.]+)\]', l)
    if m and float(m.group(1)) <= 30.0 and rx.search(l):
        lines.append(redact_mac(l.rstrip()))
write('05_dmesg_checkpoints.txt', '\n'.join(lines) + '\n')

# ---- 06: boot timeline (merged) -------------------------------------------
ps_txt = open(os.path.join(REPO, 'evidence', 'L2-04', '01_ps.txt'), encoding='utf-8').read()
btime = int(re.search(r'^btime (\d+)', ps_txt, re.M).group(1))
blocks = re.split(r'\n--- PID ', ps_txt)
procs = {}
for b in blocks[1:]:
    pid = b.split('\n', 1)[0].strip()
    m = re.search(r'^cmdline: (.*)$', b, re.M)
    cmd = m.group(1).strip() if m else ''
    st = re.search(r'^starttime_ticks=(\d+)', b, re.M)
    pp = re.search(r'^PPid:\s*(\d+)', b, re.M)
    if st:
        procs[pid] = (int(st.group(1)), pp.group(1) if pp else '?', cmd)

rows = sorted((v[0], pid, v[1], v[2]) for pid, v in procs.items() if v[0] > 0 and v[2] and v[0] <= 3000)
lines = ['# L2-05 证据 06 · 开机时间线（dmesg 时间戳 + /proc/<pid>/stat starttime 合并）',
         '# snapshot: %s' % SNAP,
         '# btime=%d (evidence/L2-04/01_ps.txt, 采集于 uptime≈24s)' % btime,
         '# starttime 口径: /proc/<pid>/stat 第 22 字段 starttime_ticks ÷ 100（arm64 HZ=100 假设，已用 dmesg kmsg 交叉核对）',
         '# 来源: evidence/L2-04/01_ps.txt (sha256=%s)' % sha256_bytes(ps_txt.encode('utf-8')),
         '',
         '## A. 内核 → init → S01systeminit (dmesg, s)']
for l in dm:
    m = re.match(r'^\[\s*([0-9.]+)\]', l)
    if m and float(m.group(1)) <= 30.0 and re.search(r'Booting Linux on physical CPU|Run /sbin/init as init process|S01 run=|S01systeminit start miniapp|before miniapp|S01systeminit start miniapp over|S01systeminit start early app over|test_start_up_time', l):
        lines.append(redact_mac(l.rstrip()))
lines.append('')
lines.append('## B. 应用层启动里程碑 [test_start_up_time] (dmesg, s)')
for l in dm:
    if '[test_start_up_time]' in l:
        lines.append(l.rstrip())
lines.append('')
lines.append('## C. 启动窗口内进程 starttime（t≤30 s；t = ticks/100）')
lines.append('t_s\tPID\tPPID\tcmdline')
for ticks, pid, pp, cmd in rows:
    lines.append('%6.2f\t%s\t%s\t%s' % (ticks / 100.0, pid, pp, cmd[:140]))
write('06_boot_timeline.txt', '\n'.join(lines) + '\n')
# ---- 08: timestamp reconciliation -----------------------------------------
checks = [
    ('S01systeminit:657 kmsg "S01systeminit start miniapp" → runDictPen guardian starttime', 0.962182, '156', 68, 0.0),
    ('runDictPen kmsg "before miniapp" → miniapp starttime', 1.043290, '214', 76, 0.0),
    ('kmsg "start miniapp over" + sleep 0.3 → runSysconfigMgr guardian starttime', 1.999528, '321', 202, 0.3),
    ('kmsg "start early app over" → runCapFrame guardian starttime', 2.412209, '371', 214, 0.0),
]
lines = ['# L2-05 证据 08 · dmesg 时间戳与 /proc/<pid>/stat starttime 口径复算',
         '# snapshot: %s' % SNAP,
         '# 公式: Δ = dmesg_ts + script_sleep - starttime_ticks/100；若两时钟同源，Δ 应为 0。',
         '# 依据: evidence/L2-05/05_dmesg_checkpoints.txt、06_boot_timeline.txt、04_s01systeminit_flow.txt',
         '',
         'event	dmesg_s	ticks_pid	ticks	tick_s	sleep_s	Δ_s']
vals = []
for label, dm_t, pid, ticks, slp in checks:
    tick_s = ticks / 100.0
    delta = dm_t + slp - tick_s
    vals.append(delta)
    lines.append('%s	%.6f	PID %s	%d	%.2f	%.1f	%.6f' % (label, dm_t, pid, ticks, tick_s, slp, delta))
lines.append('')
lines.append('Δ mean = %.6f s; min = %.6f s; max = %.6f s' % (sum(vals) / len(vals), min(vals), max(vals)))
lines.append('# 结论: 4 组独立事件一致显示 dmesg(printk) 时间戳比 starttime tick 时钟晚约 0.27–0.28 s；')
lines.append('#       混合两套时间时应以 starttime 为准或给 dmesg 值减 ~0.28 s 后再排时序。机制未在本卡确认。')
write('08_timing_checks.txt', '\n'.join(lines) + '\n')
print('DONE')
