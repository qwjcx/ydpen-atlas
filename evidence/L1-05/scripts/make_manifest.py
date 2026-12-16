#!/usr/bin/env python3
"""Build evidence/L1-05/manifest.json: content-addressed ids E-<sha256[:12]>."""
import hashlib, json
from pathlib import Path
EV = Path(__file__).resolve().parents[1]
ROOT = EV.parents[1]

items = [
 ("EVIDENCE.md", "doc", "recorded", "本桶证据说明：采集条件、方法、脱敏、局限"),
 ("01_debug_uart_console.txt", "output", "recorded", "S01DisableDebugUart/rcS/inittab 原文、cmdline 8 token、dmesg console/fiq 行、devmem 写 0xff080018=0x110000"),
 ("02_syslog_klogd.txt", "output", "recorded", "S22syslogd/S23klogd/start_logging/tar_syslog/syslog.conf 原文；ps 参数；/dev/log 与 /userdata/syslog 列表"),
 ("03_zlog.txt", "output", "recorded", "15 份 zlog 配置全文（usr 11 + oem 4）、libzlog 映射 8 次、7 个 /tmp/zlog_*.lock、LOG_LOCAL7 路由"),
 ("04_debug_cfg.txt", "output", "recorded", "etc/debug.cfg 原文、S01systeminit 640-660 复制逻辑、13 个 run* save_core 消费点、remount_diskpart"),
 ("05_adb_control.txt", "output", "recorded", ".usb_config 默认值、S98usbdevice 关键段、adbd_auth.sh（哈希脱敏）、adbd 字符串、youdao_set_adb 命令模板"),
 ("06_adb_disasm.txt", "output", "derived", "capstone 反汇编：JSystemInfoProxy set/getAdbEnable → YSystemInfoModule → YSystemInfoAdapter → youdao_set_adb（GOT 符号已解析）"),
 ("07_miniapp_dbg_socket.txt", "output", "recorded", "/var/run/miniapp-dbg.socket 运行态（inode 2671、miniapp fd 73、0755）、miniapp_cli 与 libfalcon 字符串与用法"),
 ("08_pstore.txt", "output", "recorded", "fstab pstore、dmesg ramoops 4 区、S99collect_panic 原文、syslog 目录无 kernel_panic_* 子目录"),
 ("09_rockchip_test.txt", "output", "recorded", "rockchip_test.sh 原文与 15 模块菜单、目录统计 57 文件/50 sh/17 目录、S99-auto-reboot、S99_run_test_scripts"),
 ("10_inventory_anchor.txt", "output", "derived", "关键文件 sha256/权限/大小 锚点、计数与工具版本、inventory.json 对照"),
 ("11_meta_audit.txt", "output", "recorded", "fw_dump/meta cmdline/uname/version/mounts 原文与 dmesg 相关行（带行号）"),
 ("scripts/collect.sh", "script", "replay", "只读采集：rootfs_x 关键文件哈希/原文/计数/字符串/符号（ROOTFS_X 环境变量）"),
 ("scripts/collect_extra.sh", "script", "replay", "只读采集补集：fstab、etc/default、引用方、debug.cfg 消费点、rockchip-test 目录、miniapp_cli 用法"),
 ("scripts/disasm_adb2.py", "script", "replay", "capstone 5.0.7：libjsapi_export_core.so 与 libyddal_business_core.so 的 ADB 开关函数反汇编（含 PLT/字符串注释）"),
 ("scripts/disasm_hal_adb.py", "script", "replay", "capstone 5.0.7：libydhal_base.so youdao_set_adb 与 libyddal_adapter_core.so setAdbStatus 反汇编"),
 ("scripts/resolve_stub_adb.py", "script", "replay", "解析 setAdbEnable 路径上的 GOT stub 符号（.rela.dyn）"),
 ("scripts/build_evidence.py", "script", "replay", "把原始采集输出切分/脱敏为 01-11 证据文件"),
 ("scripts/make_manifest.py", "script", "replay", "生成本 manifest（sha256 → E-<sha256[:12]>）"),
]
rows = []
for name, kind, replay, desc in items:
    p = EV / name
    b = p.read_bytes()
    h = hashlib.sha256(b).hexdigest()
    rows.append({
        "id": "E-" + h[:12], "sha256": h, "bytes": len(b),
        "path": "evidence/L1-05/" + name, "tier": "Tier 1",
        "kind": kind, "replay": replay, "description": desc,
    })
manifest = {
 "bucket": "L1-05", "title": "调试与日志接口", "rubric": "F", "snapshot": "SNAP-2026-12-15",
 "generated_at": "2026-12-16",
 "capture": {
   "source": "fw_dump/meta (SNAP-2026-12-15) + server extracted system_a rootfs_x (inventory.json consistent) + evidence/L2-04 recorded runtime files",
   "method": "只读 cat/grep/stat/sha256sum/strings/readelf + capstone 5.0.7 静态反汇编；未改设备、未做动态开关实验",
   "verification": "rootfs_x 关键文件 sha256/大小/权限与 inventory.json 对照（见 10_inventory_anchor.txt）",
 },
 "redaction": "构建路径→<build-path>；adbd_auth 口令 MD5→<md5-redacted>；不含完整 SN/密钥/本机绝对路径/设备 IP",
 "address_rule": "证据 ID = E-<sha256[:12]>；sha256 为文件整文件哈希；path 相对仓库根",
 "evidence": rows,
}
out = EV / "manifest.json"
out.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
for r in rows:
    print(r["id"], r["kind"], r["path"], r["bytes"])
