#!/usr/bin/env python3
"""Read-only DT_NEEDED scan of ELF files outside usr/lib.

Usage: sudo -n python3 - <rootfs_root>
Emits TSV: path, soname, needed (semicolon separated). Uses partial reads only.
"""
import sys, os, stat, struct

ROOT = sys.argv[1]
SKIP = os.path.join(ROOT, "usr", "lib")

def cstr(b, off):
    if off < 0 or off >= len(b):
        return ""
    e = b.find(b"\x00", off)
    if e < 0:
        e = min(len(b), off + 256)
    return b[off:e].decode("utf-8", "replace").replace("\t", " ").replace("\n", " ")

def parse(full):
    with open(full, "rb") as f:
        head = f.read(64)
        if len(head) < 52 or head[:4] != b"\x7fELF":
            return None
        cls, ed = head[4], head[5]
        if cls not in (1, 2) or ed not in (1, 2):
            return None
        end = "<" if ed == 1 else ">"
        if cls == 2:
            if len(head) < 64:
                return None
            (shoff, _flags, _ehsize, _phentsize, _phnum, shentsize, shnum, shstrndx) = struct.unpack_from(end + "QIHHHHHH", head, 0x28)
            shfmt, shlen = end + "IIQQQQIIQQ", 64
            dynfmt, dlen = end + "QQ", 16
        else:
            shoff = struct.unpack_from(end + "I", head, 0x20)[0]
            (shentsize, shnum, shstrndx) = struct.unpack_from(end + "HHH", head, 0x2E)
            shfmt, shlen = end + "IIIIIIIIII", 40
            dynfmt, dlen = end + "II", 8
        if shoff == 0 or shnum == 0 or shnum > 4096 or shentsize < shlen:
            return None
        f.seek(shoff)
        tab = f.read(shentsize * shnum)
        if len(tab) < shentsize * shnum:
            return None
        secs = []
        for i in range(shnum):
            v = struct.unpack_from(shfmt, tab, i * shentsize)
            secs.append(dict(type=v[1], offset=v[4], size=v[5], link=v[6], entsize=v[9]))
        dyn = next((s for s in secs if s["type"] == 6), None)
        if not dyn or dyn["link"] >= len(secs):
            return None
        strsec = secs[dyn["link"]]
        f.seek(dyn["offset"])
        db = f.read(min(dyn["size"], 65536))
        f.seek(strsec["offset"])
        sb = f.read(min(strsec["size"], 4 * 1024 * 1024))
        ent = dyn["entsize"] or dlen
        if ent < dlen:
            return None
        soname = ""
        needed = []
        for i in range(min(len(db) // ent, 4096)):
            if cls == 2:
                tag, val = struct.unpack_from(end + "QQ", db, i * ent)
            else:
                tag, val = struct.unpack_from(end + "II", db, i * ent)
            if tag == 0:
                break
            if tag == 1:
                s = cstr(sb, val)
                if s:
                    needed.append(s)
            elif tag == 14:
                soname = cstr(sb, val)
        return soname, needed

print("#path\tsoname\tneeded")
n = 0
for dirpath, dirnames, filenames in os.walk(ROOT, followlinks=False):
    if dirpath == SKIP or dirpath.startswith(SKIP + os.sep):
        dirnames[:] = []
        continue
    dirnames.sort()
    for name in sorted(filenames):
        full = os.path.join(dirpath, name)
        try:
            st = os.lstat(full)
        except OSError:
            continue
        if not stat.S_ISREG(st.st_mode) or st.st_size < 64:
            continue
        try:
            r = parse(full)
        except Exception:
            r = None
        if r is None:
            continue
        rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
        print("%s\t%s\t%s" % (rel, r[0], ";".join(r[1])))
        n += 1
sys.stderr.write("elf_outside_usrlib=%d\n" % n)
