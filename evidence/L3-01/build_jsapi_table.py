#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build jsapi_table.json (the 261-item JS API table) from the prior inventory JSON.
Usage: python build_jsapi_table.py <framework_inventory.json> [out_dir]
"""
import json, os, sys
src = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__))
inv = json.load(open(src, encoding="utf-8"))
tbl = {}
tbl["groups"] = [[n, ms] for n, ms, _ in inv["js_groups"]]
tbl["elements"] = [[t, c, ms] for t, c, ms, _ in inv["elm_apis"]]
tbl["base_methods"] = inv["base_api"]
tbl["canvas"] = inv["canvas_api"]
tbl["jq"] = [[n, ms] for n, ms, _ in inv["jq_modules"]]
json.dump(tbl, open(os.path.join(out, "jsapi_table.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("groups", sum(len(v) for _, v in tbl["groups"]), "elm", sum(len(v) for _, _, v in tbl["elements"]) + len(tbl["base_methods"]), "canvas", len(tbl["canvas"]), "jq", sum(len(v) for _, v in tbl["jq"]))