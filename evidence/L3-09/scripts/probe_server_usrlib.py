#!/usr/bin/env python3
"""Read-only probe of <rootfs>/usr/lib.

Usage: sudo -n python3 - <rootfs_root>
Emits TSV on stdout. No files are written on the device/server.

Columns: path kind size mode sha256 link_to fmt elf_bits elf_endian elf_type
         elf_machine soname needed dynsym_total dynsym_named dynsym_def_named
         dynsym_undef_named verneed verdef has_rpath has_runpath
"""
import sys, os, stat, hashlib, struct

ROOT = sys.argv[1]
BASE = os.path.join(ROOT, "usr", "lib")

def cstr(b, sec, off):
    if not sec:
        return ""
    p = sec["offset"] + off
    if p < 0 or p >= len(b):
        return ""
    e = b.find(b"\x00", p)
    if e < 0:
        e = min(len(b), p + 256)
    return b[p:e].decode("utf-8", "replace").replace("\t", " ").replace("\n", " ")

def parse_elf(b):
    r = dict(bits=0, endian="", etype="", machine="", soname="", needed="",
             dynsym_total=0, dynsym_named=0, dynsym_def_named=0, dynsym_undef_named=0,
             verneed=0, verdef=0, rpath=0, runpath=0)
    if len(b) < 16 or b[:4] != b"\x7fELF":
        return None
    cls, ed = b[4], b[5]
    if cls not in (1, 2) or ed not in (1, 2):
        return r
    end = "<" if ed == 1 else ">"
    bits = 32 if cls == 1 else 64
    r["bits"] = bits
    r["endian"] = "le" if ed == 1 else "be"
    if bits == 64:
        if len(b) < 64:
            return r
        vals = struct.unpack_from(end + "HHIQQQIHHHHHH", b, 16)
    else:
        if len(b) < 52:
            return r
        vals = struct.unpack_from(end + "HHIIIIIHHHHHH", b, 16)
    (etype, machine, ver, entry, phoff, shoff, flags, ehsize,
     phentsize, phnum, shentsize, shnum, shstrndx) = vals
    r["etype"] = hex(etype)
    r["machine"] = str(machine)
    if shoff == 0 or shnum == 0 or shentsize < (64 if bits == 64 else 40):
        return r
    secs = []
    for i in range(min(shnum, 4096)):
        off = shoff + i * shentsize
        if off + (64 if bits == 64 else 40) > len(b):
            break
        if bits == 64:
            (sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size,
             sh_link, sh_info, sh_addralign, sh_entsize) = struct.unpack_from(end + "IIQQQQIIQQ", b, off)
        else:
            (sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size,
             sh_link, sh_info, sh_addralign, sh_entsize) = struct.unpack_from(end + "IIIIIIIIII", b, off)
        secs.append(dict(type=sh_type, offset=sh_offset, size=sh_size,
                         link=sh_link, info=sh_info, entsize=sh_entsize))
    for s in secs:
        if s["type"] == 0x6ffffffe:
            r["verneed"] = s["info"]
        elif s["type"] == 0x6ffffffd:
            r["verdef"] = s["info"]
    dynsym = next((s for s in secs if s["type"] == 11), None)
    if dynsym and dynsym["link"] < len(secs):
        ent = dynsym["entsize"] or (24 if bits == 64 else 16)
        n = dynsym["size"] // ent if ent else 0
        total = named = defn = undefn = 0
        for i in range(min(n, 200000)):
            off = dynsym["offset"] + i * ent
            if off + ent > len(b):
                break
            if bits == 64:
                st_name = struct.unpack_from(end + "I", b, off)[0]
                st_info = b[off + 4]
                st_shndx = struct.unpack_from(end + "H", b, off + 6)[0]
            else:
                st_name = struct.unpack_from(end + "I", b, off)[0]
                st_info = b[off + 12]
                st_shndx = struct.unpack_from(end + "H", b, off + 14)[0]
            total += 1
            if st_name:
                named += 1
                if st_shndx == 0:
                    undefn += 1
                else:
                    bind = st_info >> 4
                    if bind in (1, 2, 10):
                        defn += 1
        r["dynsym_total"] = total
        r["dynsym_named"] = named
        r["dynsym_def_named"] = defn
        r["dynsym_undef_named"] = undefn
    dyn = next((s for s in secs if s["type"] == 6), None)
    if dyn and dyn["link"] < len(secs):
        strsec = secs[dyn["link"]]
        ent = dyn["entsize"] or (16 if bits == 64 else 8)
        n = dyn["size"] // ent if ent else 0
        needed = []
        for i in range(min(n, 4096)):
            off = dyn["offset"] + i * ent
            if off + ent > len(b):
                break
            if bits == 64:
                tag, val = struct.unpack_from(end + "QQ", b, off)
            else:
                tag, val = struct.unpack_from(end + "II", b, off)
            if tag == 0:
                break
            if tag == 1:
                s = cstr(b, strsec, val)
                if s:
                    needed.append(s)
            elif tag == 14:
                r["soname"] = cstr(b, strsec, val)
            elif tag == 15:
                r["rpath"] = 1
            elif tag == 29:
                r["runpath"] = 1
        r["needed"] = ";".join(needed)
    return r

