#!/usr/bin/env python3
# check_gate.py - G1/G3 checks for ydpen-atlas cards; tolerant of manifest schema variants
import json, os, re, sys, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
REQ = ["id","layer","title","rubric","depth","status","snapshot","scope","owner","reviewer","evidence","unknowns","updated_at"]

def parse_fm(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---": return None
    fm = {}; i = 1
    while i < len(lines) and lines[i].strip() != "---":
        m = re.match(r'^([A-Za-z_]+):\s*(.*)$', lines[i])
        if m:
            k, v = m.group(1), m.group(2).strip(); fm[k] = v
            if k == "unknowns" and v == "":
                cnt = 0; j = i + 1
                while j < len(lines) and (lines[j].startswith(" ") or lines[j].startswith("\t") or lines[j].strip().startswith("-")):
                    if lines[j].strip().startswith("-"): cnt += 1
                    j += 1
                fm["_unknowns_count"] = cnt
        i += 1
    return fm

def sha_of(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def entries_of(data):
    for k in ("items","entries","evidence","artifacts"):
        v = data.get(k)
        if isinstance(v, list) and v: return k, v
    return "none", []

def norm(e):
    eid = e.get("id") or e.get("eid") or ""
    path = e.get("path") or e.get("file") or ""
    return eid, path, e.get("sha256","")

def main():
    do_hash = "--hash" in sys.argv
    all_ids = set()
    evd = os.path.join(ROOT, 'evidence')
    for b in os.listdir(evd):
        mf2 = os.path.join(evd, b, 'manifest.json')
        if os.path.isfile(mf2):
            try:
                dd = json.load(open(mf2, encoding='utf-8'))
                for kk in ('items','entries','evidence','artifacts'):
                    v = dd.get(kk)
                    if isinstance(v, list):
                        for e in v:
                            x = e.get('id') or e.get('eid')
                            if x: all_ids.add(x)
            except Exception: pass
    docs = sorted(f for f in os.listdir(DOCS) if f.endswith(".md") and not f.startswith("_"))
    ok_all = True
    for fn in docs:
        p = os.path.join(DOCS, fn); text = open(p, encoding="utf-8").read()
        fm = parse_fm(text); issues = []
        if fm is None: print("GATE %-26s NO-FRONTMATTER" % fn); ok_all=False; continue
        for k in REQ:
            if k not in fm: issues.append("missing:" + k)
        uc = fm.get("_unknowns_count")
        if uc is None:
            uc = 0 if fm.get("unknowns","") in ("", "[]") else 1
        if uc == 0: issues.append("unknowns-empty")
        if not any(x in text for x in ["确证","推断","未知"]): issues.append("no-confidence-mark")
        ev = fm.get("evidence","").strip().strip('"')
        mf = os.path.join(ROOT, ev) if ev else ""
        if not ev or not os.path.isfile(mf):
            issues.append("manifest-missing")
            print("GATE %-26s issues=%s" % (fn, ",".join(issues))); ok_all=False; continue
        try: data = json.load(open(mf, encoding="utf-8"))
        except Exception: issues.append("manifest-json-err"); data = {}
        key, ents = entries_of(data)
        bdir = os.path.dirname(mf)
        ids=set(); bads=[]; missing=0
        for e in ents:
            eid, path, sh = norm(e)
            if eid: ids.add(eid)
            if not path: continue
            fp = os.path.join(ROOT, path)
            if not os.path.isfile(fp):
                fp2 = os.path.join(bdir, path)
                if os.path.isfile(fp2): fp = fp2
                else: missing += 1; continue
            if do_hash and sh and sha_of(fp) != sh: bads.append(os.path.basename(fp))
        refs = set(re.findall(r'E-[0-9a-f]{12}', text))
        unres = sorted(r for r in refs if r not in ids and r not in all_ids)
        if unres: issues.append("refs-unresolved:%d" % len(unres))
        if missing: issues.append("files-missing:%d" % missing)
        if bads: issues.append("hash-bad:%d" % len(bads))
        orphans = len(ids - refs)
        print("GATE %-26s schema=%-9s entries=%d refs=%d orphans=%d unknowns=%s issues=%s" % (fn, key, len(ents), len(refs), orphans, uc, ",".join(issues) if issues else "PASS"))
        if issues: ok_all=False
    print("RESULT", "PASS" if ok_all else "FAIL")
    return 0 if ok_all else 1

if __name__ == "__main__":
    sys.exit(main())
