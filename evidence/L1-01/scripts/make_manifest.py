#!/usr/bin/env python3
"""Generate evidence/L1-01/manifest.json (content-addressed E-<sha256[:12]>)."""
import os, sys, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
BUCKET = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(BUCKET))

DESC = {
 'README.md': ('说明与重放方法（L1-01 证据包）', ''),
 '01_image_hashes.txt': ('镜像尺寸/sha256 重算与 SHA256SUMS 核对、a/b 同槽比较', 'python evidence/L1-01/scripts/collect_boot_chain.py <fw_dump>'),
 '02_fit_boot.txt': ('boot_a/b、recovery、uboot_a/b 的 FIT 结构；kernel ARM64 头/banner；DTB model；ramdisk gzip 魔数', 'python evidence/L1-01/scripts/collect_boot_chain.py <fw_dump>'),
 '03_trust_misc.txt': ('trust_a/b 非零区与字符串；misc.img 非零区/十六进制/文本', 'python evidence/L1-01/scripts/collect_boot_chain.py <fw_dump>'),
 '04_uboot_slots.txt': ('uboot_a bootcmd 全文、A/B/AVB 字符串命中、a/b 字节差异与 FIT 尺寸', 'python evidence/L1-01/scripts/collect_boot_chain.py <fw_dump>'),
 '05_cmdline_dmesg.txt': ('meta/cmdline.txt 拆解与 dmesg 启动段摘录（脱敏）', 'python evidence/L1-01/scripts/collect_boot_chain.py <fw_dump>'),
 '06_partitions_mounts.txt': ('by-name、/proc/partitions、/proc/mounts、/etc/init.d 列表', 'python evidence/L1-01/scripts/collect_boot_chain.py <fw_dump>'),
 '07_init_scripts.txt': ('rootfs.tar 内 inittab/rcS/rcK/S01DisableDebugUart 原文+哈希与 S 脚本顺序', 'python evidence/L1-01/scripts/collect_boot_chain.py <fw_dump>'),
 'scripts/collect_boot_chain.py': ('生成 01–07 的只读分析脚本（Python 3.14 标准库）', 'python evidence/L1-01/scripts/collect_boot_chain.py <fw_dump>'),
 'scripts/make_manifest.py': ('生成 manifest.json 的脚本', 'python evidence/L1-01/scripts/make_manifest.py'),
}

def sha_of(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''): h.update(c)
    return h.hexdigest()

def main():
    entries = []
    rels = ['README.md', '01_image_hashes.txt', '02_fit_boot.txt', '03_trust_misc.txt', '04_uboot_slots.txt',
            '05_cmdline_dmesg.txt', '06_partitions_mounts.txt', '07_init_scripts.txt',
            'scripts/collect_boot_chain.py', 'scripts/make_manifest.py']
    for rel in rels:
        p = os.path.join(BUCKET, rel)
        if not os.path.isfile(p):
            print('MISSING', rel); continue
        h = sha_of(p)
        d, cmd = DESC[rel]
        entries.append({
            'id': 'E-' + h[:12], 'sha256': h, 'bytes': os.path.getsize(p),
            'path': 'evidence/L1-01/' + rel, 'tier': 'Tier 1', 'kind': 'replay',
            'description': d, 'command': cmd,
        })
    ids = [e['id'] for e in entries]
    assert len(ids) == len(set(ids)), 'evidence id collision'
    mf = {
        'bucket': 'L1-01', 'title': '引导链', 'snapshot': 'SNAP-2026-12-15', 'generated_at': '2026-12-15',
        'capture': {
            'method': 'PC 本地离线只读：解析 fw_dump 静态快照（SHA256SUMS/boot_a/b/recovery/uboot_a/b/trust_a/b/misc/meta/*/rootfs.tar）',
            'tools': 'Python 3.14 标准库 hashlib/struct/tarfile/re；无第三方依赖',
            'note': '未连线设备、未重启、未做故障注入。system_a/b、userdata、rootfs.tar 的 sha256 仅引用 SHA256SUMS（未重算）。tar 仅顺序读取到所需 etc 文件即停。'
        },
        'redaction': '输出已屏蔽 MAC/IP/主机名编号；仅相对路径；无完整 SN/密钥。',
        'evidence': entries,
    }
    out = os.path.join(BUCKET, 'manifest.json')
    json.dump(mf, open(out, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
    print('manifest entries:', len(entries))
    for e in entries: print(' ', e['id'], e['bytes'], e['path'])
if __name__ == '__main__':
    main()
