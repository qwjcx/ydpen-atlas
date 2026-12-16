#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recompute the numeric claims of docs/L3-01-libfalcon.md from raw libfalcon.so.
Usage: python verify_counts.py <libfalcon.so> <evidence/L3-01 dir> [--vendor <capstone parent dir>]
Inputs in <dir>: elf_meta.json, string_refs.json, refs_events.txt, refs_canvas.txt, refs_getcolor.txt, jsapi_table.json
capstone 5.0.7 (vendored in this workspace at sub_falcon/_vendor) is used for inline MOVZ/MOVK string decoding.
"""
import sys, os, json, struct, hashlib, re, collections

CSS_COLORS = """aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen""".split()

EVENTS = ["click","longpress","touchstart","touchmove","touchend","touchcancel","keydown","keyup","input","confirm","focus","blur","changing","change","itemclick","animationEnd","scroll","scrollstart","scrollend","scrolltoupper","scrolltolower","viewappear","viewdisappear"]

def main():
    so, outdir = sys.argv[1], sys.argv[2]
    vendor = None
    if "--vendor" in sys.argv: vendor = sys.argv[sys.argv.index("--vendor")+1]
    if vendor: sys.path.insert(0, vendor)
    b = open(so, "rb").read()
    rep = {"sha256": hashlib.sha256(b).hexdigest(), "size": len(b)}
    meta = json.load(open(os.path.join(outdir, "elf_meta.json"), encoding="utf-8"))
    rep["dynsym"] = meta["dynsym"]
    shoff = struct.unpack_from("<Q", b, 0x28)[0]; shes, shn, shstr = struct.unpack_from("<HHH", b, 0x3a)
    secs = []
    for i in range(shn):
        nm,typ,flags,addr,off,size,link,info,align,entsize = struct.unpack_from("<IIQQQQIIQQ", b, shoff+i*shes)
        secs.append(dict(nm=nm,typ=typ,addr=addr,off=off,size=size,link=link))
    so_ = secs[shstr]
    for s in secs:
        e = b.find(b"\x00", so_["off"]+s["nm"]); s["name"] = b[so_["off"]+s["nm"]:e].decode()
    def v2o(va):
        for s in secs:
            if s["addr"] and s["typ"] != 8 and s["addr"] <= va < s["addr"]+s["size"]: return s["off"]+va-s["addr"]
        return None
    def boundary(va):
        o = v2o(va)
        if o is None or o == 0: return False
        c = b[o-1]
        return not (48 <= c <= 57 or 65 <= c <= 90 or 97 <= c <= 122 or c == 95 or c == 45 and False)
    dyn = [s for s in secs if s["name"] == ".dynsym"][0]; strt = secs[dyn["link"]]
    allsym = []
    for j in range(dyn["size"]//24):
        st_name,st_info,st_other,st_shndx,st_value,st_size = struct.unpack_from("<IBBHQQ", b, dyn["off"]+j*24)
        e = b.find(b"\x00", strt["off"]+st_name)
        nm = b[strt["off"]+st_name:e].decode("utf-8","replace") if st_name else ""
        allsym.append((nm, st_info&0xf, st_shndx, st_value, st_size))
    named = [s for s in allsym if s[0]]
    rep["dynsym_recount"] = dict(entries=len(allsym), named=len(named), defined=sum(1 for s in named if s[2]!=0), undefined=sum(1 for s in named if s[2]==0))
    refs = json.load(open(os.path.join(outdir, "string_refs.json"), encoding="utf-8"))
    def key(sub): return [k for k in refs if sub in k][0]
    def boundary_strings(sub):
        out = []
        for pc,tgt,how,s in refs[key(sub)]:
            if boundary(int(tgt,16)) and s not in out: out.append(s)
        return out
    try:
        import capstone
    except Exception as e:
        capstone = None; rep["capstone"] = "missing: %s" % e
    def inline_strings(va, sz):
        if capstone is None: return []
        md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM); md.detail = True
        vals = {}; complete = []
        for ins in md.disasm(b[va:va+sz], va):
            m = ins.mnemonic; ops = ins.operands; s = ins.op_str
            mm = re.match(r"^(w|x)(\d+), #(0x[0-9a-f]+|\d+)(?:, lsl #(\d+))?$", s)
            if m in ("mov","movz","movk") and mm:
                reg = int(mm.group(2)); imm = int(mm.group(3),0); sh = int(mm.group(4) or 0); is64 = mm.group(1)=="x"
                cur,c64 = vals.get(reg,(0,False))
                if m == "movk": cur = (cur & ~(0xffff<<sh)) | ((imm & 0xffff)<<sh); c64 = c64 or is64
                else: cur = imm<<sh; c64 = is64
                vals[reg] = (cur,c64)
                bs = cur.to_bytes(8 if c64 else 4, "little")
                z = bs.find(b"\x00")
                if z >= 0: bs = bs[:z]
                if len(bs) >= 2 and all(0x20 <= c < 0x7f for c in bs): complete.append(bs.decode())
            else:
                if ops and ops[0].type == capstone.arm64.ARM64_OP_REG: vals.pop(ops[0].reg, None)
        return complete
    def find_func(sub):
        cands = [s for s in allsym if sub in s[0] and s[1] == 2 and s[2] != 0 and s[4]]
        if not cands: return None
        nm,ty,sh,va,sz = max(cands, key=lambda s: s[4])
        return va, sz, nm
    rep["exports"] = dict(named=len(named), defined=rep["dynsym_recount"]["defined"], undefined=rep["dynsym_recount"]["undefined"], mangled=sum(1 for s in named if s[0].startswith("_Z")))
    # elements
    elm_classes = [s for s in boundary_strings("_initElmApiCls") if s.endswith("ElmApi")]
    elm_classes += [s for s in boundary_strings("VideoElmApiRegister") if s.endswith("ElmApi") and s not in elm_classes]
    rep["nvue_elements"] = dict(classes=sorted(elm_classes), count=len(elm_classes))
    # events
    evtxt = open(os.path.join(outdir,"refs_events.txt"), encoding="utf-8-sig").read()
    missing = [e for e in EVENTS if ("%s" % e) not in evtxt]
    va,sz,nm = find_func("WXImage6onLoad")
    load_inline = "load" in (inline_strings(va, sz) if capstone else [])
    rep["events"] = dict(count=len(EVENTS)+(1 if load_inline else 0), names=EVENTS+["load"], missing_in_refs=missing, load_inline=load_inline)
    # style keys
    ro = boundary_strings("CSSStyleParserC1")
    va,sz,nm = find_func("CSSStyleParserC1")
    inl_all = inline_strings(va, sz) if capstone else []
    parse_methods = set()
    for nm,ty,sh,v_,sz_ in allsym:
        if nm.startswith("_ZN6JQuick14CSSStyleParser") and ty == 2 and sh != 0:
            s = nm[len("_ZN6JQuick14CSSStyleParser"):]; j = 0
            while j < len(s) and s[j].isdigit(): j += 1
            if j == 0: continue
            ln = int(s[:j]); name = s[j:j+ln]; sig = s[j+ln:]
            if name.startswith("parse") and name != "parse" and sig.startswith("EPNS_9Component"): parse_methods.add(name)
    derived = sorted(pm[5][0].lower()+pm[6:] for pm in parse_methods)
    inline_keys = [k for k in derived if k not in ro and k in inl_all]
    unknown = [k for k in derived if k not in ro and k not in inl_all]
    rep["style_keys"] = dict(rodata=len(ro), inline=len(inline_keys), total=len(derived), parse_methods=len(parse_methods), inline_keys=inline_keys, not_mapped=unknown, keys=derived)
    # colors
    va,sz,nm = find_func("JQuick8getColor")
    cs_txt = open(os.path.join(outdir,"refs_getcolor.txt"), encoding="utf-8-sig").read()
    ref_colors = set(re.findall(r"\x27([a-z]+)\x27", cs_txt))
    inl_colors = set(inline_strings(va, sz)) if capstone else set()
    present = [c for c in CSS_COLORS if ((b"\x00"+c.encode()+b"\x00") in b)]
    mapped = [c for c in CSS_COLORS if c in ref_colors or c in inl_colors]
    rep["colors"] = dict(standard_list=len(CSS_COLORS), nul_bounded_present=len(present), mapped_via_getcolor=len(mapped), via_refs=sum(1 for c in CSS_COLORS if c in ref_colors), via_inline=sum(1 for c in CSS_COLORS if c in inl_colors and c not in ref_colors), unmapped=[c for c in CSS_COLORS if c not in mapped], transparent=("transparent" in ref_colors or "transparent" in inl_colors))
    # canvas
    cs_canvas = open(os.path.join(outdir,"refs_canvas.txt"), encoding="utf-8-sig").read()
    seen = []
    for m in re.findall(r"\x27([A-Za-z]+)\x27", cs_canvas):
        if m not in seen: seen.append(m)
    rep["canvas"] = dict(createCanvasContext_members=len(seen), addColorStop=(b"addColorStop\x00" in b), api_total=len(seen)+(1 if b"addColorStop\x00" in b else 0))
    # jq modules
    jqmods = boundary_strings("register_jq_jsapi")
    rep["jq_modules"] = dict(names=jqmods, count=len(jqmods))
    # JS API table arithmetic
    tbl = json.load(open(os.path.join(outdir,"jsapi_table.json"), encoding="utf-8"))
    groups_total = sum(len(v) for _,v in tbl["groups"])
    elm_total = sum(len(v) for _,_,v in tbl["elements"]) + len(tbl["base_methods"])
    canvas_total = len(tbl["canvas"]) + 1
    jq_total = sum(len(v) for _,v in tbl["jq"])
    rep["jsapi"] = dict(groups=groups_total, elements=elm_total, canvas=canvas_total, jq=jq_total, total=groups_total+elm_total+canvas_total+jq_total)
    json.dump(rep, open(os.path.join(outdir,"verify_report.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=1)
    def p(*a): print(*a)
    p("sha256", rep["sha256"], "size", rep["size"])
    p("dynsym recount", rep["dynsym_recount"])
    p("nvue elements", rep["nvue_elements"]["count"], rep["nvue_elements"]["classes"])
    p("events", rep["events"]["count"], "missing_in_refs", missing, "load_inline", load_inline)
    p("style keys rodata", len(ro), "+ inline", len(inline_keys), "= derived", len(derived), "parse_methods", len(parse_methods), "not_mapped", unknown)
    p("inline keys", inline_keys)
    p("colors present", len(present), "mapped", len(mapped), "via_refs", rep["colors"]["via_refs"], "via_inline", rep["colors"]["via_inline"], "unmapped", rep["colors"]["unmapped"], "transparent", rep["colors"]["transparent"])
    p("canvas", rep["canvas"])
    p("jq modules", rep["jq_modules"]["count"], rep["jq_modules"]["names"])
    p("jsapi", rep["jsapi"])
if __name__ == "__main__": main()