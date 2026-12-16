#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Self-check: front-matter fields, redaction scan, manifest coverage/hashes, cited E-IDs.
Usage: python selfcheck.py   (paths resolved relative to this file)
"""
import os, re, json, hashlib
ABSPAT = [chr(67) + ":" + chr(92), chr(67) + ":/", "/data" + str(1)]
root = os.path.dirname(os.path.abspath(__file__))
doc_path = os.path.normpath(os.path.join(root, "..", "..", "docs", "L3-01-libfalcon.md"))
doc = open(doc_path, encoding="utf-8").read()
print("doc chars", len(doc), "lines", doc.count("\n") + 1)
fm = doc.split("---", 2)[1]
keys = ["id", "layer", "title", "rubric", "depth", "status", "snapshot", "scope", "owner", "reviewer", "evidence", "unknowns", "updated_at"]
print("front-matter missing:", [k for k in keys if not re.search(r"^" + k + ":", fm, re.M)])
print("doc abs-path hits:", [p for p in ABSPAT if p in doc])
print("confidence tags:", doc.count("【确证】"), doc.count("【推断】"), doc.count("【未知】"))
ev = json.load(open(os.path.join(root, "manifest.json"), encoding="utf-8"))
listed = {e["path"]: e for e in ev["entries"]}
actual = set()
for dp, dn, fn in os.walk(root):
    for f in fn:
        if f != "manifest.json":
            actual.add(os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/"))
print("entries", len(listed), "orphans", sorted(actual - set(listed)), "missing", sorted(set(listed) - actual))
print("hash_bad", [p for p, e in listed.items() if hashlib.sha256(open(os.path.join(root, p), "rb").read()).hexdigest() != e["sha256"]])
print("abs_in_evidence", [p for p in listed if any(x in open(os.path.join(root, p), encoding="utf-8", errors="ignore").read() for x in ABSPAT)])
ids = set(re.findall(r"E-[0-9a-f]{12}", doc))
allids = {e["id"] for e in ev["entries"]} | {"E-" + ev["source"]["sha256"][:12]}
print("doc_eids", len(ids), "unresolved", sorted(ids - allids))