#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L4-04 jq module static analyzer for libfalcon.so (pure stdlib + capstone).

Usage: python analyze_jq.py <libfalcon.so> <outdir>

Outputs (in outdir):
  jq_elf_meta.json      - ELF/sha256/dynamic summary
  jq_symbols.tsv        - all defined jq:: symbols (addr,size,bind,type,name,demangled)
  jq_string_refs.json   - per jq function: rodata/data string refs + inline strings
  jq_calls.json         - per jq function: BL targets resolved to nearest dynsym symbol
  jq_sections.json      - section map needed to interpret addresses
"""
import sys, os, json, struct, hashlib, collections, re

def u16(b,o): return struct.unpack_from("<H",b,o)[0]
def u32(b,o): return struct.unpack_from("<I",b,o)[0]
def u64(b,o): return struct.unpack_from("<Q",b,o)[0]

class ELF:
    def __init__(self, path):
        self.path = path
        self.b = open(path, "rb").read()
        b = self.b
        assert b[:4] == b"\x7fELF"
        self.sha256 = hashlib.sha256(b).hexdigest()
        self.size = len(b)
        self.e_type = u16(b,16); self.e_machine = u16(b,18); self.e_entry = u64(b,24)
        self.e_phoff = u64(b,32); self.e_shoff = u64(b,40); self.e_flags = u32(b,48)
        self.e_phentsize = u16(b,54); self.e_phnum = u16(b,56)
        self.e_shentsize = u16(b,58); self.e_shnum = u16(b,60); self.e_shstrndx = u16(b,62)
        self.secs = []
        for i in range(self.e_shnum):
            o = self.e_shoff + i*self.e_shentsize
            nm,typ,flags,addr,off,size,link,info,align,entsize = struct.unpack_from("<IIQQQQIIQQ", b, o)
            self.secs.append(dict(name_off=nm,type=typ,flags=flags,addr=addr,offset=off,size=size,link=link,info=info,align=align,entsize=entsize))
        shstr = self.secs[self.e_shstrndx]
        for s in self.secs:
            s["name"] = self.cstr_at_off(shstr["offset"] + s["name_off"])
        self.by_name = {s["name"]: s for s in self.secs}
        self.loaded = [s for s in self.secs if s["addr"] and s["type"] != 8 and s["flags"] & 2]
        self.sym_by_addr = {}
    def cstr_at_off(self, o, maxlen=400):
        e = self.b.find(b"\x00", o, o+maxlen)
        if e < 0: e = min(len(self.b), o+maxlen)
        return self.b[o:e].decode("utf-8", "replace")
    def vaddr_to_off(self, va):
        for s in self.loaded:
            if s["addr"] <= va < s["addr"] + s["size"]:
                return s["offset"] + (va - s["addr"])
        for s in self.secs:
            if s["addr"] and s["type"] != 8 and s["addr"] <= va < s["addr"] + s["size"]:
                return s["offset"] + (va - s["addr"])
        return None
    def strstart(self, va, maxlen=300):
        """Return a NUL-terminated printable ASCII string iff va is at a string start."""
        o = self.vaddr_to_off(va)
        if o is None or o == 0: return None
        if self.b[o-1] != 0: return None
        if not (0x20 <= self.b[o] < 0x7f): return None
        e = self.b.find(b"\x00", o, o+maxlen)
        if e < 0: return None
        try:
            t = self.b[o:e].decode("ascii")
        except Exception:
            return None
        if not all(32 <= ord(c) < 127 for c in t): return None
        return t
    def read_u64(self, va):
        o = self.vaddr_to_off(va)
        if o is None or o + 8 > len(self.b): return None
        return struct.unpack_from("<Q", self.b, o)[0]

def parse_syms(e):
    sec = e.by_name[".dynsym"]; strtab = e.secs[sec["link"]]
    n = sec["size"] // sec["entsize"]; out = []
    for j in range(n):
        o = sec["offset"] + j*sec["entsize"]
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", e.b, o)
        nm = e.cstr_at_off(strtab["offset"] + st_name) if st_name else ""
        out.append(dict(idx=j, name=nm, bind=st_info>>4, type=st_info&0xf, vis=st_other&3, shndx=st_shndx, value=st_value, size=st_size))
    return out

# ---- minimal Itanium demangler good enough for jq:: names ----
def demangle(name):
    if not name.startswith("_Z"): return name
    s = name[2:]
    nested = s.startswith("N")
    if nested: s = s[1:]
    comps = []
    while s and s[0] != "E":
        if s[0].isdigit():
            j = 0
            while j < len(s) and s[j].isdigit(): j += 1
            n = int(s[:j]); comp = s[j:j+n]; s = s[j+n:]
            # template args
            if s.startswith("I"):
                depth = 0; k = 0
                while k < len(s):
                    if s[k] == "I": depth += 1
                    elif s[k] == "E":
                        depth -= 1
                        if depth == 0: break
                    k += 1
                targs = s[1:k]
                s = s[k+1:]
                comp += "<" + targs + ">"
            comps.append(comp)
        elif s.startswith("St"):
            comps.append("std"); s = s[2:]
        elif len(s) > 1 and s[0] == "S":
            comps.append(s[:2]); s = s[2:]
        else:
            break
    if nested and s.startswith("E"): s = s[1:]
    return "::".join(comps) + ("(...)" if s else "")

def sym_kind(sym):
    nm = sym["name"]
    d = demangle(nm)
    return d

def nearest_symbol(e, addr, syms_sorted):
    import bisect
    i = bisect.bisect_right(syms_sorted, (addr, 0xffffffffffffffff)) - 1
    if i < 0: return None
    a, sz, nm = syms_sorted[i]
    if a <= addr < a + max(sz, 1):
        return nm
    if a <= addr < a + 200000: # fallback: nearest preceding symbol
        return nm + ("+0x%x" % (addr - a))
    return None

def analyze_function(e, md, start, size, syms_sorted):
    from capstone import arm64
    o = e.vaddr_to_off(start)
    if o is None: return [], [], []
    chunk = e.b[o:o+size]
    vals = {}
    refs = []   # [pc_hex, target_hex, how, string]
    inl = []
    calls = []
    seen = set()
    def note(pc, tgt, how):
        t = e.strstart(tgt)
        if t is not None and (pc, tgt) not in seen:
            seen.add((pc, tgt)); refs.append([hex(pc), hex(tgt), how, t])
        return t
    def clobber(ins):
        try:
            for op in ins.operands:
                if op.type == arm64.ARM64_OP_REG:
                    vals.pop(op.reg, None)
                    break
        except Exception:
            pass
    for ins in md.disasm(chunk, start):
        m = ins.mnemonic; ops = ins.operands
        try:
            if m == "adrp":
                vals[ops[0].reg] = ops[1].imm
            elif m == "adr":
                vals[ops[0].reg] = ops[1].imm
            elif m in ("add", "adds") and len(ops) == 3:
                if ops[0].type == arm64.ARM64_OP_REG:
                    if ops[1].type == arm64.ARM64_OP_REG and ops[2].type == arm64.ARM64_OP_IMM:
                        if ops[1].reg in vals:
                            v = (vals[ops[1].reg] + ops[2].imm) & 0xffffffffffffffff
                            vals[ops[0].reg] = v
                            if ops[0].reg != 31: note(ins.address, v, "add")
                        else: vals.pop(ops[0].reg, None)
                    elif ops[1].type == arm64.ARM64_OP_REG and ops[2].type == arm64.ARM64_OP_REG:
                        if ops[1].reg in vals and ops[2].reg in vals:
                            vals[ops[0].reg] = (vals[ops[1].reg] + vals[ops[2].reg]) & 0xffffffffffffffff
                        else: vals.pop(ops[0].reg, None)
                    else: vals.pop(ops[0].reg, None)
            elif m in ("sub", "subs") and len(ops) == 3:
                if ops[0].type == arm64.ARM64_OP_REG and ops[1].type == arm64.ARM64_OP_REG and ops[2].type == arm64.ARM64_OP_IMM and ops[1].reg in vals:
                    vals[ops[0].reg] = (vals[ops[1].reg] - ops[2].imm) & 0xffffffffffffffff
                elif ops and ops[0].type == arm64.ARM64_OP_REG: vals.pop(ops[0].reg, None)
            elif m in ("mov", "movz", "movk", "movn") and len(ops) == 2:
                if ops[0].type == arm64.ARM64_OP_REG:
                    if ops[1].type == arm64.ARM64_OP_IMM and m == "mov":
                        vals[ops[0].reg] = ops[1].imm & 0xffffffffffffffff
                    elif ops[1].type == arm64.ARM64_OP_REG and m == "mov":
                        if ops[1].reg in vals: vals[ops[0].reg] = vals[ops[1].reg]
                        else: vals.pop(ops[0].reg, None)
                    elif ops[1].type == arm64.ARM64_OP_REG and m != "mov":
                        if ops[1].reg in vals: vals[ops[0].reg] = vals[ops[1].reg]
                        else: vals.pop(ops[0].reg, None)
                    elif ops[1].type == arm64.ARM64_OP_IMM:
                        rd = ops[0].reg; sh = getattr(ops[1], "shift", None)
                        val = ops[1].imm & 0xffffffffffffffff
                        # capstone encodes movz/movk imm with shift value
                        shv = 0
                        try:
                            if ins.operands[1].shift.type == arm64.ARM64_SFT_LSL: shv = ins.operands[1].shift.value
                        except Exception:
                            shv = 0
                        if m == "movz": vals[rd] = (val << shv) & 0xffffffffffffffff
                        elif m == "movk":
                            cur = vals.get(rd, 0)
                            mask = ~(0xffff << shv) & 0xffffffffffffffff
                            vals[rd] = (cur & mask) | ((val << shv) & 0xffffffffffffffff)
                        elif m == "movn": vals[rd] = ~(val << shv) & 0xffffffffffffffff
                        cur = vals.get(rd, 0)
                        try:
                            bs = cur.to_bytes(8, "little")
                        except OverflowError:
                            bs = b""
                        z = bs.find(b"\x00")
                        if z < 0: z = len(bs)
                        seg = bs[:z]
                        for st in range(0, min(4, len(seg))):
                            cand = seg[st:]
                            if len(cand) >= 2:
                                try: txt = cand.decode("ascii")
                                except Exception: continue
                                if all(0x20 <= ord(c) < 0x7f for c in txt) and re.fullmatch(r"[A-Za-z0-9_./$:@+ -]+", txt) and (txt, ins.address) not in seen:
                                    seen.add((txt, ins.address)); inl.append([hex(ins.address), txt])
                    else:
                        vals.pop(ops[0].reg, None)
            elif m in ("ldr", "ldur", "ldrb", "ldurb", "ldrh", "ldurh", "ldrsb", "ldrsh", "ldrsw", "ldrsw") and len(ops) == 2 and ops[0].type == arm64.ARM64_OP_REG:
                rd = ops[0].reg
                if ops[1].type == arm64.ARM64_OP_MEM:
                    mem = ops[1].mem; base = mem.base
                    if base in vals and mem.index == 0:
                        addr = (vals[base] + mem.disp) & 0xffffffffffffffff
                        t = note(ins.address, addr, m)
                        # if 64-bit load from data, dereference pointer
                        if m in ("ldr", "ldur") and t is None:
                            obj = e.vaddr_to_off(addr)
                            if obj is not None and obj + 8 <= len(e.b):
                                ptr = struct.unpack_from("<Q", e.b, obj)[0]
                                st = e.strstart(ptr) if ptr else None
                                if st is not None:
                                    if (ins.address, ptr) not in seen:
                                        seen.add((ins.address, ptr)); refs.append([hex(ins.address), hex(ptr), m + "+ptr", st])
                                    vals[rd] = ptr
                                else:
                                    vals.pop(rd, None)
                            else: vals.pop(rd, None)
                        else:
                            vals.pop(rd, None)
                    else: vals.pop(rd, None)
                elif ops[1].type == arm64.ARM64_OP_IMM:
                    # ldr literal: load pointer from pc-relative
                    addr = ops[1].imm & 0xffffffffffffffff
                    if m in ("ldr", "ldur"):
                        oo = e.vaddr_to_off(addr)
                        if oo is not None and oo + 8 <= len(e.b):
                            ptr = struct.unpack_from("<Q", e.b, oo)[0]
                            st = e.strstart(ptr) if ptr else None
                            if st is not None:
                                if (ins.address, ptr) not in seen:
                                    seen.add((ins.address, ptr)); refs.append([hex(ins.address), hex(ptr), "ldr-literal", st])
                                vals[rd] = ptr
                            else: vals.pop(rd, None)
                        else: vals.pop(rd, None)
                    else: vals.pop(rd, None)
                else: vals.pop(rd, None)
            elif m in ("bl",) and len(ops) == 1 and ops[0].type == arm64.ARM64_OP_IMM:
                calls.append([hex(ins.address), ops[0].imm])
            elif m in ("cbz", "cbnz", "tbz", "tbnz", "tst", "cmp", "cmn", "b", "br", "blr", "ret", "nop", "hint", "stp", "str", "stur", "sturh", "sturb", "st1", "ldp", "prfm", "dmb", "dsb", "isb", "mrs", "msr"):
                # do not clobber source registers for compares/stores/branches
                pass
            else:
                # conservative: clobber first destination register if any
                if ops and ops[0].type == arm64.ARM64_OP_REG:
                    vals.pop(ops[0].reg, None)
        except Exception:
            pass
    return refs, inl, calls

def main():
    so = sys.argv[1]; outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    e = ELF(so)
    syms = parse_syms(e)
    defined = [s for s in syms if s["name"] and s["shndx"] != 0]
    jq = [s for s in defined if s["name"].startswith("_ZN2jq") or s["name"].startswith("_ZNK2jq") or demangle(s["name"]).startswith("jq::")]
    # sort + synthetic storage real init body (thunk target; verified by disassembly)
    syms_sorted = sorted([(s["value"], s["size"], s["name"]) for s in defined if s["value"]])
    jq_sorted = sorted(jq, key=lambda s: s["value"])

    meta = dict(sha256=e.sha256, size=e.size,
                elf=dict(e_type=e.e_type, e_machine=e.e_machine, e_entry=hex(e.e_entry), shnum=e.e_shnum),
                jq_defined=len(jq),
                sections=[dict(name=s["name"], addr=hex(s["addr"]), offset=hex(s["offset"]), size=s["size"], type=s["type"]) for s in e.secs if s["name"] in (".text",".rodata",".data.rel.ro",".data",".bss",".dynsym",".dynstr",".rela.dyn",".rela.plt")])
    json.dump(meta, open(os.path.join(outdir, "jq_elf_meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    import capstone
    from capstone import arm64
    md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM); md.detail = True

    # synthetic entry for storage_init thunk target 0x78a000 (next dynsym symbol at 0x78ac90)
    extra = dict(name="local_0x78a000_storage_registration", bind=0, type=2, vis=0, shndx=11, value=0x78a000, size=0x78ac90-0x78a000)

    all_refs = {}; all_inl = {}; all_calls = {}
    rows = []
    for s in jq_sorted + [extra]:
        d = demangle(s["name"]) if s["name"].startswith("_Z") else s["name"]
        if s["size"] == 0:
            refs, inl, calls = [], [], []
        else:
            refs, inl, calls = analyze_function(e, md, s["value"], s["size"], syms_sorted)
        key = "%s@%x" % (d, s["value"])
        if refs: all_refs[key] = refs
        if inl: all_inl[key] = inl
        if calls:
            resolved = []
            for pc, tgt in calls:
                nm = nearest_symbol(e, tgt, syms_sorted)
                resolved.append([pc, hex(tgt), nm])
            all_calls[key] = resolved
        rows.append((s["value"], s["size"], s["bind"], s["type"], s["name"], d, len(refs)))
    with open(os.path.join(outdir, "jq_symbols.tsv"), "w", encoding="utf-8") as f:
        f.write("addr\tsize\tbind\ttype\tmangled\tdemangled\tstring_refs\n")
        for v, sz, bd, tp, nm, d, nr in sorted(rows, key=lambda r: r[0]):
            f.write("%x\t%d\t%d\t%d\t%s\t%s\t%d\n" % (v, sz, bd, tp, nm, d, nr))
    json.dump(all_refs, open(os.path.join(outdir, "jq_string_refs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(all_inl, open(os.path.join(outdir, "jq_inline_strings.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(all_calls, open(os.path.join(outdir, "jq_calls.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("sha256", e.sha256, "size", e.size)
    print("jq defined symbols", len(jq), "analyzed", len(rows), "refs in", len(all_refs), "funcs")

if __name__ == "__main__":
    main()
