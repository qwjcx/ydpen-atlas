
# -*- coding: utf-8 -*-
"""gen_index.py - rebuild index.md from docs front-matter + docs/cross."""
import os, re, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs"); CROSS = os.path.join(DOCS, "cross")
LAYERS = [("L0","L0 硬件与 SoC"),("L1","L1 引导与内核"),("L2","L2 系统运行"),("L3","L3 系统库"),("L4","L4 运行时与 API"),
          ("L5","L5 应用"),("L6","L6 模型与数据"),("L7","L7 云端与协议"),("L8","L8 安全"),("X","X 横切")]

def fm(t):
    d = {}
    if not t.startswith("---"): return d
    for l in t.splitlines()[1:60]:
        if l.strip() == "---": break
        m = re.match(r'^([A-Za-z_]+):\s*(.*)$', l)
        if m:
            v = m.group(2).strip()
            if v.startswith('"') and v.endswith('"') and len(v) >= 2: v = v[1:-1]
            d[m.group(1)] = v
    return d

cards = {}
for f in sorted(os.listdir(DOCS)):
    if f.endswith(".md"):
        d = fm(open(os.path.join(DOCS, f), encoding="utf-8").read())
        if d.get("id"): cards[d["id"]] = (f, d)

def sk(b):
    m = re.match(r'([A-Za-z]+)(\d+)-(\d+)', b)
    return (m.group(1), int(m.group(2)), int(m.group(3))) if m else (b, 0, 0)

out = []
out.append("# 词典笔全系统解剖 · 总目录（index）")
out.append("")
out.append("> 状态（2026-12-16）：**100/100 桶 reviewed**（depth 全 II）+ **7 篇跨层综合章**；全库 check_gate --hash PASS、脱敏扫描 0 命中。")
out.append("> 快照 SNAP-2026-12-15；设备 X7（RK3562 / 4×A53 / 992 MB / 固件 2.8.11）。L5-26 小P控制台（自装研究件）已按用户裁定剔除，见 coverage.json 的 meta.excluded。")
out.append("")
out.append("## 先看这个")
out.append("- **[MINDMAP.html](MINDMAP.html)** — 超大整体思维导图（离线自包含、可折叠可搜索，底层 → 顶层）")
out.append("- **[MINDMAP.md](MINDMAP.md)** — 同内容 markmap 兼容大纲")
out.append("- **[README.md](README.md)** — 项目说明 / 目录结构 / 复算方法 / 许可")
out.append("- **[docs/cross/](docs/cross/)** — 7 篇跨层综合章（见文末）")
out.append("")
out.append("## 规范与台账")
out.append("- [SPEC.md](SPEC.md) — 深度 rubric、证据模型、front-matter、闸门、脱敏红线")
out.append("- [numbers.json](numbers.json) — 单一数字口径")
out.append("- [glossary.md](glossary.md) — 术语唯一写法")
out.append("- [conflicts.md](conflicts.md) — 冲突台账（允许 open）")
out.append("- [coverage.json](coverage.json) — 100 桶状态 + 波次 + 章节")
out.append("- [evidence_index.json](evidence_index.json) — 2,421 条 E-ID 全局索引")
out.append("- [inventory.json](inventory.json) — 根文件系统全量清单（4,035 文件 + 1,114 链接）")
out.append("")
out.append("## 部件卡（100 张）")
out.append("")
for pref, name in LAYERS:
    ids = sorted([i for i in cards if i.split("-")[0] == pref], key=sk)
    if not ids: continue
    out.append("### " + name + "（" + str(len(ids)) + "）")
    out.append("")
    for i in ids:
        f, d = cards[i]
        out.append("- [" + i + " " + d.get("title", "") + "](docs/" + f + ") — rubric " + d.get("rubric", "") + " · depth " + d.get("depth", ""))
    out.append("")
out.append("## 跨层综合章（7）")
out.append("")
if os.path.isdir(CROSS):
    for f in sorted(os.listdir(CROSS)):
        if f.endswith(".md"):
            out.append("- [" + f[:-3] + "](docs/cross/" + f + ")")
out.append("")
out.append("## 工具（tools/）")
out.append("")
out.append("- check_gate.py --hash 结构闸门 + front-matter 13 字段 + E-ID 解析 + manifest sha256 复算")
out.append("- numbers_check.py / conflicts_lint.py / coverage_report.py 台账 lint")
out.append("- redact_scan.py 脱敏扫描（正则，无字面量密钥）")
out.append("- evidence_index.py 重建全局证据索引")
out.append("- gen_mindmap.py 重建 MINDMAP.md / MINDMAP.html / report/mindmap-data.json")
out.append("- gen_index.py 重建本文件")
out.append("- 另有 manifest_audit.py、elf_jsapi.py、strings_scan.py、dump_rootfs.sh、dump_device.sh 等")
out.append("")
open(os.path.join(ROOT, "index.md"), "w", encoding="utf-8").write(chr(10).join(out) + chr(10))
print("index.md rebuilt:", len(cards), "cards;", len(out), "lines")
