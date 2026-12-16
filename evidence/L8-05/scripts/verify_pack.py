#!/usr/bin/env python3
"""L8-05 evidence pack verifier (defensive, read-only).

Checks:
1. conflicts.md rows == disclosure_ledger rows (103) and C-ID sets match exactly.
2. Severity counts, theme counts and recommendation refs are internally consistent.
3. Every recommendation id used by the ledger exists in recommendations.tsv.
4. No credential values, device serials, private keys, LAN addresses, drive paths
   or build paths appear in the L8-05 pack text files.
Writes verify_report.txt (deterministic, no timestamps).
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PACK = os.path.abspath(os.path.join(HERE, ".."))
CONFLICTS = os.path.join(ROOT, "conflicts.md")

FORBIDDEN = [
    ("drive_path", re.compile(r"C:[\\/]")),
    ("lan_ip", re.compile(r"192\.168\.\d+\.\d+")),
    ("home_dir", re.compile("/home/" + "ydpen|/root/" + "ydpen")),
    ("build_path", re.compile("/data1/" + "hardware")),
    ("device_sn_like", re.compile("MEB" + r"[0-9A-Za-z]{8,}")),
    ("known_secret_fragment", re.compile("K7" + "H0|0J" + "H0|Mfi" + "6h|Cherry" + "Youdao")),
    ("private_key", re.compile(r"BEGIN [A-Z ]*PRIVATE KEY")),
    ("cred_assignment", re.compile(r"(?i)(?:appsecret|secretkey|appkey|dictpen_keyid|key)\s*=\s*[A-Za-z0-9+/=@#]{8,}")),
    ("query_secret", re.compile(r"sn=[0-9A-Za-z]{10,}")),
    ("oss_appkey_like", re.compile("OSS_" + "ACCESS_KEY|AppSecret" + "Id")),
]
TEXT_EXT = {".py", ".md", ".tsv", ".json", ".txt"}
ALLOW = {"manifest.json"}


def load_conflicts():
    rows = set()
    n = 0
    with open(CONFLICTS, encoding="utf-8") as f:
        for line in f:
            if line.startswith("| C-"):
                cols = [c.strip() for c in line.strip().strip("|").split("|")]
                rows.add(cols[0])
                n += 1
    return n, rows


def main():
    problems = []
    n_conf, conf_ids = load_conflicts()
    ledger_path = os.path.join(PACK, "disclosure_ledger.json")
    with open(ledger_path, encoding="utf-8") as f:
        data = json.load(f)
    rows = data["ledger_rows"]
    ids = {r["cid"] for r in rows}

    if n_conf != len(conf_ids):
        problems.append("duplicate cids in conflicts.md")
    if data["total"] != n_conf or len(rows) != n_conf:
        problems.append("ledger total mismatch: %s vs %s" % (data["total"], n_conf))
    if ids != conf_ids:
        problems.append("cid set mismatch: missing=%s extra=%s" % (
            sorted(conf_ids - ids), sorted(ids - conf_ids)))

    sev_count = {}
    theme_count = {}
    for r in rows:
        sev_count[r["severity"]] = sev_count.get(r["severity"], 0) + 1
        theme_count[r["theme"]] = theme_count.get(r["theme"], 0) + 1
        for k in ("cid", "severity", "theme", "type", "label", "routing", "disclosure_timing", "primary_bucket"):
            if not r.get(k):
                problems.append("empty field %s for %s" % (k, r.get("cid")))
        if "L8-" in r.get("buckets", ""):
            problems.append("analysis bucket leaked into component buckets: %s" % r["cid"])
    if sev_count != data["by_severity"]:
        problems.append("by_severity mismatch")
    if theme_count != {k: v for k, v in data["by_theme"].items()} and theme_count != data["by_theme"]:
        problems.append("by_theme mismatch")
    if sorted(sev_count) != sorted(["高", "中", "低", "信息"]):
        problems.append("severity set unexpected: %s" % sorted(sev_count))
    if sum(sev_count.values()) != n_conf:
        problems.append("severity sum mismatch")

    recs = {}
    with open(os.path.join(PACK, "recommendations.tsv"), encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f, delimiter="\t")
        for row in rd:
            recs[row["id"]] = row
    if len(recs) != 20:
        problems.append("recommendations count %d != 20" % len(recs))
    sides = {}
    for rid, row in recs.items():
        sides[row["side"]] = sides.get(row["side"], 0) + 1
    for r in rows:
        for rec in [x for x in r["recommendations"].split(";") if x]:
            if rec not in recs:
                problems.append("unknown recommendation %s in %s" % (rec, r["cid"]))
    for rid, row in recs.items():
        for cid in [x for x in row["refs"].split() if x]:
            if cid not in conf_ids:
                problems.append("recommendation %s references unknown %s" % (rid, cid))

    # redaction self-scan over pack text files (manifest excluded: hashes only)
    # remove the previous report first so it is not scanned against itself
    old_report = os.path.join(PACK, "verify_report.txt")
    if os.path.isfile(old_report):
        os.remove(old_report)
    scans = 0
    hits = []
    for dp, dn, fn in os.walk(PACK):
        for name in sorted(fn):
            if os.path.splitext(name)[1].lower() not in TEXT_EXT or name in ALLOW:
                continue
            path = os.path.join(dp, name)
            scans += 1
            text = open(path, encoding="utf-8", errors="ignore").read()
            for tag, rx in FORBIDDEN:
                for _m in rx.finditer(text):
                    hits.append((os.path.relpath(path, PACK), tag))
    if hits:
        problems.append("forbidden token hits: %d" % len(hits))

    # write deterministic report
    lines = []
    lines.append("L8-05 evidence verification")
    lines.append("snapshot=SNAP-2026-12-15")
    lines.append("conflicts_rows=%d" % n_conf)
    lines.append("ledger_rows=%d" % len(rows))
    lines.append("severity=" + ",".join("%s:%d" % (k, sev_count[k]) for k in ["高", "中", "低", "信息"]))
    lines.append("themes=" + ",".join("%s:%d" % (k, theme_count[k]) for k in sorted(theme_count)))
    lines.append("recommendations=%d (%s)" % (len(recs), ",".join("%s:%d" % (k, sides[k]) for k in sorted(sides))))
    lines.append("redaction_scan_files=%d hits=%d" % (scans, len(hits)))
    for rel, tag in hits:
        lines.append("HIT %s %s" % (rel, tag))
    lines.append("issues=%d" % len(problems))
    for p in problems:
        lines.append("ISSUE " + p)
    lines.append("RESULT " + ("PASS" if not problems else "FAIL"))
    report = "\n".join(lines) + "\n"
    with open(os.path.join(PACK, "verify_report.txt"), "w", encoding="utf-8") as f:
        f.write(report)
    print(report, end="")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
