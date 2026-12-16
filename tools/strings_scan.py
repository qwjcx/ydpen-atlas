#!/usr/bin/env python3
"""strings_scan.py — 从二进制中提取域名、URL 与疑似凭据（默认脱敏）。

用法:
    python strings_scan.py a.so b.so --domains
    python strings_scan.py a.so --urls --keys
    python strings_scan.py a.so --no-redact      # 慎用，会打印原值

设计原则:
    默认脱敏。疑似密钥的字符串只保留首尾各 3 个字符，中间打码，
    因为文档的用途是"证明存在"，不是"提供利用"。
"""
import argparse
import re
import sys
from collections import Counter

STR_RE = re.compile(rb"[\x20-\x7e]{6,200}")
URL_RE = re.compile(r"(?:https?|wss?)://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+")
DOMAIN_RE = re.compile(r"\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
                       r"(?:com|cn|net|org|io|xyz|top|site|cc|tech)\b")
KEY_HINT = re.compile(r"(key|secret|token|passwd|password|salt|sign|credential|auth)", re.I)
KEY_SHAPE = re.compile(r"^[A-Za-z0-9!@#$%^&*_+\-]{12,64}$")


def strings(path, minlen=6):
    with open(path, "rb") as f:
        data = f.read()
    return [m.group().decode("latin1") for m in STR_RE.finditer(data)]


def redact(s):
    if len(s) <= 8:
        return s[:2] + "*" * (len(s) - 2)
    return s[:3] + "*" * (len(s) - 6) + s[-3:]


def looks_like_key(s):
    if not KEY_SHAPE.match(s):
        return False
    has_digit = any(c.isdigit() for c in s)
    has_alpha = any(c.isalpha() for c in s)
    has_sym = any(not c.isalnum() for c in s)
    # 至少两类字符，且不像普通英文单词
    return sum([has_digit, has_alpha, has_sym]) >= 2 and (has_digit or has_sym)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--domains", action="store_true")
    ap.add_argument("--urls", action="store_true")
    ap.add_argument("--keys", action="store_true")
    ap.add_argument("--no-redact", action="store_true")
    a = ap.parse_args(argv)

    domains, urls, keys = Counter(), Counter(), Counter()
    for f in a.files:
        for s in strings(f):
            for m in URL_RE.finditer(s):
                urls[m.group()] += 1
            for m in DOMAIN_RE.finditer(s):
                domains[m.group()] += 1
            if looks_like_key(s):
                keys[s] += 1

    if a.domains:
        print("== 域名 (%d) ==" % len(domains))
        for d, c in domains.most_common():
            tag = "  [test]" if re.search(r"(^|[.-])(test|dev|stage|daily|pre)", d) else ""
            print("  %-46s %3d%s" % (d, c, tag))
    if a.urls:
        print("== URL (%d) ==" % len(urls))
        for u, c in urls.most_common():
            print("  %s" % u)
    if a.keys:
        print("== 疑似凭据/常量 (%d) ==" % len(keys))
        for k, c in keys.most_common(60):
            print("  %s" % (k if a.no_redact else redact(k)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
