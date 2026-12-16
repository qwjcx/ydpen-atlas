#!/usr/bin/env python3
"""Build evidence/X-02/manifest.json (E-<sha256[:12]>) from the bucket files."""
import hashlib, json, os

BUCKET = os.path.dirname(os.path.abspath(__file__))          # .../evidence/X-02/scripts
BUCKET = os.path.dirname(BUCKET)                              # .../evidence/X-02
ROOT = os.path.dirname(os.path.dirname(BUCKET))               # repository root
REL = os.path.relpath(BUCKET, ROOT).replace(os.sep, "/")

ORDER = [
    ("01_inputs_binaries.txt", "replay", "inputs: 5 rootfs_x objects (bytes, sha256, DT_NEEDED, sections, dynsym counts, exports)"),
    ("02_ota_mgr_control_protocol.txt", "replay", "yd_ota_mgr.control action table (15 actions + terminator), dispatch targets, response JSON schema/branch table, event ids 61/62, observed messages"),
    ("03_ota_mgr_functions.txt", "replay", "ota_mgr eh_frame function map: PLT calls and .rodata string refs (SKU table literals excluded)"),
    ("04_ota_mgr_state_machine.txt", "replay", "check/login/download/install state flow: version getter, check thread, callbacks (notify 1-3, 4-8), worker, launcher, unpack"),
    ("05_ota_mgr_shm_and_files.txt", "replay", "ota_shm_data accessor offsets and derived layout; mmap, SysV shm, locks, log files"),
    ("06_update_engine_verify.txt", "replay", "update_engine imports (only MD5 crypto), sign-not-supported literal + owner fn, MD5 check fns, /tmp/UpdateInfo writer, misc/partition CLI"),
    ("07_ota_download_flow.txt", "replay", "ota_download imports (no crypto), update_engine/hpatchz/rkupdate/md5sum commands, /tmp/UpdateInfo removal and ota_finish tail"),
    ("08_adups_protocol.txt", "replay", "libdmgr ADUPS endpoints (18 FOTA+2 stats), iotapi.abupdate.com host, URL templates, protocol field literals, verify_file* names, live HTTP observation"),
    ("09_sku_table_counts.txt", "replay", "ota_mgr embedded SKU table counts only (60 records/60 secrets/59 ids/32 SKU codes; values redacted)"),
    ("10_live_probe_runtime.txt", "recorded", "read-only live capture (sanitized): ps/fds/maps/env, state files, ota_shm first bytes, UpdateInfo content, misc display"),
    ("11_live_ota_log_sanitized.txt", "recorded", "sanitized /userdata/applog/ota.log (170 lines): set_dl_status -> init -> chk_ver -> ADUPS HTTP port 80 register/checkVersion -> no new version"),
    ("README.md", "recorded", "evidence package notes: method, sanitization, replay, limits; raw Tier 0 in private vault"),
    ("scripts/x02_analysis.py", "replay", "static analyzer/generator for 01..09 (stdlib ELF + capstone; OTA_BIN_DIR/--bin-dir)"),
    ("scripts/sanitize_live_x02.py", "replay", "sanitizer: raw vault probe/log -> 10/11 (IPv4/token/credential redaction)"),
    ("scripts/probe_live_x02.sh", "recorded", "read-only device probe script (ssh stdin sh -s; no writes)"),
    ("scripts/make_manifest.py", "replay", "manifest builder (sha256 -> E-id)"),
]

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def main():
    arts = []
    for i, (name, mode, desc) in enumerate(ORDER, 1):
        p = os.path.join(BUCKET, name.replace("/", os.sep))
        if not os.path.isfile(p):
            raise SystemExit("missing " + name)
        h = sha(p)
        arts.append({
            "alias": "X-02#%d" % i,
            "id": "E-" + h[:12],
            "path": REL + "/" + name,
            "sha256": h,
            "bytes": os.path.getsize(p),
            "replay": mode,
            "tags": ["Tier1", mode],
            "description": desc,
        })
    mf = {
        "bucket": "X-02",
        "snapshot": "SNAP-2026-12-15",
        "schema": "X-02 manifest v1",
        "note": "E-<sha256[:12]> 指向 evidence/X-02/ 下公开脱敏产物；Tier 0 原始物（raw ota.log 含 productSecret、raw probe、原始二进制）仅存私有 vault_evidence_raw/X-02/，不在公开 evidence/。",
        "updated_at": "2026-12-16",
        "artifacts": arts,
    }
    out = os.path.join(BUCKET, "manifest.json")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(mf, f, ensure_ascii=False, indent=2)
        f.write("\n")
    for a in arts:
        print(a["alias"], a["id"], a["path"], a["bytes"])

if __name__ == "__main__":
    main()
