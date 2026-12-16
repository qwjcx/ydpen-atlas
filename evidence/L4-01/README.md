# L4-01 · JSAPI_core 证据包（evidence/L4-01）

- **对象**：`etc/miniapp/jsapis/libjsapi_export_core.so`（设备快照路径；本地只读副本 `libs/libjsapi_export_core.so`）。
- **锚定哈希**：SHA-256 `88ed844a911d7c0b318808fb6109fd8159563ebfba36978ecab678167c572535`，大小 1,210,280 B；与 `ydpen-atlas/inventory.json` 条目 `etc/miniapp/jsapis/libjsapi_export_core.so` 的 `s/h` 一致（`verify_report.json`）。
- **快照**：SNAP-2026-12-15；只读静态分析，未运行/未调用任何 JSAPI。
- **工具链**：本地 Python 3.14.6（仅标准库）；服务器 Python 3.12 + capstone 5.0.7（仅反汇编摘录，经 ssh stdin 运行只读脚本）。

## 一、复现命令（cwd = 工作区根，含 `libs/` 与 `ydpen-atlas/`）

```powershell
# 1) 主提取：ELF 元数据 + dynsym 全表 + 16 类成员表 + 模块映射 + 复算
python ydpen-atlas/evidence/L4-01/extract_core_jsapi.py `
  --bin libs/libjsapi_export_core.so `
  --secondary libs/apps/jsapi_dump/_system__libjsapi_export.so `
  --methods-json sub_sys/methods.json `
  --inventory ydpen-atlas/inventory.json `
  --out ydpen-atlas/evidence/L4-01

