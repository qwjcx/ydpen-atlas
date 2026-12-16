#!/usr/bin/env python3
"""Build evidence/L3-02/manifest.json (content-addressed E-<sha256[:12]> entries)."""
import os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
DESC = {
 "README.md": ("证据包说明（复现命令、摘录、限制、脱敏）", True),
 "elf_meta.json": ("ELF 头/段/节/dynamic/verneed/.comment/dynsym 计数（RPATH 脱敏）", True),
 "dynsym_named.tsv": (".dynsym 全量有名符号 479 行", True),
 "exports_defined.tsv": ("已定义导出 401 行（按 value 排序）", True),
 "imports.tsv": ("未定义导入 78 行", True),
 "exports_grouped.tsv": ("已定义导出分组全表（14 组）", True),
 "verify_report.json": ("复算总表（dynsym/导出/分组/NEEDED）", True),
 "key_strings.json": (".rodata 关键字符串（版本/字节码/模块/快照/MVVM）", True),
 "strings_rodata_all.txt": (".rodata 全部 >=4 字节可打印串 1788 条", True),
 "callgraph_keyfuncs.txt": ("29 个关键函数直接 BL/B 目标（PLT 已解析）", True),
 "refs_keyfuncs.json": ("关键函数 .rodata 字符串引用（ADRP+ADD 解码）", True),
 "disasm_excerpts.txt": ("关键函数 AArch64 反汇编摘录（JS_ReadObject/JS_Eval/QJS_CompileScript/QJS_ImportModule/JS_NewRuntime）", True),
 "upstream_diff.json": ("对比上游 Bellard QuickJS 固定提交 8900766（2020-07-05）源码标识符：401 导出中 319 存在 / 82 不存在", True),
 "revdeps_rootfs.json": ("rootfs_x 全量 ELF 扫描：1069 ELF；DT_NEEDED 消费者 7 个", True),
 "consumer_imports.json": ("消费者 UNDEF ∩ libquickjs 导出（libfalcon 90、libjsapi_proxy 73、export_core 18、export 20 等）", True),
 "jquickbase_check.json": ("9 个 jquick_* 导入在 libJQuickBase.so 的解析检查", True),
 "inventory_keys.json": ("inventory.json 相关条目（大小/hash）摘录", True),
 "jsbin_parse.json": ("5 个框架 .js.bin 字节码头解析（version/atom_count/对象区/hash）", True),
 "device_probe.txt": ("设备只读探测记录（sha256sum/find/maps/内核版本）", False),
 "analyze_libquickjs.py": ("主分析脚本：ELF + dynsym + 分组 + 调用图/字符串引用", True),
 "compare_upstream.py": ("上游对比脚本（固定提交；需网络或缓存）", True),
 "parse_jsbin.py": ("js.bin 头解析脚本（需先把 5 个文件放到 _bin/）", True),
 "disasm_excerpts.py": ("反汇编摘录生成脚本", True),
 "revdeps_scan.py": ("服务器端 rootfs_x DT_NEEDED 扫描脚本", True),
 "consumer_imports_scan.py": ("服务器端消费者导入符号扫描脚本", True),
 "jquickbase_scan.py": ("服务器端 jquick_* 解析检查脚本", True),
 "inventory_extract.py": ("inventory.json 摘录脚本", True),
 "device_probe.sh": ("设备只读探测脚本（经 stdin 送入 ssh）", True),
 "build_manifest.py": ("本 manifest 生成脚本", True),
}
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
entries = []
for fn in sorted(os.listdir(HERE)):
    p = os.path.join(HERE, fn)
    if not os.path.isfile(p) or fn == "manifest.json": continue
    soc = sha(p)
    d, rep = DESC.get(fn, ("附属文件", True))
    entries.append({"id": "E-" + soc[:12], "sha256": soc, "path": fn, "bytes": os.path.getsize(p),
                    "description": d, "tier": "Tier 1", "replay": rep})
missing = [fn for fn in DESC if fn not in {e["path"] for e in entries}]
man = {
  "bucket": "L3-02",
  "title": "libquickjs（rubric B）",
  "snapshot": "SNAP-2026-12-15",
  "source": {
    "name": "libquickjs.so",
    "device_path": "/usr/lib/libquickjs.so",
    "rootfs_rel": "usr/lib/libquickjs.so",
    "sha256": "17629d248379edc992dcc6e3a06071186f20b0e244c282ca1fbe9452856d2d01",
    "bytes": 952192,
    "in_repo": False,
    "note": "第三方固件库；公开仓库不收录二进制本体；复现时从快照解包树或设备只读取"
  },
  "upstream": {
    "repo": "https://github.com/bellard/quickjs",
    "commit": "89007660998db0ee55f0ab3b34bb1a84f86fd3c4",
    "release": "2020-07-05"
  },
  "toolchain": {"python_local": "3.14.6", "pyelftools": "PyPI (temp --target, removed before packaging)", "capstone": "5.0.7", "server_python": "python3 with pyelftools/capstone"},
  "entries": entries,
  "missing_described": missing
}
json.dump(man, open(os.path.join(HERE, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("entries", len(entries), "missing", missing)
for e in entries: print(e["id"], e["bytes"], e["path"])
