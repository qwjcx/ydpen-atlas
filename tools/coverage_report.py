#!/usr/bin/env python3
# coverage_report.py - status summary from coverage.json
import json, os, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(ROOT, "coverage.json"), encoding="utf-8"))
bs = d["buckets"]
c = collections.Counter(b.get("status", "pending") for b in bs)
w = collections.Counter(b.get("wave") for b in bs)
print("total=%d" % len(bs)); print("by_status=%s" % dict(c)); print("by_wave=%s" % dict(sorted(w.items())))
print("delivered:", ", ".join("%s(%s)" % (b["id"], b["wave"]) for b in bs if b.get("status") != "pending"))
