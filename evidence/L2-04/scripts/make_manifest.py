import os, hashlib, json, sys
ev = sys.argv[1]
root = os.path.dirname(os.path.dirname(ev))  # repo root (ydpen-atlas)
desc = {
 '01_ps.txt': ('recorded','ps 全量（PID/PPID/USER/PGID/STAT/ETIME/ARGS）+ 逐进程 /proc/<pid>/{status,stat,cmdline,exe,cwd,fd,maps} 摘录；SN 已脱敏为 MEB0…','ssh <pen> sh -s < scripts/collect_01_ps.sh | python scripts/sanitize.py'),
 '02_sockets.txt': ('recorded','/proc/net/{unix,tcp,tcp6,udp,udp6}、BusyBox netstat 能力探测、/run /tmp /dev/shm /var/run 目录与 socket 文件权限','ssh <pen> sh -s < scripts/collect_02_sockets.sh'),
 '03_initd.txt': ('recorded','/etc/inittab、rcS/rcK 与 S01systeminit/S22-app-launcher/S50launcher/S22syslogd/S23klogd/S41dhcpcd/S49ntp/S80dnsmasq/S99crond/S99input-event-daemon 原文及启动者 grep','ssh <pen> sh -s < scripts/collect_03_initd.sh'),
 '04_runscripts.txt': ('recorded','/usr/bin/run* 与 watch_ntpd.sh 原文（runDictPen、runSysconfigMgr、runSoundPlayer、runSoundRecord、runCapFrame、runWpas、runWifiMgr、runBluez、runBlueAlsa、runBtMgr、runOtaMgr、run_uevent_monitor、run_input_event_monitor、runDbus、runUbusd 等）','ssh <pen> sh -s < scripts/collect_04_runscripts.sh'),
 '05_guardian.txt': ('recorded','关键二进制/脚本 ls -l 与 sha256；guardian_run strings；load_3A_server.sh、S40network、bt_init.sh 原文；/tmp/guard_list 探测','ssh <pen> sh -s < scripts/collect_05_guardian.sh'),
 '06_logs.txt': ('recorded','/data/applog 清单与头尾摘录、/userdata/syslog/messages 选择摘录、dmesg 子集、wpa.log','ssh <pen> sh -s < scripts/collect_06_logs.sh'),
 '07_misc.txt': ('recorded','/etc/syslog.conf、passwd/group（dbus/dhcpcd 账号）、dhcpcd.conf/dnsmasq.conf 非秘密项、wpa_supplicant.conf 仅键名、guardian_run 环境、/tmp 标志','ssh <pen> sh -s < scripts/collect_07_misc.sh'),
 '08_guardian_disasm.txt': ('recorded','guardian_run（sha256 ed0c397f…）capstone AArch64 反汇编 + .rodata 字符串 + .rela.plt 符号映射（静态，非运行）','python scripts/analyze_guardian.py guardian_run（二进制原件不入库）'),
 '09_timeline_sockets.txt': ('recorded','由 01_ps.txt（/proc/<pid>/stat 第22字段 starttime）与 02_sockets.txt 推导的启动时序（HZ=100 假设，btime=1797340550）与进程↔socket/设备映射','python scripts/derive_timeline.py evidence/L2-04'),
 'scripts/collect_01_ps.sh': ('replay','采集脚本：进程与 /proc 明细（只读）',''),
 'scripts/collect_02_sockets.sh': ('replay','采集脚本：socket 表与运行时目录（只读）',''),
 'scripts/collect_03_initd.sh': ('replay','采集脚本：init.d 与 inittab（只读）',''),
 'scripts/collect_04_runscripts.sh': ('replay','采集脚本：run* 启动脚本原文（只读）',''),
 'scripts/collect_05_guardian.sh': ('replay','采集脚本：二进制哈希、guardian_run strings、辅助脚本（只读）',''),
 'scripts/collect_06_logs.sh': ('replay','采集脚本：日志与 dmesg 摘录（只读）',''),
 'scripts/collect_07_misc.sh': ('replay','采集脚本：syslog.conf、账号、配置文件非秘密项（只读）',''),
 'scripts/sanitize.py': ('replay','脱敏：SN→MEB0…、MAC→<MAC>、hostname→<redacted>、设备IP→<device-ip>',''),
 'scripts/decode_b64.py': ('replay','将笔侧 base64 输出解码为本地临时文件（仅用于静态反汇编，原件不入库）',''),
 'scripts/analyze_guardian.py': ('replay','capstone 反汇编与字符串/重定位提取',''),
 'scripts/derive_timeline.py': ('replay','由 01_ps.txt + 02_sockets.txt 推导时序与 socket 归属',''),
 '10_probe.txt': ('recorded','get_pcba_version=RK3562_Orange_V0、sys_config wifi=1/bt=0/sku、/proc/device-tree/model、/proc/cmdline、socket 文件权限（ubus 0666、dbus 0777、wpa_supplicant/wlan0 0770、miniapp-dbg 0755、/dev/log 0666）','ssh <pen> sh -s < scripts/collect_08_probe.sh'),
 'scripts/collect_08_probe.sh': ('replay','采集脚本：板型/配置读数与 socket 权限（只读）',''),
 'scripts/redact_scan.py': ('replay','脱敏模式扫描（结果 0 命中）',''),
 'scripts/make_manifest.py': ('replay','生成本 manifest（sha256 内容寻址 E 编号）','python scripts/make_manifest.py evidence/L2-04'),
}
items=[]
seen={}
for rootdir,dirs,files in os.walk(ev):
    for f in sorted(files):
        p=os.path.join(rootdir,f)
        rel=os.path.relpath(p,ev).replace(os.sep,'/')
        if rel=='manifest.json': continue
        if rel not in desc: print('MISSING DESC', rel); continue
        b=open(p,'rb').read()
        h=hashlib.sha256(b).hexdigest()
        eid='E-'+h[:12]
        kind,d,cmd=desc[rel]
        repo_rel=os.path.relpath(p,root).replace(os.sep,'/')
        items.append({'id':eid,'sha256':h,'bytes':len(b),'path':repo_rel,'tier':'Tier 1','kind':kind,'description':d,'command':cmd})
        if h in seen: print('DUP HASH', rel, seen[h])
        seen[h]=rel
items.sort(key=lambda x:x['path'])
manifest={
 'bucket':'L2-04',
 'title':'常驻进程逐个',
 'snapshot':'SNAP-2026-12-15',
 'generated_at':'2026-12-15',
 'capture':{'method':'SSH 只读采集（ssh -p 2222 root@<device-ip>，-T 管道执行 scripts/*.sh）','device_uptime_ps':'约 22 分钟（ps ELAPSED 最大 21:57，mm:ss）','btime':1797340550,'note':'原始输出含完整设备 SN（仅 sysconfig-manager argv 一处），入库前已脱敏为 MEB0…；原始未脱敏件与 guardian_run 二进制原件均未入库。'},
 'redaction':'scripts/redact_scan.py 对全部入库文件扫描：完整SN/MAC/hostname后缀/设备IP/本机绝对路径/私钥/psk 均 0 命中。',
 'evidence':items,
}
open(os.path.join(ev,'manifest.json'),'w',encoding='utf-8',newline='\n').write(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print('files', len(items))
for it in items: print(it['id'], it['sha256'][:16], it['path'])