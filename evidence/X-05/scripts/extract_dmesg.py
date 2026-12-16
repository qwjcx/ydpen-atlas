#!/usr/bin/env python3
"""X-05: extract boot-window peripheral/firmware lines from the snapshot dmesg.
Source default: <repo-parent>/fw_dump/meta/dmesg.txt (snapshot SNAP-2026-12-15).
Output: evidence/X-05/05_dmesg_snapshot_excerpt.txt (MAC-address redacted).
Usage: python3 extract_dmesg.py [--dmesg PATH] [--out PATH]
"""
import argparse, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_DMESG = HERE.parents[3] / "fw_dump" / "meta" / "dmesg.txt"
DEFAULT_OUT = HERE.parent / "05_dmesg_snapshot_excerpt.txt"

PAT = re.compile(r"firmware|Firmware|best2002|bes2600|hynitron|\[HYN\]|cst3|aw8680|aw883|rk817-codec|panel-simple|sc2356|gc05a2|dw9714|regulatory|hci_uart|HCI UART|Bluetooth:|input: |mmc1|RFKILL|factory section|hci0")
NOISE = re.compile(r"pwr_set_busy_event_with_timeout_async|bes2600_hw_scan|scan_work|scan_complete|set_key|update_pwr_table|sta_add|read gsensor|mir3da_close|mir3da_open")
TIME = re.compile(r"^\[\s*([0-9]+\.[0-9]+)\]")
MAC = re.compile(r"\b([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}\b")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dmesg", default=str(DEFAULT_DMESG))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    a = ap.parse_args()
    lines = Path(a.dmesg).read_text(encoding="utf-8", errors="replace").splitlines()
    keep = []
    for ln in lines:
        m = TIME.match(ln)
        if not m:
            continue
        t = float(m.group(1))
        if t > 30.0:
            continue
        if NOISE.search(ln):
            continue
        if PAT.search(ln):
            keep.append(MAC.sub("<mac>", ln))
    hdr = [
        "# X-05 snapshot dmesg excerpt (SNAP-2026-12-15, fw_dump/meta/dmesg.txt)",
        "# filter: timestamp <= 30 s, peripheral/firmware keywords, noisy bes2600 async/bat lines dropped",
        "# redaction: MAC-like tokens -> <mac>; total source lines = %d; kept lines = %d" % (len(lines), len(keep)),
    ]
    Path(a.out).write_text("\n".join(hdr + keep) + "\n", encoding="utf-8")
    print("source_lines=%d kept=%d out=%s" % (len(lines), len(keep), Path(a.out).name))

if __name__ == "__main__":
    main()
