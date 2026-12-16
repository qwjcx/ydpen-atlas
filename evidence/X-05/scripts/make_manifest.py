#!/usr/bin/env python3
"""Build evidence/X-05/manifest.json: E-<sha256[:12]> for every public artifact."""
import hashlib, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EV = HERE.parent                      # evidence/X-05
REPO = EV.parents[1]                  # ydpen-atlas

DESC = {
    "01_firmware_inventory.txt": ("replay", "rootfs_x firmware inventory: 10 files (path, bytes, mode, sha256, first 24 bytes, strings head), rtlbt empty dir, totals"),
    "02_driver_firmware_map.txt": ("replay", "driver firmware strings: bes2600 fw names/paths, hynitron_touch embedded cst*_fw objects (cst3240_fw 16352 B), modinfo"),
    "03_iqfiles_config.txt": ("replay", "/etc/iqfiles 14 JSON: bytes, sha256, top-level keys, sensor_calib entry count"),
    "04_configs_scripts.txt": ("replay", "loader/config scripts: S40network, bt_load_bes2600_firmware, set_rk817_config, wifi_ap6xxx_rftest.sh, load_3A_server.sh, runWpas, librkaiq.so IQ naming, hal-press AW8680X paths"),
    "05_dmesg_snapshot_excerpt.txt": ("replay", "SNAP dmesg <=30s peripheral/firmware lines (241 of 3574), MAC redacted to <mac>"),
    "06_live_probe.txt": ("recorded", "2026-12-16 17:22 CST read-only pen probe: sha256 cross-check, firmware_class, sysfs, /proc/modules, rkaiq fd, /data/cfg, interrupts"),
    "07_derived_counts.txt": ("replay", "derived counts: firmware 10 files 861680 B; iqfiles 14; hynitron cst fw objects 10 (175160 B); live==snapshot firmware 10/10, modules 6/6"),
    "README.md": ("replay", "evidence pack README: scope, methods, redaction, reproduction, limits"),
    "scripts/derive_counts.py": ("replay", "derived counts + live-vs-snapshot hash cross-check generator"),
    "scripts/extract_dmesg.py": ("replay", "snapshot dmesg firmware-line extractor (MAC redaction)"),
    "scripts/pen_probe_live.sh": ("recorded", "read-only device probe script (ssh stdin sh -s; no writes)"),
    "scripts/server_probe_configs.sh": ("replay", "read-only rootfs_x script/config extractor"),
    "scripts/server_probe_drivers.sh": ("replay", "read-only rootfs_x driver strings/symbols extractor"),
    "scripts/server_probe_inventory.sh": ("replay", "read-only rootfs_x firmware file inventory extractor"),
    "scripts/server_probe_iqfiles.sh": ("replay", "read-only rootfs_x /etc/iqfiles inventory extractor"),
}

ORDER = [
    "01_firmware_inventory.txt", "02_driver_firmware_map.txt", "03_iqfiles_config.txt",
    "04_configs_scripts.txt", "05_dmesg_snapshot_excerpt.txt", "06_live_probe.txt",
    "07_derived_counts.txt", "README.md",
    "scripts/extract_dmesg.py", "scripts/derive_counts.py", "scripts/make_manifest.py",
    "scripts/server_probe_inventory.sh", "scripts/server_probe_drivers.sh",
    "scripts/server_probe_configs.sh", "scripts/server_probe_iqfiles.sh",
    "scripts/pen_probe_live.sh",
]

def main():
    arts = []
    for n, rel in enumerate(ORDER, 1):
        p = EV / rel
        b = p.read_bytes()
        h = hashlib.sha256(b).hexdigest()
        replay, desc = DESC.get(rel, ("replay", "read-only probe/builder script (see README)"))
        arts.append({
            "alias": "X-05#%d" % n,
            "id": "E-" + h[:12],
            "path": "evidence/X-05/" + rel,
            "sha256": h,
            "bytes": len(b),
            "replay": replay,
            "tags": ["Tier1", replay],
            "description": desc,
        })
    man = {
        "bucket": "X-05",
        "snapshot": "SNAP-2026-12-15",
        "schema": "X-05 manifest v1",
        "note": "E-<sha256[:12]> 指向 evidence/X-05/ 下公开脱敏产物；未复制固件二进制本体；live 证据为 2026-12-16 只读探针。",
        "updated_at": "2026-12-16",
        "artifacts": arts,
    }
    (EV / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for a in arts:
        print(a["alias"], a["id"], a["bytes"], a["path"])

if __name__ == "__main__":
    main()
