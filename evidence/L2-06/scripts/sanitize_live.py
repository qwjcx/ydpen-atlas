# -*- coding: utf-8 -*-
"""Sanitize raw live capture into evidence/L2-06/out_live_runtime.txt."""
import re, sys, os, hashlib, time
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "_raw_live2.txt")
dst = os.path.join(HERE, "out_live_runtime.txt")
t = open(src, encoding="utf-8", errors="replace").read()
t = t.replace("\ufeff", "")
subs = [
    (r"MEB0[0-9A-Za-z]+", "MEB0..."),
    (r"\b192\.168\.\d+\.\d+\b", "<pen-ip>"),
    (r"\b103\.205\.\d+\.\d+\b", "<server-ip>"),
    (r"\b(?:" + ":".join(["0-9A-Fa-f"] * 0) + r")(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b", "<MAC>"),
    (r"YoudaoDictionaryPen[-_][0-9A-Za-z]+", "<hostname>"),
    (r"root@(?!notty)[0-9A-Za-z._-]+", "root@<host>"),
]
cnt = {}
for pat, rep in subs:
    t, n = re.subn(pat, rep, t)
    cnt[pat[:24]] = n
open(dst, "w", encoding="utf-8", newline="\n").write(t)
h = hashlib.sha256(t.encode("utf-8")).hexdigest()
print("wrote", dst, len(t), "chars; sha256", h)
print("subs:", cnt)
for pat in [r"MEB0[0-9A-Fa-f]{4,}", r"192\.168\.", r"103\.205\.", r"BEGIN [A-Z ]*PRIVATE KEY"]:
    hits = re.findall(pat, t)
    print("residual", pat, len(hits))
