#!/usr/bin/env python3
"""Extract quickjs/jsapi/js.bin related entries from inventory.json.
Usage: python inventory_extract.py   (run from anywhere; paths are relative to this script)
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ATLAS = os.path.dirname(os.path.dirname(HERE))
inv = json.load(open(os.path.join(ATLAS, "inventory.json"), encoding="utf-8"))
items = inv["items"]
sel = [x for x in items if any(k in x["p"].lower() for k in ["libquickjs", "libjquickbase", "libjsapi_proxy", "libjsapi_export", "miniapp_cli"]) or x["p"].endswith(".js.bin")]
out = {"source": "inventory.json (rootfs_x, SNAP-2026-12-15)",
       "inventory_counts": {"files": inv.get("files"), "links": inv.get("links"), "items": len(items)},
       "matches": sel}
json.dump(out, open(os.path.join(HERE, "inventory_keys.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for x in sel: print(x.get("t"), x.get("s"), x.get("h", "")[:16], x["p"])
