#!/usr/bin/env python3
"""Build evidence/L1-02/manifest.json with E-<sha256[:12]> content-addressed ids."""
import hashlib, json
from pathlib import Path
HERE = Path(__file__).resolve()
REPO = HERE.parents[3]
OUT = REPO / 'evidence' / 'L1-02'
DESC = [
 ('EVIDENCE.md', 'doc', 'recorded', '本桶证据说明：采集条件、文件清单、复现命令、脱敏与局限'),
 ('01_cmdline.txt', 'output', 'derived', 'cmdline.txt 原文 + 8 token 拆分 + dmesg L35 等值核对 + 分区/by-name + bootenv.sh 消费点'),
 ('02_proc_modules.txt', 'output', 'recorded', '/proc/modules 原文（42 行，编号）'),
 ('03_proc_devices.txt', 'output', 'recorded', '/proc/devices 原文（29 字符主设备 + 4 块主号）'),
 ('04_uname_version.txt', 'output', 'recorded', 'uname -a、/proc/version、dmesg L2/L3；主机名后缀遮为 <suffix>'),
 ('05_load_module.sh.txt', 'script', 'recorded', '/usr/bin/load_module.sh 原文（S40load_modules 调用）'),
 ('06_s40network.txt', 'script', 'recorded', '/usr/bin/S40network 原文（wifi 模块加载与 no_dpd 分支）'),
 ('07_s01systeminit_excerpt.txt', 'script', 'recorded', '/etc/init.d/S01systeminit 606-650 行（early insmod hynitron_touch/dw9714/gc05a2）'),
 ('08_bootenv_sh.txt', 'script', 'recorded', '/etc/profile.d/bootenv.sh 原文（从 /proc/cmdline 取 slot_suffix）'),
 ('09_ko_modinfo.txt', 'output', 'derived', '42 个 .ko 的 size/sha256/.modinfo 全量（ko_modinfo.py 在服务器解包树只读解析）'),
 ('10_modules_table.tsv', 'output', 'derived', '/proc/modules × .ko × inventory 全表（42 行）'),
 ('11_dmesg_excerpts.txt', 'excerpt', 'recorded', 'dmesg 原文摘录（保留原行号；SoC serial 遮为 <soc-serial>）'),
 ('12_analysis_summary.txt', 'output', 'derived', '派生统计：模块集合对勾、load_module.sh 缺失 .ko、参数计数、dmesg 时间线、内置驱动探针行'),
 ('13_rootfs_paths.txt', 'output', 'recorded', 'rootfs 路径：lib->usr/lib、vendor->system、usr/lib/modules 空；get_pcba_version 脚本片段'),
 ('14_insmod_grep.txt', 'excerpt', 'recorded', 'rootfs 脚本 insmod/rmmod/modprobe 引用摘录（根相对路径）'),
 ('15_mounts_dt_mem_df.txt', 'output', 'recorded', 'mounts/设备树顶层/meminfo/df 快照摘录（支撑 ro、serial@ff210000、内存与根文件系统占用）'),
 ('16_bootimg_scan.txt', 'output', 'replayable', 'boot_a.img 扫描输出：sha256、Linux version 5.10 偏移 5569346、IKCFG_ST 无命中'),
 ('scripts/probe_boot.py', 'script', 'replayable', 'boot_a.img 只读扫描脚本'),
 ('scripts/ko_modinfo.py', 'script', 'replayable', '远端只读解析 .ko .modinfo 的 Python 脚本'),
 ('scripts/build_local_evidence.py', 'script', 'replayable', '本地离线生成 01-04、09-12 的脚本'),
 ('scripts/collect_remote.sh', 'script', 'replayable', '远端采集命令（占位符化）'),
 ('scripts/build_manifest.py', 'script', 'replayable', '生成 manifest.json 的脚本'),
 ('scripts/redact_check.py', 'script', 'replayable', 'L1-02 输出脱敏扫描脚本'),
]
entries = []
for rel, kind, replay, desc in DESC:
    p = OUT / rel
    b = p.read_bytes()
    h = hashlib.sha256(b).hexdigest()
    entries.append({'id': 'E-' + h[:12], 'sha256': h, 'bytes': len(b),
                    'path': 'evidence/L1-02/' + rel, 'tier': 'Tier 1',
                    'kind': kind, 'replay': replay, 'description': desc})
manifest = {
 'bucket': 'L1-02',
 'title': 'cmdline与内核模块',
 'rubric': 'F',
 'snapshot': 'SNAP-2026-12-15',
 'generated_at': '2026-12-16',
 'capture': {
   'source': 'fw_dump/meta (SNAP-2026-12-15 snapshot of device /proc and dmesg) + server extracted system_a rootfs (inventory-consistent)',
   'device': 'Linux 5.10.160 #6 SMP aarch64; Rockchip RK3562 ORANGE LP4 V10 Board',
   'method': '本地离线解析 + 服务器解包树只读 cat/sed/grep/python3(ko_modinfo.py); 未写设备、未重跑热插拔实验',
   'verification': 'meta 文件与 fw_dump/SHA256SUMS 对勾一致；42 个 .ko sha256 在 inventory.json 与服务器文件一致'
 },
 'redaction': '主机名后缀→<suffix>；SoC serial→<soc-serial>；<pen-ip> 占位；不入库本机/服务器绝对路径与凭据；scripts/redact_check.py 扫描 0 命中。',
 'address_rule': '证据 ID = E-<sha256[:12]>；sha256 为文件整文件哈希；path 相对仓库根。',
 'evidence': entries,
}
mp = OUT / 'manifest.json'
mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
for e in entries:
    print(e['id'], e['bytes'], e['path'])
print('manifest bytes', mp.stat().st_size)
