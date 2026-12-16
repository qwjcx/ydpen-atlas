#!/usr/bin/env python3
"""L3-03 summary: dependency graph, per-lib table, namespace histogram, external consumers."""
import os, json, csv, collections, hashlib
D = os.path.dirname(os.path.abspath(__file__))
meta = json.load(open(os.path.join(D, "elf_meta.json"), encoding="utf-8"))
libs = sorted(meta)
names = set(libs)

# direct DT_NEEDED edges among the 21
ages = {}
for f in libs:
    edges = [x for x in meta[f]["needed"] if x in names]
    ages[f] = edges
indeg = collections.defaultdict(list)
for f, es in ages.items():
    for e in es:
        indeg[e].append(f)

# external consumers (rootfs scan, excludes the 21 libs themselves)
ext = collections.defaultdict(list)
rows = open(os.path.join(D, "revdeps_rootfs.tsv"), encoding="utf-8").read().splitlines()
summary_line = rows[0]
for line in rows[1:]:
    parts = line.split("\t")
    if len(parts) < 3: continue
    rel, n, needed = parts[0], parts[1], parts[2].split(",")
    if rel.startswith("oem/YoudaoDictPen/output/libs/"):
        continue
    for lib in needed:
        ext[lib].append(rel)

# namespace histogram from exports_all.tsv
ns = collections.defaultdict(collections.Counter)
for r in csv.DictReader(open(os.path.join(D, "exports_all.tsv"), encoding="utf-8"), delimiter="\t"):
    g = r["group"]
    if g == "(C)":
        key = "(C)"
    else:
        p = g.split("::")
        key = "::".join(p[:2]) if len(p) > 1 else p[0]
    ns[r["lib"]][key] += 1

graph = {
  "snapshot": "SNAP-2026-12-15",
  "scan": summary_line,
  "direct_edges_among_21": ages,
  "direct_in": {k: sorted(v) for k, v in indeg.items()},
  "external_consumers": {k: sorted(set(v)) for k, v in ext.items()},
}
json.dump(graph, open(os.path.join(D, "dep_graph.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

with open(os.path.join(D, "lib_table.tsv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, delimiter="\t")
    w.writerow(["lib", "bytes", "sha256", "soname", "needed_total", "needed_yddal_ydhal", "exports_named", "imports_named", "direct_in_21", "external_consumers", "rpath_present"])
    for f in libs:
        m = meta[f]
        w.writerow([f, m["size"], m["sha256"], m["soname"], len(m["needed"]), len(ages[f]), m["exports_named"], m["imports_named"], len(indeg.get(f, [])), len(set(ext.get(f, []))), m["rpath_present"]])

with open(os.path.join(D, "namespaces.tsv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, delimiter="\t")
    w.writerow(["lib", "namespace_prefix", "exports"])
    for f in libs:
        for k, v in ns[f].most_common():
            w.writerow([f, k, v])

# totals used in the card
tot_bytes = sum(meta[f]["size"] for f in libs)
print("TOTAL_LIBS", len(libs), "BYTES", tot_bytes, "YDDAL", sum(1 for f in libs if f.startswith("libyddal")), "YDHAL", sum(1 for f in libs if f.startswith("libydhal")))
print("TOTAL_EXPORTS", sum(meta[f]["exports_named"] for f in libs), "TOTAL_IMPORTS", sum(meta[f]["imports_named"] for f in libs))
print("TOTAL_NEEDED", sum(len(meta[f]["needed"]) for f in libs))
for f in libs:
    print(f, meta[f]["size"], meta[f]["exports_named"], meta[f]["imports_named"], "in21:", len(indeg.get(f, [])), "ext:", len(set(ext.get(f, []))), "->", ",".join(ages[f]))
