import os, sys, json, hashlib, re
BASE = sys.argv[1] if len(sys.argv) > 1 else "rootfs_x"
from elftools.elf.elffile import ELFFile
from elftools.elf.dynamic import DynamicSection

FILES = [
 "usr/lib/libydubus_sender.so","usr/lib/libydubus_center.so","usr/lib/libubus.so",
 "usr/lib/libubox.so","usr/lib/libblobmsg_json.so","usr/lib/libdbus-1.so.3.19.4",
 "usr/lib/libev.so.4.0.0","usr/lib/libevent-2.1.so.7.0.1",
 "oem/YoudaoDictPen/output/libs/libyddal_base_ipc.so",
 "usr/sbin/ubusd","usr/bin/dbus-daemon","usr/bin/ubus","usr/bin/miniapp","usr/bin/miniapp_cli",
 "usr/bin/CaptureFrame","usr/bin/guardian_run","usr/bin/wifi-manager","usr/bin/bt-manager",
 "usr/bin/ota_mgr","usr/bin/sysconfig-manager",
 "oem/YoudaoDictPen/output/SoundPlayer","oem/YoudaoDictPen/output/SoundRecord",
 "usr/lib/libfalcon.so",
]
IPC_RE = re.compile(r"ubus|dbus|/run/|/var/run|/tmp/|/dev/shm|/userdata/shm|sem\.|shm|ev_loop|ev_async|ev_run|event_base|epoll|pthread|sigaction|waitpid|SIGCHLD|YShm|YUbus|ydubus|socket|bind|listen|miniapp-dbg|UNIX\.domain|wpa_ctrl|ftok")
IMP_RE = re.compile(r"^(ubus_|ev_|event_|dbus_|shm|sem_|pthread|sigaction|sigprocmask|sigemptyset|sigaddset|sigfillset|waitpid|wait4|fork|vfork|exec|socket|bind|listen|connect|accept|epoll|timerfd|eventfd|pipe|poll|select|kill|signal|raise|cJSON|blobmsg|uloop|ftok|mmap|munmap|mq_|dlopen|dlsym|close$|read$|write$|recv|send)")

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def strings(b, minlen=5):
    return [m.group().decode("latin-1") for m in re.finditer(rb"[\x20-\x7e]{%d,}" % minlen, b)]

def analyze(rel):
    p = os.path.join(BASE, rel)
    if not os.path.exists(p): return {"path": rel, "missing": True}
    st = os.stat(p)
    rec = {"path": rel, "size": st.st_size, "sha256": sha256(p)}
    with open(p, "rb") as f:
        raw = f.read()
        f.seek(0)
        try:
            elf = ELFFile(f)
        except Exception as e:
            rec["error"] = str(e); return rec
        rec["elf"] = {"class": elf.elfclass, "machine": elf["e_machine"], "type": elf["e_type"]}
        needed, soname, rpath, runpath = [], "", "", ""
        for sec in elf.iter_sections():
            if isinstance(sec, DynamicSection):
                for tag in sec.iter_tags():
                    if tag.entry.d_tag == "DT_NEEDED": needed.append(tag.needed)
                    elif tag.entry.d_tag == "DT_SONAME": soname = tag.soname
                    elif tag.entry.d_tag == "DT_RPATH": rpath = tag.rpath
                    elif tag.entry.d_tag == "DT_RUNPATH": runpath = tag.runpath
        rec["soname"] = soname; rec["needed"] = needed
        rec["rpath"] = "<build-path-redacted>" if rpath else ""; rec["runpath"] = "<build-path-redacted>" if runpath else ""
        dyn = elf.get_section_by_name(".dynsym")
        defined, undef = [], []
        if dyn:
            for sym in dyn.iter_symbols():
                nm = sym.name
                if not nm: continue
                shndx = sym["st_shndx"]
                if isinstance(shndx, str) and shndx == "SHN_UNDEF":
                    undef.append(nm)
                else:
                    defined.append([nm, str(sym["st_info"]["type"]), str(sym["st_info"]["bind"])])
        rec["defined_count"] = len(defined); rec["undef_count"] = len(undef)
        if len(defined) <= 1200: rec["defined"] = defined
        else: rec["defined"] = [d for d in defined if IPC_RE.search(d[0])]
        if len(undef) <= 700: rec["undef"] = undef
        else: rec["undef"] = [u for u in undef if IMP_RE.search(u)]
    ss = strings(raw)
    keep = []
    for s in ss:
        if not IPC_RE.search(s): continue
        if any(x in s for x in ["/"+"home/", "/"+"data1/", "hard"+"ware", "/"+"build/", "/"+"workspace/"]): continue
        keep.append(s)
    ded = list(dict.fromkeys(keep))
    cap = 220 if rel.endswith("libfalcon.so") else 140
    rec["strings_ipc"] = ded[:cap]
    rec["strings_ipc_total"] = len(ded)
    return rec

out = {"base": "rootfs_x (server)", "files": []}
for rel in FILES: out["files"].append(analyze(rel))

TARGETS = ["libubus.so","libubox.so","libblobmsg_json.so","libydubus_sender.so","libydubus_center.so","libdbus-1.so.3","libev.so.4","libevent-2.1.so.7","libyddal_base_ipc.so"]
rev = {t: [] for t in TARGETS}
elf_seen = 0; elf_err = 0
for root, dirs, files in os.walk(BASE):
    for fn in files:
        p = os.path.join(root, fn)
        if os.path.islink(p): continue
        try:
            with open(p, "rb") as f:
                if f.read(4) != b"\x7fELF": continue
                f.seek(0); elf = ELFFile(f)
                elf_seen += 1
                ds = None
                for sec in elf.iter_sections():
                    if isinstance(sec, DynamicSection): ds = sec; break
                if ds is None: continue
                for tag in ds.iter_tags():
                    if tag.entry.d_tag == "DT_NEEDED" and tag.needed in rev:
                        rev[tag.needed].append(os.path.relpath(p, BASE))
        except Exception:
            elf_err += 1
out["revdeps"] = {k: {"count": len(v), "consumers": sorted(v)} for k, v in rev.items()}
out["elf_scanned"] = elf_seen; out["elf_parse_errors"] = elf_err
out["capstone"] = False
try:
    import capstone; out["capstone"] = True
except Exception: pass
sys.stdout.write(json.dumps(out, ensure_ascii=False))