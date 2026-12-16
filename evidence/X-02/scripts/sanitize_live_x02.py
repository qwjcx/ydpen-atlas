#!/usr/bin/env python3
"""Sanitize X-02 live captures (Tier 0 -> Tier 1).

Inputs are private vault copies:
  raw probe stdout (read-only ssh script) and raw /userdata/applog/ota.log.
Outputs (default ../):
  10_live_probe_runtime.txt
  11_live_ota_log_sanitized.txt

Redactions: IPv4 -> <IP> (private /16 -> <pen-ip>), 32+ hex -> <REDACTED-CRED len=N>,
/product/<digits>/<token> -> /product/<digits>/<TOKEN-REDACTED>, >=15 digits -> <SN-REDACTED>,
non-empty SN= value -> <SN-REDACTED>.
"""
import argparse, os, re, sys

HEX_RE = re.compile(r"\b[0-9a-fA-F]{24,}\b")
IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
TOK_RE = re.compile(r"(/product/\d+/)([0-9a-fA-F]{6,}|[A-Za-z0-9_-]{12,})")
LONGNUM_RE = re.compile(r"\b\d{15,}\b")
SN_RE = re.compile(r"(?m)^(SN=)(.+)$")
WINPATH_RE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/][^\s\"']+")


def sanitize(text):
    counts = {}

    def sub(pat, repl, key, s):
        s2, n = pat.subn(repl, s)
        counts[key] = counts.get(key, 0) + n
        return s2

    t = text
    t = sub(re.compile(r"192[.]168[.]\d{1,3}[.]\d{1,3}"), "<pen-ip>", "pen_ip", t)
    t = sub(IP_RE, "<IP>", "ip", t)
    t = sub(TOK_RE, r"\1<TOKEN-REDACTED>", "token_path", t)
    t = sub(re.compile(r"([0-9a-fA-F]{32,})"), lambda m: "<REDACTED-CRED len=%d>" % len(m.group(1)), "hex_cred", t)
    t = sub(LONGNUM_RE, "<SN-REDACTED>", "longnum", t)
    t = sub(SN_RE, lambda m: m.group(1) + "<SN-REDACTED>", "sn", t)
    t = sub(WINPATH_RE, "<LOCAL-PATH>", "winpath", t)
    return t, counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-probe", required=True)
    ap.add_argument("--raw-log", required=True)
    ap.add_argument("--out-dir", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)

    probe_raw = open(a.raw_probe, "rb").read().decode("utf-8", "replace")
    noise = re.compile(r"^(ssh : sh:|所在位置|\s*\+|\s*CategoryInfo|\s*FullyQualifiedErrorId|\s*: not found\s*$|\s*~+\s*$)")
    probe_raw = "\n".join(ln for ln in probe_raw.splitlines() if not noise.match(ln))
    probe = sanitize(probe_raw)
    L = ["# X-02 live read-only runtime capture (recorded; sanitized)",
         "# source: read-only SSH stdin script (evidence/X-02/scripts/probe_live_x02.sh)",
         "# raw Tier 0 copy: vault_evidence_raw/X-02/raw_probe_runtime.txt (not in public evidence/)",
         "# device paths are as observed; IPv4 -> <IP>/<pen-ip>; credentials/SN/token never printed",
         "# ---------- sanitized device output ----------",
         probe[0].rstrip("\n"), ""]
    with open(os.path.join(a.out_dir, "10_live_probe_runtime.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))

    raw = open(a.raw_log, "rb").read()
    txt = raw.decode("utf-8", "replace")
    san, counts = sanitize(txt)
    lines = san.splitlines()
    H = ["# X-02 /userdata/applog/ota.log (recorded; sanitized)",
         "# raw Tier 0 copy: vault_evidence_raw/X-02/ota.log.raw (contains productSecret; not in public evidence/)",
         "# raw bytes=%d decoded_lines=%d; redactions=%s" % (len(raw), len(txt.splitlines()), counts),
         "# productSecret values replaced by <REDACTED-CRED len=32>; URL token segment replaced; IPs replaced",
         "# ---------- sanitized log lines ----------"]
    for i, ln in enumerate(lines, 1):
        H.append("%03d| %s" % (i, ln))
    H.append("")
    with open(os.path.join(a.out_dir, "11_live_ota_log_sanitized.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(H))
    print("10 bytes=%d  11 raw=%d lines=%d redactions=%s" % (
        os.path.getsize(os.path.join(a.out_dir, "10_live_probe_runtime.txt")), len(raw), len(lines), counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())