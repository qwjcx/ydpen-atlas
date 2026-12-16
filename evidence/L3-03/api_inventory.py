#!/usr/bin/env python3
"""L3-03 class/interface inventories and HAL C-ABI grouping."""
import os, csv, collections, json, re
D = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(D, "exports_all.tsv"), encoding="utf-8"), delimiter="\t"))

def cls_of(g):
    p = g.split("::")
    if p[1] == "Internal": return "::".join(p[:3])
    return "::".join(p[:2])

# public classes per API namespace, with method counts
out = []
for r in rows:
    g = r["group"]
    if not re.match(r"^(YDALAPI|YADAPTERAPI|YDALCOMMONAPI|YDALBASEAPI)::", g): continue
    c = cls_of(g)
    out.append((r["lib"], c, r["symbol"], r["type"], r["size"]))
agg = collections.defaultdict(lambda: collections.Counter())
for lib, c, n, t, sz in out:
    agg[(lib, c)][t] += 1
with open(os.path.join(D, "api_classes.tsv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, delimiter="\t")
    w.writerow(["lib", "class", "exports", "func", "object", "other", "has_Instance"])
    instance = set()
    for lib, c, n, t, sz in out:
        if n.endswith("8InstanceEv") or "::Instance" in n or n.endswith("InstanceEv"):
            instance.add((lib, c))
    for (lib, c), cc in sorted(agg.items()):
        tot = sum(cc.values())
        w.writerow([lib, c, tot, cc.get("FUNC", 0), cc.get("OBJECT", 0), tot - cc.get("FUNC", 0) - cc.get("OBJECT", 0), "yes" if (lib, c) in instance else ""])

def show(lib, prefix, include_internal=False):
    d = collections.Counter()
    inst = set()
    for l, c, n, t, sz in out:
        if l != lib or not c.startswith(prefix + "::"): continue
        if not include_internal and "::Internal" in c: continue
        d[c] += 1
    return d

for lib, prefix in [("libyddal_business.so", "YDALAPI"), ("libyddal_business_core.so", "YDALAPI"),
                    ("libyddal_adapter_core.so", "YADAPTERAPI"), ("libyddal_adapter.so", "YADAPTERAPI"),
                    ("libyddal_common_resourcemanager.so", "YDALCOMMONAPI"), ("libyddal_common_soundplayer.so", "YDALCOMMONAPI"),
                    ("libyddal_common_soundrecord.so", "YDALCOMMONAPI"), ("libyddal_common_videoplayer.so", "YDALCOMMONAPI"),
                    ("libyddal_base_core.so", "YDALBASEAPI"), ("libyddal_base_ipc.so", "YDALBASEAPI"), ("libyddal_base.so", "YDALBASEAPI")]:
    d = show(lib, prefix)
    print("##", lib, prefix, len(d), "classes")
    print("   " + ", ".join(f"{c.split('::')[-1]}({n})" for c, n in sorted(d.items())))

# HAL C exports
print("## HAL C exports")
for lib in ("libydhal_base.so", "libydhal_comm.so", "libydhal_logging.so", "libydhal_ota.so", "libydhal_devices.so"):
    names = sorted(r["symbol"] for r in rows if r["lib"] == lib and r["group"] == "(C)")
    print(lib, len(names))
    print("   " + ", ".join(names))
with open(os.path.join(D, "hal_exports.tsv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, delimiter="\t")
    w.writerow(["lib", "symbol", "type", "size"])
    for r in rows:
        if r["lib"].startswith("libydhal") and r["group"] == "(C)":
            w.writerow([r["lib"], r["symbol"], r["type"], r["size"]])

# Instance pattern count among YDALAPI/YADAPTERAPI/YDALCOMMONAPI public classes
inst = collections.defaultdict(set)
for lib, c, n, t, sz in out:
    if "Instance" in n and "::" in c:
        inst[lib].add(c)
print("## Instance-bearing classes per lib")
for k, v in sorted(inst.items()):
    print(k, len(v), sorted(x.split("::")[-1] for x in v)[:60])

