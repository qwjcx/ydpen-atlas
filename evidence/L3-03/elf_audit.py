#!/usr/bin/env python3
"""L3-03 ELF audit: dynamic metadata, exports, imports, cross-library symbol edges.
Input: .so files in _work (rootfs-relative names only in outputs)."""
import os, sys, json, hashlib, struct, re, collections

WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_work")
OUT = os.path.dirname(os.path.abspath(__file__))

DT_NEEDED, DT_SONAME, DT_RPATH, DT_RUNPATH, DT_FLAGS, DT_FLAGS_1 = 1, 14, 15, 29, 30, 0x6ffffffb
SHT_DYNSYM = 11
STB = {0:"LOCAL",1:"GLOBAL",2:"WEAK"}
STT = {0:"NOTYPE",1:"OBJECT",2:"FUNC",3:"SECTION",4:"FILE",5:"COMMON",6:"TLS",10:"GNU_IFUNC"}

def u(fmt, b, off):
    return struct.unpack_from(fmt, b, off)

def parse_elf(path):
    b = open(path, "rb").read()
    h = {}
    h["sha256"] = hashlib.sha256(b).hexdigest()
    h["size"] = len(b)
    e_ident = b[:16]
    h["class"] = {1:"ELF32",2:"ELF64"}.get(e_ident[4], str(e_ident[4]))
    h["data"] = {1:"LE",2:"BE"}.get(e_ident[5], "?")
    e_type, e_machine, e_version, e_entry, e_phoff, e_shoff, e_flags, e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = u("<HHIQQQIHHHHHH", b, 16)
    h.update(e_type=e_type, machine=e_machine, entry=e_entry, phnum=e_phnum, shnum=e_shnum, flags=e_flags)
    shs = []
    for i in range(e_shnum):
        off = e_shoff + i*e_shentsize
        name, typ, flags, addr, offset, size, link, info, align, entsize = u("<IIQQQQIIQQ", b, off)
        shs.append(dict(name=name,typ=typ,flags=flags,addr=addr,offset=offset,size=size,link=link,info=info,align=align,entsize=entsize))
    shstr = shs[e_shstrndx]
    def cstr(off, base):
        end = b.find(b"\x00", base+off)
        return b[base+off:end].decode("utf-8", "replace")
    base = shstr["offset"]
    for s in shs:
        s["sname"] = cstr(s["name"], base)
    h["sections"] = [{"name":s["sname"],"addr":s["addr"],"size":s["size"]} for s in shs]
    dynsym = next((s for s in shs if s["typ"]==SHT_DYNSYM), None)
    dynstr = shs[dynsym["link"]] if dynsym else None
    dyn = next((s for s in shs if s["sname"]==".dynamic"), None)
    needed, soname, rpath, runpath = [], None, None, None
    flags, flags1 = None, None
    if dyn:
        for off in range(dyn["offset"], dyn["offset"]+dyn["size"], 16):
            tag, val = u("<qQ", b, off)
            if tag == 0: break
            if tag == DT_NEEDED: needed.append(cstr(val, dynstr["offset"]))
            elif tag == DT_SONAME: soname = cstr(val, dynstr["offset"])
            elif tag == DT_RPATH: rpath = cstr(val, dynstr["offset"])
            elif tag == DT_RUNPATH: runpath = cstr(val, dynstr["offset"])
            elif tag == DT_FLAGS: flags = val
            elif tag == DT_FLAGS_1: flags1 = val
    h.update(soname=soname, needed=needed, rpath_present=rpath is not None, runpath_present=runpath is not None,
             dt_flags=flags, dt_flags_1=flags1)
    syms = []
    if dynsym:
        n = dynsym["size"] // 24
        for i in range(n):
            off = dynsym["offset"] + i*24
            st_name, st_info, st_other, st_shndx, st_value, st_size = u("<IBBHQQ", b, off)
            if not st_name: continue
            nm = cstr(st_name, dynstr["offset"])
            syms.append(dict(name=nm, bind=STB.get(st_info>>4, str(st_info>>4)), type=STT.get(st_info&0xf, str(st_info&0xf)),
                             shndx=st_shndx, value=st_value, size=st_size))
    h["dynsym_total"] = len(syms)
    h["dynsym_defined"] = [s for s in syms if s["shndx"] != 0]
    h["dynsym_undef"] = [s for s in syms if s["shndx"] == 0]
    return h, b

