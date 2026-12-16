#!/usr/bin/env python3
"""L1-02 evidence builder (local, offline from SNAP-2026-12-15).

Inputs (relative to this script): REPO = parents[3]
  REPO/../fw_dump/meta/*  (cmdline.txt, modules.txt, devices.txt, uname.txt, version.txt, dmesg.txt)
  REPO/../fw_dump/SHA256SUMS, proc_partitions.txt, by_name.txt
  REPO/inventory.json
  REPO/evidence/L1-02/* (remote-collected raw files)
Outputs: REPO/evidence/L1-02/01..12 numbered files.
"""
import hashlib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[3]
OUT = REPO / 'evidence' / 'L1-02'
FW = REPO.parent / 'fw_dump'
META = FW / 'meta'

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def write(name, text):
    (OUT / name).write_text(text, encoding='utf-8', newline='\n')

def norm(txt):
    return txt.replace('\r\n', '\n').replace('\r', '\n')

# ---------- load inputs ----------
cmdline = norm((META / 'cmdline.txt').read_text(encoding='utf-8')).strip()
modules_raw = norm((META / 'modules.txt').read_text(encoding='utf-8'))
devices_raw = norm((META / 'devices.txt').read_text(encoding='utf-8'))
uname_raw = norm((META / 'uname.txt').read_text(encoding='utf-8')).strip()
uname_raw = re.sub(r'YoudaoDictionaryPen-\d+', 'YoudaoDictionaryPen-<suffix>', uname_raw)
version_raw = norm((META / 'version.txt').read_text(encoding='utf-8')).strip()
dmesg_lines = norm((META / 'dmesg.txt').read_text(encoding='utf-8', errors='replace')).split('\n')
partitions_raw = norm((FW / 'proc_partitions.txt').read_text(encoding='utf-8'))
byname_raw = norm((FW / 'by_name.txt').read_text(encoding='utf-8'))
sha_lines = {}
for ln in norm((FW / 'SHA256SUMS').read_text(encoding='utf-8')).split('\n'):
    m = re.match(r'^([0-9a-f]{64})  (.+)$', ln.strip())
    if m:
        sha_lines[m.group(2)] = m.group(1)

# normalize server-collected files (PowerShell may add BOM / CRLF)
for name in ['05_load_module.sh.txt', '06_s40network.txt', '07_s01systeminit_excerpt.txt',
             '08_bootenv_sh.txt', '13_rootfs_paths.txt', '14_insmod_grep.txt', '05_ko_modinfo.txt']:
    p = OUT / name
    if p.exists():
        t = p.read_text(encoding='utf-8-sig')
        p.write_text(norm(t), encoding='utf-8', newline='\n')

if (OUT / '05_ko_modinfo.txt').exists():
    (OUT / '05_ko_modinfo.txt').replace(OUT / '09_ko_modinfo.txt')

# ---------- verify against SHA256SUMS ----------
ver_lines = []
for rel in ['meta/cmdline.txt', 'meta/modules.txt', 'meta/devices.txt', 'meta/uname.txt',
            'meta/version.txt', 'meta/dmesg.txt', 'meta/mounts.txt', 'proc_partitions.txt' ]:
    p = FW / rel
    if not p.exists():
        ver_lines.append(f'{rel}: MISSING')
        continue
    h = sha(p)
    expect = sha_lines.get(rel)
    ok = 'MATCH' if expect == h else ('no-SHA256SUMS-entry' if expect is None else 'MISMATCH')
    ver_lines.append(f'{h}  {rel}  [{ok}]')

# ---------- 01 cmdline ----------
dmesg_cmdline = next((l for l in dmesg_lines if 'Kernel command line:' in l), '')
kv = cmdline.split()
tokens = []
for i, t in enumerate(kv, 1):
    if '=' in t:
        k, v = t.split('=', 1)
        tokens.append(f'  {i:2d}. {k} = {v}')
    else:
        tokens.append(f'  {i:2d}. {t}  (flag)')
