#!/usr/bin/env python3
"""Build evidence/L3-09/manifest.json from all files in this bucket."""
import hashlib, json
from pathlib import Path

EV = Path(__file__).resolve().parents[1]
ROOT = EV.parents[1]

DESCRIPTIONS = {
    "README.md": "证据包说明：目的范围、输入生成链、复算命令、口径、校验限制、脱敏",
    "raw_usr_lib_probe.tsv": "服务器 rootfs_x 的 usr/lib 只读探针原始输出（2418 行：inventory 2417 条目 + 目录软链 usr/lib/terminfo）；含 lstat/模式/SHA-256/ELF 头/SONAME/DT_NEEDED/dynsym 计数",
    "raw_revdeps_probe.tsv": "usr/lib 之外 492 个 ELF 的 DT_NEEDED 只读扫描原始输出",
    "candidate_exports.tsv": "5 个候选库（libavcodec/libMobileAPI_SHARED/libdmgr/librknnrt/liblvgl）已定义导出符号全表（2075 行）",
    "candidate_strings.tsv": "7 个候选库的关键词筛选字符串样本（280 行；去路径、限长 80、每库至多 40 条）",
    "usr_lib_entries.tsv": "inventory usr/lib 2417 条目全表：路径/类型/大小/权限/SHA-256/链接目标/格式/SONAME",
    "summary.json": "汇总统计：文件链接数、字节、格式、权限、二级目录、版本族、前缀分组、Top30、去重、SONAME 异常、依赖 Top",
    "crosscheck.json": "inventory 与服务器 rootfs_x 逐条交叉校验（类型/大小/SHA-256/链接目标/模式）及额外条目 usr/lib/terminfo",
    "top30_files.tsv": "usr/lib 内按字节排序 Top 30 文件（路径/字节/SHA-256/权限/格式）",
    "second_level_groups.tsv": "usr/lib 二级分组统计（直系 + 15 个子目录，共 16 组）",
    "so_families.tsv": "直系 lib*.so* 的 253 个版本族：条目/文件/链接/ELF 数/字节/版本/路径",
    "prefix6_groups.tsv": "直系 lib*.so* 按文件名前 6 字符分组的 150 组统计",
    "duplicates_sha.tsv": "usr/lib 内相同 SHA-256 的文件组（3 组，均为 perl5 Collate/Locale）",
    "cross_dir_duplicates.tsv": "全库范围内与 usr/lib 文件同 SHA-256 的其他路径（6 条，均为 usr/lib 内 perl locale 成对）",
    "duplicate_basenames.tsv": "usr/lib 内同名不同路径文件组（123 组）",
    "elf_all.tsv": "531 个 ELF 的逐文件元数据：字节/SHA-256/SONAME/NEEDED/dynsym 计数/verneed/verdef/rpath 布尔/反向依赖计数",
    "revdeps_outside.tsv": "直系库被 usr/lib 之外 492 个 ELF 通过 DT_NEEDED 引用的反向依赖表（含依赖者路径）",
    "scripts/probe_server_usrlib.py": "服务器只读探针：usr/lib 条目 lstat/SHA-256/ELF 解析（用法：sudo -n python3 - <rootfs_x>）",
    "scripts/probe_server_revdeps.py": "服务器只读探针：usr/lib 外 ELF 的 DT_NEEDED 局部读取（用法同上）",
    "scripts/probe_server_candidate_exports.py": "服务器只读探针：5 个候选库导出符号提取（用法同上）",
    "scripts/probe_server_candidate_strings.py": "服务器只读探针：候选库关键词字符串样本提取（去路径；用法同上）",
    "scripts/analyze_usr_lib.py": "本地汇总脚本：inventory + 探针 TSV → 全表/分组/去重/交叉校验（复算入口）",
    "scripts/make_manifest.py": "本 manifest 生成脚本",
}

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

entries = []
seen_ids = {}
for p in sorted(EV.rglob("*"), key=lambda x: x.relative_to(EV).as_posix()):
    if not p.is_file():
        continue
    rel = p.relative_to(EV).as_posix()
    if rel == "manifest.json":
        continue
    h = sha256(p)
    eid = "E-" + h[:12]
    if eid in seen_ids:
        raise SystemExit("duplicate content id: %s for %s and %s" % (eid, seen_ids[eid], rel))
    seen_ids[eid] = rel
    kind = "script" if rel.startswith("scripts/") else ("doc" if rel.endswith(".md") else ("data" if rel.endswith(".json") else "output"))
    entries.append({
        "id": eid,
        "sha256": h,
        "path": "evidence/L3-09/" + rel,
        "kind": kind,
        "tier": "Tier1",
        "replay": "recorded" if rel == "README.md" else "replayable",
        "size": p.stat().st_size,
        "description": DESCRIPTIONS.get(rel, ""),
    })

manifest = {
    "bucket": "L3-09",
    "title": "/usr/lib全清点",
    "rubric": "B",
    "snapshot": "SNAP-2026-12-15",
    "captured_at": "2026-12-16",
    "capture_condition": "静态快照 SNAP-2026-12-15：inventory.json（system_a.img erofs 解包树 rootfs_x；4035 文件/1114 链接）与服务器 rootfs_x 只读探测（2026-12-16）。未连线设备、未运行目标库、未修改设备或服务器文件。",
    "replay_command": "见 evidence/L3-09/README.md 第 3 节（脚本经 stdin 在 rootfs_x 上只读执行；地址与根路径用占位符）。",
    "address_rule": "证据 ID = E-<sha256[:12]>；sha256 为对应文件整文件哈希；path 相对仓库根。",
    "redaction": "只含仓库相对路径、usr/lib 路径、库名/符号名/SONAME/NEEDED 名称；无主机或服务器绝对路径、无内网 IP、无完整 SN、无密钥、无 RPATH/RUNPATH 原值、无构建路径。",
    "toolchain": {"python_local": "3.14.6", "python_server": "3.12.3"},
    "method": "Python 只读解析：inventory.json；rootfs_x 全量 lstat+SHA-256+ELF 头/动态段；usr/lib 外 ELF 局部读取 DT_NEEDED；本地汇总脚本产物。",
    "entries": entries,
}
with open(EV / "manifest.json", "w", encoding="utf-8", newline="") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=1)
    f.write("\n")
print("entries", len(entries))
for e in entries:
    print(e["id"], e["size"], e["path"])
