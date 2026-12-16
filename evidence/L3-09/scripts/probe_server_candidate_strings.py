#!/usr/bin/env python3
"""Extract a bounded, filtered, path-free string sample for L3-09 candidate libs.

Usage: sudo -n python3 - <rootfs_root>
Read-only; emits TSV: lib_path  string
"""
import sys, os, re

ROOT = sys.argv[1]
LIBS = [
    "usr/lib/libMobileAPI_SHARED.so",
    "usr/lib/libdmgr.so.1",
    "usr/lib/liblvgl.so",
    "usr/lib/liblvgl_demos.so",
    "usr/lib/librknnrt.so",
    "usr/lib/librkaiq.so",
    "usr/lib/librockchip_mpp.so.0",
]
KW = re.compile(r"AAC|dmgr|rknn|rk_aiq|mpp_|lv_|Lvgl|LVGL|version|VERSION|api_version|handleIncompatible|avcodec|ffmpeg")
SKIP = re.compile(r"[/\\:]")

print("lib_path\tstring")
for rel in LIBS:
    b = open(os.path.join(ROOT, rel.replace("/", os.sep)), "rb").read()
    seen = []
    sset = set()
    for m in re.finditer(rb"[ -~]{6,}", b):
        t = m.group().decode("ascii", "replace")
        if len(t) > 80 or SKIP.search(t) or not KW.search(t):
            continue
        if t in sset:
            continue
        sset.add(t); seen.append(t)
        if len(seen) >= 40:
            break
    for t in seen:
        print("%s\t%s" % (rel, t))
    sys.stderr.write("%s strings=%d\n" % (rel, len(seen)))
