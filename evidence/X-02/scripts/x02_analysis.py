#!/usr/bin/env python3
"""X-02 OTA static evidence generator (replay).

Inputs: the five read-only rootfs_x objects copied to a scratch directory
(ota_mgr, ota_download, update_engine, libydhal_ota.so, libdmgr.so.1).
Outputs: 01..09 sanitized text files next to the parent evidence directory.
Requires: Python 3 and capstone (tested with capstone 5.0.7, AArch64).
"""
import argparse, bisect, hashlib, os, re, struct, sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from capstone.arm64_const import ARM64_OP_IMM, ARM64_OP_REG, ARM64_OP_MEM

FILES = ["ota_mgr", "ota_download", "update_engine", "libydhal_ota.so", "libdmgr.so.1"]
SKU_RE = re.compile(r'^(?:youdao-[A-Za-z0-9_.+-]+|YD[A-Z0-9-]+|[0-9a-f]{32}|1[6-9][0-9]{8})$')


def sha256_hex(b):
    return hashlib.sha256(b).hexdigest()


class Elf:
    def __init__(self, path):
        self.path = path
        self.name = os.path.basename(path)
        self.b = open(path, "rb").read()
        self.sha = sha256_hex(self.b)
        b = self.b
        assert b[:4] == b"\x7fELF" and b[4] == 2
        self.e_shoff = struct.unpack_from("<Q", b, 0x28)[0]
        self.e_shentsize, self.e_shnum, self.e_shstrndx = struct.unpack_from("<HHH", b, 0x3a)
        self.secs = []
        for i in range(self.e_shnum):
            off = self.e_shoff + i * self.e_shentsize
            (name, typ, flags, addr, offset, size, link, info, align, entsize) = struct.unpack_from("<IIQQQQIIQQ", b, off)
            self.secs.append(dict(name_off=name, type=typ, flags=flags, addr=addr, offset=offset,
                                  size=size, link=link, info=info, align=align, entsize=entsize))
        shstr = self.secs[self.e_shstrndx]
        for s in self.secs:
            st = shstr["offset"] + s["name_off"]
            en = b.index(b"\0", st)
            s["name"] = b[st:en].decode("latin1")
        self.dynsym = self.sec("dynsym")
        self.dynstr = self.sec(".dynstr")
        self._syms = None
        self._insns = None

    def sec(self, name):
        for s in self.secs:
            if s["name"] == name:
                return s
        return None

    def va_to_off(self, va):
        for s in self.secs:
            if s["addr"] and s["addr"] <= va < s["addr"] + s["size"]:
                return s["offset"] + (va - s["addr"])
        return None

    def cstr(self, va, maxlen=240):
        off = self.va_to_off(va)
        if off is None:
            return None
        end = self.b.find(b"\0", off, off + maxlen)
        if end < 0:
            end = off + maxlen
        return self.b[off:end].decode("latin1")

    def dynsyms(self):
        if self._syms is not None:
            return self._syms
        out = []
        ds = self.sec(".dynsym")
        if not ds or not self.dynstr:
            return []
        for i in range(ds["size"] // 24):
            off = ds["offset"] + i * 24
            st_name, st_info, st_other, st_shndx, st_value, st_size = struct.unpack_from("<IBBHQQ", self.b, off)
            nm = ""
            if st_name:
                s = self.dynstr["offset"] + st_name
                e = self.b.index(b"\0", s)
                nm = self.b[s:e].decode("latin1")
            out.append(dict(name=nm, value=st_value, size=st_size, info=st_info, shndx=st_shndx))
        self._syms = out
        return out

    def imports(self):
        return sorted(set(s["name"] for s in self.dynsyms() if s["value"] == 0 and s["name"]))

    def exports(self):
        return sorted(set(s["name"] for s in self.dynsyms() if s["value"] != 0 and s["name"]))

    def needed(self):
        ds = self.sec(".dynamic")
        if not ds or not self.dynstr:
            return []
        res = []
        for i in range(ds["size"] // 16):
            tag, val = struct.unpack_from("<QQ", self.b, ds["offset"] + i * 16)
            if tag == 1:
                s = self.dynstr["offset"] + val
                e = self.b.index(b"\0", s)
                res.append(self.b[s:e].decode("latin1"))
            if tag == 0:
                break
        return res

    def eh_funcs(self):
        h = self.sec(".eh_frame_hdr")
        if not h:
            return []
        off, base = h["offset"], h["addr"]
        enc_eh, enc_cnt, enc_tbl = self.b[off + 1], self.b[off + 2], self.b[off + 3]
        p = off + 4

        def sdata4(enc, p):
            v = struct.unpack_from("<i", self.b, p)[0]
            app = enc & 0x70
            if app == 0x10:
                v = v + (base + (p - off))
            elif app == 0x30:
                v = v + base
            return v, p + 4

        def udata4(p):
            return struct.unpack_from("<I", self.b, p)[0], p + 4

        if (enc_eh & 0x0F) == 0x0B:
            _, p = sdata4(enc_eh, p)
        else:
            p += 4
        cnt, p = udata4(p) if (enc_cnt & 0x0F) == 0x03 else (0, p + 4)
        starts = []
        if (enc_tbl & 0x0F) == 0x0B:
            for _ in range(cnt):
                v, p = sdata4(enc_tbl, p)
                _, p = sdata4(enc_tbl, p)
                starts.append(v)
        return sorted(set(x for x in starts if x))

    def disasm(self):
        if self._insns is not None:
            return self._insns
        t = self.sec(".text")
        md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
        md.detail = True
        insns = list(md.disasm(self.b[t["offset"]:t["offset"] + t["size"]], t["addr"]))
        self._insns = insns
        return insns

    def plt_map(self):
        plt = self.sec(".plt")
        rela = self.sec(".rela.plt")
        ds = self.sec(".dynsym")
        dstr = self.sec(".dynstr")
        by_idx = {}
        if ds and dstr:
            for i in range(ds["size"] // 24):
                st_name = struct.unpack_from("<I", self.b, ds["offset"] + i * 24)[0]
                if st_name:
                    s = dstr["offset"] + st_name
                    e = self.b.index(b"\0", s)
                    by_idx[i] = self.b[s:e].decode("latin1")
        m = {}
        if not plt or not rela:
            return m
        for i in range(rela["size"] // 24):
            r_off, r_info, r_add = struct.unpack_from("<QQq", self.b, rela["offset"] + i * 24)
            m[plt["addr"] + 0x20 + 16 * i] = by_idx.get(r_info >> 32, "sym%d" % (r_info >> 32))
        return m

    def xrefs(self):
        """Return (target_refs, call_refs, insn_map). target_refs[va] -> [insn_addr]."""
        insns = self.disasm()
        pm = self.plt_map()
        page = {}
        tref = {}
        calls = {}
        insmap = {}
        for ins in insns:
            insmap[ins.address] = ins
            mn, ops = ins.mnemonic, ins.operands
            if mn == "adrp" and len(ops) == 2 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_IMM:
                page[ins.reg_name(ops[0].reg)] = ops[1].imm & ~0xFFF
            elif mn == "add" and len(ops) == 3 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_REG and ops[2].type == ARM64_OP_IMM:
                base = ins.reg_name(ops[1].reg)
                if base in page:
                    tv = page[base] + ops[2].imm
                    tref.setdefault(tv, []).append(ins.address)
                if ins.reg_name(ops[0].reg) != base:
                    page.pop(ins.reg_name(ops[0].reg), None)
            elif mn == "ldr" and len(ops) == 2 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_MEM:
                base = ins.reg_name(ops[1].mem.base) if ops[1].mem.base != 0 else None
                if base in page:
                    tv = page[base] + ops[1].mem.disp
                    tref.setdefault(tv, []).append(ins.address)
            elif mn == "adr" and len(ops) == 2 and ops[1].type == ARM64_OP_IMM:
                tref.setdefault(ops[1].imm, []).append(ins.address)
            elif mn == "bl" and len(ops) == 1 and ops[0].type == ARM64_OP_IMM:
                calls[ins.address] = pm.get(ops[0].imm, "0x%x" % ops[0].imm)
        return tref, calls, pm

    def func_of(self, addr, starts):
        i = bisect.bisect_right(starts, addr) - 1
        return starts[i] if i >= 0 else None

    def fn_range(self, fn, starts):
        i = starts.index(fn)
        return fn, (starts[i + 1] if i + 1 < len(starts) else fn + 0x400)


def strings_in(elf, minlen=3):
    res = {}
    for m in re.finditer(rb"[ -~]{%d,}" % minlen, elf.b):
        s = m.group().decode("latin1")
        res[m.start()] = s
    return res


def analyze_static(bin_dir, out_dir, write_files=True):
    E = {f: Elf(os.path.join(bin_dir, f)) for f in FILES}
    C = {}
    for f in ["ota_mgr", "ota_download", "update_engine", "libydhal_ota.so"]:
        elf = E[f]
        starts = elf.eh_funcs()
        tref, calls, pm = elf.xrefs()
        C[f] = dict(starts=starts, tref=tref, calls=calls, pm=pm)

    out = {}

    # ---------- 01 inputs ----------
    L = ["# X-02 OTA static inputs (replay)", "# snapshot: SNAP-2026-12-15; objects from rootfs_x (read-only copy)", "# sha256 is full; E-id of this file = sha256[:12]", ""]
    for f in FILES:
        e = E[f]
        ds = e.sec(".dynsym")
        L.append("%s | bytes=%d | sha256=%s | dynsym=%d und=%d exp=%d" % (
            f, len(e.b), e.sha, ds["size"] // 24 if ds else 0, len(e.imports()), len(e.exports())))
        L.append("  needed: " + ", ".join(e.needed()))
        for sn in (".text", ".rodata", ".data.rel.ro", ".data"):
            s = e.sec(sn)
            if s and s["size"]:
                L.append("  %s: addr=0x%x size=0x%x" % (sn, s["addr"], s["size"]))
    L.append("")
    for f in ["ota_mgr", "ota_download", "update_engine", "libydhal_ota.so"]:
        e = E[f]
        L.append("%s exports (dynsym value!=0): %s" % (f, ", ".join(e.exports()) or "(none)"))
    out["01_inputs_binaries.txt"] = "\n".join(L) + "\n"

    # ---------- ota_mgr helpers ----------
    m = E["ota_mgr"]
    starts = C["ota_mgr"]["starts"]
    tref = C["ota_mgr"]["tref"]
    calls = C["ota_mgr"]["calls"]
    insns = m.disasm()
    ro_m = m.sec(".rodata")
    RO_LO, RO_HI = ro_m["addr"], ro_m["addr"] + ro_m["size"]
    SKU_LO, SKU_HI = 0x7692, 0x8976   # ota_mgr embedded SKU/productSecret table
    def clean_str(s):
        if s is None:
            return False
        s = s.strip("\n")
        if len(s) < 2:
            return False
        if any((ord(c) < 32 and c != "\n") or ord(c) >= 127 for c in s):
            return False
        if re.search(r"[0-9a-fA-F]{12,}", s) or re.search(r"\d{10,}", s):
            return False
        return True
    def fn_strings(fn):
        lo, hi = m.fn_range(fn, starts)
        res = []
        for tv, refs in tref.items():
            if not (RO_LO <= tv < RO_HI) or (SKU_LO <= tv < SKU_HI):
                continue
            for r in refs:
                if lo <= r < hi:
                    s = m.cstr(tv)
                    if clean_str(s):
                        s = s.strip("\n").replace("\n", "\\n")
                        if s not in res:
                            res.append(s)
        return res
    def fn_calls(fn):
        lo, hi = m.fn_range(fn, starts)
        return [calls[a] for a in sorted(calls) if lo <= a < hi]

    # action table at data 0x1b0c0 (16 slots incl. zero terminator)
    data_sec = m.sec(".data")
    action_rows = []
    for slot in range(16):
        va = 0x1b0c0 + slot * 16
        off = m.va_to_off(va)
        if off is None:
            break
        lo32 = struct.unpack_from("<I", m.b, off)[0]
        ptr = struct.unpack_from("<Q", m.b, off + 8)[0]
        name = m.cstr(ptr) if ptr else None
        action_rows.append((slot, lo32, ptr, name))
    jump_off = m.va_to_off(0x8f60)
    jump_signed = [struct.unpack_from("<b", m.b, jump_off + i)[0] for i in range(16)]
    def handler_summary(target):
        seg = []
        saw_ret = False
        for ins in insns:
            if ins.address < target:
                continue
            if ins.address > target + 40:
                break
            if ins.mnemonic == "bl":
                seg.append("bl " + C["ota_mgr"]["pm"].get(ins.operands[0].imm, "0x%x" % ins.operands[0].imm))
            if ins.mnemonic in ("ret",) or (ins.mnemonic == "b" and ins.operands[0].type == ARM64_OP_IMM and ins.operands[0].imm in (0x6dd8, 0x6e38)):
                saw_ret = True
                break
        return "; ".join(seg) if seg else ("returns immediately" if saw_ret else "(no direct call in first window)")

    L = ["# X-02 ota_mgr control protocol (yd_ota_mgr.control)", "",
         "## 1) action lookup table in .data @VA 0x1b0c0 (16 slots x 16B; slot[15] is zero terminator)",
         "slot | id | name | jump-table handler | handler calls (first window)"]
    for slot, aid, ptr, name in action_rows:
        if name:
            if aid <= 15:
                tgt = 0x6f78 + jump_signed[aid] * 4
                summ = handler_summary(tgt)
            else:
                tgt, summ = 0, ""
            L.append("%2d | %2d | %-16s | 0x%06x | %s" % (slot, aid, name, tgt, summ))
        else:
            L.append("%2d | %2d | (terminator) | - | -" % (slot, aid))
    L += ["",
          "Notes: 15 named actions (ids 0-13 and 15; id 14 absent). Dispatch jump table @0x8f60 (signed byte x4, base 0x6f78).",
          "Response builder 0x57c4 searches the same table (16 slots) by id and emits cJSON.",
          "Data literals: action@0x1b1c4, status@0x1b1cb; rodata keys: md5, file_size, version_name, release_note, prog.",
          "Response field branch table @0x8be4 (int16 x4, base 0x5a6c):"]
    resp_off = m.va_to_off(0x8be4)
    labels = {0x5850: "detail fields: md5/file_size/version_name/release_note (real values when status in 1..3, else empty)",
              0x591c: "action/status only", 0x59cc: "action/status + prog (%.02f) field"}
    for i in range(9):
        v = struct.unpack_from("<h", m.b, resp_off + i * 2)[0]
        tgt = 0x5a6c + v * 4
        L.append("  action id %2d -> 0x%x %s" % (i + 2, tgt, labels.get(tgt, "?")))
    def has_mov_w0(fn, imm):
        lo, hi = m.fn_range(fn, starts)
        for ins in insns:
            if lo <= ins.address < hi and ins.mnemonic == "mov" and ins.op_str in ("w0, #%d" % imm, "w0, #0x%x" % imm):
                return "0x%x" % ins.address
        return None
    e61 = has_mov_w0(0x57c4, 0x3d)
    e62 = has_mov_w0(0x6b20, 0x3e)
    L += ["",
          "## 2) listener registration and reply events",
          "yd_ota_mgr.control literal @VA 0x8f1e; xref functions: " + ", ".join("0x%x" % m.func_of(r, starts) for r in sorted(set(tref.get(0x8f1e, [])))),
          "dispatch function 0x6d28 call sequence: " + ", ".join(fn_calls(0x6d28)),
          "0x57c4 response send: mov w0,#0x3d (61) before ydubus_sender_send_event: %s" % (("verified @" + e61) if e61 else "NOT FOUND"),
          "0x6b20 status notify: mov w0,#0x3e (62): %s" % (("verified @" + e62) if e62 else "NOT FOUND"),
          "",
          "## 3) observed control messages (recorded; from sanitized ota.log, see 11_live_ota_log_sanitized.txt)",
          '  msg_action_str:set_dl_status -> {"action":"set_dl_status","status":"-1"}',
          '  msg_action_str:init         -> {"action":"init","status":"0"}',
          '  msg_action_str:chk_ver      -> ota_pkg_status :0 -> (ADUPS check) -> "has no new version"',
          '  response: {"action":"chk_ver","status":"0","md5":"","file_size":"","version_name":"4.8.7","release_note":""}',
          ""]
    out["02_ota_mgr_control_protocol.txt"] = "\n".join(L) + "\n"

    # ---------- 03 ota_mgr functions ----------
    sku_strings = []
    L = ["# X-02 ota_mgr function map (eh_frame boundaries; calls via PLT; string refs via ADRP/ADD or LDR literals)",
         "# SKU table literals (youdao-*/YD*/32-hex/10-digit IDs) are counted but not printed; see 09_sku_table_counts.txt", ""]
    for i, fn in enumerate(starts):
        lo, hi = m.fn_range(fn, starts)
        cs = []
        ss = []
        for a in sorted(calls):
            if lo <= a < hi and calls[a] not in cs:
                cs.append(calls[a])
        for s in fn_strings(fn):
            if not s:
                continue
            if SKU_RE.match(s):
                sku_strings.append(s)
                continue
            if s not in ss:
                ss.append(s)
        if not cs and not ss:
            continue
        L.append("FN 0x%06x size=%-5d" % (fn, hi - lo))
        if cs:
            L.append("  calls: " + ", ".join(cs))
        if ss:
            L.append("  strs : " + " | ".join(s[:110] for s in ss[:14]))
    out["03_ota_mgr_functions.txt"] = "\n".join(L) + "\n"

    # ---------- 04 state machine (curated + verified) ----------
    def checks_str(fn):
        return "; ".join("0x%x" % a for a in sorted(calls) if fn <= a < m.fn_range(fn, starts)[1])
    L = ["# X-02 ota_mgr / ota_download / update_engine state machine and timing (static, verified by disassembly)", ""]
    L.append("## version getter 0x52e0")
    for s in fn_strings(0x52e0):
        L.append("  str: " + s[:140])
    L.append("  calls: " + ", ".join(fn_calls(0x52e0)))
    L.append("  logic: getenv(SLOT); platform-dependent hard-coded 99.99.90/99.99.94 when SLOT unset;")
    L.append("         if access(/tmp/UpdateInfo)==0: shell-read version_a/version_b by SLOT (_a/_b), else")
    L.append("         shell-read 'cat /Version| grep Version | awk {print $2}'; also compares 2.0.3; returns -1 on bad SLOT.")
    L.append("")
    L.append("## check-version thread 0x5c64 (spawned by 0x5ba4 via pthread_create when pkg_status in {0,-1})")
    L.append("  strings: " + " | ".join(s[:90] for s in fn_strings(0x5c64)))
    L.append("  calls: " + ", ".join(fn_calls(0x5c64)))
    L.append("  flow: get_cur_version(0x52e0) -> dmgr init(0x3ee0) -> dmgr_check_version -> flag[@0x1b318+0x90]?")
    L.append("        no new version -> response action=chk_ver status=0; new version -> dmgr_segment_info_get,")
    L.append("        save_version_shm(0x556c), response action=chk_ver status=2 with md5/file_size/version_name/release_note.")
    L.append("  status literals seen in response paths: -1 (get_cur_version error), -4 (is system_recovery), 0 (no new version), 2 (new version), 3 (handler busy).")
    L.append("  -2 at 0x5c48 (sem_trywait busy in 0x5ba4).")
    L.append("")
    L.append("## checkversion callback 0x33c4")
    L.append("  strings: " + " | ".join(s[:90] for s in fn_strings(0x33c4)))
    L.append("  calls: " + ", ".join(fn_calls(0x33c4)))
    L.append("  branches on notification id: 1=prepare, 2=abored(error no:%d), 3=finished (copies version/md5/etc, sets flag, sleep(1))")
    L.append("")
    L.append("## download callback 0x39cc (notification ids 4..8 via .rodata table 0x766c int16 x4 base 0x3a30)")
    cb_off = m.va_to_off(0x766c)
    for i in range(5):
        v = struct.unpack_from("<h", m.b, cb_off + i * 2)[0]
        L.append("  notify %d -> 0x%x" % (i + 4, 0x3a30 + v * 4))
    L.append("  strings: " + " | ".join(s[:110] for s in fn_strings(0x39cc)))
    L.append("  calls: " + ", ".join(fn_calls(0x39cc)))
    L.append("  progress notify computes saved/total and writes float via 0x382c; finished sets flag=1; partial sets flag=2.")
    L.append("")
    L.append("## start_dl handler 0x69f4 and worker 0x603c")
    L.append("  0x69f4 calls: " + ", ".join(fn_calls(0x69f4)))
    L.append("  0x69f4: if [0x1b2a8]==0 -> response action=start_dl status=-1; else for state in {5,6} sem_wait/sem_trywait,")
    L.append("          sets pkg_status=1 (0x3784), install progress 0 (0x3890), stores process_id @0x1b054,")
    L.append("          pthread_create(worker=0x603c), detach.")
    L.append("  0x603c strings: " + " | ".join(s[:110] for s in fn_strings(0x603c)))
    L.append("  0x603c calls: " + ", ".join(fn_calls(0x603c)))
    L.append("  0x603c: dmgr_segment_async_download_version per segment -> sem_wait -> target_segment_file checks ->")
    L.append("          md5sum check -> unpack_install_img(0x35ac) -> launcher(0x3188) -> pkg_status transitions + sem_post.")
    L.append("")
    L.append("## install launcher 0x3188")
    L.append("  strings: " + " | ".join(s[:110] for s in fn_strings(0x3188)))
    L.append("  commands: mkdir /tmp/install_ota; mount /tmp/install.img /tmp/install_ota;")
    L.append("            if SLOT==_r or SLOT empty -> /tmp/install_ota/ota_download recovery <SLOT> > /userdata/applog/ota_download_<timestamp>.log 2>&1 &")
    L.append("            else -> /tmp/install_ota/ota_download ab_update <SLOT> > ... &")
    L.append("")
    L.append("## unpack 0x35ac")
    L.append("  strings: " + " | ".join(s[:110] for s in fn_strings(0x35ac)))
    L.append("  0x35ac copies from /userdisk/update_ota.img (offset/length at .bss 0x1b280/0x1b284) to /tmp/install.img in 0x80000-byte chunks, usleep(10000) per chunk.")
    L.append("")
    L.append("## set_dl_status handler 0x5fac")
    L.append("  strings: " + " | ".join(s[:110] for s in fn_strings(0x5fac)))
    L.append("  calls: " + ", ".join(fn_calls(0x5fac)))
    L.append("")
    L.append("## cancel/pause handler 0x6c4c (can_dl/pause_dl)")
    L.append("  calls: " + ", ".join(fn_calls(0x6c4c)))
    L.append("")
    out["04_ota_mgr_state_machine.txt"] = "\n".join(L) + "\n"

    # ---------- 05 shm / files / accessors ----------
    L = ["# X-02 ota_shm_data and runtime files (ota_mgr)", ""]
    acc = {0x3744: "read u8", 0x3784: "write u8", 0x37b8: "write u8", 0x37ec: "read u8",
           0x382c: "write float", 0x3860: "read float", 0x3890: "write float",
           0x38c4: "read u8 -> global", 0x38fc: "write u8"}
    L.append("## accessor functions (offset taken from the ldrb/strb/ldr/str immediate)")
    for fn, role in acc.items():
        lo, hi = m.fn_range(fn, starts)
        offs = set()
        for ins in insns:
            if not (lo <= ins.address < hi):
                continue
            if ins.mnemonic in ("ldrb", "strb", "ldr", "str") and ins.op_str.count("[") == 1:
                mm = re.search(r"\[x\d+, #(0x[0-9a-f]+|[0-9]+)\]", ins.op_str)
                if mm:
                    v = int(mm.group(1), 0)
                    if v < 0x40:
                        offs.add(v)
        strs = [s for s in fn_strings(fn) if s]
        L.append("  0x%x %-16s offsets=%s strs=%s" % (fn, role, [hex(x) for x in sorted(offs)], " | ".join(s[:50] for s in strs)))
    L += ["",
          "Derived layout (from accessor usage + 0x556c):",
          "  +0x000: last-update timestamp (written by 0x556c via 0x3e90 gettimeofday)",
          "  +0x004: u32 file_size (from version record)",
          "  +0x008: 0x1000000 capacity constant",
          "  +0x009: ota_pkg_status (u8; 0x3744 prints 'ota_pkg_status :%d'; power scripts read 1 byte @9)",
          "  +0x00a: download/install stage byte (0x38c4/0x38fc; copied to global 0x1b204)",
          "  +0x00b: ota_dl_status (u8; 0x37ec prints 'ota_dl_status:%d'; set_dl_status writes 2 for recovery, 1 for avb_update)",
          "  +0x00c: float download progress (0x382c write / 0x3860 read)",
          "  +0x010: float install progress (0x3890 write)",
          "  +0x01c: 16-byte version string (0x556c copy)",
          "  +0x02c: 32-byte md5 string (0x556c copy)",
          "  +0x050/+0x058/+0x060/+0x068: pointers into the mmap region for strings at 0x70+ (0x556c)",
          "",
          "## file mapping and locks (ota_mgr)",
          "  mmap target: /userdata/cfg/ota_shm_data (global ptr @0x1b260; size 0x2000; live fd 4)",
          "  lock files: /tmp/ota_filelock (0x7158/0x71c0 fcntl wrapper; live fd 3), /tmp/foo.lock (ota_download)",
          "  SysV shm: /dev/shm/ota_mgr0 via ftok + shmget(0x1b6, 0x70) in 0x54f0; removed by uninit (0x5b60 -> 0x54f0)",
          "  log redirection: fd 1 and fd 2 -> /userdata/applog/ota.log (live)",
          "  child log: /userdata/applog/ota_download_<timestamp>.log (format in 0x3188)",
          ""]
    out["05_ota_mgr_shm_and_files.txt"] = "\n".join(L) + "\n"

    # ---------- 06 update_engine ----------
    u = E["update_engine"]
    uc = C["update_engine"]
    ustr = strings_in(u, 4)
    def find_str_va(needle):
        idx = u.b.find(needle)
        if idx < 0:
            return None
        # VA == file offset for .rodata in these objects; confirm via va_to_off inverse
        for s in u.secs:
            if s["offset"] <= idx < s["offset"] + s["size"] and s["addr"]:
                return s["addr"] + (idx - s["offset"])
        return None
    L = ["# X-02 update_engine: integrity / signature behavior", "",
         "imports (%d): %s" % (len(u.imports()), ", ".join(u.imports())),
         "crypto-related imports: " + ", ".join(x for x in u.imports() if re.search(r"(?i)md5|sha|rsa|ecdsa|evp|hmac|sign|verif|digest|cert|x509", x)),
         ""]
    va = find_str_va(b"md5 : not support sign image.")
    if va is not None:
        refs = uc["tref"].get(va, [])
        L.append("literal 'md5 : not support sign image.' @VA 0x%x; refs=%s; fn=%s" % (
            va, [hex(r) for r in refs], [hex(u.func_of(r, uc["starts"])) for r in refs]))
        for r in refs:
            lo, hi = u.fn_range(u.func_of(r, uc["starts"]), uc["starts"])
            L.append("  enclosing fn 0x%x size=%d calls=%s" % (lo, hi - lo, ", ".join(sorted(set(uc["calls"][a] for a in uc["calls"] if lo <= a < hi)))))
    for needle in [b"MD5Check is ok of %s", b"MD5Check is error of %s", b"Md5Check update.img fwSize:%ld",
                   b"nanddump --bb=skipbad", b"check data", b"/tmp/UpdateInfo"]:
        v = find_str_va(needle)
        if v is not None:
            refs = uc["tref"].get(v, [])
            fns = sorted(set(u.func_of(r, uc["starts"]) for r in refs))
            L.append("literal %r @0x%x refs=%s fn=%s" % (needle.decode(), v, [hex(r) for r in refs], [hex(f) for f in fns]))
    L += ["",
          "update_engine functions for MD5 check: 0xabc0 (nanddump+md5sum for MTD), 0xaed8 (MD5_Init/Update/Final over file),",
          "0xb110/0xb238 (compare/errors), 0xb918 ('Md5Check update.img', calls 0xbab4 -> sign-not-supported literal).",
          "writer of /tmp/UpdateInfo: fn 0x5d08 (unlink, open, write '[ota_info]\\n' + version strings).",
          "",
          "CLI literals: "]
    seen = set()
    for s in sorted(set(x for x in ustr.values() if x.startswith("--"))):
        if len(s) < 160 and s not in seen:
            seen.add(s)
            L.append("  " + s)
    out["06_update_engine_verify.txt"] = "\n".join(L) + "\n"

    # ---------- 07 ota_download ----------
    d = E["ota_download"]
    dc = C["ota_download"]
    dstr = strings_in(d, 5)
    L = ["# X-02 ota_download: flow / verification tools / crypto imports", "",
         "imports (%d): %s" % (len(d.imports()), ", ".join(d.imports())),
         "crypto-related imports: " + (", ".join(x for x in d.imports() if re.search(r"(?i)md5|sha|rsa|ecdsa|evp|hmac|sign|verif|digest|cert|x509", x)) or "(none)"),
         ""]
    pats = ["md5sum %s", "hpatchz", "/tmp/install_ota/rkupdate", "os_check_install_md5.sh",
            "update_engine --%s=", "--misc=other", "--misc=init", "--misc=other_clear",
            "touch /userdata/cfg/ota_finish", "umount /tmp/install_ota", "/tmp/UpdateInfo",
            "check_update_md5sum", "install ota pkt failed", "update uboot failed", "invalid Dictpen version",
            "update ota pkg %s successful", "update full pkg %s successful", "/userdisk/update_ota.img"]
    for p in pats:
        hits = [(off, s) for off, s in dstr.items() if p in s]
        for off, s in hits[:4]:
            L.append("  str 0x%x: %s" % (off, s[:170]))
    L.append("")
    fn = 0x92a0
    lo, hi = d.fn_range(fn, dc["starts"])
    L.append("selected function 0x92a0 size=%d" % (hi - lo))
    dro = d.sec(".rodata"); DRO_LO, DRO_HI = dro["addr"], dro["addr"] + dro["size"]
    ss = []
    for tv, refs in dc["tref"].items():
        if not (DRO_LO <= tv < DRO_HI):
            continue
        for r in refs:
            if lo <= r < hi:
                s = d.cstr(tv)
                if s and len(s) >= 2 and all(32 <= ord(c) < 127 for c in s) and not re.search(r"[0-9a-fA-F]{12,}", s) and s not in ss:
                    ss.append(s)
    L.append("  0x92a0 referenced strings: " + " | ".join(s[:100] for s in ss[:30]))
    cs = []
    for a in sorted(dc["calls"]):
        if lo <= a < hi and dc["calls"][a] not in cs:
            cs.append(dc["calls"][a])
    L.append("  0x92a0 calls: " + ", ".join(cs))
    L.append("  tail: remove(/tmp/UpdateInfo) @0x9904; sync; shell 'touch /userdata/cfg/ota_finish';")
    L.append("        'umount /tmp/install_ota 2>&1'; sem_destroy; exit.")
    L.append("  own version reader 0x755c mirrors ota_mgr 0x52e0 (SLOT/_a/_b, /tmp/UpdateInfo, 99.99.90/99.99.94, 2.0.3).")
    out["07_ota_download_flow.txt"] = "\n".join(L) + "\n"

    # ---------- 08 ADUPS protocol (libdmgr) ----------
    dm = E["libdmgr.so.1"]
    dstrs = strings_in(dm, 4)
    urls = sorted(set(s for s in dstrs.values() if re.match(r"^https?://", s)))
    ad = [u for u in urls if "adups" in u or "abupdate" in u or "rtindiast" in u]
    L = ["# X-02 ADUPS client (libdmgr.so.1) endpoints and protocol literals", ""]
    L.append("de-duplicated http(s) URL literals in libdmgr: total=%d; ADUPS/statistics=%d" % (len(urls), len(ad)))
    for u_ in ad:
        L.append("  " + u_)
    L.append("")
    L.append("v2 host literal: iotapi.abupdate.com (strings contain this host once; live HTTP request observed to it)")
    L.append("URL templates: %s://%s/%s/%s  and  %s://%s/%s/%s/%s/%s/%s")
    L.append("scheme literals: http, https; path/verb literals: register, checkVersion, reportDownResult, reportUpgradeResult,")
    L.append("  keepAlive, ota, product, sign, token, register/v2, checkVersion/v2")
    L.append("")
    fields = ["productId", "deviceId", "timestamp", "sign", "device_data", "models", "oem", "mid", "networkType",
              "appversion", "sdkversion", "deviceType", "platform", "mac", "mcc", "cid", "lac", "rxlev", "mnc",
              "deviceSecret", "updateStatus", "extStr", "downloadStatus", "downStart", "downEnd",
              "version", "file_size", "flags", "delta_id", "md5sum", "delta_url", "release_note", "meta_data",
              "event_id", "upgraded", "upgraded_desc", "dl_desc", "dl_start_time", "dl_end_time",
              "policy", "segmentMd5", "deltaUrl", "deltaID", "deltaId", "token"]
    present = sorted(set(f for f in fields if dm.b.find(("\0" + f + "\0").encode()) >= 0 or dm.b.find((f + ":").encode()) >= 0))
    L.append("protocol field literals located in libdmgr bytes (%d/%d): %s" % (len(present), len(fields), ", ".join(present)))
    L.append("  (presence = raw byte-literal match; schema strings like 'md5sum:string' also present)")
    L.append("")
    L.append("verification/naming literals:")
    for nm in ["verify_file", "verify_file_md5", "create_signature_data", "md5sum", "segmentMd5", "md5",
               "report_result_is_ok", "register_result_is_ok", "really_do_download", "download_work_func"]:
        L.append("  %s: %s" % (nm, "present" if dm.b.find(nm.encode()) >= 0 else "absent"))
    L.append("")
    L.append("live observation (recorded, sanitized; see 11_live_ota_log_sanitized.txt):")
    L.append("  libcurl verbose log -> Connected to iotapi.abupdate.com port 80; POST /register/<productId> HTTP/1.1;")
    L.append("  POST /product/<productId>/<TOKEN-REDACTED>/ota/checkVersion HTTP/1.1; HTTP/1.1 200 OK (chunked).")
    out["08_adups_protocol.txt"] = "\n".join(L) + "\n"

    # ---------- 09 SKU table counts ----------
    models = sorted(set(s for s in (m.cstr(v) for v in [0]) if False))
    # scan ota_mgr raw for NUL-separated strings
    raw_strings = [x.group().decode("latin1") for x in re.finditer(rb"[ -~]{3,}", m.b)]
    y = sorted(set(s for s in raw_strings if s.startswith("youdao-")))
    hx = sorted(set(s for s in raw_strings if re.fullmatch(r"[0-9a-f]{32}", s)))
    ids = sorted(set(s for s in raw_strings if re.fullmatch(r"1[6-9][0-9]{8}", s)))
    sk = sorted(set(s for s in raw_strings if re.fullmatch(r"YD[A-Z0-9]+(?:-[0-9])?", s)))
    L = ["# X-02 embedded SKU/product table in ota_mgr .rodata (counts only; values redacted)", "",
         "model strings (youdao-*): %d" % len(y),
         "32-hex productSecret-shaped strings: %d (values not printed)" % len(hx),
         "10-digit productId-shaped strings: %d" % len(ids),
         "SKU code-shaped strings (YD*): %d" % len(sk),
         "",
         "usage: ADUPS init function 0x3ee0 selects one record by platform/board globals, then calls",
         "dmgr_register_deviceinfo for oem, deviceType, platform, models, mid, productId, productSecret,",
         "appversion, networkType; dmgr_register_notifier registers check callback 0x33c4 and download callback 0x39cc.",
         "live device selected record whose productId/oem match the SKU code YDPX7-1 (productSecret redacted in live log).",
         ""]
    out["09_sku_table_counts.txt"] = "\n".join(L) + "\n"

    if write_files:
        os.makedirs(out_dir, exist_ok=True)
        for fn_, txt in out.items():
            with open(os.path.join(out_dir, fn_), "w", encoding="utf-8", newline="\n") as f:
                f.write(txt)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin-dir", default=os.environ.get("OTA_BIN_DIR", ""))
    ap.add_argument("--out-dir", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args()
    if not a.bin_dir:
        sys.stderr.write("need --bin-dir (scratch dir with the five rootfs objects) or OTA_BIN_DIR\n")
        return 2
    res = analyze_static(a.bin_dir, a.out_dir, write_files=True)
    for k, v in res.items():
        print("%s bytes=%d" % (k, len(v.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())