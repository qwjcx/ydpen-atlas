# -*- coding: utf-8 -*-
"""Derive L2-06 summary counts from out_live_runtime.txt (replay against the sanitized capture)."""
import re, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(HERE, "out_live_runtime.txt")
t = open(src, encoding="utf-8").read().splitlines()

def section(name):
    out = []; on = False
    for l in t:
        if l.strip() == "== " + name + " ==":
            on = True; continue
        if on and l.startswith("== ") and l.endswith(" =="):
            break
        if on: out.append(l)
    return out

L = []
L.append("# L2-06 derived summary (recomputed from out_live_runtime.txt)")
cred = section("per-process credential summary from /proc")
rows = []
for l in cred:
    p = l.split("\t")
    if len(p) == 8 and p[0].isdigit():
        rows.append(dict(pid=int(p[0]), ppid=int(p[1]), uid=p[2], gid=p[3], eff=p[4], bnd=p[5], nnp=p[6], comm=p[7]))
L.append("tasks_total=%d" % len(rows))
from collections import Counter
uidc = Counter(r["uid"].split(":")[0] for r in rows)
L.append("real_uid_counts=" + ", ".join("%s:%d" % kv for kv in sorted(uidc.items(), key=lambda kv: int(kv[0]))))
effc = Counter(r["eff"] for r in rows)
L.append("capeff_counts=" + ", ".join("%s:%d" % kv for kv in effc.most_common()))
bndc = Counter(r["bnd"] for r in rows)
L.append("capbnd_counts=" + ", ".join("%s:%d" % kv for kv in bndc.most_common()))
nnpc = Counter(r["nnp"] for r in rows)
L.append("nonewprivs_counts=" + ", ".join("%s:%d" % kv for kv in nnpc.most_common()))
L.append("")
L.append("non-root tasks (uid != 0):")
for r in sorted(rows, key=lambda r: r["pid"]):
    if r["uid"].split(":")[0] != "0" or r["eff"] != "000001ffffffffff":
        L.append("  pid=%s ppid=%s uid=%s gid=%s capeff=%s capbnd=%s nnp=%s comm=%s" % (r["pid"], r["ppid"], r["uid"], r["gid"], r["eff"], r["bnd"], r["nnp"], r["comm"]))
L.append("")
nk = section("non-kernel processes: pid ppid uid capeff argv")
L.append("non_kernel_tasks_with_cmdline=%d" % len([x for x in nk if x.strip()]))
gr = [x for x in nk if "guardian_run" in x]
L.append("guardian_run_processes_in_capture=%d" % len(gr))
for x in gr: L.append("  " + x[:120])
L.append("")
# net/unix
ux = section("/proc/net/unix (all)")
owners = {}
for l in section("socket inode -> owning pid/comm (from /proc/<pid>/fd)"):
    p = l.split()
    if len(p) >= 3 and p[0].isdigit():
        owners.setdefault(p[0], []).append("%s/%s" % (p[1], p[2]))
L.append("unix sockets with path (type 0001=STREAM 0002=DGRAM; flags; St; inode; owner):")
for l in ux:
    f = l.split()
    if len(f) >= 8 and len(f[0]) == 17 and f[0].endswith(":"):
        ino, path = f[6], " ".join(f[7:])
        typ = {"0001": "STREAM", "0002": "DGRAM"}.get(f[4], f[4])
        L.append("  ino=%s type=%s flags=%s st=%s path=%s owner=%s" % (ino, typ, f[3], f[5], path, ",".join(owners.get(ino, ["?"]))))
L.append("")
# selected stats from key stat section
ks = section("key paths stat (mode uid gid A size type name)")
for l in ks:
    if any(s in l for s in ["/dev/log", "/var/run/ubus/ubus.sock", "system_bus_socket", "miniapp-dbg.socket", "/usr/bin/busybox ", " /etc/shadow", " /etc/passwd", " /root ", " /tmp ", "/usr/bin "]):
        L.append("stat: " + l)
open(os.path.join(HERE, "out_summary.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print("\n".join(L))