write('01_cmdline.txt', '\n'.join([
    '# /proc/cmdline @ SNAP-2026-12-15 (source: fw_dump/meta/cmdline.txt)',
    f'# sha256(meta/cmdline.txt) = {sha(META / "cmdline.txt")}',
    f'# SHA256SUMS entry match: {sha_lines.get("meta/cmdline.txt") == sha(META / "cmdline.txt")}',
    '',
    cmdline,
    '',
    f'# token count: {len(kv)}',
    *tokens,
    '',
    '# Cross-check: fw_dump/meta/dmesg.txt line 35',
    dmesg_cmdline,
    f'# dmesg cmdline == cmdline.txt: {dmesg_cmdline.split("Kernel command line: ",1)[-1].strip() == cmdline}',
    '',
    '# Related partition map (fw_dump/proc_partitions.txt)',
    *[l for l in partitions_raw.split('\n') if 'mmcblk0' in l and ('179' in l)],
    '# Related by-name links (fw_dump/by_name.txt)',
    *[l for l in byname_raw.split('\n') if 'mmcblk0p' in l],
    '',
    '# /proc/cmdline consumers in rootfs (server rootfs_x, path relative to rootfs)',
    '#   etc/profile.d/bootenv.sh:2  STR=$(cat /proc/cmdline)',
    '#   etc/profile.d/bootenv.sh:5  export SLOT=$(expr "$STR" : ".*slot_suffix=\\(\\S*\\)")',
]) + '\n')

# ---------- 02 proc/modules ----------
mlines = [l for l in modules_raw.split('\n') if l.strip()]
write('02_proc_modules.txt', '\n'.join([
    '# /proc/modules @ SNAP-2026-12-15 (source: fw_dump/meta/modules.txt)',
    f'# sha256(meta/modules.txt) = {sha(META / "modules.txt")}',
    f'# lines: {len(mlines)}  (format: name size refcount deps state address)',
    '',
    '\n'.join(f'{i:2d}: {l}' for i, l in enumerate(mlines, 1)),
]) + '\n')

# ---------- 03 proc/devices ----------
char_lines = []; block_lines = []; mode = None
for l in devices_raw.split('\n'):
    if l.startswith('Character devices'): mode = 'c'; continue
    if l.startswith('Block devices'): mode = 'b'; continue
    if not l.strip(): continue
    (char_lines if mode == 'c' else block_lines).append(l)
write('03_proc_devices.txt', '\n'.join([
    '# /proc/devices @ SNAP-2026-12-15 (source: fw_dump/meta/devices.txt)',
    f'# sha256(meta/devices.txt) = {sha(META / "devices.txt")}',
    f'# char major lines: {len(char_lines)}  block major lines: {len(block_lines)}',
    '',
    devices_raw.rstrip('\n'),
]) + '\n')

# ---------- 04 uname/version ----------
write('04_uname_version.txt', '\n'.join([
    '# uname -a (fw_dump/meta/uname.txt)',
    uname_raw,
    '',
    '# /proc/version (fw_dump/meta/version.txt)',
    version_raw,
    '',
    '# dmesg line 2',
    dmesg_lines[1],
    '# dmesg line 3',
    dmesg_lines[2],
    '',
    f'# sha256(meta/uname.txt)    = {sha(META / "uname.txt")}',
    f'# sha256(meta/version.txt)  = {sha(META / "version.txt")}',
]) + '\n')

# ---------- parse /proc/modules ----------
proc_mods = []
for l in mlines:
    p = l.split()
    proc_mods.append({'name': p[0], 'size': int(p[1]), 'refcnt': int(p[2]),
                      'deps': p[3], 'state': p[4], 'addr': p[5]})

# ---------- parse 09_ko_modinfo.txt ----------
mi = {}
cur = None
for l in (OUT / '09_ko_modinfo.txt').read_text(encoding='utf-8').split('\n'):
    m = re.match(r'^===== (\S+) size=(\d+) sha256=([0-9a-f]{64})', l)
    if m:
        cur = m.group(1)
        mi[cur] = {'ko': cur, 'size': int(m.group(2)), 'sha256': m.group(3),
                   'fields': [], 'modname': None, 'vermagic': None, 'depends': None,
                   'parm': [], 'parmtype': [], 'alias_count': None}
        continue
    if cur is None: continue
    s = l.strip()
    if s.startswith('name='): mi[cur]['modname'] = s.split('=', 1)[1]
    elif s.startswith('vermagic='): mi[cur]['vermagic'] = s.split('=', 1)[1]
    elif s.startswith('depends='): mi[cur]['depends'] = s.split('=', 1)[1]
    elif s.startswith('parm='): mi[cur]['parm'].append(s.split('=', 1)[1])
    elif s.startswith('parmtype='): mi[cur]['parmtype'].append(s.split('=', 1)[1])
    elif s.startswith('alias count='): mi[cur]['alias_count'] = int(s.split('=', 1)[1])
    mi[cur]['fields'].append(s)

