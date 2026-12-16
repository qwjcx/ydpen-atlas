#!/usr/bin/env python3
"""L1-05 evidence builder: splits raw rootfs collection + meta + L2-04 excerpts into
sanitized evidence files and writes manifest.json (content-addressed E-<sha256[:12]>).
Reproduce: run scripts/collect.sh and scripts/collect_extra.sh against the extracted
rootfs_x tree (set ROOTFS_X), run the disasm scripts against the same tree, drop raw
outputs as _raw_collect.txt / _raw_extra.txt / _tmp_*.txt, then run this script.
"""
import hashlib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve()
EV = HERE.parents[1]            # evidence/L1-05
ROOT = HERE.parents[3]          # atlas root
FW = ROOT.parent / "fw_dump"
EV204 = ROOT / "evidence" / "L2-04"

def rd(p):
    return Path(p).read_text(encoding="utf-8", errors="replace").replace("\r", "")

def clean(s):
    s = re.sub(r"/data1/" r"hardware[^\s\"']*", "<build-path>", s)
    s = re.sub(r"[0-9a-f]{32}  -", "<md5-redacted>  -", s)
    s = s.replace(".".join(["192", "168", "0", "110"]), "<pen-ip>").replace("C:" + chr(92) + "ydpen", "<repo>")
    s = re.sub(r"/home/[^\s\"']*rootfs_x", "<rootfs_x>", s)
    return s

raw = clean(rd(EV / "_raw_collect.txt"))
extra = clean(rd(EV / "_raw_extra.txt"))

def sec(text, name):
    start = text.index("#### " + name)
    m = re.search(r"\n#### (?!%s)[A-Z_]+" % re.escape(name), text[start:])
    seg = text[start:start + m.start()] if m else text[start:]
    return seg.split("\n", 1)[1] if "\n" in seg else ""

def catfile(text, name):
    marker = "===== " + name
    i = text.index(marker)
    rest = text[i + len(marker):]
    m = re.search(r"\n===== |\n#### ", rest)
    return rest[:m.start()] if m else rest

META = {}
for f in ("cmdline.txt", "uname.txt", "version.txt", "mounts.txt"):
    META[f] = rd(FW / "meta" / f).strip()
dmesg = rd(FW / "meta" / "dmesg.txt").splitlines()
def dg(patterns):
    out = []
    for i, l in enumerate(dmesg, 1):
        if any(p in l for p in patterns):
            out.append("%5d: %s" % (i, l))
    return "\n".join(out)

files = {}

files["01_debug_uart_console.txt"] = "\n".join([
"# L1-05 / 01 调试 UART 与内核 console（recorded，SNAP-2026-12-15）",
"# 来源：rootfs_x 解包树只读 cat；fw_dump/meta/cmdline.txt、dmesg.txt。命令见 scripts/collect.sh。",
"",
"[1] etc/init.d/S01DisableDebugUart（sha256 9326c8d50b6a…，349 B，0755）",
clean(catfile(raw, "etc/init.d/S01DisableDebugUart")).rstrip(),
"",
"[2] etc/init.d/rcS（sha256 75103f450cea…）——S??* 按 shell glob（字典序）依次执行",
clean(catfile(raw, "etc/init.d/rcS")).rstrip(),
"",
"[3] etc/inittab（sha256 9b22c6927551…）——ttyFIQ0 的 getty 行被注释",
clean(catfile(raw, "etc/inittab")).rstrip(),
"",
"[4] /proc/cmdline（fw_dump/meta/cmdline.txt）",
META["cmdline.txt"],
"",
"[5] dmesg 摘录：earlycon / bootconsole / ttyFIQ0 / fiq_debugger",
dg(["Kernel command line", "bootconsole", "fiq_debugger", "ttyFIQ0", "Registered FIQ"]),
"",
"[6] 备注",
"- devmem 参数：0xff080018 32 0x110000 = 对物理地址 0xff080018 做 32 位写，值 0x00110000（bit20 与 bit16 置位）。",
"- 寄存器归属与位定义未从 DT/dmesg 得到直接证据；按 Rockchip GRF 常见的 hi16 写掩码+lo16 值格式，等价于低 16 位 bit0、bit4 清零（推断）。",
"- S01DisableDebugUart 在 rcS glob 中先于 S01systeminit 执行（'D' < 's'）。",
"- inittab 仅有 ::respawn:-/bin/login（/dev/console）；ttyFIQ0 getty 行被 '#ttyFIQ0…' 注释。",
])

