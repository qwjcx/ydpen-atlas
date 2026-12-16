#!/usr/bin/env python3
# L8-02 command-execution channel scan v2 (READ-ONLY over extracted rootfs_x tree).
# Emits one JSON bundle on stdout. No writes to the tree; no device access.
import os, sys, json, hashlib, re, time, stat

ROOT = os.environ["ROOTFS_X"]  # pass the extracted system_a tree path via env (never hardcode host paths)

EXEC_SYMS = {
    "system","popen","pclose","execl","execlp","execle","execv","execvp","execvpe",
    "execve","execveat","posix_spawn","posix_spawnp","fork","vfork","daemon","wordexp",
    "dlopen","dlsym",
}
BRIDGE_SUBSTR = ("console_run", "run_cmd", "exec_cmd", "shell_exec", "run_shell")
WATCH = {"adbd","adb","guardian_run","update_engine","ota_mgr","ota_download","switchPartition",
         "libfalcon.so","libydhal_base.so","miniapp","busybox","runOtaMgr","runDictPen",
         "S98usbdevice","usbconfig","usbdevice_action.sh","adbd_auth.sh","miniapp_cli",
         "libjsapi_export_core.so","libjsapi_export_secondary.so","libydal_business_core.so",
         "libyddal_core.so","libyddal_adapter_core.so","ota_state","update_engine_sideload"}

from elftools.elf.elffile import ELFFile