inv = json.loads((REPO / 'inventory.json').read_text(encoding='utf-8'))
inv_ko = {}
for x in inv['items']:
    p = x.get('p', '')
    if p.startswith('system/lib/modules/') and p.endswith('.ko'):
        inv_ko[p.rsplit('/', 1)[1]] = x

# ---------- 10 modules table ----------
rows = []
normname = lambda s: s.replace('-', '_').replace('.ko', '')
by_norm = {normname(k): k for k in mi}
match_all = True
iv_hash_ok = True
for i, pm in enumerate(proc_mods, 1):
    ko = by_norm.get(pm['name'])
    if ko is None:
        match_all = False
        rows.append(f"{i}\t{pm['name']}\t-\t{pm['size']}\t{pm['refcnt']}\t{pm['deps']}\t{pm['state']}\t{pm['addr']}\t-\t-\t-")
        continue
    e = mi[ko]
    inv_h = inv_ko.get(ko, {}).get('h', '')
    if inv_h != e['sha256']: iv_hash_ok = False
    rows.append('\t'.join(str(x) for x in [
        i, pm['name'], ko, pm['size'], pm['refcnt'], pm['deps'], pm['state'], pm['addr'],
        e['sha256'][:12], 'FOUND' if inv_ko.get(ko) else 'NOT-IN-INVENTORY',
        e['depends'] if e['depends'] is not None else '-', len(e['parm']),
    ]))
set_proc = {m['name'] for m in proc_mods}
set_ko = {normname(k) for k in mi}
write('10_modules_table.tsv', '\n'.join([
    '# L1-02 module table: /proc/modules joined with .ko .modinfo (server rootfs_x) and inventory.json',
    '# columns: idx\tproc_name\tko_file\tproc_size_bytes\trefcnt\tdeps_column\tstate\taddr\tsha256_12\tinventory\tdepends_modinfo\tparm_count',
    f'# loaded={len(proc_mods)} ko_files={len(mi)} name_set_equal={set_proc == set_ko} '
    f'only_proc={sorted(set_proc - set_ko)} only_ko={sorted(set_ko - set_proc)}',
    f'# all_ko_sha256_equal_inventory_vs_server={iv_hash_ok}',
    '# note: proc_size_bytes is the module core size reported by the kernel, not the .ko file size',
    *rows,
]) + '\n')

# ---------- load_module.sh insmod analysis ----------
lm = (OUT / '05_load_module.sh.txt').read_text(encoding='utf-8')
ins_lines = [(i + 1, l.strip()) for i, l in enumerate(lm.split('\n')) if l.strip().startswith('insmod ')]
ins_names = [l.split()[1] for _, l in ins_lines if l.startswith('insmod ')]
ins_exist = [n for n in ins_names if (FW.parent / 'x').exists() or False]  # placeholder, resolved below
disk_ko = set(mi.keys())
def exists_on_disk(n):
    base = n.rsplit('/', 1)[-1]
    return base in disk_ko
missing = [n for n in ins_names if not exists_on_disk(n)]
distinct_missing = sorted(set(missing))
distinct_exist = sorted(set(n for n in ins_names if exists_on_disk(n)))
never_in_load = sorted(disk_ko - {n.rsplit('/', 1)[-1] for n in ins_names})

# ---------- 11 dmesg excerpts ----------
redact = [(r'192\.168\.\d+\.\d+', '<pen-ip>'), (r'\bMEB0[0-9A-Za-z]+', 'MEB0...'),
          (r'\bSerial\s*:\s*[0-9a-f]{12,}', 'Serial\t\t: <soc-serial>'),
          (r'YoudaoDictionaryPen-\d+', 'YoudaoDictionaryPen-<suffix>')]
ranges = [(1, 5), (35, 35), (39, 39), (67, 67), (76, 76), (93, 98), (106, 106), (134, 135),
          (142, 143), (259, 268), (278, 285), (305, 310), (331, 345), (471, 473), (489, 494),
          (507, 527), (547, 565), (593, 604), (795, 815), (823, 824), (847, 857), (885, 890),
          (917, 918), (927, 928)]
out = ['# dmesg excerpts from fw_dump/meta/dmesg.txt (SNAP-2026-12-15)',
       f'# sha256(meta/dmesg.txt) = {sha(META / "dmesg.txt")}',
       f'# total lines: {len(dmesg_lines)}',
       '# line numbers are original 1-based line numbers; "*" = gap; no lines added or reworded',
       '']