# 2) 服务器只读探针（ssh stdin；占位符 <server-key>/<server-host>）
#    a. 全 rootfs ELF/文件检索 libjsapi_export_core 引用 -> server_core_consumers.txt
cmd /c "ssh -i <server-key> -p <port> <server-user>@<server-host> python3 - < ydpen-atlas/evidence/L4-01/scan_server_core_consumers.py > ydpen-atlas/evidence/L4-01/server_core_consumers.txt"
#    b. libfalcon 加载器字符串 + miniapp NEEDED -> server_loader_strings.txt
cmd /c "ssh -i <server-key> -p <port> <server-user>@<server-host> python3 - < ydpen-atlas/evidence/L4-01/probe_server_loader.py > ydpen-atlas/evidence/L4-01/server_loader_strings.txt"
#    c. 关键方法 capstone 摘录 -> disasm_excerpt.txt
cmd /c "ssh -i <server-key> -p <port> <server-user>@<server-host> python3 - < ydpen-atlas/evidence/L4-01/disasm_core_excerpt.py > ydpen-atlas/evidence/L4-01/disasm_excerpt.txt"
#    d. 39 个 .amr 包 js.bin 标识符词法扫描 -> app_core_usage.txt
cmd /c "ssh -i <server-key> -p <port> <server-user>@<server-host> python3 - < ydpen-atlas/evidence/L4-01/scan_apps_core_usage.py > ydpen-atlas/evidence/L4-01/app_core_usage.txt"
```

脚本只依赖 Python 标准库；`disasm_core_excerpt.py` 在服务器上还依赖 capstone 5.0.7。所有服务器脚本只读 `/home/ydpen/ydpen/data/rootfs_x`，输出路径均为相对 ROOT 路径。

## 二、产物清单（manifest.json 为正式索引）

| 文件 | 说明 | replay/recorded |
|---|---|---|
| `extract_core_jsapi.py` | 主脚本：ELF/dynsym 解析、16 类成员分类、模块映射、字符串筛选、复算 | replay |
| `elf_meta.json` | ELF 头/动态段（NEEDED/SONAME/RPATH 脱敏为长度）、dynsym 计数、vtable 类 | replay |
| `dynsym_named.tsv` | .dynsym 全量有名符号 3,189 行 | replay |
| `exports_defined.tsv` | 已定义导出 2,776 行（family 分组） | replay |
| `exports_grouped.tsv` | 导出按 family 计数（26 组） | replay |
| `core_classes.tsv` | 16 个 JS*Proxy 类的 method/async/signal/lifecycle/other 汇总 | replay |
| `core_members.tsv` | 16 类 493 个成员的 kind/符号/地址/大小/n_syms | replay |
| `module_map.tsv` | 类 → 模块字面量 → init 符号（16 计入 + JHeadSetInfoProxy 不计入） | replay |
| `verify_report.json` | 复算：类数/成员和/方法数/共享名/methods.json 对账/次级库对账/inventory 哈希 | replay |
| `strings_modules.txt` | 模块名、init 名、proxy 容器/mutex 字符串（已去路径串） | replay |
| `strings_validation.txt` | 78 条参数校验字符串（`should be …`，已去路径串） | replay |
| `strings_classes.json` | 每类 path-free 字符串计数与日志样例行 | replay |
| `scan_server_core_consumers.py` / `server_core_consumers.txt` | 服务器 rootfs_x 4,013 文件/1,068 ELF 扫描：core 引用 3 处 | recorded |
| `probe_server_loader.py` / `server_loader_strings.txt` | libfalcon `__load_custom_jsapis` 字符串/符号；miniapp DT_NEEDED | recorded |
| `scan_apps_core_usage.py` / `app_core_usage.txt` | 39 个预设 .amr 包 js.bin 的标识符词法命中（非运行态） | recorded |
| `disasm_core_excerpt.py` / `disasm_excerpt.txt` | capstone 摘录：8 个方法 + 5 个 init 入口的 BL/B 目标（字符串引用为启发式近似） | recorded |
| `README.md` | 本文件 | Tier 1 |

## 三、关键结果摘录（详见 verify_report.json / core_*.tsv）

```
sha256 88ed844a911d7c0b318808fb6109fd8159563ebfba36978ecab678167c572535  bytes 1210280
dynsym named 3189 = defined 2776 + undefined 413; NEEDED 66; SONAME libjsapi_export_core.so; RPATH/RUNPATH absent
JS*Proxy vtables 16; all J*Proxy vtables 17 (extra JHeadSetInfoProxy, 13 members, excluded per numbers note)
sum of 16 classes' dedup member names = 493 = 297 sync + 3 async + 152 signal + 28 lifecycle + 13 other
global distinct member names across 16 classes = 448 (19 shared by >=2 classes; OnGCCollect x16, initObserver x12)
sync JQFunctionCallbackInfo member symbols = 297 (279 distinct names, 15 classes); JQAsyncCallbackInfo = 3
methods.json cross-check: 16 classes / 493 names / 0 mismatches
secondary libjsapi_export.so: 10 classes / 122 members / 0 class-name overlap with core
app lexical scan: 39 .amr packages, 38 with >=1 core method-name token hit (NOT runtime calls)
```

## 四、限制与脱敏

- 深度 II（静态解剖）：未在设备上运行 miniapp、未调用任何 JSAPI、未 strace；方法→YDAL/服务/硬件的运行态链未验证。
- `disasm_excerpt.txt` 的 BL/B 目标已解析到符号/PLT；ADRP+ADD 字符串引用是启发式配对，仅作线索，不作定论。
- `app_core_usage.txt` 是 QuickJS 字节码中标识符 token 的词法命中，不是调用图；app 自身属性也可能同名。
- 模块字面量→类的关联：`global/headCamera/systemInfo` 的 init 包装函数已反汇编确认字面量引用；其余由 init 符号名、类名与字面量共现推断，或由前序卡 L0-03/04/06/08 佐证。
- 公开证据不含固件二进制本体；`dynsym_named.tsv`/`exports_defined.tsv` 仅符号名与地址；RPATH/RUNPATH 仅记长度；所有字符串证据均过滤含 `/`、`\`、URL 的条目，不落构建路径。不含完整 SN、密钥、本机绝对路径、局域网 IP。