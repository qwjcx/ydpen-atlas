#!/usr/bin/env python3
"""Turn raw live capture (UTF-16 from Windows PowerShell redirection) into evidence 07.

Reads  : evidence/L2-05/raw/live_hooks_raw.txt (captured by scripts/collect_live_hooks.sh)
Writes : evidence/L2-05/07_project_hooks_live.txt (UTF-8, filtered, redacted)
"""
import hashlib, os, re, sys

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
raw_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUT, 'raw', 'live_hooks_raw.txt')
b = open(raw_path, 'rb').read()
if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
    t = b.decode('utf-16', errors='replace')
else:
    t = b.decode('utf-8', errors='replace')
t = t.replace('\r\n', '\n').replace('\r', '\n')

sections = {}
cur = None
for line in t.split('\n'):
    if line.startswith('### '):
        cur = line[4:].strip()
        sections[cur] = []
    elif cur:
        sections[cur].append(line)

keep_re = re.compile(
    r'^(sh /userdisk/antishutdown\.sh|sh /userdisk/mitm_watchdog\.sh|/userdisk/node /userdisk/mitm_server\.js|'
    r'sshd: /usr/sbin/sshd -f /userdisk/ssh/sshd_config|input-event-daemon -v|'
    r'/usr/bin/guardian_run ubusd$|/usr/bin/guardian_run /usr/bin/runDictPen$|/bin/sh /usr/bin/runDictPen$|/usr/bin/miniapp$)')
proc_rows = []
for l in sections.get('HOOK_PROC_STARTTIME', []):
    m = re.match(r'^(\d+)\s+(\d+)\s+(.*?)\s*$', l)
    if not m:
        continue
    pid, ticks, cmd = m.group(1), int(m.group(2)), m.group(3)
    if ticks >= 2000:
        continue  # drop SSH-session noise and non-boot processes
    if keep_re.match(cmd) or (cmd.startswith('input-event-daemon') and 'grep' not in cmd):
        proc_rows.append((ticks, pid, cmd))

def redact(s):
    s = re.sub(r'192\.168\.\d+\.\d+', '<pen-ip>', s)
    s = re.sub(r'(?<![0-9A-Fa-f:])[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}(?![0-9A-Fa-f:])', '<MAC>', s)
    s = re.sub(r'\bMEB0[0-9A-Za-z]{6,}\b', 'MEB0<redacted>', s)
    return s

lines = []
lines.append('# L2-05 证据 07 · 项目期自启钩子实测（live 笔，只读采集；非原厂）')
lines.append('# 采集命令: sh -s < scripts/collect_live_hooks.sh  (经由既有只读调试 SSH 入口)')
lines.append('# 说明: 本文件由 scripts/process_live_capture.py 从 raw/live_hooks_raw.txt 生成；')
lines.append('#       仅保留钩子/基线进程的 starttime 行，去掉本次 SSH 会话自身的 ps 噪声；IP/MAC/SN 已脱敏。')
lines.append('# 注意: 这次开机(uptime/btime 见下)是装好项目期钩子之后的二次开机，不是 L2-04 的 21:37 那次采集。')
lines.append('')
lines.append('## UPTIME_BTIME')
for l in sections.get('UPTIME_BTIME', []):
    if l.strip():
        lines.append(redact(l))
lines.append('')
lines.append('## 钩子相关进程 starttime（ticks ÷ 100 = 秒；USER_HZ=100）')
lines.append('t_s\tPID\tcmdline')
for ticks, pid, cmd in sorted(proc_rows):
    lines.append('%6.2f\t%s\t%s' % (ticks / 100.0, pid, redact(cmd)))
lines.append('')
lines.append('## INITD_SHA256（live /etc/init.d/S??*；与 rootfs.tar 抽取结果一致）')
for l in sections.get('INITD_SHA256', []):
    if l.strip():
        lines.append(redact(l.strip()))
lines.append('')
lines.append('## HOOK_FILES (live; 项目期写入 /userdata 与 /userdisk)')
for l in sections.get('HOOK_FILES', []):
    lines.append(redact(l.rstrip()))
lines.append('')
lines.append('## DIRS (live)')
for l in sections.get('DIRS', []):
    lines.append(redact(l.rstrip()))
lines.append('')
lines.append('## MITM_BOOT (live; 仅作钩子链条说明，不展开服务器配置)')
for l in sections.get('MITM_BOOT_HEAD', []):
    lines.append(redact(l.rstrip()))

text = '\n'.join(lines) + '\n'
out = os.path.join(OUT, '07_project_hooks_live.txt')
open(out, 'wb').write(text.encode('utf-8'))
print('07_project_hooks_live.txt', len(text.encode('utf-8')), hashlib.sha256(text.encode('utf-8')).hexdigest())
print('proc rows:'); [print(' ', r) for r in sorted(proc_rows)]