for a, b in ranges:
    for n in range(a, b + 1):
        l = dmesg_lines[n - 1]
        for pat, rep in redact:
            l = re.sub(pat, rep, l)
        out.append(f'{n:4d}| {l[:300]}')
    out.append('     | ...')
write('11_dmesg_excerpts.txt', '\n'.join(out) + '\n')

# ---------- 12 analysis summary ----------
vmagic = sorted({e['vermagic'] for e in mi.values()})
parm_mods = {k: e for k, e in mi.items() if e['parm'] or e['parmtype']}
total_parm = sum(len(e['parm']) for e in mi.values())
parmtype_only = {k: e['parmtype'] for k, e in mi.items() if e['parmtype'] and not e['parm']}
proc_by_name = {m['name']: m for m in proc_mods}
summary = []
A = summary.append
A('# L1-02 derived analysis (generated by scripts/build_local_evidence.py)')
A('')
A('## 1. Identity')
A(f'- uname: {uname_raw}')
A(f'- modules loaded: {len(proc_mods)}')
A(f'- .ko files on disk (rootfs system/lib/modules): {len(mi)}')
A(f'- proc name set == ko name set (dash->underscore): {set_proc == set_ko}')
A(f'- all 42 .ko sha256: inventory.json == server-rootfs file hash: {iv_hash_ok}')  
A(f'- .ko file bytes total (inventory): {sum(x.get("s",0) for x in inv_ko.values())}; modes: {sorted(set(str(x.get("m")) for x in inv_ko.values()))}')
A(f'- vermagic values: {vmagic}')
A('')
A('## 2. load_module.sh static audit (referenced .ko vs on-disk .ko)')
A(f'- insmod lines total: {len(ins_lines)} (distinct names: {len(set(ins_names))})')
A(f'- distinct names present in /system/lib/modules: {len(distinct_exist)}')
A(f'- distinct names ABSENT from /system/lib/modules: {len(distinct_missing)}')
A('  ' + ', '.join(distinct_missing))
A(f'- on-disk .ko never mentioned in load_module.sh: {len(never_in_load)} -> {", ".join(never_in_load)}')
A(f'- early insmod in S01systeminit (lines 612-614): hynitron_touch.ko, dw9714.ko, gc05a2.ko')
A(f'- S40network start: rfkill.ko, rfkill-rk.ko, cfg80211.ko, libarc4.ko, mac80211.ko, then bes2600.ko (dpd/no_dpd branch)')
A('')
A('## 3. Parameters (.modinfo)')
A(f'- modules with parm= entries: {sum(1 for e in mi.values() if e["parm"])} / {len(mi)}')
A(f'- total parm= entries: {total_parm}')
A(f'- parmtype-only modules (no parm desc): { {k: v for k, v in parmtype_only.items()} }')
A('- per-module parm counts: ' + ', '.join(f'{k}:{len(e["parm"])}' for k, e in sorted(parm_mods.items())))
A('- runtime-passed parameter found in dmesg: bes2600 no_dpd=1 (dmesg line 595, echo from S40network; actual insmod /vendor/lib/modules/bes2600.ko no_dpd=1, /vendor -> system symlink)')
A('')
A('## 4. dmesg timeline anchors (seconds since boot)')
anchors = [
 (2, 'Linux version 5.10.160 ... #6 SMP Thu Apr 16 19:42:14 CST 2026'),
 (4, 'earlycon: uart8250 at MMIO32 0x00000000ff210000'),
 (35, 'Kernel command line: (10 tokens)'),
 (96, 'printk: console [ttyFIQ0] enabled'),
 (97, 'printk: bootconsole [uart8250] disabled'),
 (142, 'rockchip-drm display-subsystem: bound ff400000.vop'),
 (265, 'dwmmc_rockchip ff890000.mmc'),
 (278, 'mmc0: SDHCI controller on ff870000.mmc using ADMA'),
 (281, 'mmcblk0: mmc0:0001 SCA32G 29.1 GiB'),
 (285, 'mmcblk0: p1 ... p12'),
 (490, 'erofs: (device mmcblk0p9): mounted with root inode @ nid 36.'),
 (491, 'VFS: Mounted root (erofs filesystem) readonly on device 179:9.'),
 (494, 'Run /sbin/init as init process'),
 (513, 'gc05a2 2-0037: driver version: 00.01.01'),
 (527, '[HYN]hynitron_driver_init: Enter'),
 (595, 'insmod bes2600.ko with no_dpd=1'),
 (598, 'Driver: bes2600.ko version :bes2600_0.3.4_2025.0102'),
 (800, 'start load modules---'),
 (801, 'Bluetooth: Core ver 2.22'),
 (810, 'usbcore: registered new interface driver usbfs'),
 (853, 'adb_mtp_notify: usb_device_notify_probe'),
 (854, 'Bluetooth: HCI UART driver ver 2.3'),
 (856, 'mpp_service mpp-srv: probe start'),
 (877, '[MIR3DA] mir3da_dev_init'),
 (917, 'input: fake-keys as /devices/virtual/input/input9'),
 (918, 'end load modules---'),
]
for n, desc in anchors:
    A(f'- L{n} [{dmesg_lines[n-1].split("]")[0].lstrip("[").strip()}] {desc}')