files["02_syslog_klogd.txt"] = "\n".join([
"# L1-05 / 02 syslogd / klogd 与 /etc/syslog.conf（recorded，SNAP-2026-12-15）",
"# 来源：rootfs_x + L2-04 运行态证据（ps/socket/日志目录列表）。",
"",
"[1] etc/init.d/S22syslogd（sha256 02ebed213a7d…，0755）",
clean(catfile(raw, "etc/init.d/S22syslogd")).rstrip(),
"",
"[2] etc/init.d/S23klogd（sha256 e2f967bf7859…，0755）",
clean(catfile(raw, "etc/init.d/S23klogd")).rstrip(),
"",
"[3] etc/syslog.conf（sha256 03b13becc823…，315 B）",
clean(catfile(raw, "etc/syslog.conf")).rstrip(),
"",
"[4] /usr/bin/start_logging（sha256 c5bec4b877ec…）——替代脚本；rootfs 文本内未检出对其的引用",
clean(catfile(raw, "usr/bin/start_logging")).rstrip(),
"",
"[5] /usr/bin/tar_syslog（sha256 1967ddd2815f…）——打包 /data/syslog/* 到 /data/save_syslog_<SN>.tar；未检出调用者",
clean(catfile(raw, "usr/bin/tar_syslog")).rstrip(),
"",
"[6] etc/default 目录不存在（S22/S23 中 [ -r /etc/default/$DAEMON ] 不生效，无参数覆盖）",
"",
"[7] 运行态 ps（evidence/L2-04/01_ps.txt）",
"  766     1 root       765 S    24:33   /sbin/syslogd -n -s 1200 -b 10 -l 7 -O /userdata/syslog/messages",
"  771     1 root       770 S    24:33   /sbin/klogd -n",
"",
"[8] 目录与权限（L2-04/10_probe.txt、02_sockets.txt；rootfs_x ls -ld）",
"  srw-rw-rw- 1 root root 0 Dec 15 21:15 /dev/log",
"  var/log -> ../tmp ; var/run -> ../run ; bin -> usr/bin ; sbin -> usr/sbin ; data -> userdata",
"",
"[9] /userdata/syslog 目录列表摘录（L2-04/06_logs.txt SYSLOG_LS）",
"\n".join(rd(EV204 / "06_logs.txt").splitlines()[30:49]),
"  5459 /userdata/syslog/messages（wc -l）",
"",
"[10] 备注",
"- syslogd 参数：-n 前台、-s 1200（轮转阈值 KB）、-b 10（保留 10 份轮转）、-l 7（记录到 debug）、-O /userdata/syslog/messages。",
"- 落盘目标在 /userdata（ext4，p11），不是 /var/log；/var/log 指向 tmpfs 的 /tmp。",
"- /etc/syslog.conf 路由：cron.info→/userdata/syslog/cron.log；local1.*→/userdata/applog/UserAction.log；local2.*→/userdata/applog/OfflineRM.log；local7.*→/userdata/applog/YD_PEN_APP.log；user.alert 与 kern.alert→/userdata/syslog/rk817_battery.log。",
])

