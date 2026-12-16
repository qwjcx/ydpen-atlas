#!/usr/bin/env python3
"""X-05 derived counts + live-vs-snapshot hash cross-check.
Reads inventory.json (repo root), evidence/X-05/06_live_probe.txt and 02_driver_firmware_map.txt.
Usage: python3 derive_counts.py [--inventory PATH] [--out PATH]
"""
import argparse, hashlib, re
from pathlib import Path

HERE = Path(__file__).resolve().parent          # evidence/X-05/scripts
EV = HERE.parent                                # evidence/X-05
REPO = EV.parents[1]                            # ydpen-atlas
DEFAULT_INV = REPO / "inventory.json"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inventory", default=str(DEFAULT_INV))
    ap.add_argument("--out", default=str(EV / "07_derived_counts.txt"))
    a = ap.parse_args()
    inv = __import__("json").loads(Path(a.inventory).read_text(encoding="utf-8"))
    items = inv["items"]
    fw = [it for it in items if (it["p"].startswith("usr/lib/firmware/") or it["p"].startswith("etc/firmware/")) and it.get("t") == "f"]
    iq = [it for it in items if it["p"].startswith("etc/iqfiles/") and it.get("t") == "f"]
    mods = [it for it in items if it["p"].startswith("system/lib/modules/") and it["p"].endswith(".ko")]
    out = []
    out.append("# X-05 derived counts (from inventory.json + evidence files)")
    out.append("firmware_files=%d" % len(fw))
    out.append("firmware_total_bytes=%d" % sum(it["s"] for it in fw))
    out.append("firmware_usr_lib_files=%d" % sum(1 for it in fw if it["p"].startswith("usr/lib/firmware/")))
    out.append("firmware_usr_lib_bytes=%d" % sum(it["s"] for it in fw if it["p"].startswith("usr/lib/firmware/")))
    out.append("firmware_etc_files=%d" % sum(1 for it in fw if it["p"].startswith("etc/firmware/")))
    out.append("firmware_etc_bytes=%d" % sum(it["s"] for it in fw if it["p"].startswith("etc/firmware/")))
    b2 = [it for it in fw if "best2002_" in it["p"]]
    out.append("best2002_files=%d" % len(b2))
    out.append("best2002_bytes=%d" % sum(it["s"] for it in b2))
    aw8680 = [it for it in fw if "aw8680" in it["p"]]
    out.append("aw8680x_files=%d" % len(aw8680))
    out.append("aw8680x_bytes=%d" % sum(it["s"] for it in aw8680))
    out.append("iqfiles_total=%d" % len(iq))
    out.append("iqfiles_total_bytes=%d" % sum(it["s"] for it in iq))
    rel = [it for it in iq if re.search(r"(gc05a2|sc2356)", it["p"])]
    out.append("iqfiles_gc05a2_sc2356=%d" % len(rel))
    out.append("iqfiles_gc05a2_sc2356_bytes=%d" % sum(it["s"] for it in rel))
    for it in sorted(rel, key=lambda x: x["p"]):
        out.append("  iq=%s bytes=%d sha256=%s" % (it["p"].split("/")[-1], it["s"], it["h"]))
    out.append("modules_ko=%d" % len(mods))
    out.append("modules_ko_bytes=%d" % sum(it["s"] for it in mods))
    # cross-check live hashes (06_live_probe.txt) against inventory
    live = (EV / "06_live_probe.txt").read_text(encoding="utf-8")
    pairs = re.findall(r"^([0-9a-f]{64})  (\S+)$", live, re.M)
    fwmap = {it["p"].split("/")[-1]: it["h"] for it in fw}
    modmap = {it["p"].split("/")[-1]: it["h"] for it in mods}
    fw_ok = fw_n = mod_ok = mod_n = 0
    for h, p in pairs:
        b = p.split("/")[-1]
        if p.startswith("/lib/firmware/") or p.startswith("/etc/firmware/"):
            fw_n += 1; fw_ok += (fwmap.get(b) == h)
        elif p.startswith("/system/lib/modules/"):
            mod_n += 1; mod_ok += (modmap.get(b) == h)
    out.append("live_vs_snapshot_firmware=%d/%d" % (fw_ok, fw_n))
    out.append("live_vs_snapshot_modules=%d/%d" % (mod_ok, mod_n))
    # embedded touch firmware objects from 02 readelf section
    txt = (EV / "02_driver_firmware_map.txt").read_text(encoding="utf-8")
    sec = txt.split("--- hynitron_touch.ko OBJECT symbols")[1].split("--- hynitron_touch.ko cst3240_update_judge")[0]
    objs = []
    for ln in sec.splitlines():
        f = ln.split()
        if len(f) >= 4 and f[2] == "OBJECT":
            objs.append((f[3], int(f[1]), f[0]))
    fwobjs = [o for o in objs if o[0].endswith("_fw")]
    out.append("hynitron_cst_fw_objects=%d" % len(fwobjs))
    out.append("hynitron_cst_fw_bytes_total=%d" % sum(o[1] for o in fwobjs))
    for name, size, _ in sorted(fwobjs, key=lambda x: -x[1]):
        out.append("  fwobj=%s bytes=%d" % (name, size))
    Path(a.out).write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))

if __name__ == "__main__":
    main()
