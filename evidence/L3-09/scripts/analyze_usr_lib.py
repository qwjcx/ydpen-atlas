#!/usr/bin/env python3
"""L3-09 /usr/lib census: analyze inventory.json + server probe TSVs.

Inputs (repo-relative):
  inventory.json
  evidence/L3-09/raw_usr_lib_probe.tsv
  evidence/L3-09/raw_revdeps_probe.tsv
Outputs are written next to the raw TSVs in evidence/L3-09/.
All paths emitted are repo-relative; no host absolute paths.
"""
import json, re, sys
from pathlib import Path
from collections import Counter, defaultdict

SCRIPT = Path(__file__).resolve()
EV = SCRIPT.parents[1]
ROOT = SCRIPT.parents[3]
INV = ROOT / "inventory.json"
PREFIX = "usr/lib/"
SO_RE = re.compile(r"^(lib.+?\.so)(?:\.(\d+(?:\.\d+)*))?$")

def read_tsv(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        hdr = f.readline().rstrip("\n").lstrip("#").split("\t")
        out = []
        for line in f:
            if not line.strip():
                continue
            out.append(dict(zip(hdr, line.rstrip("\n").split("\t"))))
        return out

def write_tsv(path, cols, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(cols) + "\n")
        for r in rows:
            vals = []
            for c in cols:
                v = r.get(c, "")
                if isinstance(v, (list, tuple)):
                    v = ";".join(v)
                vals.append(str(v))
            f.write("\t".join(vals) + "\n")

def main():
    inv = json.load(open(INV, encoding="utf-8"))
    items = inv["items"]
    usl = [x for x in items if x["p"].startswith(PREFIX)]
    files = [x for x in usl if x["t"] == "f"]
    links = [x for x in usl if x["t"] == "l"]
    probe = read_tsv(EV / "raw_usr_lib_probe.tsv")
    probe_by = {r["path"]: r for r in probe}
    rd = read_tsv(EV / "raw_revdeps_probe.tsv")

    file_bytes = sum(x["s"] for x in files)
    link_lstat_bytes = sum(x["s"] for x in links)

    # ---- full entry table (inventory + probe format/soname) ----
    ent_rows = []
    for x in sorted(usl, key=lambda x: x["p"]):
        p = probe_by.get(x["p"], {})
        ent_rows.append({
            "path": x["p"], "type": x["t"], "size": x["s"],
            "mode": x.get("m", ""), "sha256": x.get("h", ""),
            "link_target": x.get("to", ""),
            "fmt": p.get("fmt", ""), "soname": p.get("soname", ""),
        })
    write_tsv(EV / "usr_lib_entries.tsv",
              ["path", "type", "size", "mode", "sha256", "link_target", "fmt", "soname"],
              ent_rows)

    # ---- second-level dirs ----
    def dir2(p):
        parts = p.split("/")
        return "usr/lib (direct)" if len(parts) == 3 else "usr/lib/" + parts[2]
    g = defaultdict(lambda: {"entries": 0, "files": 0, "links": 0, "bytes": 0})
    for x in usl:
        k = dir2(x["p"]); g[k]["entries"] += 1
        if x["t"] == "f":
            g[k]["files"] += 1; g[k]["bytes"] += x["s"]
        else:
            g[k]["links"] += 1
    dir_rows = [{"group": k, **v} for k, v in sorted(g.items(), key=lambda kv: (-kv[1]["bytes"], kv[0]))]
    write_tsv(EV / "second_level_groups.tsv",
              ["group", "entries", "files", "links", "bytes"], dir_rows)

    # ---- top 30 files ----
    top = sorted(files, key=lambda x: (-x["s"], x["p"]))[:30]
    top_rows = [{"rank": i + 1, "path": x["p"], "bytes": x["s"], "sha256": x["h"],
                 "mode": x.get("m", ""), "fmt": probe_by.get(x["p"], {}).get("fmt", "")}
                for i, x in enumerate(top)]
    write_tsv(EV / "top30_files.tsv",
              ["rank", "path", "bytes", "sha256", "mode", "fmt"], top_rows)
    top30_bytes = sum(x["s"] for x in top)

    # ---- direct lib*.so* families ----
    direct = [x for x in usl if x["p"].count("/") == 2]
    so_like = [x for x in direct
               if x["p"].rsplit("/", 1)[1].startswith("lib") and ".so" in x["p"].rsplit("/", 1)[1]]
    fams = defaultdict(lambda: {"entries": [], "files": [], "links": []})
    for x in so_like:
        b = x["p"].rsplit("/", 1)[1]
        m = SO_RE.match(b)
        if not m:
            continue
        fams[m.group(1)]["entries"].append(x)
        fams[m.group(1)]["files" if x["t"] == "f" else "links"].append(x)
    fam_rows = []
    for fam, v in fams.items():
        elf_files = [x for x in v["files"] if probe_by.get(x["p"], {}).get("fmt") == "elf"]
        vers = []
        for x in v["files"] + v["links"]:
            m = SO_RE.match(x["p"].rsplit("/", 1)[1])
            vers.append(m.group(2) or "")
        fam_rows.append({
            "family": fam, "entries": len(v["entries"]), "files": len(v["files"]),
            "links": len(v["links"]), "elf_files": len(elf_files),
            "bytes": sum(x["s"] for x in v["files"]),
            "real_basenames": [x["p"].rsplit("/", 1)[1] for x in v["files"]],
            "link_basenames": [x["p"].rsplit("/", 1)[1] for x in v["links"]],
            "versions": [z for z in vers if z],
            "paths": [x["p"] for x in v["entries"]],
        })
    fam_rows.sort(key=lambda r: (-r["bytes"], r["family"]))
    write_tsv(EV / "so_families.tsv",
              ["family", "entries", "files", "links", "elf_files", "bytes",
               "real_basenames", "link_basenames", "versions", "paths"], fam_rows)
    fam_pattern = Counter((r["files"], r["links"]) for r in fam_rows)
    multi_real = [r for r in fam_rows if r["files"] > 1]
    link_only = [r for r in fam_rows if r["files"] == 0]

    # ---- prefix grouping (first 6 chars of lib*.so* basename) ----
    pref = defaultdict(lambda: {"entries": 0, "files": 0, "links": 0, "bytes": 0, "fams": set()})
    for x in so_like:
        b = x["p"].rsplit("/", 1)[1]
        k = b[:6]
        pref[k]["entries"] += 1
        if x["t"] == "f":
            pref[k]["files"] += 1; pref[k]["bytes"] += x["s"]
        else:
            pref[k]["links"] += 1
        m = SO_RE.match(b)
        if m:
            pref[k]["fams"].add(m.group(1))
    pref_rows = [{"prefix": k, "entries": v["entries"], "files": v["files"],
                  "links": v["links"], "bytes": v["bytes"], "families": len(v["fams"])}
                 for k, v in pref.items()]
    pref_rows.sort(key=lambda r: (-r["entries"], r["prefix"]))
    write_tsv(EV / "prefix6_groups.tsv",
              ["prefix", "entries", "files", "links", "bytes", "families"], pref_rows)

    # ---- sha duplicates within usr/lib and across whole inventory ----
    by_hash = defaultdict(list)
    for x in files:
        by_hash[x["h"]].append(x)
    dup_rows = []
    for h, xs in sorted(by_hash.items(), key=lambda kv: (-(len(kv[1]) - 1) * kv[1][0]["s"], kv[0])):
        if len(xs) > 1:
            dup_rows.append({"sha256": h, "bytes_each": xs[0]["s"], "count": len(xs),
                             "wasted_if_one_copy": (len(xs) - 1) * xs[0]["s"],
                             "paths": [x["p"] for x in sorted(xs, key=lambda y: y["p"])]})
    write_tsv(EV / "duplicates_sha.tsv",
              ["sha256", "bytes_each", "count", "wasted_if_one_copy", "paths"], dup_rows)
    all_by_hash = defaultdict(list)
    for x in items:
        if x["t"] == "f":
            all_by_hash[x["h"]].append(x["p"])
    cross = []
    for x in files:
        others = [p for p in all_by_hash[x["h"]] if p != x["p"]]
        if others:
            cross.append({"path": x["p"], "bytes": x["s"], "other_paths": others})
    write_tsv(EV / "cross_dir_duplicates.tsv", ["path", "bytes", "other_paths"], sorted(cross, key=lambda r: r["path"]))

    # ---- duplicate basenames (files) ----
    bn = defaultdict(list)
    for x in files:
        bn[x["p"].rsplit("/", 1)[1]].append(x["p"])
    bn_rows = [{"basename": k, "count": len(v), "paths": sorted(v)}
               for k, v in bn.items() if len(v) > 1]
    bn_rows.sort(key=lambda r: (-r["count"], r["basename"]))
    write_tsv(EV / "duplicate_basenames.tsv", ["basename", "count", "paths"], bn_rows)
    so_bn_dups = [r for r in bn_rows if ".so" in r["basename"]]

    # ---- ELF metadata ----
    elf = [r for r in probe if r["fmt"] == "elf"]
    direct_elf = [r for r in elf if r["path"].count("/") == 2]
    soname_set = {r["soname"] for r in direct_elf if r["soname"]}
    # outside revdeps
    out_counter = Counter()
    out_paths = defaultdict(list)
    for r in rd:
        for n in [z for z in r["needed"].split(";") if z]:
            out_counter[n] += 1
            out_paths[n].append(r["path"])
    in_counter = Counter()
    for r in elf:
        for n in [z for z in r["needed"].split(";") if z]:
            if n in soname_set:
                in_counter[n] += 1

    def so_ver(s):
        i = s.find(".so")
        if i < 0:
            return s, ()
        base = s[:i + 3]
        rest = s[i + 3:]
        if rest.startswith("."):
            rest = rest[1:]
        try:
            ver = tuple(int(z) for z in rest.split(".")) if rest else ()
        except ValueError:
            ver = None
        return base, ver

    def ver_prefix(a, b):
        return len(a) <= len(b) and b[:len(a)] == a

    expected_mismatch = []
    for r in direct_elf:
        if not r["soname"]:
            continue
        b = r["path"].rsplit("/", 1)[1]
        fb, fv = so_ver(b)
        sb, sv = so_ver(r["soname"])
        if fb != sb or fv is None or sv is None:
            expected_mismatch.append({"path": r["path"], "soname": r["soname"], "kind": "base_or_parse"})
        elif not (ver_prefix(fv, sv) or ver_prefix(sv, fv)):
            expected_mismatch.append({"path": r["path"], "soname": r["soname"], "kind": "major_version_conflict"})

    elf_rows = []
    for r in elf:
        needed = [z for z in r["needed"].split(";") if z]
        soname = r["soname"]
        key = soname if soname else r["path"].rsplit("/", 1)[1]
        elf_rows.append({
            "path": r["path"], "bytes": int(r["size"]), "sha256": r["sha256"],
            "soname": soname, "needed_count": len(needed), "needed": needed,
            "dynsym_total": int(r["dynsym_total"]), "dynsym_named": int(r["dynsym_named"]),
            "dynsym_def_named": int(r["dynsym_def_named"]),
            "dynsym_undef_named": int(r["dynsym_undef_named"]),
            "verneed": int(r["verneed"]), "verdef": int(r["verdef"]),
            "has_rpath": int(r["has_rpath"]), "has_runpath": int(r["has_runpath"]),
            "within_usrlib_indegree": in_counter.get(soname, 0),
            "outside_dt_needed_dependents": out_counter.get(key, 0),
        })
    elf_rows.sort(key=lambda r: (-r["bytes"], r["path"]))
    write_tsv(EV / "elf_all.tsv",
              ["path", "bytes", "sha256", "soname", "needed_count", "needed",
               "dynsym_total", "dynsym_named", "dynsym_def_named", "dynsym_undef_named",
               "verneed", "verdef", "has_rpath", "has_runpath",
               "within_usrlib_indegree", "outside_dt_needed_dependents"], elf_rows)

    # reverse deps: direct usr/lib SONAMEs required by files outside usr/lib
    rev_rows = []
    for r in direct_elf:
        key = r["soname"] if r["soname"] else r["path"].rsplit("/", 1)[1]
        c = out_counter.get(key, 0)
        if c:
            rev_rows.append({"soname": key, "outside_dependents": c,
                             "dependent_paths": sorted(out_paths[key])})
    rev_rows.sort(key=lambda r: (-r["outside_dependents"], r["soname"]))
    write_tsv(EV / "revdeps_outside.tsv",
              ["soname", "outside_dependents", "dependent_paths"], rev_rows)

    # ---- cross-check probe vs inventory ----
    inv_by = {x["p"]: x for x in usl}
    probe_only = sorted(set(probe_by) - set(inv_by))
    inv_only = sorted(set(inv_by) - set(probe_by))
    bad = {"type": 0, "size": 0, "sha256": 0, "link_target": 0, "mode_files": 0}
    for p, x in inv_by.items():
        y = probe_by.get(p)
        if not y:
            continue
        if x["t"] != y["kind"]:
            bad["type"] += 1
        if str(x["s"]) != y["size"]:
            bad["size"] += 1
        if x["t"] == "f":
            if x["h"] != y["sha256"]:
                bad["sha256"] += 1
            if x.get("m") != y["mode"]:
                bad["mode_files"] += 1
        else:
            if x.get("to") != y["link_to"]:
                bad["link_target"] += 1
    probe_files = [r for r in probe if r["kind"] == "f"]
    suid = [r["path"] for r in probe_files if int(r["mode"], 8) & 0o4000]
    sgid = [r["path"] for r in probe_files if int(r["mode"], 8) & 0o2000]
    crosscheck = {
        "inventory_entries_usr_lib": len(usl),
        "inventory_files_usr_lib": len(files),
        "inventory_links_usr_lib": len(links),
        "probe_entries_usr_lib": len(probe),
        "probe_only": probe_only,
        "inventory_only": inv_only,
        "all_inventory_entries_matched_in_probe": not inv_only,
        "mismatch_counts": bad,
        "probe_file_format_counts": dict(Counter(r["fmt"] for r in probe if r["kind"] == "f")),
        "probe_kind_counts": dict(Counter(r["kind"] for r in probe)),
        "probe_mode_counts_files": dict(Counter(r["mode"] for r in probe_files)),
        "probe_suid_count": len(suid),
        "probe_sgid_count": len(sgid),
        "mode_caveat": "rootfs_x extracted tree modes are subject to C-018 (SUID/SGID lost in extraction/inventory); 0 here is not evidence of 0 in system_a.img",
        "outside_elf_scanned": len(rd),
        "outside_elf_by_topdir": dict(Counter("/".join(r["path"].split("/")[:2]) for r in rd)),
        "outside_needed_names_total": sum(out_counter.values()),
    }
    json.dump(crosscheck, open(EV / "crosscheck.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    # ---- symlink resolution inside inventory ----
    import posixpath
    item_by_path = {x["p"]: x for x in items}
    def resolve_link(start):
        cur = start
        for _ in range(20):
            it = item_by_path.get(cur)
            if it is None:
                return None, "missing"
            if it["t"] != "l":
                return cur, it["t"]
            t = it["to"]
            cur = posixpath.normpath(posixpath.join(posixpath.dirname(cur), t)) if not t.startswith("/") else t.lstrip("/")
        return None, "loop"
    link_stats = {"total": len(links), "resolved_to_file": 0, "resolved_to_link_chain": 0,
                  "dangling": 0, "resolves_outside_usr_lib": 0, "loop": 0}
    dangling_examples = []
    for x in links:
        r, st = resolve_link(x["p"])
        if r is None:
            if st == "loop":
                link_stats["loop"] += 1
            else:
                link_stats["dangling"] += 1
                if len(dangling_examples) < 5:
                    dangling_examples.append({"path": x["p"], "to": x.get("to")})
            continue
        if not r.startswith(PREFIX):
            link_stats["resolves_outside_usr_lib"] += 1
        if st == "f":
            link_stats["resolved_to_file"] += 1
        else:
            link_stats["resolved_to_link_chain"] += 1
    link_stats["dangling_examples"] = dangling_examples

    # ---- ELF by second-level dir ----
    elf_by_dir = Counter()
    for r in elf:
        parts = r["path"].split("/")
        elf_by_dir["usr/lib (direct)" if len(parts) == 3 else "usr/lib/" + parts[2]] += 1

    # ---- candidate clues ----
    def cand_files(pred):
        sel = [x for x in files if pred(x["p"].rsplit("/", 1)[1])]
        return {"files": len(sel), "bytes": sum(x["s"] for x in sel),
                "paths": sorted(x["p"] for x in sel)}
    cand = {
        "ffmpeg_libav": cand_files(lambda b: (b.startswith("libav") and ".so" in b) or b.startswith(("libswresample.so", "libswscale.so"))),
        "aac_libMobileAPI_SHARED": cand_files(lambda b: b == "libMobileAPI_SHARED.so"),
        "rockchip_vision": cand_files(lambda b: b.startswith(("librknnrt", "librkaiq", "librockchip_mpp", "librockchip_vpu", "librga", "librkcam"))),
        "lvgl": cand_files(lambda b: b.startswith("liblvgl")),
        "dmgr": cand_files(lambda b: b.startswith("libdmgr")),
        "perl5_subtree": {"entries": sum(1 for x in usl if x["p"].startswith("usr/lib/perl5/")),
                           "files": sum(1 for x in usl if x["p"].startswith("usr/lib/perl5/") and x["t"] == "f"),
                           "elf": sum(1 for r in probe if r["path"].startswith("usr/lib/perl5/") and r["fmt"] == "elf"),
                           "bytes": sum(x["s"] for x in usl if x["p"].startswith("usr/lib/perl5/") and x["t"] == "f")},
    }

    # ---- summary ----
    elf_bytes = sum(int(r["size"]) for r in probe_files if r["fmt"] == "elf")
    summary = {
        "scope": "usr/lib/ (inventory items whose path starts with usr/lib/)",
        "entries_total": len(usl),
        "files_total": len(files),
        "links_total": len(links),
        "files_bytes_total": file_bytes,
        "files_mib_total": round(file_bytes / 1048576, 2),
        "links_lstat_size_sum": link_lstat_bytes,
        "mode_counts_files": dict(Counter(x.get("m", "") for x in files)),
        "format_counts_files": dict(Counter(r["fmt"] for r in probe_files)),
        "elf_files_total": len(elf),
        "elf_files_bytes": elf_bytes,
        "elf_bytes_share_pct": round(elf_bytes / file_bytes * 100, 2),
        "elf_machine_counts": dict(Counter(r["elf_machine"] for r in elf)),
        "elf_bits_endian_type_counts": dict(Counter("%s/%s/%s" % (r["elf_bits"], r["elf_endian"], r["elf_type"]) for r in elf)),
        "parent_dirs": len(set(x["p"].rsplit("/", 1)[0] for x in usl)),
        "direct_bytes_share_pct": round(sum(x["s"] for x in direct if x["t"] == "f") / file_bytes * 100, 2),
        "direct_entries": len(direct),
        "direct_files": sum(1 for x in direct if x["t"] == "f"),
        "direct_links": sum(1 for x in direct if x["t"] == "l"),
        "direct_bytes": sum(x["s"] for x in direct if x["t"] == "f"),
        "direct_elf_count": len(direct_elf),
        "direct_elf_dynsym_total": sum(int(r["dynsym_total"]) for r in direct_elf),
        "direct_elf_dynsym_named": sum(int(r["dynsym_named"]) for r in direct_elf),
        "direct_elf_dynsym_def_named": sum(int(r["dynsym_def_named"]) for r in direct_elf),
        "direct_elf_dynsym_undef_named": sum(int(r["dynsym_undef_named"]) for r in direct_elf),
        "direct_elf_missing_soname": [r["path"] for r in direct_elf if not r["soname"]],
        "soname_expected_mismatch": expected_mismatch,
        "direct_elf_rpath_count": sum(1 for r in direct_elf if r["has_rpath"] == "1"),
        "direct_elf_runpath_count": sum(1 for r in direct_elf if r["has_runpath"] == "1"),
        "all_elf_rpath_count": sum(1 for r in elf if r["has_rpath"] == "1"),
        "all_elf_runpath_count": sum(1 for r in elf if r["has_runpath"] == "1"),
        "so_like_entries": len(so_like),
        "so_like_files": sum(1 for x in so_like if x["t"] == "f"),
        "so_like_links": sum(1 for x in so_like if x["t"] == "l"),
        "so_families": len(fam_rows),
        "so_family_real_files": sum(r["files"] for r in fam_rows),
        "so_family_links": sum(r["links"] for r in fam_rows),
        "so_family_pattern_files_links": {"%d/%d" % k: v for k, v in sorted(fam_pattern.items())},
        "so_families_multi_real_file": [(r["family"], r["real_basenames"]) for r in multi_real],
        "so_families_link_only": [r["family"] for r in link_only],
        "prefix6_groups": len(pref_rows),
        "prefix6_top": pref_rows[:12],
        "top30_bytes": top30_bytes,
        "top30_share_pct": round(top30_bytes / file_bytes * 100, 2),
        "dup_sha_groups_within": len(dup_rows),
        "dup_sha_extra_files": sum(r["count"] - 1 for r in dup_rows),
        "dup_sha_wasted_bytes": sum(r["wasted_if_one_copy"] for r in dup_rows),
        "dup_sha_all_inside_perl_locale": all("usr/lib/perl5/" in p for r in dup_rows for p in r["paths"]),
        "cross_dir_same_sha_files": len(cross),
        "dup_basename_groups": len(bn_rows),
        "dup_basename_extra_files": sum(r["count"] - 1 for r in bn_rows),
        "dup_so_basename_groups": [(r["basename"], r["paths"]) for r in so_bn_dups],
        "nested_dirs_with_entries": sum(1 for r in dir_rows if r["group"] != "usr/lib (direct)"),
        "second_level_groups": dir_rows,
        "outside_elf_scanned": len(rd),
        "outside_dependents_top": out_counter.most_common(20),
        "direct_libs_with_zero_outside_dependents": sum(
            1 for r in direct_elf if out_counter.get(r["soname"] or r["path"].rsplit("/", 1)[1], 0) == 0),
        "within_usrlib_indegree_top": in_counter.most_common(20),
        "link_resolution": link_stats,
        "elf_by_second_level": dict(elf_by_dir),
        "candidate_clues": cand,
    }
    json.dump(summary, open(EV / "summary.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("entries", len(usl), "files", len(files), "links", len(links))
    print("families", len(fam_rows), "prefix6", len(pref_rows))
    print("direct", len(direct), "direct_elf", len(direct_elf), "elf_all", len(elf))
    print("outside_elf", len(rd))
    print("wrote outputs to", EV.name)

if __name__ == "__main__":
    main()
