#!/usr/bin/env python3
"""Build evidence/L2-05/manifest.json (content-addressed IDs: E-<sha256[:12]>).

Usage: python evidence/L2-05/scripts/make_manifest.py
"""
import hashlib, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
EVD = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(EVD, '..', '..'))

DESC = {
    '01_initd_order_rcs.txt': ('fw_dump 快照：/etc/inittab、/etc/init.d/rcS 原文、设备 init.d 列表、20 个 S??* 的字节数/sha256/rcS 调用方式（按 glob 字节序）',
                               'python evidence/L2-05/scripts/build_static_evidence.py'),
    '02_s99_scripts.txt': ('S99-auto-reboot / S99_run_test_scripts / S99collect_panic / S99crond / S99input-event-daemon 原文（rootfs.tar）',
                           'python evidence/L2-05/scripts/build_static_evidence.py'),
    '03_launch_chain_scripts.txt': ('rcS 链路其余直接拉起服务的脚本原文：S01DisableDebugUart、S22-app-launcher、S22syslogd、S23klogd、S41dhcpcd、S49ntp、S50launcher、S80dnsmasq',
                                    'python evidence/L2-05/scripts/build_static_evidence.py'),
    '04_s01systeminit_flow.txt': ('S01systeminit 启动主流程节选（含 MINIAPP_WAIT_DELAY=9000000、wait_miniapp_finish、application_init_with_fb、capture_frame_start、start 分支），带原文件行号',
                                  'python evidence/L2-05/scripts/build_static_evidence.py'),
    '05_dmesg_checkpoints.txt': ('dmesg 启动检查点原文（≤30 s；内核 probe、init 交接、S01systeminit kmsg、[test_start_up_time] 应用里程碑），MAC 已脱敏',
                                 'python evidence/L2-05/scripts/build_static_evidence.py'),
    '06_boot_timeline.txt': ('开机时间线合并表：dmesg 检查点 + 应用里程碑 + 进程 starttime（源 evidence/L2-04/01_ps.txt，btime=1797340550，USER_HZ=100）',
                             'python evidence/L2-05/scripts/build_static_evidence.py'),
    '07_project_hooks_live.txt': ('项目期自启钩子 live 只读采集：二次开机 btime=1797344569 下钩子进程 starttime、init.d sha256 对照、power_lost_test.sh/skip_login.sh/ssh_boot.sh/install_boot.sh/antishutdown*.sh/mitm_boot.sh/mitm_watchdog.sh 原文（脱敏）',
                                  "ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < evidence/L2-05/scripts/collect_live_hooks.sh | python evidence/L2-05/scripts/process_live_capture.py <raw>"),
    '08_timing_checks.txt': ('dmesg 时间戳与 starttime tick 口径差复算（4 组事件，Δ mean 0.279302 s）',
                             'python evidence/L2-05/scripts/build_static_evidence.py'),
    '09_userdata_img_hook.txt': ('fw_dump/userdata.img（sha256 574a84d8…）经 debugfs -c 只读读取 /rockchip-test/power_lost_test.sh：快照时已是 748 B 项目期钩子，mtime 2026-12-15 14:22:25 UTC',
                                 'sh evidence/L2-05/scripts/collect_userdata_img.sh <server-data>/fw_dump/userdata.img'),
}

SCRIPTS = {
    'build_static_evidence.py': '静态证据构建：从 fw_dump/rootfs.tar 与 meta/dmesg.txt、evidence/L2-04/01_ps.txt 生成 01–06、08',
    'collect_live_hooks.sh': 'live 只读采集脚本（经既有调试 SSH 入口，sh -s 管道执行）：钩子文件、init.d sha256、钩子进程 starttime',
    'process_live_capture.py': 'live 采集加工：UTF-16→UTF-8、去 SSH 会话噪声（ticks≥2000）、IP/MAC/SN 脱敏，生成 07',
    'redact_scan.py': '脱敏扫描（文档+本桶证据；0 命中）',
    'make_manifest.py': '生成本 manifest（sha256 → E-<sha256[:12]>）',
    'collect_userdata_img.sh': '服务器端只读：debugfs -c 从 userdata.img 读取 power_lost_test.sh 原文',
}

entries = []
for root, dirs, names in os.walk(EVD):
    dirs.sort()
    for n in sorted(names):
        if n == 'manifest.json':
            continue
        full = os.path.join(root, n)
        rel = os.path.relpath(full, REPO).replace(os.sep, '/')
        b = open(full, 'rb').read()
        h = hashlib.sha256(b).hexdigest()
        if os.path.basename(root) == 'scripts':
            desc = SCRIPTS.get(n, 'L2-05 脚本')
            cmd = ''
            kind = 'replay'
        else:
            desc, cmd = DESC.get(n, (n, ''))
            kind = 'replay' if n.startswith('08_') else 'recorded'
        entries.append({
            'id': 'E-' + h[:12], 'sha256': h, 'bytes': len(b), 'path': rel,
            'tier': 'Tier 1', 'kind': kind, 'description': desc, 'command': cmd,
        })

entries.sort(key=lambda e: e['path'])
man = {
    'bucket': 'L2-05',
    'title': '启动时序与自启',
    'snapshot': 'SNAP-2026-12-15',
    'generated_at': '2026-12-15',
    'capture': {
        'method': '静态：fw_dump/rootfs.tar 单成员抽取 + fw_dump/meta/dmesg.txt；运行态：复用 evidence/L2-04/01_ps.txt（btime=1797340550，单次开机）；live：ssh -p 2222 root@<pen-ip> 只读脚本 collect_live_hooks.sh（二次开机，btime=1797344569，项目期钩子已生效）',
        'btime_runtime_snapshot': 1797340550,
        'btime_live_hook_boot': 1797344569,
        'note': 'live 采集发生在项目期钩子安装并重启之后，只用于项目期自启钩子与 init.d 哈希对照，不混入原厂启动时序结论。所有路径为工作区相对路径。',
    },
    'redaction': 'scripts/redact_scan.py 对本卡与全部入库文件扫描：设备/内网/服务器 IP、完整 SN、MAC、本机绝对路径、私钥、公钥 blob、真实 hostname 均 0 命中。',
    'evidence': entries,
}
out = os.path.join(EVD, 'manifest.json')
open(out, 'w', encoding='utf-8').write(json.dumps(man, ensure_ascii=False, indent=2) + '\n')
print('manifest entries:', len(entries))
for e in entries:
    print(' ', e['id'], e['path'], e['bytes'])
