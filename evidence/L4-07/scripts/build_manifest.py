import os, hashlib, json, datetime
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(D))
DESC = {
 "EVIDENCE.md": "证据包说明：采集条件、方法、脱敏、复现与限制",
 "01_live_probe.txt": "只读探针 2026-12-16 04:33 CST：17 库哈希、23 进程 status/信号/线程/maps/fd、unix socket、SysV IPC、/dev/shm、ubus list",
 "01b_live_confirm.txt": "04:35 CST 复核：/run/ubus 无 ubus.sock、ubus list 失败、ubusd 146 fd 列表",
 "02_static_ipc_elf.json": "23 文件 ELF 元数据/哈希/NEEDED/dynsym/字符串 + 全树 1068 ELF 反依赖",
 "03_live_maps_threads.txt": "04:41 CST 复核：164 进程/283 线程、关键进程线程数、映射 IPC 库的进程",
 "03b_static_summary.txt": "静态结果汇总（派生）",
 "04_exports_defined.tsv": "已定义 dynsym 表（核心 IPC 库与关键进程；libfalcon 仅 IPC 相关子集）",
 "05_undefined_symbols.tsv": "未定义 dynsym 导入符号",
 "05b_revdeps.tsv": "DT_NEEDED 反依赖（1068 ELF 解析）",
 "06_disasm_shims.txt": "capstone 反汇编：ydubus_sender 全部函数、youdao_console_run、ydubus_center 初始化/退出；sender 全字符串",
 "07_disasm_sender_helper.txt": "ydubus_sender 本地函数 0x1344：sprintf(ubus send) -> youdao_console_run",
 "08_center_strings_sender_templates.txt": "ydubus_center 全字符串（5 个 uevent 接收主题）与 sender rodata 模板地址解析",
 "08_strings_ipc.txt": "23 文件 IPC 相关字符串过滤摘录",
 "09_disasm_base_ipc.txt": "libyddal_base_ipc：YUbusCenterPrivate/YUbusCenter/YUbusSender 构造与 Instance",
 "10_disasm_ubuscenter_thread.txt": "YUbusCenterPrivate 线程 lambda @0x51aa8：setname UbusCenter -> ydubus_center_init",
 "11_signal_decode.txt": "实时 SigIgn/SigCgt/SigBlk 信号解码",
 "scripts/probe_pen.sh": "只读探针脚本（stdin 送入远端 sh -s）",
 "scripts/probe_confirm.sh": "ubus.sock 路径复核探针",
 "scripts/probe_maps.sh": "线程/映射扫描探针",
 "scripts/analyze_ipc.py": "ELF 元数据/dynsym/字符串/反依赖分析（pyelftools）",
 "scripts/disasm_ipc.py": "shim 与 console helper 反汇编（capstone）",
 "scripts/disasm_range.py": "任意 vaddr 范围反汇编（capstone）",
 "scripts/build_derived.py": "由 02 JSON 与 01 探针生成派生表",
 "scripts/build_manifest.py": "生成本 manifest.json",
}
RECORDED = {"01_live_probe.txt","01b_live_confirm.txt","03_live_maps_threads.txt"}
entries = []
for root, dirs, files in os.walk(D):
    for fn in sorted(files):
        if fn == "manifest.json": continue
        p = os.path.join(root, fn)
        rel = os.path.relpath(p, D).replace(os.sep, "/")
        if rel not in DESC: print("WARN no description:", rel)
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        entries.append({
            "id": "E-" + h[:12], "sha256": h, "bytes": os.path.getsize(p),
            "path": "evidence/L4-07/" + rel, "tier": "Tier 1",
            "kind": "doc" if rel.endswith(".md") else ("script" if rel.startswith("scripts/") else "output"),
            "replay": "recorded" if rel in RECORDED else "replay",
            "description": DESC.get(rel, ""),
        })
entries.sort(key=lambda e: e["path"])
m = {
 "bucket": "L4-07", "title": "IPC线程模型", "rubric": "B", "snapshot": "SNAP-2026-12-15",
 "generated_at": "2026-12-16",
 "capture": {
  "static": "server rootfs_x（SNAP-2026-12-15 system_a.img 解包）；python3.12 + pyelftools + capstone；1068 个非符号链接 ELF 解析（12 个解析失败）",
  "runtime": "只读探针 2026-12-16 04:33–04:42 CST（设备时间；uptime 22233–22749 s）：/proc 状态/线程/maps/fd、/proc/net/unix、/dev/shm、/proc/sysvipc、ubus list",
  "note": "运行证据为单次只读窗口；未做受控 IPC 实验、strace、抓包",
 },
 "redaction": "无完整 SN/密钥/本机绝对路径/设备 IP/构建路径；ELF rpath 值替为 <build-path-redacted>；sysconfig-manager cmdline 省略",
 "address_rule": "证据 ID = E-<sha256[:12]>，sha256 为文件整文件哈希；path 相对仓库根",
 "evidence": entries,
}
open(os.path.join(D, "manifest.json"), "w", encoding="utf-8", newline="\n").write(json.dumps(m, ensure_ascii=False, indent=1) + "\n")
print("entries:", len(entries))
for e in entries: print(e["id"], e["path"], e["bytes"])