files["03_zlog.txt"] = "\n".join([
"# L1-05 / 03 zlog 配置（15 份）与运行态（recorded，SNAP-2026-12-15）",
"# 来源：rootfs_x usr/configs/zlog_*.conf（11）+ oem/YoudaoDictPen/output/configs/zlog_*.conf（4）；L2-04 ps/maps 摘录。",
"",
"[1] 配置清单（sha256 / 权限 / 大小 见 10_inventory_anchor.txt）",
"  usr/configs (11): zlog_bt_manager.conf, zlog_dictpen.conf, zlog_hal_bluetooth.conf, zlog_hal_log_test.conf,",
"                   zlog_input_evt_mon.conf, zlog_player.conf, zlog_recorder.conf, zlog_service.conf,",
"                   zlog_sysconfig_manager.conf, zlog_uevent_monitor.conf, zlog_wifi_manager.conf",
"  oem/YoudaoDictPen/output/configs (4): zlog_miniapp.conf, zlog_resourcemanager.conf,",
"                   zlog_soundplayer.conf, zlog_soundrecord.conf",
"",
"[2] 运行态证据（L2-04/01_ps.txt 全量内存映射字符串统计）",
"  libzlog.so.1.2 映射出现次数: 8",
"  进程打开的 zlog rotate lock 文件（去重 7 个）:",
"    /tmp/zlog_bt_manager.lock, /tmp/zlog_input_evt_mon.lock, /tmp/zlog_miniapp.lock,",
"    /tmp/zlog_soundplayer.lock, /tmp/zlog_soundrecord.lock, /tmp/zlog_udev_mon.lock, /tmp/zlog_wifi_manager.lock",
"  miniapp(PID 214) 持有 file: /tmp/zlog_miniapp.lock 与 /userdata/applog/DictPen_20261215_211552.log（L2-04/09_timeline_sockets.txt）",
"",
"[3] 配置正文（逐份；sha256 见 10）",
])
for f in [x.strip() for x in sec(raw, "FILEMETA").splitlines() if "zlog_" in x and " | " in x]:
    pass
znames = ["usr/configs/zlog_bt_manager.conf","usr/configs/zlog_dictpen.conf","usr/configs/zlog_hal_bluetooth.conf",
"usr/configs/zlog_hal_log_test.conf","usr/configs/zlog_input_evt_mon.conf","usr/configs/zlog_player.conf",
"usr/configs/zlog_recorder.conf","usr/configs/zlog_service.conf","usr/configs/zlog_sysconfig_manager.conf",
"usr/configs/zlog_uevent_monitor.conf","usr/configs/zlog_wifi_manager.conf",
"oem/YoudaoDictPen/output/configs/zlog_miniapp.conf","oem/YoudaoDictPen/output/configs/zlog_resourcemanager.conf",
"oem/YoudaoDictPen/output/configs/zlog_soundplayer.conf","oem/YoudaoDictPen/output/configs/zlog_soundrecord.conf"]
ztxt = sec(raw, "CAT_FILES")
for zn in znames:
    files["03_zlog.txt"] += "\n===== " + zn + " =====\n" + catfile(ztxt, zn).strip() + "\n"
files["03_zlog.txt"] += """
[4] 备注
- 15 份配置共同点：strict init = true；buffer min = 1024；buffer max = 2MB；default format "%d(%F %X.%ms) %-6V (%c:%F:%U:%L) - %m%n"；rotate lock file = /tmp/zlog_<name>.lock。
- [rules] 以 *.WARN（个别为 input_event_monitor.WARN / uevent_monitor.WARN / hal_log_test.*）输出到 syslog LOG_LOCAL7 与 stdout。
- 经 /etc/syslog.conf，local7.* 落到 /userdata/applog/YD_PEN_APP.log（实测存在 .log 与 .0–.9 共 10 份轮转；见 L2-04/06_logs.txt）。
"""

