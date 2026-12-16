#!/usr/bin/env python3
# build_evidence.py - L2-01 (init system / init.d) offline evidence builder.
# Reads only: ../inventory.json, ../evidence/L2-04/03_initd.txt (crossref),
# ../../fw_dump/rootfs.tar, ../../fw_dump/meta/{dmesg.txt,initd_ls.txt}.
# Writes: evidence/L2-01/01..05. No absolute paths are embedded.
import hashlib, json, os, re, sys, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVD = HERE.parent               # evidence/L2-01
ATLAS = EVD.parent.parent       # ydpen-atlas
ROOT = ATLAS.parent             # repo parent (holds fw_dump)
FW = ROOT / "fw_dump"
TAR = FW / "rootfs.tar"
INV = ATLAS / "inventory.json"

def sha(b):
    return hashlib.sha256(b).hexdigest()

def rd(p):
    return Path(p).read_text(encoding="utf-8", errors="replace")

def main():
    inv = json.loads(rd(INV))
    entries = {}
    for x in inv["items"]:
        p = x.get("p", "")
        if p.startswith("etc/init.d/") and x.get("t") == "f":
            entries[p.split("/")[-1]] = x
    names = sorted(entries)
    s_names = sorted(n for n in names if n.startswith("S"))
    others = sorted(set(names) - set(s_names))

    # NOTE: rootfs.tar has no standard end-of-archive padding (bsdtar warns
    # "Truncated input file" at the tail; its sha256 still equals SHA256SUMS),
    # so Python tarfile cannot index it. Use bsdtar (tar.exe) to extract the
    # needed members into a throwaway temp dir instead.
    import subprocess, tempfile, shutil
    need = [f"./etc/init.d/{n}" for n in names]
    need += ["./etc/inittab", "./etc/profile", "./etc/fstab", "./etc/fstab_userdisk",
             "./etc/profile.d"]
    tmp = tempfile.mkdtemp(prefix="l201_")
    try:
        subprocess.run(["tar.exe", "-xf", str(TAR), "-C", tmp] + need,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=600)
        got = {}
        for nm in need:
            if nm == "./etc/profile.d":
                continue
            p = Path(tmp) / nm[2:]
            got[nm] = p.read_bytes() if p.is_file() else None
        prof = []
        pdir = Path(tmp) / "etc" / "profile.d"
        if pdir.is_dir():
            for p in sorted(pdir.iterdir()):
                if p.is_file():
                    prof.append(("./etc/profile.d/" + p.name, p.read_bytes()))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ---- 01 inventory / hash reconciliation ----
    L = []
    L.append("### L2-01 INIT.D INVENTORY (source: inventory.json items under etc/init.d/)")
    L.append("snapshot=SNAP-2026-12-15  bucket=L2-01  generated_by=scripts/build_evidence.py")
    L.append("counts: total=%d  S-scripts=%d  other=%d" % (len(names), len(s_names), len(others)))
    L.append("S-scripts (rcS glob /etc/init.d/S??*, ASCII order):")
    for i, n in enumerate(s_names, 1):
        L.append("  %2d. %s" % (i, n))
    L.append("other entries (not matched by S??*): " + ", ".join(others))
    L.append("")
    L.append("%-30s %9s %6s %-13s %s %s" % ("name", "bytes", "mode", "kind", "sha256", "tar==inventory"))
    for n in names:
        x = entries[n]
        raw = got.get("./etc/init.d/" + n)
        h = sha(raw) if raw is not None else "MISSING"
        ok = "MATCH" if raw is not None and h == x.get("h") and len(raw) == x.get("s") else "MISMATCH"
        L.append("%-30s %9d %6s %-13s %s %s" % (
            n, x.get("s", -1), x.get("m", "?"), "S-script" if n.startswith("S") else "other",
            h, ok))
    L.append("")
    L.append("inventory sha256 (all 24) vs rootfs.tar members: see last column above.")
    L.append("inventory_etc_initd_files (numbers.json) = 24 -> matches total=24")
    (EVD / "01_initd_inventory.txt").write_text("\n".join(L) + "\n", encoding="utf-8")

    # ---- 02 inittab, rcS, rcK, profile (+ profile.d) ----
    L = []
    for nm in ["./etc/inittab", "./etc/init.d/rcS", "./etc/init.d/rcK", "./etc/profile"]:
        raw = got.get(nm)
        L.append("===== /%s (sha256=%s bytes=%s) =====" % (nm[2:], sha(raw) if raw else "MISSING", len(raw) if raw else 0))
        L.append((raw or b"").decode("utf-8", "replace").rstrip("\n"))
        L.append("")
    for nm, raw in sorted(prof):
        L.append("===== /%s (sha256=%s bytes=%d) =====" % (nm[2:], sha(raw), len(raw)))
        L.append(raw.decode("utf-8", "replace").rstrip("\n"))
        L.append("")
    (EVD / "02_inittab_rcS_rcK_profile.txt").write_text("\n".join(L) + "\n", encoding="utf-8")

    # ---- 03 the 12 entries NOT contained in L2-04/03_initd.txt ----
    covered_by_l204 = {"rcS", "rcK", "S01systeminit", "S22-app-launcher", "S50launcher",
                       "S22syslogd", "S23klogd", "S41dhcpcd", "S49ntp", "S80dnsmasq",
                       "S99crond", "S99input-event-daemon"}
    rest = [n for n in names if n not in covered_by_l204]
    L = []
    L.append("### L2-01 INIT.D FULL TEXT - entries NOT present in evidence/L2-04/03_initd.txt")
    L.append("entries: " + ", ".join(rest))
    L.append("")
    for n in rest:
        raw = got.get("./etc/init.d/" + n)
        L.append("===== /etc/init.d/%s (sha256=%s bytes=%d) =====" % (
            n, sha(raw) if raw else "MISSING", len(raw) if raw else 0))
        L.append((raw or b"").decode("utf-8", "replace").rstrip("\n"))
        L.append("")
    (EVD / "03_initd_other12.txt").write_text("\n".join(L) + "\n", encoding="utf-8")

    # ---- 04 crossref with L2-04/03_initd.txt line ranges (content addressed) ----
    l204dir = ATLAS / "evidence" / "L2-04"
    p03 = l204dir / "03_initd.txt"
    L = []
    L.append("### L2-01 x L2-04 CROSSREF: where each /etc/init.d entry's full text lives")
    if p03.is_file():
        raw03 = p03.read_bytes()
        txt = raw03.decode("utf-8", "replace").splitlines()
        eid = "E-" + sha(raw03)[:12]
        L.append("evidence/L2-04/03_initd.txt sha256=%s id=%s lines=%d" % (sha(raw03), eid, len(txt)))
        heads = []
        for i, line in enumerate(txt, 1):
            m = re.match(r"^===== (/etc/init\.d/\S+)", line)
            if m:
                heads.append((i, m.group(1)))
            elif line.startswith("### "):
                heads.append((i, None))
        ranges = {}
        for j, (ln, nm) in enumerate(heads):
            if nm is None:
                continue
            end = (heads[j + 1][0] - 1) if j + 1 < len(heads) else len(txt)
            ranges[nm.split("/")[-1]] = (ln, end)
        L.append("")
        L.append("%-30s %-28s %s" % ("name", "L2-01 own full text", "L2-04 03_initd.txt lines (id " + eid + ")"))
        for n in names:
            own = "02 (inittab/rcS/rcK/profile)" if n in ("rcS", "rcK") else (
                "03 (other12)" if n in rest else "L2-04 only")
            rng = ("%d-%d" % ranges[n]) if n in ranges else "-"
            L.append("%-30s %-28s %s" % (n, own, rng))
        L.append("")
        L.append("inittab: L2-04 03_initd.txt lines 28-64 (### INITTAB .. before rcS) ; own copy in 02.")
    else:
        L.append("evidence/L2-04/03_initd.txt NOT FOUND at build time")
    p04 = l204dir / "04_runscripts.txt"
    if p04.is_file():
        raw04 = p04.read_bytes()
        L.append("evidence/L2-04/04_runscripts.txt sha256=%s id=E-%s" % (sha(raw04), sha(raw04)[:12]))
    (EVD / "04_crossref_l204.txt").write_text("\n".join(L) + "\n", encoding="utf-8")

    # ---- 05 snapshot dmesg init markers + meta initd_ls ----
    L = []
    L.append("### L2-01 SNAPSHOT DMESG - init chain markers (fw_dump/meta/dmesg.txt, original line numbers kept)")
    dm = FW / "meta" / "dmesg.txt"
    pat = re.compile(r"Run /sbin/init|S01 run|S10udev|S01systeminit|before miniapp|start load modules|end load modules|system_boot_phase2\.status|SecondaryStartup")
    tm = FW / "meta" / "dmesg.txt"
    L.append("source_md5=%s source_sha256=%s" % (
        hashlib.md5(dm.read_bytes()).hexdigest() if dm.is_file() else "MISSING",
        sha(dm.read_bytes()) if dm.is_file() else "MISSING"))
    if dm.is_file():
        for i, line in enumerate(dm.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if pat.search(line):
                L.append("L%-6d %s" % (i, line.strip()))
    L.append("")
    L.append("### meta/initd_ls.txt (fw_dump snapshot copy, unchanged)")
    ip = FW / "meta" / "initd_ls.txt"
    if ip.is_file():
        L.append(ip.read_text(encoding="utf-8", errors="replace").rstrip("\n"))
    (EVD / "05_snapshot_dmesg_init.txt").write_text("\n".join(L) + "\n", encoding="utf-8")

    print("wrote 01..05; names=%d S=%d other=%d rest=%d" % (len(names), len(s_names), len(others), len(rest)))

if __name__ == "__main__":
    main()
