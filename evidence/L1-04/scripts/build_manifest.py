#!/usr/bin/env python3
# Build evidence/L1-04/manifest.json (content-addressed E-<sha256[:12]>).
import hashlib, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVD = HERE.parent
ATLAS = EVD.parent.parent

DESC = {
 "EVIDENCE.md": ("doc", "recorded", "本桶证据说明：采集条件、复现命令、脱敏与局限"),
 "01_mounts_snapshot.txt": ("output", "recorded", "快照 /proc/mounts 原文副本（18 行，含 bind 重复项）"),
 "02_df_snapshot.txt": ("output", "recorded", "快照 df 原文副本（容量与使用率）"),
 "03_cmdline_snapshot.txt": ("output", "recorded", "快照 /proc/cmdline 原文（ro root=/dev/mmcblk0p9）"),
 "04_meminfo_excerpt.txt": ("output", "derived", "快照 meminfo 摘录：MemTotal/SwapTotal/SwapFree/Shmem 等"),
 "05_dmesg_mount_excerpt.txt": ("output", "derived", "快照 dmesg 挂载/swap 时序摘录（带原行号）"),
 "06_analysis_summary.txt": ("output", "derived", "派生摘要：mounts 分解、bind 源、tmpfs 计算、swap、原件/运行态哈希、overlay 检查、时间线"),
 "07_inventory_crosscheck.txt": ("output", "derived", "inventory.json 交叉核对：关键 etc 文件哈希/尺寸；/data 链接缺项说明"),
 "probe_mounts_live.txt": ("output", "recorded", "只读 live 探针输出（已脱敏主机名）：mounts/mountinfo/df/swaps/sha256/overlay 检查"),
 "scripts/build_evidence.py": ("script", "replay", "生成 01–07 的 Python 脚本（相对路径）"),
 "scripts/extract_sources.ps1": ("script", "replay", "从 fw_dump/rootfs.tar 抽取 etc 成员的脚本（相对路径；尾部截断为已知）"),
 "scripts/probe_mounts_live.sh": ("script", "replay", "只读 live 探针脚本（经 ssh stdin 执行，无写操作）"),
}
def d(rel):
    if rel in DESC:
        return DESC[rel]
    base = rel.split("/")[-1]
    if rel.startswith("sources/rootfs_x/"):
        return ("source", "recorded", "erofs 解包原件（rootfs_x）：" + rel[len("sources/rootfs_x/"):])
    if rel.startswith("sources/rootfs/"):
        return ("source", "recorded", "rootfs.tar 抽出的运行态副本：" + rel[len("sources/rootfs/"):])
    return ("source", "recorded", base)

entries = []
for p in sorted(EVD.rglob("*")):
    if not p.is_file() or p.name == "manifest.json":
        continue
    rel = p.relative_to(EVD).as_posix()
    b = p.read_bytes()
    h = hashlib.sha256(b).hexdigest()
    kind, replay, desc = d(rel)
    entries.append({
        "id": "E-" + h[:12],
        "sha256": h,
        "bytes": len(b),
        "path": "evidence/L1-04/" + rel,
        "tier": "Tier 1",
        "kind": kind,
        "replay": replay,
        "description": desc,
    })
ids = [e["id"] for e in entries]
assert len(ids) == len(set(ids)), "duplicate evidence id"
manifest = {
    "bucket": "L1-04",
    "title": "文件系统与挂载",
    "rubric": "F",
    "snapshot": "SNAP-2026-12-15",
    "generated_at": "2026-12-16",
    "capture": {
        "source": "fw_dump/meta (SNAP-2026-12-15 snapshot of /proc, df, dmesg) + fw_dump/rootfs.tar (etc members, runtime copy) + server rootfs_x extracted from system_a erofs + one read-only live probe (device clock 2026-12-15T18:06Z)",
        "method": "本地离线解析 tar.exe -xf 选择性抽取、Python 3.14 派生；服务器 rootfs_x 只读 base64/sha256sum；笔只读 SSH 经 stdin 执行 probe_mounts_live.sh（无挂载/卸载/写入）",
        "verification": "snapshot meta 三件（mounts/df/cmdline）原样复制；rootfs_x 关键文件 sha256 与 inventory.json 一致；live sha256 与运行态 tar 副本一致（hosts/asound/input-event-daemon.conf）；挂载表逐行与 live /proc/mounts 一致（live 多 configfs）"
    },
    "redaction": "主机名后缀→<suffix>；不写序列号、密钥/私钥/CA 文件名与内容、本机或服务器绝对路径、内网地址；live 探针未列出证书目录清单",
    "address_rule": "证据 ID = E-<sha256[:12]>；sha256 为文件整文件哈希；path 相对仓库根",
    "evidence": entries,
}
(EVD / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("manifest entries:", len(entries))
for e in entries:
    print(e["id"], e["bytes"], e["path"])