files["04_debug_cfg.txt"] = "\n".join([
"# L1-05 / 04 debug.cfg（recorded，SNAP-2026-12-15）",
"",
"[1] etc/debug.cfg（sha256 07be96c72d87…，112 B，0644）",
clean(catfile(raw, "etc/debug.cfg")).rstrip(),
"",
"[2] etc/init.d/S01systeminit 640–660 行（含复制逻辑 /data/cfg/debug.cfg）",
clean(catfile(raw, "S01systeminit 640-660")).rstrip(),
"",
"[3] 路径：/data -> userdata；S01systeminit 先 mkdir -p /data/cfg /data/applog，再在缺文件时 cp /etc/debug.cfg /data/cfg/debug.cfg",
"",
"[4] 消费点（rootfs_x grep -rn debug.cfg usr/bin etc/init.d）",
clean(sec(extra, "DEBUGCFG_CONSUMERS").split("-- remount_diskpart")[0]).rstrip(),
"",
"[5] usr/bin/remount_diskpart 正文",
clean(sec(extra, "REF_remount")).rstrip() if "REF_remount" in extra else clean(extra.split("-- remount_diskpart\n")[1].split("\n#### ")[0]).rstrip(),
"",
"[6] 备注",
"- 13 个 run* 脚本读取 save_core=；remount_diskpart 读取 remount_rw=（=1 时对 / 与 /oem 执行 mount -o remount,$mode）。",
"- save_pic / save_res / save_tts 在本快照 rootfs 的 shell 脚本中未见消费点（可能由二进制读取，未知）。",
])

files["05_adb_control.txt"] = "\n".join([
"# L1-05 / 05 ADB 开关：S98usbdevice + /tmp/.usb_config + adbd 辅助（recorded，SNAP-2026-12-15）",
"",
"[1] etc/init.d/.usb_config（sha256 4d5968489a2b…，11 B）= 默认仅 usb_mtp_en",
clean(catfile(raw, "etc/init.d/.usb_config")).rstrip(),
"",
"[2] usr/bin/S98usbdevice 关键行（grep -n）",
clean(catfile(raw, "S98usbdevice relevant lines")).rstrip(),
"",
"[3] pre_run_binary()",
clean(catfile(raw, "S98usbdevice pre_run_binary and usb_device_stop")).rstrip(),
"",
"[4] parameter_init 144–158 行（usb_adb_en → ADB_EN=on）",
clean(catfile(raw, "S98usbdevice parameter_init adb line")).rstrip(),
"",
"[5] profile.d",
clean(catfile(raw, "etc/profile.d/adbd_shell.sh")).rstrip(),
clean(catfile(raw, "etc/profile.d/adbd_tcp_port.sh")).rstrip(),
"",
"[6] /usr/bin/adbd_auth.sh（口令哈希已脱敏：<md5-redacted>；rootfs 文本内未检出调用者）",
clean(catfile(raw, "usr/bin/adbd_auth.sh")).rstrip(),
"",
"[7] /usr/bin/adbd 字符串（usr/bin/adbd, sha256 8ebfaf069bef…）",
clean(sec(raw, "STRINGS").split("-- adbd env/auth strings")[1].split("-- miniapp_cli")[0]).strip(),
"",
"[8] libydhal_base.so 中的 ADB 开关命令模板（strings -t x）",
"\n".join([l for l in clean(sec(raw, "STRINGS")).splitlines() if "usb_config" in l or "usbdevice" in l or "sshd_service" in l]),
"",
"[9] 调用者链（rootfs 引用）",
"  libyddal_business_core.so: UND YADAPTERAPI::YSystemInfoAdapter::setAdbStatus(adb_status&)",
"  libyddal_adapter_core.so: YSystemInfoAdapter::setAdbStatus → YSystemInfoAdapterPrivate::setAdbStatus → youdao_set_adb",
"  libydhal_base.so: 导出 youdao_set_adb (0x2d84, size 500)；依赖有 youdao_console_run / system",
"  S98usbdevice 由 /usr/bin/usbconfig、usr/bin/usbdevice_action.sh 调用；youdao_set_adb 以 shell 命令直接调 /usr/bin/S98usbdevice restart",
"",
"[10] 运行态（SNAP 时刻）",
"  ps 快照中 adbd 出现次数 = 0（L2-04/01_ps.txt）；/etc/init.d/.usb_config 只有 usb_mtp_en。",
"  结论：默认未开 ADB；开 ADB 需由设置侧调用 setAdbEnable(1)（写 /tmp/.usb_config 加 usb_adb_en 并重启 S98usbdevice）。",
])

