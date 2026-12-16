#!/usr/bin/env python3
"""Parse the QuickJS bytecode header/atom table of the five framework .js.bin files.
Usage: python parse_jsbin.py   (expects the .js.bin files staged in ./_bin/, not shipped)
Header layout (verified): [0] BC_VERSION=1 | leb128 atom_count | atom strings (leb128 (len<<1)|wide) | object region
"""
import os, hashlib, json
HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, "_bin")
def leb(d, i):
    r = 0; s = 0
    while True:
        b = d[i]; i += 1
        r |= (b & 0x7f) << s
        if not (b & 0x80): break
        s += 7
        if s > 35: raise ValueError("leb too long")
    return r, i
def atom_string(d, i):
    v, i = leb(d, i); ln = v >> 1; wide = v & 1
    if wide:
        raw = d[i:i + ln * 2]; i += ln * 2; return raw.decode("utf-16-le", "replace"), i
    raw = d[i:i + ln]; i += ln; return raw.decode("utf-8", "replace"), i
out = []
for fn in sorted(os.listdir(B)):
    if not fn.endswith(".js.bin"): continue
    d = open(os.path.join(B, fn), "rb").read()
    h = hashlib.sha256(d).hexdigest()
    v = d[0]; cnt, i = leb(d, 1)
    atoms = []; ok = True; err = ""
    try:
        for k in range(cnt):
            s2, i = atom_string(d, i); atoms.append(s2)
    except Exception as e:
        ok = False; err = repr(e)
    out.append({"file": fn, "size": len(d), "sha256": h, "first_bytes_hex": d[:16].hex(" "), "version_byte": v,
                "atom_count": cnt, "atoms_parsed": len(atoms), "ok": ok, "error": err,
                "object_region_offset": i, "object_region_size": len(d) - i,
                "first_atoms": atoms[:12], "last_atoms": atoms[-4:]})
    print(json.dumps(out[-1], ensure_ascii=False))
json.dump(out, open(os.path.join(HERE, "jsbin_parse.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
