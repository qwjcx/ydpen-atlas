import re, os
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
seen = {}
for fn in ("02_proc_shell.txt", "03_business_children.txt"):
    raw = open(os.path.join(BASE, fn), encoding="utf-8").read()
    for m in re.finditer(r"^===== pid=(\d+)\n(.*?)(?=^===== pid=|\Z)", raw, re.M | re.S):
        pid, body = m.group(1), m.group(2)
        cmd = body.split("-- cmdline\n", 1)[1].split("\n", 1)[0].strip()
        st = body.split("-- starttime_ticks\n", 1)[1].split("\n", 1)[0].strip()
        try:
            ticks = int(st)
        except ValueError:
            continue
        if pid in seen:
            continue
        seen[pid] = (ticks, pid, cmd)
rows = sorted(seen.values())
out = ["# L2-03 运行态启动时序（本次采集开机，btime=1797344569，HZ=100 假设：t=starttime_ticks/100）",
       "# 来源：02_proc_shell.txt + 03_business_children.txt 的 /proc/<pid>/stat 第22字段（按 pid 去重）", "",
       "t(s)\tticks\tpid\tcmdline"]
for ticks, pid, cmd in rows:
    out.append("%.2f\t%d\t%s\t%s" % (ticks / 100.0, ticks, pid, cmd))
txt = "\n".join(out) + "\n"
open(os.path.join(BASE, "08_timeline.txt"), "w", encoding="utf-8", newline="\n").write(txt)
print(txt)
