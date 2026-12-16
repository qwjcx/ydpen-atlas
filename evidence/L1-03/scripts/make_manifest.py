#!/usr/bin/env python3
"""Build evidence/L1-03/manifest.json (E-id = sha256[:12])."""
import os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); BUCKET = os.path.dirname(HERE)
COLLECT = 'python evidence/L1-03/scripts/collect_l1_03.py --fw <fw_dump> --rootfs <rootfs_x>'
META = [
 ('README.md', 'replay', '本桶证据说明：输入、重放命令、口径、脱敏与局限', ''),
 ('01_image_hashes.txt', 'replay', '12 个镜像全量 sha256 重算与 SHA256SUMS 核对；A/B 对比较（boot/system 相等、uboot/trust 不等）；uboot 差异簇；boot/recovery kernel·dtb 哈希与 banner；resource FDT 一致性', COLLECT),
 ('02_recovery_ramdisk.txt', 'replay', 'recovery.img FIT 解析与 payload hash 校验；ramdisk gzip→cpio 统计与关键文件；init/inittab/fstab/S50_recovery/S40network 等原文；RSCE resource 条目与 FDT；与 rootfs 对照', COLLECT),
 ('03_misc_ab_layout.txt', 'replay', 'misc.img 非零区段；AvbABData 32B 字段与 CRC32(BE)；0x4000 块（0x440B）与 0x100000 块（0x200B）字段/CRC；全零区', COLLECT),
 ('04_uboot_ab_state_machine.txt', 'replay', 'uboot_a bootcmd 与 A/B/recovery 字符串；boot_mode 判定、set_recovery_env、boot_ab_decrease_tries、reset_ab_data、boot_fit 反汇编摘录', COLLECT),
 ('05_update_engine_ota.txt', 'replay', 'update_engine 选项/分区掩码/xrefs 与 misc 读写反汇编；ota_mgr/ota_download 关键字符串；DT_NEEDED；libydhal_ota 导出；misc 结构偏移', COLLECT),
 ('06_rootfs_scripts_ota.txt', 'replay', 'rootfs /Version；runOtaMgr/runDictPen/switchPartition.sh/recovery_other_system/bootenv.sh 原文；ota_download/ota_mgr 调用串；与 recovery ramdisk 差异', COLLECT),
 ('07_live_runtime.txt', 'recorded', '活体只读：cmdline/mounts/by-name/ps/misc 现场字节/update_engine --misc=display/sha256sum/dmesg grep（uptime 15404s）', 'python evidence/L1-03/scripts/run_live_capture.py --ssh "<ssh-to-pen>"'),
 ('08_dmesg_snapshot.txt', 'replay', '快照 cmdline/dmesg/mounts 相关行；version；by_name；proc_partitions；dmesg 关键字计数', COLLECT),
 ('09_cpio_ownership.txt', 'replay', 'recovery ramdisk newc cpio 的 uid/gid 真实分布：2374/2376 为 0/0；非 0 仅 run/dbus=1000/1000、var/www=33/33', 'python evidence/L1-03/scripts/probe_cpio_ownership.py --fw <fw_dump>'),
 ('scripts/collect_l1_03.py', 'replay', '生成 01–06、08 的只读分析脚本（Python 3.14 + capstone）', COLLECT),
 ('scripts/probe_cpio_ownership.py', 'replay', '重算 recovery ramdisk newc cpio 的 uid/gid 分布（读 fw_dump/recovery.img）', 'python evidence/L1-03/scripts/probe_cpio_ownership.py --fw <fw_dump>'),
 ('scripts/collect_live_ab.sh', 'recorded', '活体只读采集命令脚本（不写设备；update_engine --misc=display 为只读显示）', ''),
 ('scripts/run_live_capture.py', 'replay', '通过 ssh stdin 运行 collect_live_ab.sh 并落盘 07（需 Python subprocess）', 'python evidence/L1-03/scripts/run_live_capture.py --ssh "<ssh-to-pen>"'),
 ('scripts/make_manifest.py', 'replay', '生成本 manifest（sha256 内容寻址 E 编号）', 'python evidence/L1-03/scripts/make_manifest.py'),
]
ev = []
for rel, kind, desc, cmd in META:
    p = os.path.join(BUCKET, rel)
    data = open(p, 'rb').read()
    h = hashlib.sha256(data).hexdigest()
    ev.append({'id': 'E-' + h[:12], 'sha256': h, 'bytes': len(data), 'path': 'evidence/L1-03/' + rel, 'tier': 'Tier 1', 'kind': kind, 'description': desc, 'command': cmd})
m = {
 'bucket': 'L1-03', 'title': 'A/B与recovery', 'snapshot': 'SNAP-2026-12-15', 'generated_at': '2026-12-15',
 'capture': {'method': 'PC 本地离线只读解析 fw_dump 镜像 + 服务器 rootfs_x（system_a erofs 解包树）只读摘录 + 一次设备 SSH 只读窗口', 'tools': 'Python 3.14 (hashlib/zlib/struct/gzip) + capstone; readelf/strings（服务器只读，recorded）', 'note': '未重启、未切槽、未做故障注入；活体采集中 update_engine --misc=display 仅读 misc 并打印' },
 'redaction': '无完整 SN/密钥/证书；无本机绝对路径；无设备 IP（占位符化）；不存二进制/镜像原件',
 'evidence': ev
}
with open(os.path.join(BUCKET, 'manifest.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(m, f, ensure_ascii=False, indent=2); f.write('\n')
print('manifest entries', len(ev))
for e in ev: print(e['id'], e['bytes'], e['path'])