def classify(first):
    if not first:
        return "empty"
    if first[:4] == b"\x7fELF":
        return "elf"
    if first[:2] == b"#!":
        return "script"
    try:
        first.decode("ascii")
        printable = sum(1 for c in first if c in (9, 10, 13) or 32 <= c < 127)
        if printable >= 0.9 * len(first):
            return "text"
    except Exception:
        pass
    return "data"

COLS = ["path", "kind", "size", "mode", "sha256", "link_to", "fmt",
        "elf_bits", "elf_endian", "elf_type", "elf_machine", "soname", "needed",
        "dynsym_total", "dynsym_named", "dynsym_def_named", "dynsym_undef_named",
        "verneed", "verdef", "has_rpath", "has_runpath"]
print("#" + "\t".join(COLS))
count = 0
for dirpath, dirnames, filenames in os.walk(BASE, followlinks=False):
    dirnames.sort()
    for name in sorted(filenames) + [d for d in dirnames if os.path.islink(os.path.join(dirpath, d))]:
        full = os.path.join(dirpath, name)
        rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
        st = os.lstat(full)
        row = ["", "", str(st.st_size), "0o%o" % stat.S_IMODE(st.st_mode), "", "", "", "", "", "", "",
               "", "", "0", "0", "0", "0", "0", "0", "0", "0"]
        row[0] = rel
        if stat.S_ISLNK(st.st_mode):
            row[1] = "l"
            row[5] = os.readlink(full)
            row[6] = "symlink"
        elif stat.S_ISREG(st.st_mode):
            row[1] = "f"
            with open(full, "rb") as fh:
                b = fh.read()
            row[4] = hashlib.sha256(b).hexdigest()
            fmt = classify(b[:512])
            row[6] = fmt
            if fmt == "elf":
                m = parse_elf(b)
                if m:
                    row[7] = str(m["bits"])
                    row[8] = m["endian"]
                    row[9] = m["etype"]
                    row[10] = m["machine"]
                    row[11] = m["soname"]
                    row[12] = m["needed"]
                    row[13] = str(m["dynsym_total"])
                    row[14] = str(m["dynsym_named"])
                    row[15] = str(m["dynsym_def_named"])
                    row[16] = str(m["dynsym_undef_named"])
                    row[17] = str(m["verneed"])
                    row[18] = str(m["verdef"])
                    row[19] = str(m["rpath"])
                    row[20] = str(m["runpath"])
        else:
            continue
        count += 1
        print("\t".join(row))
sys.stderr.write("entries=%d\n" % count)
