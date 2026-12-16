#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build manifest.json (E-<sha256[:12]> -> sha256 -> file -> description) for evidence/L3-01."""
import os, hashlib, json
root = os.path.dirname(os.path.abspath(__file__))
DESC = {
 "elf_meta.json": "ELF 头/程序头/节表/.dynamic(NEEDED/SONAME)/.gnu.version_r/dynsym 计数（RPATH 已脱敏）",
 "dynsym_named.tsv": "libfalcon.so .dynsym 全量有名符号表（19828 行）",
 "exports_grouped.tsv": "18820 个定义符号的分组计数 + 组内 Top 类",
 "funcs_of_interest.json": "关键函数符号（地址/大小/修饰名）",
 "string_refs.json": "纯 stdlib AArch64 定点扫描：关键函数的字符串引用",
 "inline_strings.json": "纯 stdlib MOVZ/MOVK 内联短字符串候选（关键函数）",
 "refs_nvue_elements.txt": "Vue::_initElmApiCls + VideoElmApiRegister 字符串引用（Capstone）",
 "refs_events.txt": "事件触发/白名单函数字符串引用（Capstone）",
 "refs_css_ctor.txt": "CSSStyleParser 构造器字符串引用（Capstone）",
 "refs_getcolor.txt": "JQuick::getColor 具名颜色字符串引用（Capstone）",
 "refs_routing.txt": "路由/页面栈相关函数字符串引用（Capstone）",
 "refs_jq_modules.txt": "register_jq_jsapi 与各 jq::*_init 字符串引用（Capstone）",
 "refs_jsapi_globals.txt": "全局对象/模块注册函数字符串引用（Capstone）",
 "refs_canvas.txt": "JSCanvasContext::createCanvasContext 字符串引用（Capstone）",
 "refs_callgraph.txt": "关键函数的 BL 调用目标（解析到 .dynsym/PLT 符号）",
 "key_strings.json": "关键字精确 NUL 字符串 + 文件偏移",
 "verify_report.json": "verify_counts.py 复算结果（所有计数）",
 "jsapi_table.json": "261 项 JS API 的明细表（分组/元素/Canvas/jq）",
 "revdeps_device.txt": "设备只读探测记录（哈希、/proc 映射、定向 grep）",
 "README.md": "证据包说明（复现命令、摘录、限制、脱敏）",
 "analyze_libfalcon.py": "主脚本：ELF 解析 + dynsym 分组 + 字符串定点扫描",
 "cs_refs.py": "Capstone 单函数字符串引用解码器",
 "verify_counts.py": "数字复算脚本（12 元素/24 事件/73 样式/148 颜色/261 API 等）",
 "callgraph_excerpt.py": "BL 调用目标解析脚本",
 "extract_key_strings.py": "关键字精确字符串提取脚本",
 "build_jsapi_table.py": "由历史 inventory 生成 jsapi_table.json",
 "build_manifest.py": "生成本 manifest.json",
 "inspect_refs.py": "查看 string_refs.json 的辅助脚本",
 "show_inline.py": "查看 inline_strings.json 的辅助脚本",
 "show_meta.py": "打印 elf_meta 摘要的辅助脚本",
 "parse_needed_sample.py": "ELF64 DT_NEEDED 解析脚本（用于 libyddal_business_core.so 样本）",
}
entries = []
for dirpath, dirnames, filenames in os.walk(root):
    for fn in sorted(filenames):
        if fn == "manifest.json": continue
        fp = os.path.join(dirpath, fn)
        rel = os.path.relpath(fp, root).replace(os.sep, "/")
        data = open(fp, "rb").read()
        h = hashlib.sha256(data).hexdigest()
        entries.append(dict(id="E-" + h[:12], sha256=h, path=rel, bytes=len(data),
                            description=DESC.get(rel, "探索脚本（非主复现链）" if rel.startswith("probes/") else "派生证据"),
                            tier="Tier 1", replay=not rel.startswith("revdeps_device")))
entries.sort(key=lambda e: (not e["path"].startswith("probes/"), e["path"]))
manifest = dict(bucket="L3-01", title="libfalcon（rubric B）", snapshot="SNAP-2026-12-15",
                source=dict(name="libfalcon.so", device_path="/usr/lib/libfalcon.so", local_ref="libs/libfalcon.so",
                            sha256="96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5", bytes=10559696,
                            in_repo=False, note="第三方固件库，公开仓库不收录二进制本体"),
                toolchain=dict(python="3.14.6", capstone="5.0.7 (vendored, optional for inline decode)"),
                entries=entries)
json.dump(manifest, open(os.path.join(root, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("entries", len(entries))
for e in entries[:60]: print(e["id"], e["path"], e["bytes"])