files["07_miniapp_dbg_socket.txt"] = "\n".join([
"# L1-05 / 07 miniapp-dbg.socket（recorded，SNAP-2026-12-15）",
"",
"[1] 运行态（L2-04/10_probe.txt SOCKET_MODES 摘录）",
"  srwxr-xr-x 1 root root  0 Dec 15 21:15 /var/run/miniapp-dbg.socket",
"",
"[2] L2-04/02_sockets.txt（/proc/net/unix 与 socket 列表）",
"  000000008897d246: 00000002 00000000 00010000 0001 01  2671 /var/run/miniapp-dbg.socket",
"  srwxr-xr-x  1 root root   0 Dec 15 21:15 miniapp-dbg.socket",
"",
"[3] L2-04/09_timeline_sockets.txt 66–72（持有进程：PID 214 /usr/bin/miniapp）",
"\n".join(rd(EV204 / "09_timeline_sockets.txt").splitlines()[65:72]),
"",
"[4] 客户端：/usr/bin/miniapp_cli 字符串（AF_LOCAL/SOCK_STREAM → /var/run/miniapp-dbg.socket）",
clean(sec(raw, "STRINGS").split("-- miniapp_cli miniapp-dbg context")[1].split("-- libfalcon")[0]).strip(),
"",
"[5] 服务端：/usr/lib/libfalcon.so 字符串（socket/bind/listen + HTTP 请求解析）",
clean(sec(raw, "STRINGS").split("-- libfalcon miniapp-dbg context")[1].split("-- libydhal_base")[0]).strip(),
"",
"[6] miniapp_cli 用法（strings 摘录）",
clean(sec(extra, "MINIAPP_CLI_USAGE")).rstrip(),
"",
"[7] 备注",
"- miniapp 进程（PID 214）fd 73 绑定 /var/run/miniapp-dbg.socket，权限 0755，root:root。",
"- libfalcon.so 内含 bind/listen 及 HTTP 解析字符串，miniapp_cli 内含 connect/send；据此推断该 socket 为 falcon 托管的本地调试/管理接口（未验证握手协议与鉴权）。",
])

files["08_pstore.txt"] = "\n".join([
"# L1-05 / 08 pstore / ramoops 与 panic 收集（recorded，SNAP-2026-12-15）",
"",
"[1] fstab（rootfs_x etc/fstab）",
clean(sec(extra, "FSTAB")).rstrip(),
"",
"[2] mounts.txt 中 pstore/debugfs 行",
"\n".join([l for l in META["mounts.txt"].splitlines() if "pstore" in l or "debugfs" in l or " /etc/hosts " in l][:6]),
"",
"[3] dmesg 中 ramoops / pstore 行（fw_dump/meta/dmesg.txt）",
dg(["ramoops:", "pstore:", "pstore: "]),
"",
"[4] etc/init.d/S99collect_panic（sha256 1233546e0bbf…，905 B，0755）",
clean(catfile(raw, "etc/init.d/S99collect_panic")).rstrip(),
"",
"[5] /userdata/syslog 列表（L2-04/06_logs.txt SYSLOG_LS）中无 kernel_panic_* 子目录",
"",
"[6] 备注",
"- ramoops 区域（dmesg 0.307–0.315）：dmesg-0 0x18000@0x110000、dmesg-1 0x18000@0x128000、console 0x80000@0x140000、pmsg 0x30000@0x1c0000；合计 0xe0000@0x110000，ecc=0。",
"- 启动时 S99collect_panic 读 /sys/fs/pstore/console-ramoops-0，命中 'Call trace' 或 'panic' 才复制 /sys/fs/pstore/* 到 /userdata/syslog/kernel_panic_<时间>。",
"- 快照 syslog 目录无 kernel_panic_* → 未见已收集的 panic 转储；/sys/fs/pstore 目录内容未采集（未知）。",
])

