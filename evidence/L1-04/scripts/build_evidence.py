#!/usr/bin/env python3
# L1-04 evidence builder: copies snapshot inputs and derives analysis summaries.
# All paths are relative to this file; no host-absolute paths are written.
import hashlib, json, platform, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVD = HERE.parent
ATLAS = EVD.parent.parent
YD = ATLAS.parent
FW = YD / "fw_dump"
META = FW / "meta"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def write(name, text):
    (EVD / name).write_text(text, encoding="utf-8", newline="\n")

def copy_bytes(src, dst):
    (EVD / dst).write_bytes(Path(src).read_bytes())

# 01-03 snapshot copies
for src, dst in [("mounts.txt", "01_mounts_snapshot.txt"),
                 ("df.txt", "02_df_snapshot.txt"),
                 ("cmdline.txt", "03_cmdline_snapshot.txt")]:
    copy_bytes(META / src, dst)

# 04 meminfo excerpt
keys = ("MemTotal", "MemFree", "MemAvailable", "Buffers", "Cached", "SwapTotal", "SwapFree", "Shmem")
mem = {}
for line in (META / "meminfo.txt").read_text(encoding="utf-8", errors="ignore").splitlines():
    k = line.split(":")[0].strip()
    if k in keys:
        mem[k] = line.strip()
