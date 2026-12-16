#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build manifest.json (E-<sha256[:12]> -> sha256 -> file -> description) for evidence/L4-03."""
import os, hashlib, json
root = os.path.dirname(os.path.abspath(__file__))
DESC = {
 "README.md": "证据包说明（复现命令、摘要、边界、脱敏）",
 "extract_contract.py": "主提取脚本：元素/属性/事件/样式键/颜色/JS API 分组 + 数字复算",
 "callers_scan.py": "原始 BL 调用者扫描 + PLT 桩映射脚本",
 "elements.tsv": "12 个 nvue 元素参考表（标签/ElmApi 类/方法/访问器/dynsym 核对）",
 "elements_detail.json": "元素明细（dynsym 成员、accessor、FillTemplate）",
 "element_method_symbols.tsv": "48 条元素特有方法的符号/地址/大小",
 "element_attrs.tsv": "WX 组件 setProperty/parseAttributes 属性字符串（标签映射为推断）",
 "base_elmapi.tsv": "BaseElmApi 5 个基础方法与 genTemplate 引用串",
 "events.tsv": "24 个事件 → 来源函数（去重）",
 "event_sources.tsv": "事件来源函数的全部字符串引用",
 "style_keys.tsv": "73 个样式键：类别/来源/rodata 地址",
 "colors.tsv": "148 个 CSS 具名色：rodata 地址/getColor 映射方式",
 "api_groups.tsv": "261 项 JS API 分组明细",
 "contract_symbols.tsv": "契约相关关键符号地址/大小",
 "callers.tsv": "关键契约符号的直接/PLT 调用者",
 "contract_summary.json": "复算汇总与 numbers.json 一致性检查",
 "build_manifest.py": "生成本 manifest.json",
}
entries = []
for fn in sorted(os.listdir(root)):
    if fn == "manifest.json" or not os.path.isfile(os.path.join(root, fn)):
        continue
    data = open(os.path.join(root, fn), "rb").read()
    h = hashlib.sha256(data).hexdigest()
    entries.append(dict(id="E-" + h[:12], sha256=h, path=fn, bytes=len(data),
                        description=DESC.get(fn, "派生证据"), tier="Tier 1", replay=True))
manifest = dict(bucket="L4-03", title="falcon_API事件样式（rubric B）", snapshot="SNAP-2026-12-15",
    source=dict(name="libfalcon.so", device_path="/usr/lib/libfalcon.so", local_ref="libs/libfalcon.so",
                sha256="96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5", bytes=10559696,
                in_repo=False, note="第三方固件库，公开仓库不收录二进制本体"),
    toolchain=dict(python="3.14.6", capstone="5.0.7"),
    upstream=["evidence/L3-01/manifest.json", "evidence/L3-01/verify_report.json", "evidence/L3-01/jsapi_table.json"],
    entries=entries)
json.dump(manifest, open(os.path.join(root, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("entries", len(entries))
for e in entries: print(e["id"], e["path"], e["bytes"])
