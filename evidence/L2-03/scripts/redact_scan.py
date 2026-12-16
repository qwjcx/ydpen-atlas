import os, re, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BASE = os.path.join(ROOT, "evidence", "L2-03")
DOCS = [os.path.join(ROOT, "docs", "L2-03-run星服务.md")]
PAT = [
 ("full_SN", re.compile(r"MEB0[A-Za-z0-9_-]{4,}")),
 ("private_ip", re.compile(r"\b192\.168\.\d+\.\d+\b")),
 ("mac", re.compile(r"(?<![0-9A-Fa-f:])([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}(?![0-9A-Fa-f:])")),
 ("privkey", re.compile(r"BEGIN [A-Z ]*PRIVATE KEY")),
 ("win_path", re.compile(r"(?<!\\)(?:[A-Za-z]:\\)[A-Za-z0-9_]")),
 ("server_home", re.compile("/home/" + "yd" + "pen")),
]
hits = []
files = []
for dp, dn, fn in os.walk(BASE):
    for f in fn:
        files.append(os.path.join(dp, f))
for f in DOCS:
    if os.path.isfile(f): files.append(f)
for fp in files:
    try: t = open(fp, encoding="utf-8").read()
    except Exception: continue
    for name, rx in PAT:
        for m in rx.finditer(t):
            # manifest.json 里的自述文本也会被扫到
            hits.append((os.path.relpath(fp, ROOT), name, m.group(0)[:40]))
print("files_scanned=%d hits=%d" % (len(files), len(hits)))
for h in hits[:40]: print("HIT", h)
