#!/usr/bin/env python3
"""L8-05 manifest generator.

Hashes the public Tier 1 artifacts in evidence/L8-05 and writes manifest.json
with E-<sha256[:12]> ids.  Paths are repository-relative; no absolute paths are
stored.  Deterministic: no timestamps.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(PACK, "..", ".."))
REL_BASE = "evidence/L8-05/"

ARTIFACTS = [
    ("scripts/classify_conflicts.py", "classify_conflicts.py: parse conflicts.md (103 C rows), classify severity/theme/recs, emit ledger + recommendations; asserts full coverage"),
    ("disclosure_ledger.tsv", "103-row conflict classification ledger (cid, severity high/medium/low/info, theme, primary bucket, recommendations, routing, disclosure timing, label)"),
    ("disclosure_ledger.json", "machine-readable ledger with severity/theme/routing counts and high-severity primary buckets"),
    ("recommendations.tsv", "20 defensive recommendations: vendor fixes V-01..V-09, user mitigations U-01..U-06, disclosure cadence D-01..D-05, with acceptance and refs"),
    ("scripts/verify_pack.py", "verifier: conflict coverage 103/103, count consistency, recommendation refs, redaction self-scan; writes verify_report.txt"),
    ("verify_report.txt", "deterministic verification output (counts, redaction scan, PASS/FAIL)"),
    ("README.md", "evidence pack README: scope, files, reproduction, severity criteria, defensive/redaction boundaries"),
    ("scripts/make_manifest.py", "manifest generator: hashes Tier 1 artifacts and writes evidence/L8-05/manifest.json"),
]


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    arts = []
    for i, (rel, desc) in enumerate(ARTIFACTS, 1):
        path = os.path.join(PACK, rel)
        if not os.path.isfile(path):
            raise SystemExit("missing artifact: " + rel)
        digest = sha256_of(path)
        arts.append({
            "alias": "L8-05#%d" % i,
            "id": "E-" + digest[:12],
            "path": REL_BASE + rel,
            "sha256": digest,
            "bytes": os.path.getsize(path),
            "replay": "replay",
            "tags": ["Tier1", "replay", "L8-05"],
            "description": desc,
        })
    manifest = {
        "bucket": "L8-05",
        "snapshot": "SNAP-2026-12-15",
        "schema": "L8-05 manifest v1",
        "note": "Tier 1 public defensive pack. Derived from conflicts.md (103 rows) and published cards; no credential values, device serials, private keys, internal IPs, raw firmware or exploit steps.",
        "updated_at": "2026-12-15",
        "artifacts": arts,
    }
    out = os.path.join(PACK, "manifest.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    for a in arts:
        print("%s %s %8d %s" % (a["alias"], a["id"], a["bytes"], a["path"]))
    print("artifacts=%d" % len(arts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
