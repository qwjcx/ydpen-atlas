import hashlib, json, os
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = {
 "01_ps_run_services.txt": ("recorded", "笔侧只读 ps 实测：btime/uptime、14 个 guardian_run、13 个 run* 壳进程、受管业务子进程（SN 脱敏为 MEB0...）；runGsorChger/runLcdEsd 不在 ps", "ssh -p <pen-port> root@<pen-ip> sh -s < scripts/collect_01_ps.sh"),
 "02_proc_shell.txt": ("recorded", "27 个 guardian_run / run* 壳进程的 cmdline、exe、Uid/Gid/CapEff、starttime_ticks、fd0-2、environ", "ssh -p <pen-port> root@<pen-ip> sh -s < scripts/collect_02_proc.sh"),
 "03_business_children.txt": ("recorded", "受管业务子进程（miniapp、sysconfig-manager、SoundPlayer、SoundRecord、CaptureFrame、wpa_supplicant、wifi-manager、ueventmon、input_subsytem_monitor、ota_mgr、bluealsa、hciattach、bluetoothd、bt-manager）的 cmdline/exe/status/starttime", "ssh -p <pen-port> root@<pen-ip> sh -s < scripts/collect_03_business.sh"),
 "04_runscripts_snapshot.txt": ("recorded", "rootfs_x 快照里 21 个 /usr/bin/run* 脚本原文 + sha256sum + ls -l", "ssh -p <server-port> <server-user>@<server-host> 'sudo ROOTFS_X=<rootfs_x> sh -s' < scripts/collect_static.sh"),
 "05_callers.txt": ("recorded", "init.d/inittab 对 run*/guardian_run 的引用 grep（带行号）+ runGsorChger/runLcdEsd 的全部文本引用", "ssh -p <server-port> <server-user>@<server-host> 'sudo sh -s' < scripts/collect_static_callers.sh"),
 "06_initd_context.txt": ("recorded", "inittab、S01systeminit 560-700、S22-app-launcher、S50launcher、S99input-event-daemon 60-120 原文与 input-event-daemon_Orange.conf", "ssh -p <server-port> <server-user>@<server-host> 'sudo sh -s' < scripts/collect_static_initd.sh"),
 "07_script_hash_check.txt": ("replay", "21 个 run* 脚本正文 sha256 与 inventory.json 及远端 sha256sum 三方比对（21/21 一致）", "python scripts/verify_script_hashes.py"),
 "08_timeline.txt": ("replay", "由 /proc/<pid>/stat 第22字段（starttime_ticks/100，HZ=100 假设）推导的启动时序", "python scripts/derive_timeline.py"),
 "09_bootenv_rcs.txt": ("recorded", "etc/profile.d/bootenv.sh（SN/SLOT/ALSA_LIB_* 环境变量来源）与 etc/init.d/rcS 原文", "ssh -p <server-port> <server-user>@<server-host> 'sudo cat etc/profile.d/bootenv.sh etc/init.d/rcS'"),
 "10_extra_probe.txt": ("recorded", "笔侧只读探针：cmdline 的 androidboot.slot_suffix=_a、/tmp 崩溃计数文件不存在、wpa.log 校验通过、Capframe 校准参数、save_core=0、/tmp/.screen_state 与 charge_cur=6", "ssh -p <pen-port> root@<pen-ip> sh -s < inline probe"),
}
SCRIPTS = {
 "collect_01_ps.sh": "采集脚本：笔侧 ps / uptime（只读）",
 "collect_02_proc.sh": "采集脚本：guardian_run 与 run* 壳进程 status/starttime/environ/fd（只读）",
 "collect_03_business.sh": "采集脚本：受管业务子进程 status/starttime（只读）",
 "collect_static.sh": "采集脚本：服务器解包树 rootfs_x 上 run* 原文与 sha256（只读，ROOTFS_X 由环境变量给出）",
 "collect_static_callers.sh": "采集脚本：init.d/inittab 调用点与 runGsorChger/runLcdEsd 引用 grep（只读）",
 "collect_static_initd.sh": "采集脚本：init.d 上下文原文摘录（只读）",
 "verify_script_hashes.py": "复算：run* 脚本正文 sha256 三方比对",
 "derive_timeline.py": "复算：starttime_ticks → 启动时序",
 "redact_scan.py": "复算：脱敏扫描（本桶 + 文档）",
 "make_manifest.py": "生成本 manifest（sha256 内容寻址 E 编号）",
}
entries = []
for fn in sorted(os.listdir(BASE)):
    fp = os.path.join(BASE, fn)
    if not os.path.isfile(fp) or fn == "manifest.json":
        continue
    data = open(fp, "rb").read()
    h = hashlib.sha256(data).hexdigest()
    kind, desc, cmd = META[fn]
    entries.append({"id": "E-" + h[:12], "sha256": h, "bytes": len(data), "path": "evidence/L2-03/" + fn, "tier": "Tier 1", "kind": kind, "description": desc, "command": cmd})
sdir = os.path.join(BASE, "scripts")
for fn in sorted(os.listdir(sdir)):
    fp = os.path.join(sdir, fn)
    if not os.path.isfile(fp): continue
    data = open(fp, "rb").read()
    h = hashlib.sha256(data).hexdigest()
    entries.append({"id": "E-" + h[:12], "sha256": h, "bytes": len(data), "path": "evidence/L2-03/scripts/" + fn, "tier": "Tier 1", "kind": "replay", "description": SCRIPTS.get(fn, fn), "command": ""})
manifest = {
 "bucket": "L2-03", "title": "run*服务(7个)", "snapshot": "SNAP-2026-12-15", "generated_at": "2026-12-16",
 "capture": {
   "method": "笔侧 SSH 只读采集（sh -s 管道，未 kill/未重启/未改配置）+ 服务器解包树 rootfs_x 只读 cat/grep + 本地复算",
   "device_state": "本次采集为另一次开机：btime=1797344569，uptime≈12971 s（约 3h36m）；与 W1/L2-04 的 btime=1797340550 不同",
   "static_baseline": "rootfs_x（system_a.img erofs 解包）21 个 /usr/bin/run* 脚本 sha256 与 inventory.json 21/21 一致",
   "note": "原始输出在入库前已脱敏：SN→MEB0...，设备 IP→<pen-ip>，MAC→<MAC>；本机路径与密钥不写入证据文件。"
 },
 "redaction": "scripts/redact_scan.py 对证据目录与 docs/L2-03-run星服务.md 扫描完整 SN/MAC/192.168.x.x/私钥头/本机盘符路径，0 命中。",
 "entries": entries,
}
json.dump(manifest, open(os.path.join(BASE, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("entries:", len(entries))
for e in entries: print(e["id"], e["bytes"], e["path"])
