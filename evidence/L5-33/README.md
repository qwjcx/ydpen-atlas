# L5-33 拼读 · 证据包（Tier 1）

- 桶：L5-33 拼读 · rubric A · 快照 SNAP-2026-12-15 · appid 8080262605498742 · version 2.8.10
- 原料：预设包 `rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080262605498742.amr`
  - 812,742 B，sha256 `58d2e62b1f20438db1706aad767160fb64d3e2fb2f3eea7a2f5e2f26b828c951`
  - 解包（ZIP）43 成员 / 43 文件（13 个 js.bin → 12 个 *.js.bin + manifest.json + 28 png + 2 so）
- Tier 0（不入库）：.amr 原件、解包树、两份 .so 原件均在仓库外 vault 目录；本目录只含脚本与脱敏产物。

## 复现（Python 3.12 标准库，无需第三方包）

设 `<scratch>` 为仓库外 Tier 0 工作目录，`<ev>` 为 `evidence/L5-33`：

1. `python3 unpack_amr.py <preset>/8080262605498742.amr <scratch>/unpack`
2. `python3 analyze_app.py <scratch>/unpack <ev>` → app_audit.txt、atom_tables.json、depgraph.json、pages.json、ui_strings.json、img_audit.json、kw_matrix.txt、api_candidates.json、hooks.json、stats.json
3. `python3 extract_api.py <ev>` → jsapi_usage.json、cross_app_ids.json
4. `python3 elf_dump.py <scratch>/unpack <ev>` → elf_report.json、so_api.json、elf_summary.txt（RPATH/RUNPATH 只记存在性，不落值）
5. `python3 so_strings.py <scratch>/unpack <ev>/so_strings_filtered.txt`
6. 设备只读探针（快照外 2026-12-16 一次观测，只读）：
   `ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < <ev>/device_probe.sh`（输出 device_probe.txt）
   `ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < <ev>/device_probe2.sh`（输出 device_probe2.txt）
   注：device_probe.txt 中 `sh: : not found` 是 busybox ash 对嵌套 `$(...)` 探针行的一条无害告警，紧随其后的 pid/maps 计数为实测值。
7. 笔上 .so 只读拉取（ssh base64 → 本地解码到 `<scratch>/device_libs`）后：
   `python3 elf_dump.py <scratch>/device_libs <scratch>/device_elf`
   `python3 compare_installed.py <ev>/elf_report.json <scratch>/device_elf/elf_report.json <ev>/device_lib_diff.json`
8. `python3 make_manifest.py` 重建 manifest.json（E 编号 = sha256[:12]）。

## 关键结论（别名索引）

- L5-33#1 app_audit：43 文件 / 1,161,104 B；cert 42 条（12 bin + 28 png + 2 so）42/42 一致；manifest.json 5,729 B（唯一不在 cert）。
- L5-33#2 atom_tables：12 个 js.bin / 1,714 atom；宽字符 atom 仅 6 条（app.js.bin 的内嵌 i18n 文案）。全部模块 atom 表版本字节 1。
- L5-33#3 depgraph：12 节点 / 13 条唯一边 / 0 悬空 / 4 个入度 0 根（app.js.bin、index.js.bin、page.js.bin、services/spell.js.bin）。
- L5-33#4 pages：app.js.bin pages 段 2 条路由（pages/index/index.js、pages/page/page.vue）；services 段 1 条（services/spell.js / 名 spell）；themes 20 个。
- L5-33#5 hooks：13 个 data-v-* scope id、14 个 .vue 源标记（9 共享 ui + 5 本包）、24 个 theme-* atom；Service 生命周期仅在 services/spell.js.bin。
- L5-33#6/#7/#8/#9/#10/#11：注释/资源/关键字/端点/JSAPI/appid 表。
- L5-33#13/#14/#15：两个 .so 的 ELF 全表（libbusiness_spell.so dynsym 732 / 导出 617 / 导入 114；libjsapi_spell.so dynsym 308 / 导出 212 / 导入 95）。
- L5-33#16 device_lib_diff：笔上已装 .so 改名带 `_43411663` 后缀且哈希/体积不同（408,016 / 217,944 B），但导出/导入符号集与分组完全一致，libjsapi 的 DT_NEEDED 指向改名后的 business 库。
- L5-33#18/#19：#18 探针：pkg 父目录 38 个 app 目录；本 app 槽位 `b/`（无 a/）；43 文件 / 28 图 / 2 so / data 为空；`/usr/bin/miniapp` pid 260 运行中，/proc/260/maps 958 行中 appid 命中 0 → 探针时未装载。非 lib 的 41 个文件 md5 与预设解包 41/41 一致。

## 脱敏

- 无本机绝对路径、无完整设备 SN、无密钥/凭据值、无内网 IP（文档用 `<pen-ip>`）。
- 共享组件源路径前缀归一为 `<src>/ui/...`；.so 的 RPATH/RUNPATH 实际值（含构建路径）不落盘，只记 `rpath_present/runpath_present`。
- 未收录原始 .amr、解包树、.so 二进制或截图。

## 限制

- 深度 II：未反编译/未运行字节码，未打开小程序；页面切换、生命周期触发顺序、桥调用实参与返回均无运行日志。
- 设备探针（2026-12-16）是快照 SNAP-2026-12-15 之外的一次只读实时观测，app 槽位/哈希可能随 OTA 变化。
