# L7-03 生产测试开关 · 证据说明（notes）

- 桶：L7-03《生产测试开关》（rubric E，深度 II）；快照 SNAP-2026-12-15。
- 本目录只放 Tier 1 公开脱敏加工产物与脚本；Tier 0 原始 ELF/AMR 未落盘（仅服务端只读扫描，输出为派生文本）。

## 1. 输入与只读边界
- 服务端解包树 `rootfs_x`（只读，`~/ydpen/data/rootfs_x`）：1068 个 ELF 文件（合计约 266.5 MB，逐个读入内存扫描；单文件 >120 MB 跳过规则未触发）、39 个 `.amr` 预设包（合计约 661.5 MB，内存解包并扫描成员：67 个 `.so`、2020 个 `.js.bin`）。
- `amr` 覆盖：`etc/miniapp/resources/presetpkgs/` 2 个 + `oem/secondary/etc/miniapp/resources/presetpkgs/` 37 个。
- 词典笔现场只读探针（`sh -s` stdin）：仅读取 `/proc/[0-9]*/environ` 的变量名与 `/data/cfg/sys_config.conf`、`/userdata/cfg/sys_config.conf`、`/data/cfg/debug.cfg` 的键名；值一律不输出。
- 既有卡与 evidence 仅作交叉参照（L5-00 应用表、L5-03/16/17/21、L7-02 等），未修改任何他桶文件。

## 2. 方法与产物
1. `scan_switches.py` → `switch_hits.json`：对 ELF 与 `.amr` 成员做字节级字面量扫描。
   - 环境开关名：`USE_[A-Z0-9_]{2,80}`；`.so` 以 NUL 结尾精确截断；`.js.bin`（QuickJS 字节码原子池）用「原子前一字节 = (len<<1)|wide 的末字节」规则修正跨界伪尾字符（如 `..._URLB`/`..._CAMERA0` 的尾字符来自下一原子头）。
   - 开关 token：`usingTestUrl`、`usingDevUrl`、`shouldUseTestServer`、`isUsingTestMode`、`useTestHttp`、`testHttp`、`getMathBookTestUrl`、`interfaceTestServerMap`、`isCheckSign`、`TestUrl`、`TestServer` 等。
   - 测试/内网端点：`https?://…` 中主机含 test/dev/daily/pre/inner/corp/sandbox/staging/qa/gray 的 URL，及明文 `http://` 且主机为有道/网易系域名的 URL；`.so` 额外匹配 `*.corp.*`。`sn=` 查询值统一替换为 `sn=<sn-literal>`。
2. `summarize_scan.js` → `switch_summary.txt`：脱敏扫描的汇总视图（env / token / test URL / plain-http / corp）。
3. `build_matrix.js` → `switch_matrix.tsv`、`switch_matrix_summary.json`：逐库矩阵与统计；应用中文名取自 `docs/L5-00-应用通用框架.md` §6.3 的 38 app 表，另有 6 个非表内预设包按库名推断并标注「库名推断」。
4. `disasm_env_switch.py` → `disasm_env_switch.txt`：服务端 Python 3.12 + capstone 5.0.7，AArch64 反汇编；自实现 ELF64 节表/dynsym/`.rela.*`→PLT 解析并标注 `bl` 目标与 RIP 相对字符串。
   - `libyddal_base_core.so`（sha256 9bb76133…）：`YEnvironment::usingTestUrl`@0x93fb4(236 B)、`usingDevUrl`@0x940a0(236 B)、`contains`@0x93ea4(32 B)、`value`@0x93ec4(76 B)、`setValue`@0x93f9c(16 B)。
   - `libjsapi_export_core.so`（sha256 88ed844a…）：`JSGlobalProxy::isUsingTestMode`@0x88c30(468 B)。
   - `8001730445555047.amr!libbusiness_mathbook.so`（sha256 71175928…）：`YMathBookCommon::getMathBookTestUrl`@0x73f8(48 B)、`formatMathBookUrl`@0x74e8(196 B)、`shouldUseTestServer`@0x7488(96 B)。
   - `libyddal_business_core.so`（sha256 c49e2c06…）：仅导入符号，无定义命中。
5. `probe_pen_env.sh` → `pen_env_probe.txt`（recorded）：遍历 `/proc/[0-9]*/environ` 只输出命中 `USE_*` 的 PID/comm/变量名。
6. `probe_pen_syscfg.sh` → `pen_sys_config_probe.txt`（recorded）：仅列配置键名（值写 `<v>`）。

## 3. 脱敏
- 不输出完整 SN：配置探测中 `dev_sn=<v>`、`sku=<v>`；URL 中 `sn=` 替换为 `<sn-literal>`。
- 不落盘密钥/凭据值；反汇编输出只含符号名、控制流与开关/URL/日志字面量。
- 本目录全部使用相对路径（`rootfs:…`、`amr:<appid>!<member>`），无本机盘符路径、无 IP。

## 4. 局限
- 静态词法命中不等于运行期调用；JS 原子出现 `isUsingTestMode` 仅证明词法存在。
- 39 个 `.amr` 为预设树；安装态/仅 dump 的 app（如 8001689142645268 53中高考，见 C-060）不在本次扫描范围，需引既有卡。
- 未做「设环境变量后重跑/抓包」的实验，因此无法证明开启后的实际请求落点与可达性；深度取 II。
- QuickJS 原子长度修正对 len≥64 的多字节头未做完整 LEB128 解析（实际命中名均 <64）；`.js.bin` 中非原子池的嵌入字符串理论上仍可能带 1 字节尾噪。
- `.corp.*` 匹配只在 `.so` 上执行；JS 中的 corp 域名由 URL 规则捕获。
- `env_switches` 的 `count` 为命中次数（同文件多处会重复计数），文件覆盖以 `sources` 为准（每键最多保留 60 个来源）。

## 5. 复现（占位符代表环境参数，不写真实地址）
```
# 开关扫描（服务端只读；默认根 ~/ydpen/data/rootfs_x，可用 ROOTFS_X 覆盖）
ssh -i <key> -p <port> <server-user>@<server-host> 'python3 -' < scan_switches.py > switch_hits.json
# 反汇编（服务端需 capstone 5.x）
ssh -i <key> -p <port> <server-user>@<server-host> 'python3 -' < disasm_env_switch.py > disasm_env_switch.txt
# 本地矩阵与汇总
node summarize_scan.js && node build_matrix.js
# 词典笔只读探针
ssh -i <key> -p <port> root@<pen> 'sh -s' < probe_pen_env.sh
ssh -i <key> -p <port> root@<pen> 'sh -s' < probe_pen_syscfg.sh
```

## 6. 与既有卡的交叉关系
- 开关语义（env 存在性）可回填 L5-03/L5-16/L5-17/L5-21/L5-24/L5-28/L5-29 等卡的「切换条件未知」条目；`isUsingTestMode` API 定义在 L4-01 的 JSGlobalProxy 方法表中。
- C-059（L5-16 明文 corp 端点）在本桶得到同源复核，并新增 zj180x/zj184x/ai-bookcenter-edit-test 三个 corp 域名与若干明文 http 测试域。
- 预算数字（47 条测试型 URL 含 11 条明文 http 测试/corp URL、8 条明文 http 生产域 URL、73 个相关 env 名、59 个设置 debugmodeMixin 旗标 等）在卡内以 Proposal 行登记，不改 numbers.json。