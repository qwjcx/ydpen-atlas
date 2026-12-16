#!/usr/bin/env python3
# make_manifest.py - build evidence/L2-01/manifest.json with E-<sha256[:12]> ids.
import hashlib, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVD = HERE.parent
ATLAS = EVD.parent.parent

META = {
 "01_initd_inventory.txt": ("replay", "scripts/build_evidence.py", "/etc/init.d 24 项（size/mode/sha256）与 rootfs.tar 成员核对：24/24 与 inventory.json 相等；20 个 S 脚本 + .usb_config/ninfod.sh/rcK/rcS"),
 "02_inittab_rcS_rcK_profile.txt": ("replay", "tar.exe -xf rootfs.tar ./etc/inittab ./etc/init.d/rcS ./etc/init.d/rcK ./etc/profile ./etc/profile.d", "inittab、rcS、rcK、/etc/profile 与 profile.d 原文（raw copy, UTF-8 解码）"),
 "03_initd_other12.txt": ("replay", "scripts/build_evidence.py", "L2-04 未收录的 12 项原文：S01DisableDebugUart、S10async_commit.sh、S20blocklink、S20urandom、S21mountall.sh、S23sysctl、S40load_modules、S99-auto-reboot、S99_run_test_scripts、S99collect_panic、ninfod.sh、.usb_config"),
 "04_crossref_l204.txt": ("replay", "scripts/build_evidence.py", "L2-01 × L2-04 对照：24 项全文所在证据与 03_initd.txt 行范围；含 L2-04 03/04 文件 sha256 派生的 E 编号"),
 "05_snapshot_dmesg_init.txt": ("replay", "scripts/build_evidence.py", "fw_dump/meta/dmesg.txt 的 init 链标记行（原行号）+ meta/initd_ls.txt 原文"),
 "06_live_probe.txt": ("recorded", "ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < evidence/L2-01/scripts/probe_live.sh", "只读复探（2026-12-16 02:11:46 CST，up 3:48）：PID1、24 项 sha256、守护进程、cron、sysctl、input-event、条件文件、工具存在性"),
 "07_usb_config_consumer.txt": ("recorded", "server rootfs_x 只读 grep/sed/sha256sum（经 ssh sudo sh -s，输出中服务器路径前缀已改写为 rootfs_x/）", ".usb_config 消费者：/usr/bin/S98usbdevice 引用 /etc/init.d/.usb_config 与 usb_mtp_en；S98usbdevice 不在 /etc/init.d；usbconfig 调用 /etc/init.d/S98usbdevice（该路径缺）"),
 "scripts/probe_live.sh": ("replay", "", "06 的只读采集脚本（无写操作）"),
 "scripts/build_evidence.py": ("replay", "", "离线生成 01–05 的 Python 脚本（相对路径解析）"),
 "scripts/make_manifest.py": ("replay", "", "生成 manifest.json（E-<sha256[:12]>）"),
 "scripts/redact_scan.py": ("replay", "", "脱敏模式扫描脚本"),
 "README.md": ("replay", "", "本目录说明、复现命令、条件与局限"),
}

files = sorted(p for p in EVD.rglob("*") if p.is_file() and p.name != "manifest.json" and "__pycache__" not in p.parts)
ev = []
seen = {}
for p in files:
    b = p.read_bytes()
    h = hashlib.sha256(b).hexdigest()
    rel = p.relative_to(ATLAS).as_posix()
    rel_ev = p.relative_to(EVD).as_posix()
    kind, cmd, desc = META.get(rel_ev, ("replay", "", "L2-01 evidence artifact"))
    eid = "E-" + h[:12]
    if eid in seen:
        raise SystemExit("E id collision: %s %s %s" % (eid, seen[eid], rel_ev))
    seen[eid] = rel_ev
    ev.append({"id": eid, "sha256": h, "bytes": len(b), "path": rel,
               "tier": "Tier 1", "kind": kind, "description": desc, "command": cmd})

doc = {
  "bucket": "L2-01",
  "title": "init体系与init.d脚本",
  "snapshot": "SNAP-2026-12-15",
  "generated_at": "2026-12-16",
  "capture": {
    "static": "fw_dump/rootfs.tar（sha256 与 fw_dump/SHA256SUMS 一致）+ fw_dump/meta/{dmesg.txt,initd_ls.txt} + inventory.json（SNAP-2026-12-15）",
    "runtime_primary": "引用 evidence/L2-04（2026-12-15 单次开机只读采集，btime=1797340550，up 24:37）E-394a18162f72 / E-7750b0a762ef / E-e1d23e1fd20a / E-d6fce8977f12 / E-f6672f6800a4",
    "runtime_aux": "本桶只读复探 06_live_probe.txt（2026-12-16 02:11:46 CST，up 3:48，另一启动周期）",
    "note": "未写设备、未 kill、未重启。rootfs.tar 尾部无标准 tar EOF 填充（tar.exe 报 Truncated input file），sha256 仍与 SHA256SUMS 一致；24 个成员逐个核对与 inventory 全等。"
  },
  "redaction": "全部入库文件经 scripts/redact_scan.py；文档与证据不含完整 SN（SN 以 MEB0… 记，本包未出现）、完整密钥、本机绝对路径或设备局域网 IP。",
  "evidence": ev
}
(EVD / "manifest.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("manifest entries=%d" % len(ev))
for e in ev:
    print(e["id"], e["bytes"], e["path"])
