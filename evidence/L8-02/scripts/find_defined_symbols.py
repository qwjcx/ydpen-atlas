#!/usr/bin/env python3
# L8-02: locate defined symbols matching a regex across rootfs_x ELF dynsyms (read-only).
import os, sys, json, re
from elftools.elf.elffile import ELFFile
ROOT = os.environ["ROOTFS_X"]  # pass the extracted system_a tree path via env
RX = re.compile(os.environ.get("RX", r"YShell|execShell|YProcess"))
hits = []
for dp, dn, fns in os.walk(ROOT, followlinks=False):
    for fn in fns:
        if not fn.endswith((".so", ".so.0", ".so.1")) and not fn.startswith(("lib",)):
            pass
        p = os.path.join(dp, fn)
        try:
            with open(p, "rb") as f:
                if f.read(4) != b"\x7fELF":
                    continue
        except OSError:
            continue
        rel = os.path.relpath(p, ROOT)
        try:
            with open(p, "rb") as f:
                ef = ELFFile(f)
                dyn = ef.get_section_by_name(".dynsym")
                if dyn is None:
                    continue
                for s in dyn.iter_symbols():
                    nm = s.name.split("@")[0] if s.name else ""
                    if nm and s["st_shndx"] != "SHN_UNDEF" and RX.search(nm):
                        hits.append({"path": rel, "sym": nm, "addr": hex(s["st_value"]), "size": s["st_size"]})
        except Exception:
            continue
print(json.dumps(hits, ensure_ascii=False, indent=1))
