#!/usr/bin/env python3
# redact_scan.py - scan L2-01 evidence + card for forbidden patterns.
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVD = HERE.parent
ATLAS = EVD.parent.parent
pats = [
    ("win-abs-path", re.compile(r"(?:^|[\s\"'(=])[A-Za-z]:[\\/][A-Za-z0-9_.$-]")),
    ("lan-ip", re.compile(r"192\.168\.")),
    ("server-ip", re.compile(r"103\.205\.254")),
    ("server-key", re.compile(r"server_key")),
    ("full-sn", re.compile(r"MEB0[0-9A-Za-z]{4,}")),
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("home-abs", re.compile(r"/(?:home|Users)/[A-Za-z0-9_.-]+/")),
]
targets = [EVD / "manifest.json"] + [p for p in EVD.rglob("*") if p.is_file() and p.suffix in (".txt", ".sh", ".py", ".md") and p.name != "redact_scan.py"]
for a in sys.argv[1:]:
    targets.append(Path(a))
hits = 0
for p in targets:
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except Exception as ex:
        print("skip", p, ex); continue
    for i, line in enumerate(text.splitlines(), 1):
        for name, rx in pats:
            if rx.search(line):
                hits += 1
                try:
                    rel = p.resolve().relative_to(ATLAS).as_posix()
                except Exception:
                    rel = p.name
                print("HIT %s:%d [%s] %s" % (rel, i, name, line.strip()[:120]))
print("REDACT hits=%d files=%d" % (hits, len(targets)))
sys.exit(1 if hits else 0)
