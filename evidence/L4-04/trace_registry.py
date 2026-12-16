#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Trace the jq C-module registration chain in libfalcon.so.

Usage: python trace_registry.py <libfalcon.so> <out.json>

Chain recovered:
  register_jq_jsapi (0x75e3e0)
    -> 13x registerCModuleLoader("<name>", wrapper_ptr)
  wrapper(name)  [local function, 0x75dd60..0x75e360]
    -> JS_NewCModule(ctx, "<name>", cmod_init) + JS_AddModuleExport(ctx, m, "default")
  cmod_init(ctx, m)
    -> jq::JSModuleEnv::CreateModule(ctx, m, "<name>") -> jq::<name>_init(env)
"""
import sys, json, struct, capstone

def main():
    so, out = sys.argv[1], sys.argv[2]
    b = open(so, "rb").read()
    shoff = struct.unpack_from("<Q", b, 0x28)[0]
    shes, shn, shstr = struct.unpack_from("<HHH", b, 0x3a)
    secs = []
    for i in range(shn):
        nm, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from("<IIQQQQIIQQ", b, shoff + i*shes)
        secs.append(dict(nm=nm, typ=typ, addr=addr, off=off, size=size, link=link, entsize=entsize))
    sh = secs[shstr]
    for s in secs:
        o = sh["off"] + s["nm"]; e = b.find(b"\x00", o); s["name"] = b[o:e].decode("utf-8", "replace")
    def sec(name): return [s for s in secs if s["name"] == name][0]
    def v2o(va):
        for s in secs:
            if s["addr"] and s["typ"] != 8 and s["addr"] <= va < s["addr"] + s["size"]:
                return s["off"] + va - s["addr"]
    def strstart(va):
        o = v2o(va)
        if o is None or o == 0 or b[o-1] != 0 or not (0x20 <= b[o] < 0x7f): return None
        e = b.find(b"\x00", o, o+200)
        if e < 0: return None
        try: t = b[o:e].decode("ascii")
        except Exception: return None
        return t if all(32 <= ord(c) < 127 for c in t) else None
    dyn = sec(".dynsym"); strt = secs[dyn["link"]]
    def cstr(o):
        e = b.find(b"\x00", o, o+400); return b[o:e].decode("utf-8", "replace")
    syms = []; byidx = {}
    for j in range(dyn["size"] // dyn["entsize"]):
        o = dyn["off"] + j*dyn["entsize"]
        st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", b, o)
        nm = cstr(strt["off"] + st_name) if st_name else ""
        syms.append(dict(name=nm, value=st_value, size=st_size, shndx=st_shndx, type=st_info & 0xf))
        byidx[j] = nm
    def find_sym(sub):
        for s in syms:
            if sub in s["name"] and s["shndx"] != 0: return s
        return None
    # PLT map: stub -> symbol name (via .rela.plt GOT slot)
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
    REG = A64.ARM64_OP_REG; IMM = A64.ARM64_OP_IMM; X0 = A64.ARM64_REG_X0; X1 = A64.ARM64_REG_X1; X2 = A64.ARM64_REG_X2
    def emulate(va, size, on_ins):
        vals = {}
        o = v2o(va)
        for ins in md.disasm(b[o:o+size], va):
            m = ins.mnemonic; ops = ins.operands
            on_ins(ins, vals)
            if m == "adrp": vals[ops[0].reg] = ops[1].imm
            elif m == "adr": vals[ops[0].reg] = ops[1].imm
            elif m == "add" and len(ops) == 3 and ops[0].type == REG:
                if ops[1].type == REG and ops[2].type == IMM and ops[1].reg in vals:
                    vals[ops[0].reg] = vals[ops[1].reg] + ops[2].imm
                else: vals.pop(ops[0].reg, None)
            elif m == "sub" and len(ops) == 3 and ops[0].type == REG:
                if ops[1].type == REG and ops[2].type == IMM and ops[1].reg in vals:
                    vals[ops[0].reg] = vals[ops[1].reg] - ops[2].imm
                else: vals.pop(ops[0].reg, None)
            elif m == "mov" and len(ops) == 2 and ops[0].type == REG:
                if ops[1].type == REG and ops[1].reg in vals: vals[ops[0].reg] = vals[ops[1].reg]
                else: vals.pop(ops[0].reg, None)
            elif m in ("ldr", "ldpb"): vals.pop(ops[0].reg, None)
        return
    # 1) register_jq_jsapi -> registerCModuleLoader calls
    reg = find_sym("register_jq_jsapi")
    pairs = []
    def on_reg(ins, vals):
        if ins.mnemonic in ("bl", "b") and ins.operands[0].type == IMM:
            nm = plt.get(ins.operands[0].imm, "")
            if "registerCModuleLoader" in nm:
                pairs.append((ins.address, {k: v for k, v in vals.items()}))
    # capture vals BEFORE call executes (registers hold args): need snapshot before on_ins updates
    # re-run with pre-call hook: emulate() calls on_ins before applying instruction, so vals are pre-instruction
    emulate(reg["value"], reg["size"], on_reg)
    # 2) for each pair: name string in x0, wrapper in x1
    out_rows = []
    for pc, vals in pairs:
        name = strstart(vals.get(X0, 0))
        if name is None:
            o = v2o(vals.get(X0, 0) or 0)
            if o is not None:
                e = b.find(b"\x00", o, o+64)
                if e > o:
                    t = b[o:e].decode("ascii", "replace")
                    if t.strip() and all(32 <= ord(c) < 127 for c in t): name = t
        wrapper = vals.get(X1)
        out_rows.append(dict(module=name, register_pc=hex(pc), wrapper=hex(wrapper) if wrapper else None))
    # 3) wrapper -> JS_NewCModule x2 (cmod init)
    for r in out_rows:
        w = r.get("wrapper")
        if not w: continue
        found = []
        def on_wrap(ins, vals):
            if ins.mnemonic == "bl" and ins.operands[0].type == IMM:
                nm = plt.get(ins.operands[0].imm, "")
                if nm == "JS_NewCModule":
                    found.append(vals.get(X2))
        emulate(int(w, 16), 0x80, on_wrap)
        r["cmod_init"] = hex(found[0]) if found and found[0] else None
    # 4) cmod init -> jq::*_init
    for r in out_rows:
        ci = r.get("cmod_init")
        if not ci: continue
        hits = []
        def on_c(ins, vals):
            if ins.mnemonic == "bl" and ins.operands[0].type == IMM:
                nm = plt.get(ins.operands[0].imm, "")
                if nm.startswith("_ZN2jq") and "_initE" in nm: hits.append(nm)
        emulate(int(ci, 16), 0x120, on_c)
        r["init_symbol"] = hits[0] if hits else None
        r["init_addr"] = hex(find_sym(hits[0])["value"]) if hits else None
    json.dump(out_rows, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in out_rows:
        print(r["module"], r["register_pc"], r["wrapper"], r.get("cmod_init"), r.get("init_addr"), r.get("init_symbol"))

if __name__ == "__main__":
    main()