out = ["# fw_dump/meta/meminfo.txt excerpt (snapshot SNAP-2026-12-15)", ""] + [mem.get(k, k + ": <missing>") for k in keys]
if "MemTotal" in mem:
    mt = int(mem["MemTotal"].split()[1])
    out += ["", "MemTotal_kB=%d" % mt, "MemTotal_half_kB=%d" % (mt // 2)]
write("04_meminfo_excerpt.txt", "\n".join(out) + "\n")

# 05 dmesg excerpt (1-based line numbers)
dl = (META / "dmesg.txt").read_text(encoding="utf-8", errors="ignore").splitlines()
ranges = [(486, 506), (760, 772), (918, 929)]
out = ["# fw_dump/meta/dmesg.txt excerpt (snapshot SNAP-2026-12-15), line numbers 1-based", ""]
for a, b in ranges:
    out.append("--- dmesg.txt lines %d-%d ---" % (a, b))
    for i in range(a, b + 1):
        if i <= len(dl):
            out.append("%d: %s" % (i, dl[i - 1]))
    out.append("")
write("05_dmesg_mount_excerpt.txt", "\n".join(out) + "\n")

# 06 analysis summary
mounts = (EVD / "01_mounts_snapshot.txt").read_text(encoding="utf-8").splitlines()
mrows = []
for ln in mounts:
    if not ln.strip():
        continue
    parts = ln.split(" on ", 1)
    src = parts[0]
    rest = parts[1]
    tgt, tail = rest.split(" type ", 1)
    fstype = tail.split(" ", 1)[0]
    opts = tail.split("(", 1)[1].rsplit(")", 1)[0]
    mrows.append((src, tgt, fstype, opts))
dev_rows = [r for r in mrows if r[0].startswith("/dev/")]
nondev_rows = [r for r in mrows if not r[0].startswith("/dev/")]
whole = [r for r in dev_rows if r[1] in ("/", "/userdata", "/userdisk")]
filebinds = [r for r in dev_rows if r[1] not in ("/", "/userdata", "/userdisk")]

def h(p):
    p = Path(p)
    return "%d B  %s" % (p.stat().st_size, sha(p)) if p.is_file() else "MISSING"

R = EVD / "sources" / "rootfs"
X = EVD / "sources" / "rootfs_x"
lines = []
lines.append("=== L1-04 派生摘要（build_evidence.py，Python %s）===" % platform.python_version())
lines.append("snapshot=/proc/mounts: fw_dump/meta/mounts.txt; df: fw_dump/meta/df.txt; cmdline: fw_dump/meta/cmdline.txt")
lines.append("")
lines.append("[1] /proc/mounts 分解（snapshot）")
lines.append("total_rows=%d  /dev-source_rows=%d  non-/dev_rows=%d" % (len(mrows), len(dev_rows), len(nondev_rows)))
lines.append("whole-filesystem rows=%d:" % len(whole))
for r in whole:
    lines.append("  %s -> %s type=%s opts=%s" % r)
lines.append("file-bind rows=%d across %d distinct targets:" % (len(filebinds), len(set(r[1] for r in filebinds))))
from collections import Counter
c = Counter(r[1] for r in filebinds)
for t in sorted(c):
    lines.append("  %s x%d" % (t, c[t]))
lines.append("non-/dev rows:")
for r in nondev_rows:
    lines.append("  %s -> %s type=%s opts=%s" % r)
lines.append("")
lines.append("[2] bind 源路径（live /proc/self/mountinfo，设备时钟 2026-12-15T18:06Z；已脱敏）")
lines.append("  /etc/asound.conf | root=/etc/asound.conf.VOrange-dvt | 179:9 erofs ro | 建立者 S01systeminit:571 (audio_params_init_on_orange)")
lines.append("  /etc/input-event-daemon.conf | root=/cfg/input-event-daemon.conf | 179:11 ext4 rw | 建立者 S99input-event-daemon:87 (经 /data -> userdata)")
lines.append("  /etc/ssl/certs/ca-certificates.crt | root=/mitm_ca/ca-bundle-merged.crt | 179:12 ext4 rw | 根文件系统脚本无引用；挂两次 (mount IDs 29/30)")
lines.append("  /etc/hosts | root=/mitm_state/hosts.new | 179:12 ext4 rw | 根文件系统脚本无引用；挂两次 (mount IDs 31/32)")
lines.append("  rootfs_x 全树文本 grep：ca-certificates.crt 仅命中 usr/lib/perl5/.../HTTP/Tiny.pm；/etc/hosts 无初始化脚本命中")
lines.append("")
lines.append("[3] tmpfs / devtmpfs")
lines.append("meminfo: MemTotal=1016288 kB -> half=508144 kB; df -k tmpfs /dev/shm,/tmp,/run 1K-blocks=508144 each")
lines.append("  df -h shows 497M (508144 KiB = 496.23 MiB); no size= in fstab/mounts -> kernel default 50% RAM (推断)")
lines.append("  fstab: /dev/shm mode=0777; /tmp mode=1777; /run mode=0755,nosuid,nodev")
lines.append("  mounts: /dev/shm opts include mode=777; /run opts nosuid,nodev,mode=755; /tmp opts rw,relatime (stat mode 1777 live)")
lines.append("  devtmpfs: size=442032k nr_inodes=110508 mode=755")
lines.append("")
lines.append("[4] swap")
lines.append("en_swap.sh: SWAP_PARTITION=/userdisk/swap/; dd bs=1024 count=524288 => 536870912 B = 524288 KiB = 512 MiB; du -m <500 => recreate; swappiness=60")
lines.append("snapshot meminfo: SwapTotal=524284 kB SwapFree=523516 kB (used=768 kB at meminfo capture)")
lines.append("snapshot dmesg L927: Adding 524284k swap on /userdisk/swap//swap.file. Priority:-2 extents:3 across:3153916k SS")
lines.append("live /proc/swaps: /userdisk/swap/swap.file file 524284 used 9984 priority -2")
lines.append("delta file KiB vs active swap KiB: 524288 - 524284 = 4 KiB")
lines.append("")
lines.append("[5] original (erofs rootfs_x) vs runtime-bound files (hashes recomputed from stored copies)")
pairs = [
 ("etc/hosts", X/"etc/hosts", R/"etc/hosts", None),
 ("etc/asound.conf (tar runtime copy is byte-identical to VOrange-dvt)", X/"etc/asound.conf", R/"etc/asound.conf.VOrange-dvt", R/"etc/asound.conf.VOrange-dvt"),
 ("etc/input-event-daemon.conf", X/"etc/input-event-daemon.conf", R/"etc/input-event-daemon.conf", X/"etc/input-event-daemon_Orange.conf"),
 ("etc/fstab (non-bound; tar copy == erofs inventory hash)", R/"etc/fstab", R/"etc/fstab", None),
 ("etc/fstab_userdisk (non-bound; tar copy == erofs inventory hash)", R/"etc/fstab_userdisk", R/"etc/fstab_userdisk", None),
]
for name, orig, rt, alt in pairs:
    lines.append("  %s" % name)
    lines.append("    original(erofs): %s" % (h(orig) if orig and Path(orig).is_file() else "n/a"))
    lines.append("    runtime-copy(tar): %s" % (h(rt) if rt and Path(rt).is_file() else "n/a"))
    if alt:
        lines.append("    compare-file: %s %s" % (alt.relative_to(EVD).as_posix(), h(alt) if Path(alt).is_file() else "MISSING"))
lines.append("  etc/ssl/certs/ca-certificates.crt")
lines.append("    original(erofs, inventory.json + server sha256sum): 233394 B  21ee2f40f0f19bb2cb7eb339a6c459a3621c5395741f657f44d68c99e7118aa4")
lines.append("    runtime(live sha256sum of bound target): 234550 B  601183c345f912ca2e6e79680a2189bbad7da9bd9e5c05dec9801d86b5cb5458")
lines.append("")
lines.append("[6] overlay / 其它")
lines.append("snapshot overlays rows=0; live mounts overlay rows=0; live /proc/filesystems matched: tmpfs devtmpfs ext4 erofs")
lines.append("live /proc/modules overlay count=0; /system/lib/modules overlay ko: none")
lines.append("live /proc/self/mountinfo adds configfs (mount ID 34 /sys/kernel/config), absent from snapshot meta/mounts.txt")
lines.append("/data -> userdata (relative symlink; live readlink / readlink -f /userdata; tar -tvf shows lrwxrwxrwx ./data -> userdata)")
lines.append("")
lines.append("[7] 时间线（snapshot dmesg）")
lines.append("  0.770671 erofs: (device mmcblk0p9): mounted with root inode @ nid 36")
lines.append("  0.770703 VFS: Mounted root (erofs filesystem) readonly on device 179:9")
lines.append("  0.784806 Run /sbin/init as init process")
lines.append("  0.862871 EXT4-fs (mmcblk0p11): mounted filesystem with ordered data mode")
lines.append("  0.920065 mount data..")
lines.append("  0.962182 S01systeminit start miniapp")
lines.append("  2.412209 S01systeminit start early app over")
lines.append("  3.363835 EXT4-fs (mmcblk0p12): mounted filesystem with ordered data mode")
lines.append("  3.372141 system_boot_phase2.status")
lines.append("  5.161423 Adding 524284k swap on /userdisk/swap//swap.file. Priority:-2 extents:3 across:3153916k SS")
write("06_analysis_summary.txt", "\n".join(lines) + "\n")

# 07 inventory cross-check
inv = json.loads((ATLAS / "inventory.json").read_text(encoding="utf-8"))
items = inv.get("items", [])
want = {"etc/hosts", "etc/asound.conf", "etc/input-event-daemon.conf",
        "etc/ssl/certs/ca-certificates.crt", "etc/fstab", "etc/fstab_userdisk",
        "etc/input-event-daemon_Orange.conf", "etc/asound.conf.VOrange-dvt"}
out = ["# inventory.json cross-check (relative repo artifact)", ""]
out.append("inventory summary: files=%s links=%s bytes=%s items=%d" % (inv.get("files"), inv.get("links"), inv.get("bytes"), len(items)))
out.append("")
out.append("-- matching items --")
for it in items:
    if it.get("p") in want:
        out.append(json.dumps(it, ensure_ascii=False, sort_keys=True))
out.append("")
out.append("-- top-level symlink /data --")
has_data = [it for it in items if it.get("p") == "data"]
out.append("inventory items with p=='data': %d" % len(has_data))
out.append("server extracted tree: data -> userdata (symlink); tar -tvf: lrwxrwxrwx ./data -> userdata")
out.append("note: inventory items contains files/symlinks enumerated under subdirectories; top-level link /data absent.")
write("07_inventory_crosscheck.txt", "\n".join(out) + "\n")
print("built 01-07; sources under", EVD.relative_to(ATLAS).as_posix())