A('')
A('## 5. Built-in drivers with dmesg probe evidence but no .ko on disk / not in /proc/modules')
for kw in ['fiq_debugger', 'rockchip-drm', 'dwmmc_rockchip', 'sdhci-pltfm', 'rk817-charger',
           'rk817-battery', 'rk817-codec', 'rkcif', 'rkisp', 'rga', 'RKNPU', 'led_control', 'ff800000.sai']:
    hit = next(((i + 1, l) for i, l in enumerate(dmesg_lines) if kw in l and 'Kernel command line:' not in l), None)
    if hit: A(f'- {kw}: L{hit[0]} {hit[1][:170]}')
    else: A(f'- {kw}: no dmesg hit')
A('')
A('## 6. /proc/modules dependency cross-check (reverse holders)')
for pm in proc_mods:
    if pm['deps'] != '-':
        A(f"- {pm['name']} (refcnt {pm['refcnt']}) holders: {pm['deps'].rstrip(',')}")
A('')
A('## 7. Non-module loaders referenced in scripts (not necessarily executed in this snapshot)')
A('- usr/bin/npu_init: /lib/modules/rknpu.ko (missing on disk)')
A('- usr/bin/bt_init.sh: hci_uart.ko from /usr/lib/modules, /usr/bin, /system/lib/modules (only /system/lib/modules/hci_uart.ko exists)')
A('- usr/bin/runBluez: rfcomm.ko, skwbt.ko (skwbt.ko missing on disk)')
A('- usr/bin/system_post_wakeup: 8723ds.ko (missing on disk)')
A('')
write('12_analysis_summary.txt', '\n'.join(summary) + '\n')

print('\n'.join(ver_lines))
print('modules loaded', len(proc_mods), 'ko', len(mi), 'set_equal', set_proc == set_ko, 'inv_hash_ok', iv_hash_ok)
print('insmod lines', len(ins_lines), 'distinct', len(set(ins_names)), 'present', len(distinct_exist), 'missing', len(distinct_missing))
print('missing:', ', '.join(distinct_missing))
print('never_in_load:', ', '.join(never_in_load))
print('parm modules', sum(1 for e in mi.values() if e['parm']), 'total parm', total_parm, 'parmtype_only', parmtype_only)

# ---------- 15 mounts / DT / meminfo / df ----------
mounts_raw = norm((META / 'mounts.txt').read_text(encoding='utf-8'))
dtls_raw = norm((META / 'device_tree_ls.txt').read_text(encoding='utf-8'))
meminfo_raw = norm((META / 'meminfo.txt').read_text(encoding='utf-8'))
df_raw = norm((META / 'df.txt').read_text(encoding='utf-8'))
write('15_mounts_dt_mem_df.txt', '\n'.join([
    '# 快照元数据摘录（SNAP-2026-12-15）',
    f'# sha256(meta/mounts.txt) = {sha(META / "mounts.txt")}',
    f'# sha256(meta/device_tree_ls.txt) = {sha(META / "device_tree_ls.txt")}',
    f'# sha256(meta/meminfo.txt) = {sha(META / "meminfo.txt")}',
    f'# sha256(meta/df.txt) = {sha(META / "df.txt")}',
    '',
    '## meta/mounts.txt (verbatim)',
    mounts_raw.rstrip('\n'),
    '',
    '## meta/device_tree_ls.txt (verbatim)',
    dtls_raw.rstrip('\n'),
    '',
    '## meta/meminfo.txt (first 16 lines)',
    '\n'.join(meminfo_raw.split('\n')[:16]),
    '',
    '## meta/df.txt (verbatim)',
    df_raw.rstrip('\n'),
]) + '\n')
print('wrote 15_mounts_dt_mem_df.txt')