def demangle(nm):
    # Minimal Itanium demangler: enough to recover namespace::class::method for grouping.
    if not nm.startswith("_Z"): return nm
    s = nm
    i = 2
    if i < len(s) and s[i] == "N":
        i += 1
        # optional CV/ref qualifiers on member functions
        parts = []
        while i < len(s) and s[i] != "E":
            c = s[i]
            if c in "KVrO":
                i += 1; continue
            if c.isdigit():
                j = i
                while j < len(s) and s[j].isdigit(): j += 1
                ln = int(s[i:j]); part = s[j:j+ln]
                parts.append(part); i = j + ln
            elif c == "S":
                # substitution: skip code digits/underscore
                j = i+1
                if j < len(s) and s[j] == "_": j += 1
                while j < len(s) and s[j].isdigit(): j += 1
                parts.append("{S}"); i = j
            elif c == "B":
                parts.append("{abi}"); i += 1
            else:
                break
        name = "::".join(parts)
        rest = s[i+1:] if i < len(s) and s[i]=="E" else s[i:]
        rest = re.sub(r"^[A-Za-z0-9_]*", "", rest, count=0)
        return name + ("(...)" if rest else "") if name else nm
    return nm

def group_of(nm):
    if nm.startswith("_Z"):
        d = demangle(nm)
        return d.split("(")[0] or "(anon)"
    return "(C)"

libs = sorted(f for f in os.listdir(WORK) if f.endswith(".so"))
meta = {}
all_exports = []
for f in libs:
    h, b = parse_elf(os.path.join(WORK, f))
    meta[f] = {k:v for k,v in h.items() if k not in ("dynsym_defined","dynsym_undef")}
    for s in h["dynsym_defined"]:
        all_exports.append(dict(lib=f, name=s["name"], demangled=demangle(s["name"]), group=group_of(s["name"]), type=s["type"], bind=s["bind"], size=s["size"], value=s["value"]))
    meta[f]["exports_named"] = len(h["dynsym_defined"])
    meta[f]["imports_named"] = len(h["dynsym_undef"])
    meta[f]["exports_func"] = sum(1 for s in h["dynsym_defined"] if s["type"]=="FUNC")
    meta[f]["exports_object"] = sum(1 for s in h["dynsym_defined"] if s["type"]=="OBJECT")
    meta[f]["imports_func"] = sum(1 for s in h["dynsym_undef"] if s["type"]=="FUNC")

with open(os.path.join(OUT, "elf_meta.json"), "w", encoding="utf-8") as fh:
    json.dump(meta, fh, ensure_ascii=False, indent=1)

# exports TSV
with open(os.path.join(OUT, "exports_all.tsv"), "w", encoding="utf-8", newline="") as fh:
    fh.write("lib\tgroup\tsymbol\tdemangled\ttype\tbind\tsize\tvalue\n")
    for e in all_exports:
        fh.write("\t".join(str(x) for x in [e["lib"], e["group"], e["name"], e["demangled"], e["type"], e["bind"], e["size"], hex(e["value"])]) + "\n")

# imports TSV (per lib, undefined dynsym)
with open(os.path.join(OUT, "imports_all.tsv"), "w", encoding="utf-8", newline="") as fh:
    fh.write("lib\tsymbol\tdemangled\ttype\tbind\n")
    for f in libs:
        h = parse_elf(os.path.join(WORK, f))[0]
        for s in h["dynsym_undef"]:
            fh.write("\t".join([f, s["name"], demangle(s["name"]), s["type"], s["bind"]]) + "\n")

# library-level defined/index for cross edges
defined = collections.defaultdict(set)
for e in all_exports:
    defined[e["name"]].add(e["lib"])
edges = collections.defaultdict(lambda: collections.defaultdict(list))  # consumer -> provider -> [sym]
for f in libs:
    h = parse_elf(os.path.join(WORK, f))[0]
    for s in h["dynsym_undef"]:
        for prov in defined.get(s["name"], []):
            if prov != f:
                edges[f][prov].append(s["name"])
edge_rows = []
for c in sorted(edges):
    for p in sorted(edges[c]):
        edge_rows.append((c, p, len(edges[c][p]), sorted(set(edges[c][p]))))
with open(os.path.join(OUT, "sym_edges.json"), "w", encoding="utf-8") as fh:
    json.dump([{"consumer":c,"provider":p,"count":n,"symbols":syms} for c,p,n,syms in edge_rows], fh, ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "sym_edges.tsv"), "w", encoding="utf-8", newline="") as fh:
    fh.write("consumer\tprovider\tcount\tsymbols\n")
    for c,p,n,syms in edge_rows:
        fh.write(f"{c}\t{p}\t{n}\t{','.join(syms)}\n")

print("libs:", len(libs))
for f in libs:
    m = meta[f]
    print(f"{f}\t{m['size']}\t{m['sha256'][:12]}\tSONAME={m['soname']}\tNEEDED={','.join(m['needed'])}\texp={m['exports_named']}\timp={m['imports_named']}")
