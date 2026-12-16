#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L4-01 libjsapi_export_core.so: dynsym -> JS*Proxy class/member/registration evidence.

Pure standard library. Usage (cwd = workspace root):
  python ydpen-atlas/evidence/L4-01/extract_core_jsapi.py \
      --bin libs/libjsapi_export_core.so \
      --secondary libs/apps/jsapi_dump/_system__libjsapi_export.so \
      --methods-json sub_sys/methods.json \
      --inventory ydpen-atlas/inventory.json \
      --out ydpen-atlas/evidence/L4-01
"""
import argparse, hashlib, json, os, re, struct
from collections import defaultdict, Counter

LIFECYCLE = {"OnGCCollect", "initObserver"}
CTOR_DTOR = {"C1", "C2", "C3", "D0", "D1", "D2"}

# module literal <- module init symbol stem. Literal presence is verified against the binary.
MODULE_TABLE = [
    ("JSGlobalProxy", "global", "global_module_init_jsapis"),
    ("JSHeadCameraProxy", "headCamera", "headCamera_module_init_jsapis"),
    ("JSHttpBridgeProxy", "httpbridge", "httpbridge_module_init_jsapis"),
    ("JSLogManagerProxy", "logmanager", "logmanager_module_init_jsapis"),
    ("JSSoundPlayerProxy", "soundPlayer", "sound_player_module_init_jsapis"),
    ("JSBlueToothProxy", "bluetooth", "bluetooth_module_init_jsapis"),
    ("JSBrightnessProxy", "brightness", "brightness_module_init_jsapis"),
    ("JSButtonEventModuleProxy", "buttonEvent", "buttonEvent_module_init_jsapis"),
    ("JSGsensornessProxy", "gsensor", "gsensor_module_init_jsapis"),
    ("JSLteProxy", "lte", "lte_module_init_jsapis"),
    ("JSystemInfoProxy", "systemInfo", "systemInfo_module_init_jsapis"),
    ("JSTelProxy", "tel", "tel_module_init_jsapis"),
    ("JSVolumenessProxy", "volume", "volume_module_init_jsapis"),
    ("JSWifiProxy", "wifi", "wifi_module_init_jsapis"),
    ("JSUserCenterCommonProxy", "userCenterCommon", "userCenterCommon_module_init_jsapis"),
    ("JSStrUtilsProxy", "yStrUtils", "str_utils_module_init_jsapis"),
    ("JHeadSetInfoProxy", "headSetInfo", "headSetInfo_module_init_jsapis"),
]

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def read_cstr(b, off, end=None):
    e = b.find(b"\x00", off) if end is None else end
    if e < 0: e = len(b)
    return b[off:e].decode("latin1")

def parse_elf(b):
    if b[:4] != b"\x7fELF" or b[4] != 2 or b[5] != 1:
        raise ValueError("not a 64-bit little-endian ELF")
    e_type, e_machine = struct.unpack_from("<HH", b, 16)
    e_shoff, = struct.unpack_from("<Q", b, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", b, 0x3A)
    secs = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        sh = struct.unpack_from("<IIQQQQIIQQ", b, off)
        secs.append({"name_off": sh[0], "type": sh[1], "flags": sh[2], "addr": sh[3],
                     "offset": sh[4], "size": sh[5], "link": sh[6], "info": sh[7],
                     "align": sh[8], "entsize": sh[9]})
    shstr = secs[e_shstrndx]
    for s in secs:
        s["name"] = read_cstr(b, shstr["offset"] + s["name_off"])
    return {"type": e_type, "machine": e_machine, "secs": secs}

def read_dynsyms(b, secs):
    out = []
    for s in secs:
        if s["type"] != 11 or not s["entsize"]:
            continue
        strtab = secs[s["link"]]
        n = s["size"] // s["entsize"]
        for k in range(n):
            o = s["offset"] + k * s["entsize"]
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", b, o)
            if not st_name:
                continue
            name = read_cstr(b, strtab["offset"] + st_name)
            out.append({"idx": k, "name": name, "bind": st_info >> 4, "type": st_info & 0xf,
                        "shndx": st_shndx, "value": st_value, "size": st_size})
    return out

BIND = {0: "LOCAL", 1: "GLOBAL", 2: "WEAK", 10: "UNIQUE"}
STYPE = {0: "NOTYPE", 1: "OBJECT", 2: "FUNC", 3: "SECTION", 4: "FILE", 6: "TLS"}

def read_dynamic(b, secs):
    out = {"NEEDED": [], "SONAME": None, "RPATH": None, "RUNPATH": None}
    for s in secs:
        if s["type"] != 6:
            continue
        strtab = secs[s["link"]]
        for k in range(s["size"] // 16):
            tag, val = struct.unpack_from("<qQ", b, s["offset"] + k * 16)
            if tag == 1: out["NEEDED"].append(read_cstr(b, strtab["offset"] + val))
            elif tag == 14: out["SONAME"] = read_cstr(b, strtab["offset"] + val)
            elif tag == 15: out["RPATH"] = read_cstr(b, strtab["offset"] + val)
            elif tag == 29: out["RUNPATH"] = read_cstr(b, strtab["offset"] + val)
    return out

def itanium_components(sym):
    """Parse leading _ZN<len><part>...E components; returns list or [] if not parseable."""
    if not sym.startswith("_ZN"):
        return []
    i = 3; comps = []
    while i < len(sym) and sym[i] != 'E':
        if not sym[i].isdigit():
            return comps
        j = i
        while j < len(sym) and sym[j].isdigit(): j += 1
        ln = int(sym[i:j])
        if ln <= 0 or j + ln > len(sym): return comps
        comps.append(sym[j:j+ln]); i = j + ln
    return comps

def vtable_classes(syms):
    js, allproxy = set(), set()
    for s in syms:
        n = s["name"]
        m = re.match(r"^_ZTV(\d+)([A-Za-z0-9_]+)$", n)
        if not m: continue
        cls = m.group(2)
        if cls.startswith("J") and cls.endswith("Proxy"):
            allproxy.add(cls)
        if cls.startswith("JS"):
            js.add(cls)
    return sorted(js), sorted(allproxy)

def canonical_member(sym, cls):
    comps = itanium_components(sym)
    if len(comps) >= 2 and comps[0] == cls:
        m = comps[1]
        if m not in CTOR_DTOR:
            return m
    return None

def classify_class(cls, syms, sym_by_name):
    members = defaultdict(list)
    for s in syms:
        m = canonical_member(s["name"], cls)
        if m: members[m].append(s)
    rows = []
    for name, ss in sorted(members.items()):
        sigs = [s["name"] for s in ss]
        is_sync = any("R22JQFunctionCallbackInfo" in x for x in sigs)
        is_async = any("R19JQAsyncCallbackInfo" in x for x in sigs)
        if is_sync: kind = "method"
        elif is_async: kind = "method_async"
        elif name in LIFECYCLE: kind = "lifecycle"
        elif name.startswith("on"): kind = "signal"
        else: kind = "other"
        # primary symbol: JQ callback form for methods, otherwise shortest canonical
        prim = sorted(ss, key=lambda s: (not ("R22JQFunctionCallbackInfo" in s["name"] or "R19JQAsyncCallbackInfo" in s["name"]), s["size"]))[0]
        rows.append({"class": cls, "member": name, "kind": kind, "symbol": prim["name"],
                     "value": prim["value"], "size": prim["size"], "stype": STYPE.get(prim["type"], str(prim["type"])),
                     "defined": prim["shndx"] != 0, "n_syms": len(ss)})
    counts = Counter(r["kind"] for r in rows)
    # registration evidence
    tpl_set = sum(1 for s in syms if ("JQObjectTemplate3SetI" + str(len(cls)) + cls) in s["name"])
    conn = sum(1 for s in syms if ("connect_member_magicI" + str(len(cls)) + cls) in s["name"])
    proto = sum(1 for s in syms if ("SetProtoMethodI" + str(len(cls)) + cls) in s["name"])
    proto_async = sum(1 for s in syms if ("SetProtoMethodAsyncI" + str(len(cls)) + cls) in s["name"])
    proxys = []
    for pat in ("_" + cls.lower() + "_proxys", "_" + cls.lower() + "_mutex"):
        if pat in sym_by_name: proxys.append(pat)
    return rows, {
        "class": cls, "total": len(rows), "method": counts["method"],
        "method_async": counts["method_async"], "signal": counts["signal"],
        "lifecycle": counts["lifecycle"], "other": counts["other"],
        "tpl_set_syms": tpl_set, "connect_member_syms": conn,
        "set_proto_method_syms": proto, "set_proto_method_async_syms": proto_async,
        "vtable": "_ZTV%d%s" % (len(cls), cls),
    }

def export_family(name):
    if name.startswith("_ZTV"): return "vtable"
    if name.startswith("_ZTI") or name.startswith("_ZTS"): return "typeinfo"
    if name.startswith("_ZN") or name.startswith("_ZNK"):
        comps = itanium_components(name[1:] if name.startswith("_ZNK") else name)
        if not comps: return "other_mangled"
        first = comps[0]
        if first.startswith("St") or first.startswith("NSt"): return "std"
        if first.startswith("JS") and first.endswith("Proxy"): return first
        for p in ("JQ", "JQuick"):
            if first.startswith(p): return p
        return first[:24]
    if re.match(r"^JS_", name): return "QuickJS_C_API"
    return "C_other"

def extract_strings(b):
    return [m.group().decode("latin1") for m in re.finditer(rb"[ -~]{3,}", b)]

def safe(s):
    # exclude absolute/build paths and URL-like material from public evidence
    bad = ("/", "\\", "data1", "workspace", "http://", "https://")
    return not any(x in s for x in bad)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--secondary")
    ap.add_argument("--methods-json")
    ap.add_argument("--inventory")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    b = open(a.bin, "rb").read()
    elf = parse_elf(b)
    syms = read_dynsyms(b, elf["secs"])
    dyn = read_dynamic(b, elf["secs"])
    sym_names = {s["name"] for s in syms}
    named = syms
    defined = [s for s in syms if s["shndx"] != 0]
    undef = [s for s in syms if s["shndx"] == 0]
    exports_def = [s for s in defined if s["bind"] in (1, 2, 10)]
    js_vtables, all_proxy = vtable_classes(syms)
    js_classes = [c for c in js_vtables if any(canonical_member(s["name"], c) for s in syms)]
    js_vtables_no_members = sorted(set(js_vtables) - set(js_classes))
    class_rows, class_summary = {}, []
    for cls in js_classes:
        rows, summ = classify_class(cls, syms, sym_names)
        class_rows[cls] = rows; class_summary.append(summ)
    # every Proxy vtable (incl. non-JS JHeadSetInfoProxy) for scope note
    extra_proxy = []
    for cls in all_proxy:
        if cls in js_classes: continue
        rows, summ = classify_class(cls, syms, sym_names)
        class_rows[cls] = rows; extra_proxy.append(summ)
    total_members = sum(x["total"] for x in class_summary)
    union_names = sorted({r["member"] for cls in js_classes for r in class_rows[cls]})
    name_class_use = Counter(r["member"] for cls in js_classes for r in class_rows[cls])
    shared = {k: v for k, v in name_class_use.items() if v > 1}
    # module init symbols
    init_syms = sorted(n for n in sym_names if n.endswith("_module_init_jsapis") or n in ("custom_init_jsapis", "custom_init_jsapi_core"))
    strings = extract_strings(b)
    sset = set(strings)
    module_rows = []
    for cls, literal, init_sym in MODULE_TABLE:
        module_rows.append({"class": cls, "module_literal": literal,
                            "literal_present": literal in sset,
                            "init_symbol": init_sym, "init_symbol_present": init_sym in sym_names,
                            "counted_in_16": cls in js_classes})
    # ELF meta
    meta = {
        "file": os.path.basename(a.bin), "bytes": len(b), "sha256": sha256(b),
        "elf_class": "ELF64", "endian": "little", "e_type": elf["type"],
        "e_machine": elf["machine"], "dynsym_total": len(syms),
        "dynsym_named": len(named), "defined": len(defined), "undefined": len(undef),
        "defined_global_weak_unique": len(exports_def),
        "soname": dyn["SONAME"], "needed": dyn["NEEDED"],
        "rpath": ("<redacted:build-rpath len=%d>" % len(dyn["RPATH"])) if dyn["RPATH"] else None,
        "runpath": ("<redacted:build-runpath len=%d>" % len(dyn["RUNPATH"])) if dyn["RUNPATH"] else None,
        "js_proxy_classes": len(js_classes), "all_proxy_vtables": len(all_proxy),
        "js_vtables_without_members": js_vtables_no_members,
        "proxy_without_js_prefix": sorted(set(all_proxy) - set(js_classes)),
        "module_init_symbols": init_syms,
    }
    json.dump(meta, open(os.path.join(a.out, "elf_meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # TSVs
    with open(os.path.join(a.out, "dynsym_named.tsv"), "w", encoding="utf-8") as f:
        f.write("idx\tbind\ttype\tshndx\tvalue\tsize\tname\n")
        for s in syms:
            f.write("%d\t%s\t%s\t%d\t0x%x\t%d\t%s\n" % (s["idx"], BIND.get(s["bind"], str(s["bind"])), STYPE.get(s["type"], str(s["type"])), s["shndx"], s["value"], s["size"], s["name"]))
    with open(os.path.join(a.out, "exports_defined.tsv"), "w", encoding="utf-8") as f:
        f.write("family\tbind\ttype\tvalue\tsize\tname\n")
        for s in sorted(exports_def, key=lambda x: (export_family(x["name"]), x["name"])):
            f.write("%s\t%s\t%s\t0x%x\t%d\t%s\n" % (export_family(s["name"]), BIND.get(s["bind"], str(s["bind"])), STYPE.get(s["type"], str(s["type"])), s["value"], s["size"], s["name"]))
    fam = Counter(export_family(s["name"]) for s in exports_def)
    with open(os.path.join(a.out, "exports_grouped.tsv"), "w", encoding="utf-8") as f:
        f.write("family\tcount\n")
        for k, v in sorted(fam.items(), key=lambda kv: (-kv[1], kv[0])):
            f.write("%s\t%d\n" % (k, v))
    with open(os.path.join(a.out, "core_classes.tsv"), "w", encoding="utf-8") as f:
        cols = ["class", "total", "method", "method_async", "signal", "lifecycle", "other", "tpl_set_syms", "connect_member_syms", "set_proto_method_syms", "set_proto_method_async_syms", "vtable"]
        f.write("\t".join(cols) + "\n")
        for c in sorted(class_summary, key=lambda x: (-x["total"], x["class"])):
            f.write("\t".join(str(c[k]) for k in cols) + "\n")
    with open(os.path.join(a.out, "core_members.tsv"), "w", encoding="utf-8") as f:
        f.write("class\tkind\tmember\tstype\tvalue\tsize\tn_syms\tsymbol\n")
        for cls in sorted(js_classes):
            for r in class_rows[cls]:
                f.write("%s\t%s\t%s\t%s\t0x%x\t%d\t%d\t%s\n" % (cls, r["kind"], r["member"], r["stype"], r["value"], r["size"], r["n_syms"], r["symbol"]))
    with open(os.path.join(a.out, "module_map.tsv"), "w", encoding="utf-8") as f:
        f.write("class\tmodule_literal\tliteral_present\tinit_symbol\tinit_symbol_present\tcounted_in_16\n")
        for r in module_rows:
            f.write("%s\t%s\t%s\t%s\t%s\t%s\n" % (r["class"], r["module_literal"], r["literal_present"], r["init_symbol"], r["init_symbol_present"], r["counted_in_16"]))
    # strings evidence (curated, path-free)
    cls_short = [c for c, _, _ in MODULE_TABLE]
    strs_mod = sorted({s for s in strings if safe(s) and ("module_init" in s or "init_jsapi" in s or s in {x[1] for x in MODULE_TABLE} or "_proxys" in s or "_mutex" in s and s.startswith("_") and s.endswith("_mutex") and any(c.lower() in s for c in cls_short))})
    strs_err = sorted({s for s in strings if safe(s) and "should be" in s and len(s) <= 120})
    strs_cls = {c: sorted({s for s in strings if safe(s) and c in s}) for c in cls_short}
    with open(os.path.join(a.out, "strings_modules.txt"), "w", encoding="utf-8") as f:
        f.write("# printable ASCII strings >=3 chars containing module_init/init_jsapi/module literal/proxy mutex; path-bearing strings removed\n")
        for s in strs_mod: f.write(s + "\n")
    with open(os.path.join(a.out, "strings_validation.txt"), "w", encoding="utf-8") as f:
        f.write("# argument-validation strings ('should be') in the binary; path-bearing strings removed\n")
        for s in strs_err: f.write(s + "\n")
    with open(os.path.join(a.out, "strings_classes.json"), "w", encoding="utf-8") as f:
        json.dump({"counts": {c: len(v) for c, v in strs_cls.items()},
                   "logs": {c: [s for s in v if (c + "::") in s][:40] for c, v in strs_cls.items()},
                   "all_path_free_hits": {c: v[:120] for c, v in strs_cls.items()}}, f, ensure_ascii=False, indent=1)
    # verification / cross-checks
    vr = {
        "binary_sha256": sha256(b), "binary_bytes": len(b),
        "js_proxy_classes": len(js_classes), "classes": js_classes,
        "sum_members_in_16_classes": total_members,
        "per_class_totals": {c["class"]: c["total"] for c in class_summary},
        "kind_totals": {k: sum(c[k] for c in class_summary) for k in ("method", "method_async", "signal", "lifecycle", "other")},
        "method_symbol_count_sync": len([s for s in syms if re.match(r"^_ZN\d+JS[A-Za-z0-9_]+Proxy\d+[A-Za-z0-9_]+ER22JQFunctionCallbackInfo$", s["name"])]),
        "method_symbol_count_async": len([s for s in syms if re.match(r"^_ZN\d+JS[A-Za-z0-9_]+Proxy\d+[A-Za-z0-9_]+ER19JQAsyncCallbackInfo$", s["name"])]),
        "distinct_method_names_sync": len({r["member"] for c in js_classes for r in class_rows[c] if r["kind"] == "method"}),
        "classes_with_sync_method": sorted({r["class"] for c in js_classes for r in class_rows[c] if r["kind"] == "method"}),
        "classes_with_async_only": sorted({c for c in js_classes if any(r["kind"]=="method_async" for r in class_rows[c]) and not any(r["kind"]=="method" for r in class_rows[c])}),
        "other_members": {r["member"]: r["stype"] for c in js_classes for r in class_rows[c] if r["kind"] == "other"},
        "other_kind_counts": dict(Counter(r["stype"] for c in js_classes for r in class_rows[c] if r["kind"] == "other")),
        "distinct_member_names_across_16": len(union_names),
        "member_names_shared_by_multiple_classes": len(shared),
        "most_shared_names": sorted(shared.items(), key=lambda kv: (-kv[1], kv[0]))[:20],
        "all_proxy_vtables": len(all_proxy),
        "extra_proxy_classes_excluded": [c["class"] for c in extra_proxy],
        "extra_proxy_totals": {c["class"]: c["total"] for c in extra_proxy},
        "extra_proxy_members": {c["class"]: [r["member"] for r in class_rows[c["class"]]] for c in extra_proxy},
        "defined_export_families": dict(fam.most_common()),
    }
    if a.inventory:
        inv = json.load(open(a.inventory, encoding="utf-8"))
        hit = [it for it in inv.get("items", []) if it.get("p") == "etc/miniapp/jsapis/libjsapi_export_core.so"]
        vr["inventory_entry"] = hit[0] if hit else None
        vr["inventory_sha_match"] = bool(hit and hit[0].get("h") == sha256(b) and hit[0].get("s") == len(b))
    if a.methods_json:
        mj = json.load(open(a.methods_json, encoding="utf-8"))
        rec = mj.get("_system__libjsapi_export_core.so", {}).get("classes", {})
        our = {c: sorted(r["member"] for r in class_rows[c]) for c in js_classes}
        mism = []
        for c in sorted(set(our) | set(rec)):
            a1, a2 = our.get(c, []), sorted(rec.get(c, []))
            if a1 != a2: mism.append({"class": c, "only_ours": sorted(set(a1)-set(a2)), "only_methods_json": sorted(set(a2)-set(a1))})
        vr["methods_json"] = {"path_basename": os.path.basename(a.methods_json), "sha256": sha256(open(a.methods_json, "rb").read()),
                               "classes": len(rec), "sum": sum(len(v) for v in rec.values()), "mismatches": mism}
    if a.secondary:
        b2 = open(a.secondary, "rb").read()
        elf2 = parse_elf(b2); syms2 = read_dynsyms(b2, elf2["secs"])
        js2_all, allp2 = vtable_classes(syms2)
        js2 = [c for c in js2_all if any(canonical_member(s["name"], c) for s in syms2)]
        js2_no_members = sorted(set(js2_all) - set(js2))
        rows2 = []; s2 = {}
        for cls in js2:
            r, su = classify_class(cls, syms2, {s["name"] for s in syms2}); rows2.extend(r); s2[cls] = su
        with open(os.path.join(a.out, "secondary_classes.tsv"), "w", encoding="utf-8") as f:
            f.write("class\ttotal\tmethod\tmethod_async\tsignal\tlifecycle\tother\n")
            for c in sorted(s2):
                x = s2[c]; f.write("%s\t%d\t%d\t%d\t%d\t%d\t%d\n" % (c, x["total"], x["method"], x["method_async"], x["signal"], x["lifecycle"], x["other"]))
        vr["secondary"] = {"path_basename": os.path.basename(a.secondary), "sha256": sha256(b2), "bytes": len(b2),
                           "js_proxy_classes": len(js2), "sum_members": sum(x["total"] for x in s2.values()),
                           "classes": js2, "vtables_without_members": js2_no_members,
                           "class_overlap_with_core": sorted(set(js2) & set(js_classes)),
                           "per_class": {c: s2[c]["total"] for c in sorted(s2)}}
    json.dump(vr, open(os.path.join(a.out, "verify_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("sha256", meta["sha256"])
    print("dynsym named=%d defined=%d undef=%d exports_defined=%d" % (len(named), len(defined), len(undef), len(exports_def)))
    print("JS*Proxy classes=%d sum_members=%d kinds=%s" % (len(js_classes), total_members, vr["kind_totals"]))
    print("all J*Proxy vtables=%d extra=%s" % (len(all_proxy), vr["extra_proxy_classes_excluded"]))
    print("distinct member names=%d shared=%d" % (len(union_names), len(shared)))
    print("module init symbols:", init_syms)
    for c in sorted(class_summary, key=lambda x: (-x["total"], x["class"])):
        print("  %-26s total=%-3d method=%-3d async=%d signal=%-2d life=%d other=%d" % (c["class"], c["total"], c["method"], c["method_async"], c["signal"], c["lifecycle"], c["other"]))
    if a.methods_json: print("methods.json check:", vr["methods_json"]["sum"], "mismatches", len(vr["methods_json"]["mismatches"]))
    if a.secondary: print("secondary:", vr["secondary"]["js_proxy_classes"], vr["secondary"]["sum_members"])

if __name__ == "__main__":
    main()