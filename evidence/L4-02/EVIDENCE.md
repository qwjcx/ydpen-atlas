# L4-02 JSAPI_secondary · 证据包（Tier 1，公开脱敏）

- 桶：`L4-02`（rubric B，接口/契约层）；snapshot `SNAP-2026-12-15`。
- 对象：`oem/secondary/etc/miniapp/jsapis/libjsapi_export.so`（rootfs_x 解包树；快照内唯一副本）。
- 对象 SHA-256：`ad52c12f83c15a077e3f2521432b0d11d41aed4c2c78d2c008f24ca43cc7a4fb`，大小 **575,416** B（与 `inventory.json` 一致）。
- 第三方固件库本体不入库；本目录只含文本脚本、反汇编摘录、符号/计数表。

## 1. 复现步骤（工作目录：atlas 仓库根）

```sh
# 0) 只读取二进制（从服务器解包树 rootfs_x 或设备只读拷贝）到临时目录 T
sha256sum "$T/libjsapi_export.so"   # 期望 ad52c12f...cc7a4fb

# 1) 纯 Python ELF64 .dynsym 解析（不依赖 pyelftools）
python scripts/parse_dynsym.py "$T/libjsapi_export.so" raw/libjsapi_export
# 2) 反修饰（服务器 c++filt；raw/libjsapi_export_names.txt → demangled.txt）
ssh ... 'c++filt' < raw/libjsapi_export_names.txt > raw/libjsapi_export_demangled.txt
# 3) 分组/计数/逐类方法与 YDAL 导入
python scripts/export_table.py; python scripts/classify_methods.py raw/libjsapi_export; python scripts/ydal_imports.py raw/libjsapi_export
# 4) 项目自带 122 方法复算（tools/elf_jsapi.py，--prefix 默认 JS）
python tools/elf_jsapi.py "$T/libjsapi_export.so" --json raw/methods_elf_jsapi.json
# 5) 反汇编（capstone 5.0.7）：模块 init / 模块回调 / 关键方法
python scripts/disasm_jsapi.py "$T/libjsapi_export.so" camera_module_init_jsapis '@0x43ecc:0x110' ...
# 6) 调用边（BL thunk → GOT 重定位名）
python scripts/callmap.py "$T/libjsapi_export.so" raw/libjsapi_export
# 7) 笔上 app 原子扫描（只读；ssh 'sh -s' < scripts/pen_app_atom_scan.sh）
python scripts/summarize_atoms.py raw/pen_app_atom_scan.txt
# 8) 本桶脱敏自检
python scripts/verify_redact.py evidence/L4-02
```

说明：`*_demangled.txt` 由服务器 c++filt 一次生成（1778→1780 行；输入 1780 个名字，空名 0 行已剔除）。
`scripts/disasm_jsapi.py` 里的 `ELF` 类同时被 `callmap.py`/`xref_strings.py`/`elf_meta.py` 复用（importlib 载入）。

## 2. 工具与条件（recorded）

- 本地分析：Python 3.14.6 + capstone 5.0.7（`raw/tool_versions.txt`）；ELF 头/节表/重定位自写解析。
- 反修饰：服务器 Python 3.12.3 环境，`c++filt`（binutils，通过 ssh stdin 管道）。
- 笔上扫描：BusyBox v1.34.1（2025-04-03），Linux 5.10.160 aarch64；2026-12-16 05:00 CST；`ssh ... 'sh -s'` 喂 `pen_app_atom_scan.sh`；只读 `find`/`tr`/`grep`/`sed`，耗时约 111 s。
- 扫描范围：`/userdisk/secondary/miniapp/data/mini_app/pkg/*/` 38 个 app，2164 个 `*.js.bin`（1.3G），34 个 `libjsapi_*.so`。
- 反汇编注释：ADRP/ADD 计算字符串地址；LDR 从 GOT 取 `.rela.dyn/.rela.plt` 符号名；`bl` 目标若为 PLT thunk（adrp x16; ldr x17; br x17）则跟随 1 跳解析导入名。

## 3. 限制

- 全部为静态分析 + 只读盘点；**未在设备上加载 libjsapi_export.so、未调用任何 JSAPI、未触发信号**。
- 122 方法口径来自项目 `tools/elf_jsapi.py --prefix JS`：按 `_ZN<len>Class<len>Method...` 取前两个名字组件，排除构造/析构；因此包含静态数据成员 `camera_appid`/`camera_result` 与 `OnGCCollect/initObserver` 等非 JS 可调用成员。
- app 原子命中是**文本下界**（NUL 剥离后整文件 grep），不等于运行时调用；通用词（如 `VideoPlayer`、`playTts`、`startService`、`playMedia`）存在跨模块同名，卡内分“强/弱”两档。
- 模块回调只反汇编了 12 个具体地址窗口（大小 0x300–0x1000 B），字符串引用为直接 ADRP/ADD；未逐函数还原控制流。

## 4. 脱敏

- 二进制内构建路径在 raw 文本中统一替换为 `<build-path>`；本机/服务器绝对路径替换为 `<local-path>`/`<server-home>`；设备 IP 不入库。
- 未记录设备序列号/完整主机名；`raw/pen_meta.txt` 只保留内核版本与 BusyBox 版本。
- 复扫：`python scripts/verify_redact.py evidence/L4-02`（0 命中）。