def sha12(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()[:12]

def head(p, n=4):
    try:
        with open(p, "rb") as f:
            return f.read(n)
    except OSError:
        return b""

def first_line(p, n=120):
    b = head(p, 256)
    if b.startswith(b"#!"):
        return b.split(b"\n", 1)[0][:n].decode("utf-8", "replace")
    return ""

def mode_of(p):
    try:
        st = os.lstat(p)
        return "%04o" % stat.S_IMODE(st.st_mode), st.st_size, st.st_uid, st.st_gid
    except OSError:
        return "", 0, 0, 0

elf_rows = []
cmd_strings = []
watch = {}
scripts_rows = []
script_hits = []
config_lines = []
jsapi_rows = []
jsapi_libs = []
mode_rows = []

STR_PATS = [
    ("ubus_cmd", re.compile(rb"ubus (call|send|invoke|listen)[^\x00]{0,100}")),
    ("update_engine", re.compile(rb"[\x20-\x7e]{0,30}update_engine[\x20-\x7e]{0,70}")),
    ("sh_c", re.compile(rb"[\x20-\x7e]{0,24}/bin/sh[\x20-\x7e]{0,12}-c[\x20-\x7e]{0,50}")),
    ("sys_config", re.compile(rb"[\x20-\x7e]{0,30}sys_config[\x20-\x7e]{0,50}")),
    ("adb_cmd", re.compile(rb"[\x20-\x7e]{0,30}(usb_adb_en|setAdbEnable|/tmp/\.adbOn)[\x20-\x7e]{0,60}")),
]

def dyn_syms(ef):
    sec = ef.get_section_by_name(".dynsym")
    if sec is None:
        return
    for s in sec.iter_symbols():
        name = s.name
        if not name:
            continue
        yield s, name.split("@")[0]

def elf_scan(p):
    rel = os.path.relpath(p, ROOT)
    try:
        size = os.path.getsize(p)
    except OSError:
        return
    if size > 100 * 1024 * 1024:
        return
    base = os.path.basename(p)
    try:
        with open(p, "rb") as f:
            ef = ELFFile(f)
            e_mach = ef.header.get("e_machine")
            und = set(); deff = set(); n_und = 0; n_def = 0
            for s, base_sym in dyn_syms(ef):
                if s["st_shndx"] == "SHN_UNDEF":
                    n_und += 1
                    if base_sym in EXEC_SYMS or any(k in base_sym for k in BRIDGE_SUBSTR) or base_sym.startswith("ubus_"):
                        und.add(base_sym)
                else:
                    n_def += 1
                    if base_sym in EXEC_SYMS or any(k in base_sym for k in BRIDGE_SUBSTR):
                        deff.add(base_sym)
            und = sorted(und); deff = sorted(deff)
            is_watch = base in WATCH or "jsapi_export" in base
            if (und or deff or is_watch) and size <= 60 * 1024 * 1024:
                elf_rows.append({"path": rel, "bytes": size,
                                 "sha12": sha12(p) if (und or deff or is_watch) else "",
                                 "mach": e_mach, "def": n_def, "und": n_und,
                                 "exec_imports": und, "exec_defined": deff})
            if is_watch:
                watch.setdefault(base, []).append({
                    "path": rel, "bytes": size, "sha12": sha12(p), "mode": mode_of(p)[0],
                    "ubus_imports": [s for s in und if s.startswith("ubus_")],
                    "exec_imports": und, "exec_defined": deff,
                })
    except Exception as e:
        return
    # string scan only for ELFs with exec/bridge imports or watch-listed
    if not (und and (any(s in EXEC_SYMS for s in und) or any(any(k in s for k in BRIDGE_SUBSTR) for s in und)) or base in WATCH):
        return
    try:
        with open(p, "rb") as f:
            data = f.read(6 * 1024 * 1024)
        for tag, rx in STR_PATS:
            seen = set()
            for m in rx.finditer(data):
                s = m.group(0)[:150]
                if s in seen:
                    continue
                seen.add(s)
                if len(seen) > 4:
                    break
                cmd_strings.append({"path": rel, "tag": tag, "text": s.decode("utf-8", "replace")})
    except OSError:
        pass

SCRIPT_HIT_PATS = [
    ("update_engine", re.compile(r"update_engine")),
    ("ubus", re.compile(r"\bubus\b")),
    ("eval", re.compile(r"\beval\b")),
    ("sh_c", re.compile(r"sh\s+-c")),
    ("setprop", re.compile(r"\bsetprop\b")),
    ("insmod", re.compile(r"\b(insmod|rmmod)\b")),
    ("reboot", re.compile(r"\b(reboot|poweroff)\b")),
    ("adb", re.compile(r"adb|setAdbEnable")),
]
CFG_PATS = [
    ("sys_config", re.compile(r"sys_config")),
    ("wpas", re.compile(r"wpas\.conf|wpa_supplicant")),
    ("debug_cfg", re.compile(r"debug\.cfg")),
    ("usb_config", re.compile(r"\.usb_config|usb_config")),
    ("bt_conf", re.compile(r"bt_|bluetooth|bluez|btmgmt", re.I)),
    ("ota", re.compile(r"update_engine|ota_mgr|ota_download|switchPartition|check_ota")),
]

def read_text(p, cap=200000):
    try:
        with open(p, "rb") as f:
            b = f.read(cap)
        if b"\x00" in b[:4096]:
            return None
        return b.decode("utf-8", "replace")
    except OSError:
        return None

def script_scan(p):
    rel = os.path.relpath(p, ROOT)
    txt = read_text(p)
    if txt is None:
        return
    lines = txt.splitlines()
    scripts_rows.append({"path": rel, "bytes": os.path.getsize(p), "sha12": sha12(p),
                         "shebang": first_line(p), "lines": len(lines), "mode": mode_of(p)[0]})
    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        for tag, rx in SCRIPT_HIT_PATS:
            if rx.search(s):
                script_hits.append({"path": rel, "line": i, "tag": tag, "text": s[:200]})
                break
        for tag, rx in CFG_PATS:
            if rx.search(s):
                config_lines.append({"path": rel, "line": i, "tag": tag, "text": s[:200]})
                break

t0 = time.time()
n_files = 0; n_elf = 0; n_script = 0; n_symlink = 0
for dirpath, dirnames, filenames in os.walk(ROOT, followlinks=False):
    for fn in filenames:
        p = os.path.join(dirpath, fn)
        try:
            st = os.lstat(p)
        except OSError:
            continue
        n_files += 1
        if stat.S_ISLNK(st.st_mode):
            n_symlink += 1
            continue
        if not stat.S_ISREG(st.st_mode):
            continue
        h = head(p, 4)
        if h == b"\x7fELF":
            n_elf += 1
            elf_scan(p)
        elif h[:2] == b"#!":
            n_script += 1
            script_scan(p)

JS_RISK = re.compile(r"(exec|system|popen|shell|command|writeFile|writeData|writeAt|remove|delete|createFile|createDir|createDirectory|mkdir|copyFile|rename|download|saveFile|setAdb|reboot|shutdown|install|upgrade|mount|chmod|unzip|extract|setDate|setTime|factory)", re.I)
jsapi_paths = []
for r in (os.path.join(ROOT, "etc", "miniapp", "jsapis"), os.path.join(ROOT, "usr", "lib"), os.path.join(ROOT, "oem")):
    if not os.path.isdir(r):
        continue
    for dp, dn, fns in os.walk(r):
        for fn in fns:
            if "jsapi" in fn and fn.endswith(".so"):
                jsapi_paths.append(os.path.join(dp, fn))
for p in sorted(set(jsapi_paths)):
    rel = os.path.relpath(p, ROOT)
    try:
        with open(p, "rb") as f:
            ef = ELFFile(f)
            names = []
            for s, base_sym in dyn_syms(ef):
                if s["st_shndx"] != "SHN_UNDEF" and JS_RISK.search(base_sym):
                    names.append((base_sym, hex(s["st_value"]), s["st_size"]))
        jsapi_libs.append({"path": rel, "bytes": os.path.getsize(p), "sha12": sha12(p), "risky_exports": len(names)})
        for n in sorted(set(names)):
            jsapi_rows.append({"path": rel, "symbol": n[0], "addr": n[1], "size": n[2]})
    except Exception as e:
        jsapi_libs.append({"path": rel, "error": str(e)})

jq_probe = []
for cand in ("usr/lib/libfalcon.so",):
    p = os.path.join(ROOT, cand)
    if os.path.isfile(p):
        try:
            with open(p, "rb") as f:
                ef = ELFFile(f)
                symtab = ef.get_section_by_name(".symtab") or ef.get_section_by_name(".dynsym")
                for s in symtab.iter_symbols():
                    if not s.name:
                        continue
                    if re.search(r"JSProcess.*exec|JSFsModule.*(rm|mkdir|readFile)|JSHttp.*download|JSDatabase.*exec|JSProcessModule", s.name):
                        jq_probe.append({"file": cand, "symbol": s.name, "addr": hex(s["st_value"]), "size": s["st_size"],
                                         "defined": s["st_shndx"] != "SHN_UNDEF"})
        except Exception as e:
            jq_probe.append({"file": cand, "error": str(e)})

mode_targets = ["usr/bin/adbd","usr/bin/adb","usr/bin/adbd_auth.sh","usr/bin/guardian_run","usr/bin/update_engine",
                "usr/bin/ota_mgr","usr/bin/ota_download","usr/bin/switchPartition","usr/bin/busybox","usr/bin/sh",
                "bin/sh","usr/bin/miniapp","usr/bin/miniapp_cli","usr/lib/libydhal_base.so","usr/lib/libfalcon.so",
                "etc/init.d/S98usbdevice","etc/init.d/S50launcher","etc/init.d/S01systeminit","etc/init.d/S22-app-launcher",
                "usr/bin/runDictPen","usr/bin/runOtaMgr","usr/bin/runWifiMgr","usr/bin/runBtMgr","usr/bin/usbconfig",
                "usr/bin/usbdevice_action.sh"]
for t in mode_targets:
    p = os.path.join(ROOT, t)
    if os.path.lexists(p):
        m, sz, uid, gid = mode_of(p)
        mode_rows.append({"path": t, "exists": True, "mode": m, "bytes": sz, "uid": uid, "gid": gid,
                          "sha12": sha12(p) if os.path.isfile(p) and not os.path.islink(p) else "",
                          "islink": os.path.islink(p), "link": os.readlink(p) if os.path.islink(p) else ""})
    else:
        mode_rows.append({"path": t, "exists": False})

initd = []
idir = os.path.join(ROOT, "etc", "init.d")
if os.path.isdir(idir):
    for fn in sorted(os.listdir(idir)):
        p = os.path.join(idir, fn)
        if os.path.isfile(p):
            m, sz, uid, gid = mode_of(p)
            initd.append({"name": fn, "mode": m, "bytes": sz, "uid": uid, "gid": gid,
                          "sha12": sha12(p), "shebang": first_line(p)})

by_dir = {}
for r in scripts_rows:
    d = os.path.dirname(r["path"])
    by_dir[d] = by_dir.get(d, 0) + 1
top_dirs = sorted(by_dir.items(), key=lambda kv: -kv[1])[:40]

def dedupe_rows(rows, key):
    seen = set(); out = []
    for r in rows:
        k = tuple(r.get(x) for x in key)
        if k in seen: continue
        seen.add(k); out.append(r)
    return out

bundle = {
  "meta": {
    "root": "rootfs_x (system_a erofs extract, read-only)", "python": sys.version.split()[0],
    "elapsed_s": round(time.time() - t0, 1), "files_walked": n_files, "symlinks": n_symlink,
    "elf_count": n_elf, "script_count": n_script,
    "note": "Static snapshot (SNAP-2026-12-15) read from server extracted tree; no device writes.",
  },
  "elf_rows": elf_rows,
  "cmd_strings": dedupe_rows(cmd_strings, ("path","tag","text")),
  "watch": watch,
  "scripts_rows": scripts_rows,
  "script_hits": script_hits,
  "config_lines": dedupe_rows(config_lines, ("path","line","tag")),
  "jsapi_libs": jsapi_libs,
  "jsapi_rows": dedupe_rows(jsapi_rows, ("path","symbol","addr")),
  "jq_probe": jq_probe,
  "mode_rows": mode_rows,
  "initd": initd,
  "scripts_by_dir": top_dirs,
}
sys.stdout.write(json.dumps(bundle, ensure_ascii=False))
