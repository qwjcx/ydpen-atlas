#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Print manifest E-IDs/paths; optionally probe a binary for data-format strings.
Usage: python show_manifest.py [libfalcon.so]
"""
import json, os, re, sys
p = os.path.dirname(os.path.abspath(__file__))
m = json.load(open(os.path.join(p, "manifest.json"), encoding="utf-8"))
for e in m["entries"]:
    print(e["id"], e["path"], e["bytes"])
if len(sys.argv) > 1:
    b = open(sys.argv[1], "rb").read()
    for w in (b"manifest", b"js.bin", b"app.json", b"cert", b"nvue", b"WebView"):
        hits = [mm.start() for mm in re.finditer(re.escape(w), b)][:6]
        print(w, len(hits), [hex(h) for h in hits])