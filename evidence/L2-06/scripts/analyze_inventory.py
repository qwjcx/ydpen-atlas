# -*- coding: utf-8 -*-
import json, sys, re, os, time
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
j = json.load(open(os.path.join(ROOT, "inventory.json"), encoding="utf-8"))
items = j["items"]
print("items:", len(items), "files:", j.get("files"), "links:", j.get("links"))

def mode(v):
    try: return int(v, 8) if isinstance(v, str) else None
    except Exception: return None

suid=[]; sgid=[]; ww=[]; wwd=[]; sock=[]; busy=[]; keypaths=[]; dirs=[]
for it in items:
    p = it.get("p",""); t = it.get("t",""); m = mode(it.get("m",""))
    if "busybox" in p:
        busy.append((p,t,it.get("m"),it.get("s"),it.get("to","")))
    if m is not None:
        if t == "f":
            if m & 0o4000: suid.append((p, it.get("m"), it.get("s"), it.get("h","")[:12]))
            elif m & 0o2000: sgid.append((p, it.get("m"), it.get("s")))
            if m & 0o002: ww.append((p, it.get("m"), it.get("s")))
        elif t == "d":
            if m & 0o002: wwd.append((p, it.get("m"), bool(m & 0o1000)))
            dirs.append(p)
        elif t == "s":
            sock.append((p, it.get("m")))
    if p in ("etc/passwd","etc/group","etc/shadow","etc/gshadow","etc/inittab","etc/init.d","etc/init.d/rcS",
             "root","home","usr","usr/bin","usr/bin/busybox","usr/sbin","var","var/run","dev","tmp","userdisk",
             "etc/init.d/S01systeminit","etc/init.d/S50launcher","etc/init.d/S22syslogd","etc/init.d/S41dhcpcd",
             "etc/init.d/S80dnsmasq","etc/init.d/S99crond","usr/bin/guardian_run","usr/sbin/ubusd","usr/bin/miniapp",
             "usr/bin/su","usr/bin/sudo","usr/bin/passwd","etc/sudoers","etc/busybox.conf","etc/profile",
             "usr/bin/ssh","usr/sbin/sshd","usr/bin/dbus-daemon","usr/sbin/dbus-daemon","etc/dbus-1","etc/dbus-1/system.conf",
             "etc/shinit","etc/rc.d","etc/ssl","etc/ssl/certs"):
        keypaths.append((p,t,it.get("m"),it.get("s"),it.get("to",""),it.get("h","")[:12]))

print("\n== key paths ==")
for r in keypaths: print(r)
print("\n== busybox-path entries:", len(busy))
for r in busy:
    if r[1] != "l": print("NON-LINK:", r)
print("sample links:", [b for b in busy if b[1]=="l"][:3])
print("\n== SUID files:", len(suid))
for r in suid: print(r)
print("\n== SGID files (not suid):", len(sgid))
for r in sgid[:50]: print(r)
print("\n== world-writable files:", len(ww))
for r in ww[:80]: print(r)
print("\n== world-writable dirs:", len(wwd))
for r in wwd[:80]: print(r)
print("\n== socket nodes in inventory:", len(sock))
for r in sock[:40]: print(r)
print("\n== root/home entries ==")
for it in items:
    p = it.get("p","")
    if p == "root" or p.startswith("root/") or p == "home" or p.startswith("home/"):
        print(it)