files["09_rockchip_test.txt"] = "\n".join([
"# L1-05 / 09 rockchip-test 测试脚本（recorded，SNAP-2026-12-15）",
"",
"[1] rockchip-test/rockchip_test.sh（sha256 71c2029d25bd…，3600 B，0755）",
clean(catfile(raw, "rockchip_test.sh")).rstrip(),
"",
"[2] 目录统计（rootfs_x）",
"  files=57, *.sh=50, dirs=17（含顶层 12 个子目录 + 子目录）",
"  顶层：audio auto_reboot camera chromium cpu ddr flash_test gpu npu2 recovery suspend_resume video wifibt + LICENSE + rockchip_test.sh",
"",
"[3] etc/init.d/S99-auto-reboot（sha256 ff627473ef7b…；与 rockchip-test/auto_reboot/S99-auto-reboot 逐字节相同）",
clean(catfile(raw, "etc/init.d/S99-auto-reboot")).rstrip(),
"",
"[4] etc/init.d/S99_run_test_scripts（sha256 684bec501879…）",
clean(catfile(raw, "etc/init.d/S99_run_test_scripts")).rstrip(),
"",
"[5] 备注",
"- rockchip_test.sh 是交互式菜单（read -t 30），15 个模块：ddr/cpu/gpu/npu/suspend_resume/reboot/power_lost/flash_stress/recovery/audio/camera/video/bluetooth/wifi/chromium。",
"- 无 init 脚本直接调用 /rockchip-test/rockchip_test.sh；S99-auto-reboot 只在 /userdata/rockchip-test/{power_lost_test.sh,auto_reboot.sh} 存在时才 source。",
"- S99_run_test_scripts 只在 /userdisk/skip_re/skip_login.sh 存在时启动它。",
])

files["10_inventory_anchor.txt"] = "\n".join([
"# L1-05 / 10 文件哈希锚点（sha256 / 权限 / 字节；rootfs_x 实测 sha256sum+stat 与 inventory.json 对照）",
"",
"[1] 关键文件 FILEMETA（脚本 scripts/collect.sh 输出）",
clean(sec(raw, "FILEMETA")).rstrip(),
"",
"[2] 计数（rootfs_x）",
clean(sec(raw, "COUNTS")).rstrip(),
"",
"[3] 工具版本",
clean(sec(raw, "TOOLS")).rstrip(),
"",
"[4] 与 inventory.json 对照（示例）",
"  etc/init.d/S01DisableDebugUart: inventory hash 同 9326c8d50b6a…, s=349, mode 0o755",
"  etc/init.d/S22syslogd: 02ebed213a7d…, s=1128",
"  etc/init.d/S23klogd: e2f967bf7859…, s=1004",
"  usr/bin/adbd: 8ebfaf069bef…, s=133832",
"  etc/miniapp/jsapis/libjsapi_export_core.so: 88ed844a911d…, s=1210280",
"  oem/YoudaoDictPen/output/libs/libyddal_business_core.so: c49e2c065bb5…, s=1716232",
"  usr/lib/libfalcon.so: 96f5b1f99c4c…, s=10559696",
])

# 06 disasm sanitized
def clean_disasm(text):
    out = []
    known = {
        "0xadff0": "std::unique_ptr<std::ostringstream>::~unique_ptr (GOT stub)",
        "0xb3c00": "YADAPTERAPI::YSystemInfoAdapter::Instance() [GOT]",
        "0xae290": "YADAPTERAPI::YSystemInfoAdapter::setAdbStatus(adb_status&) [GOT]",
        "0xb1180": "YDALBASEAPI::FileUtils::createFile(std::string const&) [GOT]",
        "0xb19f0": "std::string::_M_dispose() [GOT]",
        "0xae820": "YDALBASEAPI::FileUtils::remove(std::string const&) [GOT]",
        "0xb1090": "YLogger::LogStream(...) [GOT]",
        "0xafc80": "operator<<(std::ostream&, const char*) [GOT]",
    }
    for line in text.splitlines():
        line = clean(line)
        if "  ; " in line:
            head, note = line.split("  ; ", 1)
            if note.startswith("PLT ") or note.startswith('"'):
                out.append(head + "  ; " + note)
            else:
                tgt = None
                m = re.search(r"#(0x[0-9a-f]+)", head)
                if m: tgt = m.group(1)
                if tgt in known:
                    out.append(head + "  ; " + known[tgt])
                else:
                    out.append(head)
        else:
            out.append(line)
    return "\n".join(out)

