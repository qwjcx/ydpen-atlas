#!/usr/bin/env python3
"""Build evidence/L3-03/manifest.json (E-<sha256[:12]> content-addressed)."""
import os, json, hashlib
D = os.path.dirname(os.path.abspath(__file__))
DESC = {
 "README.md": "证据包说明（复现步骤、工具链、口径与限制）",
 "elf_audit.py": "ELF 解析与审计：PT_DYNAMIC/DT_NEEDED/SONAME/.dynsym，导出/导入全表与跨库符号边",
 "extract_strings.py": "可打印字符串提取与主题筛选（ubus/sound/adapter/ydal/ipc）",
 "summarize.py": "依赖图、每库汇总表、命名空间直方图",
 "api_inventory.py": "YDAL/YADAPTER/YDALCOMMON/YDALBASE 类清单与 HAL C 导出分组",
 "chain_stats.py": "跨层符号调用链摘录与统计",
 "server_revdep_scan.py": "服务器端全 rootfs DT_NEEDED 反向依赖扫描脚本（Python 3.12）",
 "probe_ydubus.py": "三个 ubus 垫片库（libydubus_sender/center、libubus）的导出与依赖探针",
 "build_markers.py": "扫描 .comment 中的 GCC 构建标记",
 "build_manifest.py": "生成本 manifest.json",
 "elf_meta.json": "21 库 ELF 元数据：sha256/大小/sections/SONAME/NEEDED/符号计数（无 RPATH/RUNPATH）",
 "lib_table.tsv": "21 库总表：字节/sha256/SONAME/NEEDED/导出/导入/内部被依赖/外部消费者数",
 "dep_graph.json": "21 库内部 128 条 DT_NEEDED 边、直接入边、外部消费者清单、扫描口径行",
 "exports_all.tsv": "导出符号全表 17,685 行（lib/group/symbol/demangled/type/bind/size/value）",
 "imports_all.tsv": "未定义导入符号全表 3,589 行",
 "sym_edges.json": "跨库符号解析边：68 对库、677 个符号引用（含符号清单）",
 "sym_edges.tsv": "跨库符号解析边的 TSV 摘要",
 "namespaces.tsv": "每库导出命名空间前缀直方图",
 "api_classes.tsv": "YDALAPI/YADAPTERAPI/YDALCOMMONAPI/YDALBASEAPI 类级导出统计",
 "api_inventory.txt": "API 类清单、HAL C 导出分组、带 Instance 的类统计",
 "hal_exports.tsv": "5 个 libydhal 库的 C 导出全表（23/28/3/19/165）",
 "strings_counts.tsv": "每库可打印字符串数量",
 "strings_topics.json": "主题字符串命中（ubus/sound/adapter/ydal/ipc），每库最多 120 条",
 "strings_ubus.txt": "ubus 主题字符串摘录（含脱敏）",
 "strings_sound.txt": "声音/录音/播放接口相关字符串摘录（含脱敏）",
 "strings_adapter.txt": "YADAPTERAPI/hal-* 字符串摘录（含脱敏）",
 "strings_ydal.txt": "YDALAPI/YDALCOMMONAPI/YDALBASEAPI 字符串摘录（含脱敏）",
 "strings_yadapter_ns.txt": "YADAPTERAPI 命名空间字符串摘录（含脱敏）",
 "strings_ipc.txt": "共享内存/sem/ubus IPC 字符串摘录（含脱敏）",
 "revdeps_rootfs.tsv": "全 rootfs 反向依赖扫描结果：4035 普通文件 / 1063 ELF64 / 61 条命中（44 外部消费者）",
 "chain_excerpt.txt": "跨层符号调用链摘录：YDALAPI→YADAPTERAPI→yd_hal_*、YDALCOMMONAPI、YUbus*",
 "ydubus_shim.txt": "libydubus_sender/center 与 libubus 的 SONAME/NEEDED/导出探针记录（记录型，二进制未入库）",
 "build_markers.txt": "21 库 .comment GCC 构建标记（16 个 yddal 为 GCC 11.3.0，base_core 另含 9.3.0；5 个 ydhal 无）",
}
SKIP = {"manifest.json", "_work"}
entries = []
for fn in sorted(os.listdir(D)):
    p = os.path.join(D, fn)
    if not os.path.isfile(p) or fn in SKIP: continue
    b = open(p, "rb").read()
    sha = hashlib.sha256(b).hexdigest()
    entries.append({
        "id": "E-" + sha[:12], "sha256": sha, "path": fn, "bytes": len(b),
        "description": DESC.get(fn, fn), "tier": "Tier 1", "replay": True,
    })
missing = [k for k in DESC if k not in [e["path"] for e in entries]]
if missing: print("WARN missing:", missing)
m = {
 "bucket": "L3-03",
 "title": "libyddal 平台层（rubric B）",
 "snapshot": "SNAP-2026-12-15",
 "source": {
   "kind": "firmware binaries (not in repo)",
   "rootfs_paths": ["oem/YoudaoDictPen/output/libs/libyddal_*.so (16)", "usr/lib/libydhal_*.so (5)"],
   "bytes_total": 8102088,
   "in_repo": False,
   "note": "第三方固件库，公开证据包不收录二进制本体；sha256 21/21 与 inventory.json 一致（见 elf_meta.json）"
 },
 "toolchain": {"local_python": "3.14.6 (Windows, stdlib only)", "server_python": "3.12.3 (rootfs scan)"},
 "entries": entries,
}
json.dump(m, open(os.path.join(D, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for e in entries:
    print(e["id"], e["path"], e["bytes"])

