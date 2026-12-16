#!/usr/bin/env python3
"""manifest_audit.py — 审计小程序 manifest 与 cert 清单。

用法:
    python manifest_audit.py *.json
    python manifest_audit.py manifests_dump.txt     # 也支持含 "=====APPID:xxx=====" 分隔的合并文件

输出:
    1. 键集合统计（这个平台的 manifest 到底声明了什么）
    2. cert 规模（条目数 / 总字节）—— 用于说明它是完整性清单而非签名
    3. 平台声明统计（props.addDesktop.*_platform 的一致性）
    4. 缺失字段与异常
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict

KNOWN_KEYS = {"appName", "version", "appid", "icon", "quickjs", "meta", "props", "cert"}
SPLIT_RE = re.compile(r"^=====APPID:([^=]+)=====\s*$", re.M)


def load_documents(paths):
    """返回 [(appid 或文件名, manifest dict)]。"""
    docs = []
    for p in paths:
        raw = open(p, "r", encoding="utf-8", errors="ignore").read()
        parts = SPLIT_RE.split(raw)
        if len(parts) > 1:
            # [前导, appid, body, appid, body, ...]
            for i in range(1, len(parts), 2):
                appid, body = parts[i], parts[i + 1]
                body = body.strip()
                if not body:
                    continue
                try:
                    docs.append((appid, json.loads(body)))
                except json.JSONDecodeError:
                    docs.append((appid, None))
        else:
            try:
                docs.append((p, json.loads(raw)))
            except json.JSONDecodeError:
                docs.append((p, None))
    return docs


def audit(docs):
    key_counter = Counter()
    cert_entries = 0
    cert_bytes = 0
    platform_true = Counter()
    platform_any = Counter()
    missing = defaultdict(list)
    bad = []

    for name, m in docs:
        if m is None:
            bad.append(name)
            continue
        key_counter.update(m.keys())
        for k in KNOWN_KEYS - set(m.keys()):
            missing[k].append(name)

        cert = m.get("cert") or {}
        if isinstance(cert, dict):
            cert_entries += len(cert)
            for v in cert.values():
                if isinstance(v, dict) and "size" in v:
                    cert_bytes += int(v["size"])

        props = m.get("props") or {}
        add = props.get("addDesktop") if isinstance(props, dict) else None
        if isinstance(add, dict):
            named = [k for k in add if k.endswith("_platform")]
            if named:
                platform_any[name] = len(named)
            for k, v in add.items():
                if k.endswith("_platform") and v is True:
                    platform_true[k] += 1
    return dict(key_counter=key_counter, cert_entries=cert_entries, cert_bytes=cert_bytes,
                platform_true=platform_true, platform_any=platform_any,
                missing=missing, bad=bad, count=len(docs))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    a = ap.parse_args(argv)
    docs = load_documents(a.paths)
    r = audit(docs)

    print("== 概览 ==")
    print("  文档数: %d   解析失败: %d" % (r["count"], len(r["bad"])))
    for b in r["bad"]:
        print("    失败: %s" % b)

    print("\n== 键集合（说明 manifest 能声明什么）==")
    for k, c in r["key_counter"].most_common():
        flag = "" if k in KNOWN_KEYS else "   <-- 非预期键"
        print("  %-14s %3d%s" % (k, c, flag))
    for k in ("permissions", "permission", "signature", "sign"):
        if k in r["key_counter"]:
            print("  注意：存在 %s 字段！" % k)

    print("\n== cert 清单 ==")
    print("  条目总数: %d   总字节: %s" % (r["cert_entries"], format(r["cert_bytes"], ",")))
    print("  （结构为 {size, md5}，是完整性清单，不含证书链/签名）")

    print("\n== 平台声明 ==")
    have = len(r["platform_any"])
    none_true = r["count"] - sum(1 for v in r["platform_true"].values() if v) 
    print("  声明了 *_platform 的包: %d / %d" % (have, r["count"]))
    for k, c in r["platform_true"].most_common(12):
        print("    %-28s %2d 个包为 true" % (k, c))

    if r["missing"]:
        print("\n== 缺失字段 ==")
        for k, names in sorted(r["missing"].items(), key=lambda kv: -len(kv[1])):
            print("  %-10s %2d 个包缺" % (k, len(names)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
