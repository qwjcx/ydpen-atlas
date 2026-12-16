import hashlib, json, re, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BASE = os.path.join(ROOT, "evidence", "L2-03")
raw = open(os.path.join(BASE, "04_runscripts_snapshot.txt"), encoding="utf-8").read()
sums = {}
for m in re.finditer(r"^([0-9a-f]{64})  (usr/bin/\S+)$", raw, re.M):
    sums[m.group(2)] = m.group(1)
parts = re.split(r"^===== /(usr/bin/\S+)\n", raw, flags=re.M)
bodies = {}
for i in range(1, len(parts), 2):
    name = parts[i]; body = parts[i+1]
    if body.endswith("(end)\n"):
        body = body[:-len("(end)\n")]
    # 采集用 "cat f; echo"：echo 追加 1 个换行，去掉它即还原原始字节
    if body.endswith("\n"):
        body = body[:-1]
    bodies[name] = body.encode("utf-8")
inv = json.load(open(os.path.join(ROOT, "inventory.json"), encoding="utf-8"))["items"]
invhash = {x["p"]: x.get("h") for x in inv if x["t"] == "f"}
out = []; ok = 0
for name in sorted(bodies):
    h = hashlib.sha256(bodies[name]).hexdigest()
    inv_h = invhash.get(name); sh = sums.get(name)
    m = (h == inv_h == sh); ok += 1 if m else 0
    out.append("%s  bytes=%d  sha256=%s  inventory=%s  sha256sum=%s  match=%s" % (name, len(bodies[name]), h, "Y" if inv_h == h else "N", "Y" if sh == h else "N", m))
out.append("# total=%d match=%d" % (len(bodies), ok))
txt = "\n".join(out) + "\n"
open(os.path.join(BASE, "07_script_hash_check.txt"), "w", encoding="utf-8", newline="\n").write(txt)
print(txt[-1200:])
