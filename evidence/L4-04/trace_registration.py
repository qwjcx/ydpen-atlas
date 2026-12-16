#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract jq module JS registration events from libfalcon.so (capstone).

Usage: python trace_registration.py <libfalcon.so> <out.json>

For each of the 13 jq init functions (+ registerChildProcess / createHashTpl),
walk the AArch64 instruction stream, resolve ADRP+ADD string addresses and at
JS_NewAtom capture the atom string; then attach the next registration call
(SetAccessor / _SetPromise / Set(int,fn) / Set(int,int) / Set(const char*,tpl)).
"""
import sys, json, struct, capstone

FUNCS = [
    ("fs_init", 0x76dae0, 6652),
    ("path_init", 0x77c0b0, 1176),
    ("zipfile_init", 0x7a6220, 1800),
    ("sqlite3_init", 0x784e20, 7008),
    ("util_init", 0x78c290, 1160),
    ("http_init", 0x762a60, 2152),
    ("storage_body", 0x78a000, 0xc90),   # storage_init @0x78bb20 is a 4-byte thunk: b 0x78a000
    ("crypto_init", 0x7a70b0, 808),
    ("createHashTpl", 0x7a8870, 2228),
    ("miniapp_init", 0x775bc0, 2456),
    ("wpa_init", 0x78d240, 1848),
    ("network_init", 0x77b8a0, 1176),
    ("net_init", 0x7784a0, 3656),
    ("process_init", 0x77e080, 1436),
    ("registerChildProcess", 0x77d530, 2884),
]

def main():
    so, out = sys.argv[1], sys.argv[2]
    b = open(so, "rb").read()
    shoff = struct.unpack_from("<Q", b, 0x28)[0]
    shes, shn, shstr = struct.unpack_from("<HHH", b, 0x3a)
    secs = []
    for i in range(shn):
        nm, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from("<IIQQQQIIQQ", b, shoff + i*shes)
        secs.append(dict(nm=nm, typ=typ, flags=flags, addr=addr, off=off, size=size, link=link, info=info, align=align, entsize=entsize))
    sh = secs[shstr]
    for s in secs:
        o = sh["off"] + s["nm"]; e = b.find(b"\x00", o); s["name"] = b[o:e].decode("utf-8", "replace")
    def sec(name): return [s for s in secs if s["name"] == name][0]
    def v2o(va):
        for s in secs:
            if s["addr"] and s["typ"] != 8 and s["addr"] <= va < s["addr"] + s["size"]:
                return s["off"] + va - s["addr"]
    def cstr_va(va, maxlen=160):
        o = v2o(va)
        if o is None: return None
        e = b.find(b"\x00", o, o+maxlen)
        if e <= o: return None
        try: t = b[o:e].decode("ascii")
        except Exception: return None
        if not t or not all(32 <= ord(c) < 127 for c in t): return None
        return t
    dyn = sec(".dynsym"); strt = secs[dyn["link"]]
    def cstr(o):
        e = b.find(b"\x00", o, o+400); return b[o:e].decode("utf-8", "replace")
    syms = []; byidx = {}
    for j in range(dyn["size"] // dyn["entsize"]):
        o = dyn["off"] + j*dyn["entsize"]
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", b, o)
        nm = cstr(strt["off"] + st_name) if st_name else ""
        syms.append(nm); byidx[j] = nm
    rela = sec(".rela.plt"); relmap = {}
    for j in range(rela["size"] // 24):
        r_off, r_info, r_add = struct.unpack_from("<QQq", b, rela["off"] + j*24)
        relmap[r_off] = byidx.get(r_info >> 32, "?")
    md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM); md.detail = True
    plt = {}
    plts = sec(".plt")
    for i in range(0, plts["size"] - 12, 4):
        va = plts["addr"] + i; o = plts["off"] + i
        ins = list(md.disasm(b[o:o+16], va))
        if len(ins) >= 4 and ins[0].mnemonic == "adrp" and ins[1].mnemonic == "ldr" and ins[2].mnemonic == "add" and ins[3].mnemonic == "br":
            got = ins[0].operands[1].imm + ins[1].operands[1].mem.disp
            if got in relmap: plt[va] = relmap[got]
    from capstone import arm64 as A64
    REG = A64.ARM64_OP_REG; IMM = A64.ARM64_OP_IMM; X1 = A64.ARM64_REG_X1
    def short(n):
        for k, label in [
            ("SetAccessor", "set_accessor"), ("_SetPromise", "set_promise"),
            ("JQObjectTemplate3SetEji", "set_int_const"),
            ("JQObjectTemplate3SetEPKcN6JQuick2spINS_18JQFunctionTemplateEEE", "set_class_prop"),
            ("JQObjectTemplate3SetEjPFv", "set_sync_fn"),
            ("JQObjectTemplate3SetEjSt8function", "set_fn"),
            ("NewInstance", "new_instance"), ("CallConstructor", "call_ctor"),
            ("GetFunction", "get_function"), ("registerFunction", "register_function"),
            ("setAsyncSchedule", "async_schedule"),
            ("_SetAsync", "set_async"),
        ]:
            if k in n: return label
        return None
    result = {}
    for label, va, sz in FUNCS:
        events = []; vals = {}; last_str = None
        o = v2o(va)
        for ins in md.disasm(b[o:o+sz], va):
            m = ins.mnemonic; ops = ins.operands
            note = None
            if m == "adrp": vals[ops[0].reg] = ops[1].imm
            elif m == "adr": vals[ops[0].reg] = ops[1].imm
            elif m in ("add", "adds") and len(ops) == 3 and ops[0].type == REG and ops[1].type == REG and ops[2].type == IMM:
                if ops[1].reg in vals:
                    v = vals[ops[1].reg] + ops[2].imm
                    vals[ops[0].reg] = v
                    s = cstr_va(v)
                    if s and s != last_str and len(s) >= 2 and "basic_string" not in s:
                        events.append(dict(pc=hex(ins.address), kind="str", value=s)); last_str = s
                else: vals.pop(ops[0].reg, None)
            elif m in ("ldr", "ldrb", "ldrh", "ldrsw", "ldur") and len(ops) == 2 and ops[0].type == REG:
                if ops[1].type == A64.ARM64_OP_MEM and ops[1].mem.base in vals and ops[1].mem.index == 0:
                    v = vals[ops[1].mem.base] + ops[1].mem.disp
                    s = cstr_va(v)
                    if s and s != last_str and len(s) >= 2 and "basic_string" not in s:
                        events.append(dict(pc=hex(ins.address), kind="str_ldr", value=s)); last_str = s
                vals.pop(ops[0].reg, None)
            elif m == "bl" and ops[0].type == IMM:
                n = plt.get(ops[0].imm, "")
                if n == "JS_NewAtom":
                    v = vals.get(X1)
                    s = cstr_va(v) if v else None
                    events.append(dict(pc=hex(ins.address), kind="atom", value=s))
                elif n == "JS_SetPropertyStr":
                    v = vals.get(A64.ARM64_REG_X2)
                    s = cstr_va(v) if v else None
                    events.append(dict(pc=hex(ins.address), kind="js_set_prop_str", value=s))
                else:
                    lab = short(n)
                    if lab: events.append(dict(pc=hex(ins.address), kind=lab, api=n[:90]))
            elif m in ("mov", "movz", "movk", "movn") and ops and ops[0].type == REG:
                if m == "mov" and ops[1].type == REG and ops[1].reg in vals: vals[ops[0].reg] = vals[ops[1].reg]
                elif ops[1].type == IMM and m == "mov": vals[ops[0].reg] = ops[1].imm
                else: vals.pop(ops[0].reg, None)
            elif m in ("bl", "b", "cbz", "cbnz", "tbz", "tbnz", "cmp", "cmn", "tst", "ret", "nop", "br", "blr", "stp", "str", "stur", "sturb", "sturh", "ldp", "prfm", "dmb", "dsb", "isb", "mrs", "msr", "b.eq", "b.ne", "b.ls", "b.hi", "b.lt", "b.gt", "b.ge", "b.le", "b.cs", "b.cc", "b.mi", "b.pl", "b.vs", "b.vc", "b.al"):
                pass
            else:
                if ops and ops[0].type == REG: vals.pop(ops[0].reg, None)
        result[label] = events
    json.dump(result, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k in result:
        print(k, len(result[k]))

if __name__ == "__main__":
    main()
