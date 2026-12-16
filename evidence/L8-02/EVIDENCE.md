# L8-02 命令执行通道 · 证据说明（Tier 1，公开脱敏）

- 快照：SNAP-2026-12-15（固件静态快照）；采集日期 2026-12-16。
- 原料：服务器上 `system_a.img` 的 erofs 解包树（下称 `<rootfs_x>`，含 /usr、/etc、/oem、/usr/lib 等），只读访问；未写设备、未改解包树、未重启任何服务。
- 工具：服务器 Python 3.12.3 + pyelftools（读 `.dynsym` / `.rela.plt`）+ capstone（反汇编 ARM64）；本地 Node.js 汇总为 TSV/JSON。

## 采集方法

1. `scripts/scan_exec_surfaces.py`：遍历 `<rootfs_x>` 全部普通文件；按 ELF magic 识别 ELF 1069 个、按 `#!` 识别脚本 268 个（不含符号链接 1114 个）。
   - ELF：解析 `.dynsym` 未定义符号，统计执行族导入（system/popen/pclose/execl*/execv*/execve/posix_spawn/fork/vfork/wordexp/dlopen/dlsym）、`youdao_console_run`/桥接符号、`ubus_*`；
   - 字符串：仅对带执行族/桥接导入或关注名单的 ELF 扫前 6 MB 可打印串（ubus 命令、update_engine、/bin/sh -c、sys_config、adb 路径）；
   - 脚本：读前 200 KB，抽取 shebang/行数/权限/sha12，并匹配 update_engine、ubus、eval、sh -c、setprop、insmod/rmmod、reboot/poweroff、adb 以及 sys_config/wpas/debug.cfg/usb_config/bt/ota 关键字；
   - JSAPI 导出：对 3 个 libjsapi_export*.so 的导出符号按风险词过滤；对 `libfalcon.so` 的 `.symtab` 探测 jq 模块执行/文件符号。
2. `scripts/probe_jsapi_execshell.py`：对 `libjsapi_export_core.so` 的 JSGlobalProxy::execShell / createFile / createDirectory / reboot / removeStartupScanFile 与 JSystemInfoProxy::setAdbEnable 做反汇编，BL 目标经 `.dynsym` + `.plt`（JUMP_SLOT 顺序）解析。
3. `scripts/probe_func.py`：对 `libyddal_base_core.so` 的 `YDALBASEAPI::YShell::exec` 与 `libydhal_base.so` 的 `youdao_console_run` 做同样反汇编。
4. `scripts/find_defined_symbols.py`：全树 ELF `.dynsym` 定位 `YShell`/`execShell`/`YProcess` 定义。
5. `scripts/build_evidence.mjs`：把 `scan_bundle.json` 汇总为 01–08 证据文件。

## 结果规模（可与 08_scan_summary.json 复算）

| 项 | 值 |
|---|---:|
| 遍历项（普通文件 + 符号链接） | 5149 |
| 符号链接 | 1114 |
| 普通文件 | 4035（与 numbers.json inventory_files 一致） |
| ELF magic 普通文件 | 1069 |
| 脚本（`#!` 普通文件） | 268 |
| /etc/init.d 条目 | 24（22 个 0755 可执行 + `.usb_config`/ninfod.sh 0644） |
| 有执行族动态导入的 ELF | 215 |
| 导入 `youdao_console_run` 的 ELF | 15 |

注：L4-07 记录「非符号链接 ELF 解析 1068 个（12 个解析失败）」，本桶按 ELF magic 数得 1069 个；口径/成功解析数不同，非冲突，本卡引用本桶实数。

## 证据文件

| 文件 | 内容 |
|---|---|
| 01_elf_exec_imports.tsv | 230 个含执行族/ubus/关注名单导入或定义的 ELF：路径、字节、sha12、dynsym 计数、执行族导入 |
| 02_script_inventory.tsv | 268 个脚本：路径、字节、sha12、权限、行数、shebang |
| 03_script_hits_vendor.tsv | 剔除 perl 工具链/rockchip-test 后的厂商脚本高危关键词命中（tag、路径:行、原文行） |
| 04_elf_cmd_strings.tsv | 执行族/关注 ELF 的命令串命中（ubus/update_engine/sh -c/sys_config/adb） |
| 05_config_consumers.tsv | 厂商脚本对 sys_config/wpas/debug.cfg/usb_config/bt/ota 的消费行 |
| 06_jsapi_key_exports.tsv | libjsapi_export* 中执行/文件/ADB 相关的导出符号（地址、大小） |
| 07_env_channel_inventory.tsv | 通道×调用方×身份/鉴权×可控输入×风险的合成清单（防御性） |
| 08_scan_summary.json | meta、计数、导入 tally、init.d/mode 表、jq 探针、ubus 导入方 |
| jsapi_execshell_disasm.json | JSGlobalProxy 相关方法反汇编的 BL 解析结果 |
| yshell_exec_disasm.json | YDALBASEAPI::YShell::exec 的调用/串解析（popen/fread/pclose） |
| console_run_disasm.json | youdao_console_run 的调用解析（system + popen 式分支） |
| yshell_defs.json | YShell 定义位置（libyddal_base_core.so @0xcf948） |
| scan_bundle.json | 扫描原始 JSON（供复算） |

## 重放（仓库根；路径占位符）

```sh
# 1) 服务器只读扫描（<rootfs_x> 为 system_a erofs 解包树绝对路径）
ssh -i <key> -p <port> <user>@<server> "sudo ROOTFS_X=<rootfs_x> python3 -" < evidence/L8-02/scripts/scan_exec_surfaces.py > evidence/L8-02/scan_bundle.json
# 2) 本地汇总（需 09_scan_bundle.json 已生成）
node evidence/L8-02/scripts/build_evidence.mjs
# 3) 反汇编复算（以 libjsapi_export_core.so 为例）
ssh -i <key> -p <port> <user>@<server> "sudo TARGET=<rootfs_x>/etc/miniapp/jsapis/libjsapi_export_core.so python3 -" < evidence/L8-02/scripts/probe_jsapi_execshell.py
```

## 脱敏与局限

- 未写入 SN、设备标识、内网 IP、主机名、口令/哈希凭据；`/usr/bin/adbd_auth.sh` 的 MD5 比对值不收录（仅记录其存在与行数结构，判据脱敏为 `<md5-redacted>`）。
- 服务端绝对路径统一占位为 `<rootfs_x>`；证据文件仅含相对路径与 sha256 前 12 位。
- 静态证据：导入符号存在 ≠ 运行期调用；字符串存在 ≠ 运行期拼接。JS app 侧对 `execShell`/`setAdbEnable` 只是标识符级命中（来自 L4-01/L5-34 已入库证据），无运行期调用记录。
- 字符串扫描限前 6 MB 且只针对关注 ELF；脚本读取限 200 KB；静态链接或加密/加壳二进制不在覆盖内。
- 未做任何攻击性验证；所有风险判断均为防御性静态分析。
