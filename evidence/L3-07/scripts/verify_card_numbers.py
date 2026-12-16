#!/usr/bin/env python3
# verify_card_numbers.py -- recompute the headline numbers of docs/L3-07-网络库.md from evidence/L3-07/summary.json
# and the 19 dynsym TSVs, and assert they appear in the card.
# Usage: python3 evidence/L3-07/scripts/verify_card_numbers.py
import json, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(HERE))
card = open(os.path.join(ROOT, "docs", "L3-07-网络库.md"), encoding="utf-8").read()
s = json.load(open(os.path.join(HERE, "summary.json"), encoding="utf-8"))
libs = {l["id"]: l for l in s["libs"]}

fails = []
def need(txt):
    if txt not in card:
        fails.append(txt)

need("{:,}".format(sum(l["bytes"] for l in s["libs"])))          # 8,709,944
need("{:,}".format(sum(l["dynsym"]["defined"] for l in s["libs"])))  # 11,928
need("{:,}".format(sum(l["dynsym"]["named"] for l in s["libs"])))    # 15,596
need("{:,}".format(sum(l["dynsym"]["undef"] for l in s["libs"])))    # 3,668
need("{:,}".format(s["tree"]["all_files"]))                       # 4,035
need("{:,}".format(s["tree"]["elf_files"]))                       # 1,069

for lid, l in libs.items():
    need("| " + lid + " |")
    need(l["sha256"])
    need("{:,}".format(l["bytes"]))
    d = l["dynsym"]
    need("| " + lid + " | " + str(d["named"]) + " | " + str(d["defined"]) + " | " + str(d["undef"]) + " | " + str(d["group_count"]) + " |")

# curl public API count from TSV
pub = 0; defined = 0
for line in open(os.path.join(HERE, "dynsym_libcurl.tsv"), encoding="utf-8").read().splitlines()[1:]:
    f = line.split("\t")
    if len(f) >= 8 and f[5] != "0":
        defined += 1
        if f[7].startswith("curl_"):
            pub += 1
if pub != 86 or defined != 584:
    fails.append("curl public/defined mismatch %d/%d" % (pub, defined))
need("**86**")

# cpr demangled count
cpr = len([x for x in open(os.path.join(HERE, "libcpr_exports_demangled.txt"), encoding="utf-8").read().splitlines() if x.strip()])
if cpr != 318: fails.append("cpr demangled %d" % cpr)
need("**161**")

# revdeps headline
rd = json.load(open(os.path.join(HERE, "revdeps.json"), encoding="utf-8"))
for k, n in [("libcrypto.so.1.1", 59), ("libssl.so.1.1", 44), ("libcurl.so.4", 27), ("libcpr.so", 20), ("libev.so.4", 20)]:
    if len(rd.get(k, [])) != n:
        fails.append("revdeps %s=%d expected %d" % (k, len(rd.get(k, [])), n))
need("libcrypto 59")
need("libssl 44")
need("libcurl 27")
need("libcpr 20")
need("libev 20")

# dependency / dependency count
n = libs["libcurl"]["needed"]
if len(n) != 9: fails.append("curl needed %d" % len(n))
need("NEEDED（9）")

print("checks: libs=%d card_bytes=%d card_lines=%d" % (len(libs), len(card.encode('utf-8')), card.count(chr(10))+1))
if fails:
    print("FAIL", fails[:20]); sys.exit(1)
print("RESULT PASS")
