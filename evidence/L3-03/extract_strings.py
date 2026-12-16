#!/usr/bin/env python3
"""Extract printable strings (len>=4) from the 21 L3-03 libraries and topic excerpts."""
import os, re, json, sys
WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_work")
OUT = os.path.dirname(os.path.abspath(__file__))
libs = sorted(f for f in os.listdir(WORK) if f.endswith(".so"))
strs = {}
pat = re.compile(rb"[\x20-\x7e]{4,}")
for f in libs:
    b = open(os.path.join(WORK, f), "rb").read()
    strs[f] = [m.group().decode("ascii", "replace") for m in pat.finditer(b)]
with open(os.path.join(OUT, "strings_counts.tsv"), "w", encoding="utf-8") as fh:
    fh.write("lib\tstrings\n")
    for f in libs:
        fh.write(f"{f}\t{len(strs[f])}\n")
topics = {
  "ubus": r"ubus|UBUS|Ubus",
  "sound": r"YSOUNDPLAYER|YSoundPlayer|SoundPlayer|soundplayer|YSoundRecord|SoundRecord",
  "adapter": r"YADAPTERAPI|YAdapter|hal-[a-z]+",
  "ydal": r"YDALAPI|YDALCOMMONAPI|YDALBASEAPI",
  "yadapter_ns": r"YADAPTERAPI",
  "ipc": r"shm|Shm|/dev/shm|sem_open|/var/run",
}
out = {}
for topic, rx in topics.items():
    r = re.compile(rx)
    out[topic] = []
    for f in libs:
        seen = []
        s = set()
        for line in strs[f]:
            if r.search(line) and line not in s:
                s.add(line); seen.append(line)
        if seen:
            out[topic].append({"lib": f, "n": len(seen), "sample": seen[:120]})
with open(os.path.join(OUT, "strings_topics.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)
# per-topic text excerpts
for topic in topics:
    with open(os.path.join(OUT, f"strings_{topic}.txt"), "w", encoding="utf-8") as fh:
        for e in out[topic]:
            fh.write(f"## {e['lib']} ({e['n']} unique matches)\n")
            for line in e["sample"]:
                fh.write(line + "\n")
print({k: sum(e["n"] for e in v) for k, v in out.items()})
for e in out["ubus"]:
    print(e["lib"], e["n"])