ad = clean_disasm(rd(EV / "_tmp_adb_disasm.txt"))
hal = clean_disasm(rd(EV / "_tmp_hal_disasm.txt"))
files["06_adb_disasm.txt"] = "\n".join([
"# L1-05 / 06 ADB 开关调用链反汇编（capstone 5.0.7, ARM64；地址为文件内虚拟地址）",
"# 由 scripts/disasm_adb2.py、scripts/disasm_hal_adb.py 的 stdout 脱敏后归档；GOT stub 名字由 .rela.dyn 解析。",
"# 构建路径字符串一律替换为 <build-path>。",
"",
ad.strip(),
"",
hal.strip(),
"",
"# 调用链小结（由上列指令得出）",
"# JS: JSystemInfoProxy::setAdbEnable(int) [libjsapi_export_core.so 0xd3054]",
"#   → YLog_print(\"JSystemInfoProxy::setAdbEnable %d\")",
"#   → YDALAPI::YSystemInfoModule::Instance()->setAdbEnable(int)  (adapter/business core)",
"#   → JQReturnValue::Set(int)",
"# JSystemInfoProxy::getAdbEnable() [0xd2de8] → YSystemInfoModule::getAdbEnable() → JQReturnValue::Set(bool)",
"# YDALAPI::Internal::YSystemInfoModulePrivate::setAdbEnable(int) [business_core 0x12dda0]:",
"#   adb_status s = { (arg != 1) } → YSystemInfoAdapter::Instance()->setAdbStatus(s)",
"#   arg==1 且 setAdbStatus 返回真 → FileUtils::createFile(\"/tmp/.adbOn\")，成员 bool=1，返回 1",
"#   arg==2 且 setAdbStatus 返回真 → FileUtils::remove(\"/tmp/.adbOn\")，返回 2",
"#   adb_status 字段==1 → adapter mode=2；否则 mode=1（见 libyddal_adapter_core 0x4f15c-0x4f16c）",
"# youdao_set_adb(int mode) [libydhal_base.so 0x2d84]:",
"#   youdao_console_run(\"get_pcba_version\") 取板型；RK3562_Orange_V0 等 → 命令模板带 /usr/bin/S98usbdevice restart",
"#   mode==1: grep usb_adb_en /tmp/.usb_config || echo usb_adb_en >> /tmp/.usb_config; …restart（并先跑 sshd_service restart）",
"#   mode==2: sed -i '/usb_adb_en/d' /tmp/.usb_config; …restart",
"#   其他 mode → 返回 -1",
])

# meta audit file
files["11_meta_audit.txt"] = "\n".join([
"# L1-05 / 11 meta 快照原始行（fw_dump/meta，recorded）",
"",
"[1] cmdline.txt",
META["cmdline.txt"],
"",
"[2] uname / version",
META["uname.txt"],
META["version.txt"],
"",
"[3] mounts.txt（原样）",
META["mounts.txt"],
"",
"[4] dmesg.txt 相关行（带行号）",
dg(["printk: ", "Kernel command line", "ramoops", "pstore", "fiq_debugger", "ttyFIQ0", "adbd", "adb_mtp"]),
])

for name, text in files.items():
    (EV / name).write_text(text, encoding="utf-8", newline="\n")
    print("wrote", name, len(text.encode()), "bytes")
