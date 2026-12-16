#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L4-03 supplementary contract extraction for libfalcon.so (replay from local copy).
Usage: python extract_contract.py <libfalcon.so> <evidence/L3-01 dir> <out evidence/L4-03 dir>
Read-only over the binary; writes TSV/JSON tables only (no binary copied).
"""
import sys, os, json, struct, hashlib, re, collections, csv
import capstone

SO, L301, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
b = open(SO, "rb").read()
sha = hashlib.sha256(b).hexdigest()

# ---------- ELF sections / dynsym ----------
shoff = struct.unpack_from("<Q", b, 0x28)[0]
shes, shn, shstr = struct.unpack_from("<HHH", b, 0x3a)
secs = []
for i in range(shn):
    nm, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from("<IIQQQQIIQQ", b, shoff + i * shes)
    secs.append(dict(nm=nm, typ=typ, flags=flags, addr=addr, off=off, size=size, link=link))
def cstr(o):
    e = b.find(b"\x00", o, o + 400)
    return b[o:e].decode("utf-8", "replace")
so_ = secs[shstr]
for s in secs:
    s["name"] = cstr(so_["off"] + s["nm"])
dyn = [s for s in secs if s["name"] == ".dynsym"][0]
strt = secs[dyn["link"]]
syms = []
for j in range(dyn["size"] // 24):
    st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", b, dyn["off"] + j * 24)
    nm = cstr(strt["off"] + st_name) if st_name else ""
    syms.append(dict(name=nm, value=st_value, size=st_size, bind=st_info >> 4, typ=st_info & 0xf, shndx=st_shndx))
funcs = [s for s in syms if s["name"] and s["typ"] == 2 and s["shndx"] != 0 and s["size"]]

def v2o(va):
    for s in secs:
        if s["addr"] and s["typ"] != 8 and s["addr"] <= va < s["addr"] + s["size"]:
            return s["off"] + va - s["addr"]
    return None

def o2v(o):
    for s in secs:
        if s["addr"] and s["typ"] != 8 and s["off"] <= o < s["off"] + s["size"]:
            return s["addr"] + o - s["off"]
    return None

def str_at(va, need_nul=True):
    o = v2o(va)
    if o is None or o == 0:
        return None
    if need_nul and b[o - 1] != 0:
        return None
    if not (0x20 <= b[o] < 0x7f):
        return None
    e = b.find(b"\x00", o, o + 300)
    if e < 0:
        return None
    t = b[o:e].decode("utf-8", "replace")
    return t if all(32 <= ord(c) < 127 for c in t) else None

md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
md.detail = True

def decode(va, sz, need_nul=True):
    off = v2o(va)
    chunk = b[off:off + sz]
    pages = {}
    vals = {}
    out = []
    for ins in md.disasm(chunk, va):
        m = ins.mnemonic
        ops = ins.operands
        s = ins.op_str
        mm = re.match(r"^(w|x)(\d+), #(0x[0-9a-f]+|\d+)(?:, lsl #(\d+))?$", s)
        if m in ("mov", "movz", "movk") and mm:
            reg = int(mm.group(2)); imm = int(mm.group(3), 0); sh = int(mm.group(4) or 0); is64 = mm.group(1) == "x"
            cur, c64 = vals.get(reg, (0, False))
            if m == "movk":
                cur = (cur & ~(0xffff << sh)) | ((imm & 0xffff) << sh); c64 = c64 or is64
            else:
                cur = imm << sh; c64 = is64
            vals[reg] = (cur, c64)
            bs = cur.to_bytes(8 if c64 else 4, "little")
            z = bs.find(b"\x00")
            if z >= 0:
                bs = bs[:z]
            if len(bs) >= 2 and all(0x20 <= c < 0x7f for c in bs):
                out.append((ins.address, "-", "inline", bs.decode()))
            continue
        if m == "adrp":
            pages[ops[0].reg] = ops[1].imm
        elif m == "adr":
            pages.pop(ops[0].reg, None); t = ops[1].imm; st = str_at(t, need_nul)
            if st is not None:
                out.append((ins.address, hex(t), m, st))
        elif m in ("add", "adds") and len(ops) == 3 and ops[1].type == capstone.arm64.ARM64_OP_REG and ops[2].type == capstone.arm64.ARM64_OP_IMM:
            base = pages.get(ops[1].reg)
            if base is not None:
                t = base + ops[2].imm; st = str_at(t, need_nul)
                if st is not None:
                    out.append((ins.address, hex(t), m, st))
                pages.pop(ops[0].reg, None)
        elif m == "ldr" and len(ops) == 2 and ops[1].type == capstone.arm64.ARM64_OP_MEM:
            mem = ops[1].mem; base = pages.get(mem.base)
            if base is not None and mem.index == 0:
                t = base + mem.disp; st = str_at(t, need_nul)
                if st is not None:
                    out.append((ins.address, hex(t), m, st))
            pages.pop(ops[0].reg, None)
        elif m in ("bl", "b", "br", "blr", "ret", "cbz", "cbnz", "tbz", "tbnz"):
            pass
        else:
            if ops and ops[0].type == capstone.arm64.ARM64_OP_REG and m not in ("cmp", "tst", "fadd"):
                pages.pop(ops[0].reg, None)
                vals.pop(ops[0].reg, None)
    return out

def write_tsv(name, header, rows):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow(r)

# ---------- inputs from L3-01 evidence ----------
tbl = json.load(open(os.path.join(L301, "jsapi_table.json"), encoding="utf-8"))
vrep = json.load(open(os.path.join(L301, "verify_report.json"), encoding="utf-8"))
numbers = json.load(open(os.path.join(os.path.dirname(os.path.dirname(OUT)), "ydpen-atlas", "numbers.json"), encoding="utf-8")) if False else None

def find_func(sub, exact_start=None):
    c = [s for s in funcs if sub in s["name"]]
    if not c:
        return None
    return max(c, key=lambda s: s["size"])

# ---------- 1. elements ----------
elm_rows = []
elm_method_total = 0
elm_detail = []
for tag, cls, methods in tbl["elements"]:
    acc = set()
    members = set()
    for s in funcs:
        nm = s["name"]
        tok = cls.split("::")[-1]
        if not nm.startswith("_ZN") or tok not in nm or "FillTemplate" in nm or "genTemplate" in nm:
            continue
        if not nm.endswith("ER22JQFunctionCallbackInfo") and not nm.endswith("ER22JQFunctionCallbackInfoE"):
            continue
        i = nm.find(tok)
        rest = nm[i + len(tok):]
        d = 0
        while d < len(rest) and rest[d].isdigit():
            d += 1
        if d == 0:
            continue
        ln = int(rest[:d]); mname = rest[d:d + ln]
        if not rest[d + ln:].startswith("E"):
            continue
        if mname.endswith("Getter") or mname.endswith("Setter"):
            acc.add(mname[:-6])
        else:
            members.add(mname)
    # FillTemplate strings (secondary evidence of registered names)
    ft = None
    for s in funcs:
        nm = s["name"]
        if not nm.startswith("_ZN") or "FillTemplate" not in nm or "Ul" in nm:
            continue
        i = nm.find(cls)
        if i < 0:
            continue
        rest = nm[i + len(cls):]
        m = re.match(r"(\d+)FillTemplate", rest)
        if m:
            ft = s
            break
    ft_strings = []
    if ft:
        refs = decode(ft["value"], ft["size"])
        seen = []
        for pc, t, how, st in refs:
            if st not in seen:
                seen.append(st)
        ft_strings = seen
    short = [x.split(" ")[0] for x in methods]
    # cross-check: table method names must equal dynsym-derived methods/accessors
    derived = sorted(members | acc)
    tset = sorted(set(short))
    match = (derived == tset)
    status = "match" if match else ("no_out_of_line_symbols" if not derived else "DIFF:" + ",".join(sorted(set(derived) ^ set(tset))))
    elm_method_total += len(methods)
    elm_rows.append([tag, cls, len(methods), "; ".join(methods), "; ".join(sorted(acc)) or "-", ("0x%x" % ft["value"]) if ft else "-", ",".join(str(x) for x in ft_strings)[:400], status])
    elm_detail.append(dict(tag=tag, cls=cls, methods=methods, accessors=sorted(acc), dynsym_members=sorted(members), fill_template=("0x%x" % ft["value"]) if ft else None, fill_template_strings=ft_strings, dynsym_match=match))

write_tsv("elements.tsv", ["tag", "elm_api_class", "method_count", "methods_or_accessors", "accessors", "fill_template_addr", "fill_template_strings", "dynsym_crosscheck"], elm_rows)
base_methods = tbl["base_methods"]
base_row = []
bf = find_func("BaseElmApi11genTemplate")
base_strings = [st for pc, t, how, st in decode(bf["value"], bf["size"])] if bf else []
write_tsv("base_elmapi.tsv", ["methods", "count", "gen_template_addr", "gen_template_strings"], [["; ".join(base_methods), len(base_methods), ("0x%x" % bf["value"]) if bf else "-", " | ".join(dict.fromkeys(base_strings))[:500]]])


# ---------- 1b. element method symbols ----------
ems = []
for tag, cls, methods in tbl["elements"]:
    tok = cls.split("::")[-1]
    for s in funcs:
        nm = s["name"]
        if not nm.startswith("_ZN") or tok not in nm or "FillTemplate" in nm or not nm.endswith("ER22JQFunctionCallbackInfo"):
            continue
        rest = nm[nm.find(tok) + len(tok):]
        d = 0
        while d < len(rest) and rest[d].isdigit():
            d += 1
        if d == 0:
            continue
        mname = rest[d:d + int(rest[:d])]
        ems.append([tag, cls, mname, "0x%x" % s["value"], s["size"], nm])
write_tsv("element_method_symbols.tsv", ["tag", "class", "method", "addr", "size", "mangled"], ems)

# ---------- 1c. component property/attribute strings (WX layer) ----------
WX_MAP = [
    ("div", "Component", ["Component11setProperty"]),
    ("text", "WXText", ["WXText11setProperty"]),
    ("textarea", "WXTextarea", ["WXTextarea11setProperty"]),
    ("input", "WXInput", ["WXInput15parseAttributes", "WXInput11setProperty"]),
    ("img/image", "WXImage", ["WXImage11setProperty"]),
    ("image-frame", "WXImageFrame", ["WXImageFrame11setProperty"]),
    ("scroller", "WXScroller", ["WXScroller11setProperty"]),
    ("slider", "WXSlider", ["WXSlider11setProperty"]),
    ("slider", "WXExternalSlider", ["WXExternalSlider11setProperty"]),
    ("lottie", "WXLottie", ["WXLottie11setProperty"]),
    ("video", "JQuick::gst::WXGStreamer", ["WXGStreamer11setProperty"]),
]
attr_rows = []
for tag, wxcls, pats in WX_MAP:
    for pat in pats:
        for s in funcs:
            if pat not in s["name"]:
                continue
            refs = decode(s["value"], s["size"])
            strs = list(dict.fromkeys(st for pc, t, how, st in refs))
            attr_rows.append([tag, wxcls, s["name"], "0x%x" % s["value"], s["size"], "; ".join(strs)])
write_tsv("element_attrs.tsv", ["elm_tag", "wx_component", "source", "addr", "size", "raw_strings"], attr_rows)

# ---------- 2. events ----------
EVENTS = vrep["events"]["names"]
ev_txt = open(os.path.join(L301, "refs_events.txt"), encoding="utf-8-sig").read()
blocks = re.split(r"^### ", ev_txt, flags=re.M)[1:]
ev_by_src = []
for blk in blocks:
    lines = blk.splitlines()
    head = lines[0]
    m = re.match(r"(\S+)\s+(0x[0-9a-f]+)\s+size=(\d+)", head)
    nm, va, sz = m.group(1), m.group(2), int(m.group(3))
    strs = re.findall(r"'([^']+)'", "\n".join(lines[1:]))
    ev_by_src.append((nm, va, strs))
event_rows = []
src_for_event = collections.OrderedDict()
for nm, va, strs in ev_by_src:
    for st in strs:
        if st in EVENTS and st != "load":
            src_for_event.setdefault(st, []).append((nm, va))
# load: inline decode in WXImage::onLoad
wl = find_func("WXImage6onLoad")
wl_inline = [st for pc, t, how, st in decode(wl["value"], wl["size"]) if how == "inline"]
load_ok = "load" in wl_inline
if load_ok:
    src_for_event.setdefault("load", []).append((wl["name"], "0x%x" % wl["value"]))
ondd = sorted(set(s["name"] for s in funcs if "onAddEvent" in s["name"]))
for ev in EVENTS:
    srcs = src_for_event.get(ev, [])
    uniq = []
    for n, v in srcs:
        if (n, v) not in uniq:
            uniq.append((n, v))
    event_rows.append([ev, len(uniq), " | ".join("0x%s %s" % (v.replace("0x", ""), n) for n, v in uniq)])
write_tsv("events.tsv", ["event", "source_count", "sources"], event_rows)
write_tsv("event_sources.tsv", ["symbol", "addr", "all_string_refs"], [[nm, va, "; ".join(dict.fromkeys(strs))] for nm, va, strs in ev_by_src])

# ---------- 3. style keys ----------
css = find_func("CSSStyleParserC1")
parse_methods = set()
for s in funcs:
    nm = s["name"]
    if nm.startswith("_ZN6JQuick14CSSStyleParser") and s["typ"] == 2:
        rest = nm[len("_ZN6JQuick14CSSStyleParser"):]
        j = 0
        while j < len(rest) and rest[j].isdigit():
            j += 1
        if j == 0:
            continue
        ln = int(rest[:j]); name = rest[j:j + ln]; sig = rest[j + ln:]
        if name.startswith("parse") and name != "parse" and sig.startswith("EPNS_9Component"):
            parse_methods.add(name)
derived = sorted(pm[5].lower() + pm[6:] for pm in parse_methods)
refs = decode(css["value"], css["size"], need_nul=False)
ro_addr = {}
for pc, t, how, st in refs:
    if how != "inline" and st in derived and st not in ro_addr:
        ro_addr[st] = t
inline_all = [st for pc, t, how, st in decode(css["value"], css["size"]) if how == "inline"]
inline_keys = [k for k in derived if k not in ro_addr and k in inline_all]
unmapped_keys = [k for k in derived if k not in ro_addr and k not in inline_keys]
VISUAL = {"opacity", "visibility", "overflow", "backgroundColor", "backgroundImage", "backgroundRepeat", "backgroundPosition", "backgroundSize", "boxShadow", "transform", "transformOrigin"}
LAYOUT = {"display", "position", "top", "left", "right", "bottom", "zIndex", "width", "height", "minWidth", "maxWidth", "minHeight", "maxHeight", "flex", "flexGrow", "flexShrink", "flexBasis", "flexDirection", "flexWrap", "justifyContent", "alignItems", "alignContent", "alignSelf", "aspectRatio", "gap", "rowGap", "columnGap"}
def classify(k):
    if k.startswith("margin"):
        return "margin"
    if k.startswith("padding"):
        return "padding"
    if k.startswith("border"):
        return "border"
    if k in VISUAL:
        return "visual"
    if k in LAYOUT:
        return "layout"
    return "UNCLASSIFIED"
style_rows = []
for k in derived:
    origin = "rodata" if k in ro_addr else ("inline" if k in inline_keys else "UNMAPPED")
    style_rows.append([k, classify(k), origin, ro_addr.get(k, "-")])
write_tsv("style_keys.tsv", ["key", "category", "origin", "rodata_addr"], style_rows)
style_cat = collections.Counter(r[1] for r in style_rows)

# ---------- 4. colors ----------
CSS_COLORS = """aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen""".split()
gc = find_func("JQuick8getColor")
gc_refs = decode(gc["value"], gc["size"], need_nul=True)
gc_ref_map = {}
for pc, t, how, st in gc_refs:
    if how != "inline" and st not in gc_ref_map:
        gc_ref_map[st] = t
gc_inline = set(st for pc, t, how, st in decode(gc["value"], gc["size"]) if how == "inline")
color_rows = []
for i, c in enumerate(CSS_COLORS):
    pat = b"\x00" + c.encode() + b"\x00"
    o = b.find(pat)
    addr = ("0x%x" % o2v(o + 1)) if o >= 0 and o2v(o + 1) is not None else "-"
    if c in gc_ref_map:
        mp = "ref"
    elif c in gc_inline:
        mp = "inline"
    else:
        mp = "unmapped"
    color_rows.append([i + 1, c, addr, mp, gc_ref_map.get(c, "-")])
transparent = ("transparent" in gc_ref_map) or ("transparent" in gc_inline)
write_tsv("colors.tsv", ["idx", "color", "rodata_addr", "getcolor_mapping", "getcolor_ref_target"], color_rows)
color_counts = collections.Counter(r[3] for r in color_rows)

# ---------- 5. JS API groups (derived from L3-01 jsapi_table.json) ----------
api_rows = []
for g, members in tbl["groups"]:
    api_rows.append(["global_object", g, len(members), "; ".join(members)])
for tag, cls, members in tbl["elements"]:
    api_rows.append(["element:" + tag, cls, len(members), "; ".join(members)])
api_rows.append(["element:base", "BaseElmApi", len(base_methods), "; ".join(base_methods)])
api_rows.append(["canvas", "JSCanvasContext", len(tbl["canvas"]) + 1, "; ".join(tbl["canvas"]) + "; addColorStop"])
for mod, members in tbl["jq"]:
    api_rows.append(["jq:" + mod, mod, len(members), "; ".join(members)])
write_tsv("api_groups.tsv", ["layer", "group", "count", "members"], api_rows)

g_total = sum(len(v) for _, v in tbl["groups"])
e_total = sum(len(v) for _, _, v in tbl["elements"])
c_total = len(tbl["canvas"]) + 1
j_total = sum(len(v) for _, v in tbl["jq"])
jsapi = dict(groups=g_total, elements=e_total + len(base_methods), base=len(base_methods), element_specific=e_total, canvas=c_total, jq=j_total, total=g_total + e_total + len(base_methods) + c_total + j_total)

# ---------- 6. key symbols ----------
SYM_PATTERNS = ["Vue14_initElmApiCls", "VideoElmApiRegister", "CSSStyleParserC1Ev", "getColorERK", "WXImage6onLoad", "Component10onAddEvent", "WXScroller15fireScrollEvent", "WXScroller13onScrollStart", "WXScroller12onScrollStop", "WXScroller13scrollToUpper", "WXScroller13onScrollToEnd", "WXScroller13scrollToLower", "WRoot10viewAppear", "WRoot13viewDisappear", "WXInput10onAddEvent", "WXExternalSlider10onAddEvent", "WXText10onAddEvent", "WXSlider10onAddEvent", "WXRichText10onAddEvent", "Component9fireEvent", "JSBridge9fireEvent", "Vue9fireEvent", "JSCanvasContext19createCanvasContext", "register_jq_jsapi", "Vue14_initModuleCls", "ServiceProvider11sendCommand", "ServiceProvider21linkToPointAsProvider", "ServiceProvider11unlinkDLink", "installJSEnvironment", "register_sp_jsapi", "register_http_jsapi", "JSNavigator4init", "JSApi4init", "Vue12createElmApi", "Vue12getElmApiCls", "JSTimer4init", "JSTimerExtend4init", "Vue14_initElmApiCls", "installServiceAPI", "Vue6OnCtor", "Vue7_initJSE", "JQuick12init_runtime", "init_falcon_core", "ElmApiHolder7resolve", "VNode18_getOrCreateElmApi"]
sym_rows = []
for pat in SYM_PATTERNS:
    cands = [s for s in funcs if pat in s["name"]]
    if cands:
        s = max(cands, key=lambda x: x["size"])
        sym_rows.append([pat, s["name"], "0x%x" % s["value"], s["size"]])
    else:
        sym_rows.append([pat, "NOT_FOUND", "-", 0])
write_tsv("contract_symbols.tsv", ["pattern", "symbol", "addr", "size"], sym_rows)

# ---------- 7. summary + checks ----------
summary = {
  "binary": {"sha256": sha, "size": len(b)},
  "elements": {"count": len(tbl["elements"]), "tags": [t for t, _, _ in tbl["elements"]],
               "element_specific_methods": sum(len(m) for _, _, m in tbl["elements"]),
               "base_methods": len(base_methods), "total_methods": elm_method_total + len(base_methods),
               "dynsym_crosscheck_matched": [d["cls"] for d in elm_detail if d["dynsym_match"]],
               "dynsym_no_out_of_line": [d["cls"] for d in elm_detail if not d["dynsym_match"] and not d["dynsym_members"] and not d["accessors"]],
               "dynsym_mismatch": [d["cls"] for d in elm_detail if not d["dynsym_match"] and (d["dynsym_members"] or d["accessors"])],
               "onAddEvent_overrides": [n for n in ondd]},
  "events": {"count": len(EVENTS), "names": EVENTS, "load_inline_decoded": load_ok,
             "functions_with_refs": len(ev_by_src), "unmapped_events": [e for e in EVENTS if e not in src_for_event]},
  "style_keys": {"total": len(derived), "rodata": len(ro_addr), "inline": len(inline_keys), "inline_keys": sorted(inline_keys),
                 "parse_methods": len(parse_methods), "unmapped": unmapped_keys, "categories": dict(style_cat),
                 "rodata_65_plus_inline_8": len(ro_addr) + len(inline_keys)},
  "colors": {"css_standard": len(CSS_COLORS), "present_nul_bounded": sum(1 for r in color_rows if r[2] != "-"),
             "mapped": color_counts.get("ref", 0) + color_counts.get("inline", 0), "via_refs": color_counts.get("ref", 0),
             "via_inline": color_counts.get("inline", 0), "unmapped": [r[1] for r in color_rows if r[3] == "unmapped"],
             "transparent_mapped": transparent},
  "jsapi": jsapi,
  "numbers_check": {},
  "tools": {"python": sys.version.split()[0], "capstone": capstone.__version__}
}
# compare with numbers.json (read-only)
nums_path = os.path.join(os.path.dirname(os.path.dirname(OUT)), "numbers.json")
if os.path.exists(nums_path):
    nj = json.load(open(nums_path, encoding="utf-8"))
    def val(k):
        v = nj.get("numbers", nj).get(k)
        return v.get("value") if isinstance(v, dict) else v
    checks = {
      "falcon_elements": (val("falcon_elements"), summary["elements"]["count"]),
      "falcon_events": (val("falcon_events"), summary["events"]["count"]),
      "falcon_jsapi": (val("falcon_jsapi"), jsapi["total"]),
      "falcon_style_keys": (val("falcon_style_keys"), summary["style_keys"]["total"]),
      "falcon_named_colors": (val("falcon_named_colors"), summary["colors"]["present_nul_bounded"]),
    }
    summary["numbers_check"] = {k: {"numbers_json": a, "recomputed": c, "equal": a == c} for k, (a, c) in checks.items()}
json.dump(summary, open(os.path.join(OUT, "contract_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(elm_detail, open(os.path.join(OUT, "elements_detail.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("sha256", sha, "size", len(b), "capstone", capstone.__version__)
print("elements", summary["elements"]["count"], "element_specific", summary["elements"]["element_specific_methods"], "base", len(base_methods), "total", summary["elements"]["total_methods"], "matched", len(summary["elements"]["dynsym_crosscheck_matched"]), "no_out_of_line", summary["elements"]["dynsym_no_out_of_line"], "mismatch", summary["elements"]["dynsym_mismatch"])
print("events", summary["events"]["count"], "load_inline", load_ok, "unmapped", summary["events"]["unmapped_events"])
print("style", summary["style_keys"]["total"], "rodata", summary["style_keys"]["rodata"], "inline", summary["style_keys"]["inline"], "parse_methods", summary["style_keys"]["parse_methods"], "unmapped", unmapped_keys, "cats", dict(style_cat))
print("styles rodata targets", {k: ro_addr.get(k) for k in ("paddingTop", "paddingRight", "paddingBottom", "top", "right", "bottom")})
print("colors present", summary["colors"]["present_nul_bounded"], "mapped", summary["colors"]["mapped"], "refs", summary["colors"]["via_refs"], "inline", summary["colors"]["via_inline"], "unmapped", summary["colors"]["unmapped"], "transparent", transparent)
print("jsapi", jsapi)
print("numbers", summary["numbers_check"])
print("onAddEvent overrides", len(ondd))
