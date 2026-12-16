#!/usr/bin/env python3
"""elf_jsapi.py — 从 ELF 动态符号表还原 QuickJS 绑定的 API 面。

用法:
    python elf_jsapi.py libjsapi_foo.so [more.so ...] [--json out.json] [--prefix JS]

原理:
    这类小程序的扩展库用 C++ 类注册 JS 方法，符号形如
        _ZN10JSLteProxy10getLteImeiER22JQFunctionCallbackInfo
    按 Itanium C++ ABI 拆出前两个名字组件即 (类名, 方法名)。
    只保留以 --prefix（默认 JS）开头的类。

只依赖标准库。
"""
import argparse
import json
import struct
import sys
from collections import defaultdict

SHT_DYNSYM = 11


def read_dynsyms(path):
    """返回 (类名, 方法名) 列表。"""
    with open(path, "rb") as f:
        b = f.read()
    if b[:4] != b"\x7fELF":
        return []
    is64 = b[4] == 2
    if not is64:
        # 32 位 ELF 头部布局不同，这里只支持 64 位（本项目的设备均为 aarch64）
        return []
    e_shoff, = struct.unpack_from("<Q", b, 0x28)
    e_shentsize, = struct.unpack_from("<H", b, 0x3A)
    e_shnum, = struct.unpack_from("<H", b, 0x3C)

    def section(i):
        off = e_shoff + i * e_shentsize
        name, typ, flags, addr, offset, size, link, info, align, entsize = \
            struct.unpack_from("<IIQQQQIIQQ", b, off)
        return dict(typ=typ, offset=offset, size=size, link=link, entsize=entsize)

    secs = [section(i) for i in range(e_shnum)]
    out = []
    for s in secs:
        if s["typ"] != SHT_DYNSYM or not s["entsize"]:
            continue
        str_off = secs[s["link"]]["offset"]
        for k in range(s["size"] // s["entsize"]):
            st_name, = struct.unpack_from("<I", b, s["offset"] + k * s["entsize"])
            if not st_name:
                continue
            p = str_off + st_name
            end = b.index(b"\0", p)
            out.append(b[p:end].decode("latin1"))
    return out


def split_mangled(sym):
    """_ZN <len><name> <len><name> ... E  ->  (class, method) 或 None。"""
    if not sym.startswith("_ZN"):
        return None
    i, comps = 3, []
    while i < len(sym):
        if sym[i] == "E":
            break
        j = i
        while j < len(sym) and sym[j].isdigit():
            j += 1
        if j == i:
            break
        ln = int(sym[i:j])
        comps.append(sym[j:j + ln])
        i = j + ln
    if len(comps) < 2:
        return None
    cls, meth = comps[0], comps[1]
    if meth in ("", cls):          # 构造/析构
        return None
    return cls, meth


def analyse(path, prefix="JS"):
    syms = read_dynsyms(path)
    table = defaultdict(set)
    for s in syms:
        r = split_mangled(s)
        if r and r[0].startswith(prefix):
            table[r[0]].add(r[1])
    return {cls: sorted(ms) for cls, ms in table.items()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--json")
    ap.add_argument("--prefix", default="JS")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)

    report = {}
    for f in a.files:
        table = analyse(f, a.prefix)
        total = sum(len(v) for v in table.values())
        report[f] = {"classes": table, "class_count": len(table), "method_count": total}
        if not a.quiet:
            print("=== %s ===" % f)
            print("  类: %d   方法: %d" % (len(table), total))
            for cls in sorted(table, key=lambda c: -len(table[c])):
                print("    %-28s %d" % (cls, len(table[cls])))

    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)
        print("JSON 已写入 %s" % a.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
