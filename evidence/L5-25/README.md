# evidence/L5-25 · YoudaoOpenEar（appid 8001736586947101）

W7 桶 L5-25 的公开脱敏证据包。**不包含** .amr、解包树、.so 等 Tier 0 原始二进制；原始物仅存放在私有 vault。

## 1. 原始物与范围

| 项 | 值 |
|---|---|
| 源包（仓库内相对路径） | `oem/secondary/etc/miniapp/resources/presetpkgs/8001736586947101.amr` |
| .amr 大小 | 18,722,130 B |
| .amr sha256 | `88f4b76b850b15c9b16a7d2f5d0e728ae70fefd0086cadc2e827aa2e81efe099` |
| ZIP 成员 | 316（全部 deflate，create_system=3，无 zip64、无重复名、无越界名，CRC 全通过） |
| manifest | appName=Youdao OpenEar，version=2.8.10，appid=8001736586947101，icon=app_icon.png，quickjs.version=20200705，meta.otaVersion=4.8.6 |
| cert | 314 条 {size,md5}，逐条重算 314/314 一致；不含 manifest.json 与根 app_icon.png |
| 设备已安装树 | `/userdisk/secondary/miniapp/data/mini_app/pkg/8001736586947101/a`（槽位 `a`；`data/` 为空） |
| 设备探针时间 | 2026-12-16 10:11:51 CST（只读） |

## 2. 文件索引（E 编号见 manifest.json；桶内别名 L5-25#n）

| 文件 | 内容 | 模式 |
|---|---|---|
| `amr_analysis.json` | .amr 只读解剖：ZIP/manifest/cert/5 个 js.bin 的 atom 表与宽 atom/依赖图/页面/304 张图片引用对账/资产/关键词/端点/脱敏计数 | replay |
| `summary.json` | 上述结果的汇总视图 + ELF 摘要 + 设备对比 + 关键词表 | replay |
| `audit.txt` | 关键数字对账文本（哈希、成员数、cert、js.bin 表、.so、设备对比） | replay |
| `depgraph.txt` | 5 节点 / 2 条 require 边（index→BackButton、useGuidePage→BackButton）与入度/根 | replay |
| `kw_matrix.txt` | atom 精确匹配关键词矩阵（生命周期/框架/桥/bluetooth/http/UI 等） | replay |
| `sensitive_scan.txt` | 敏感字面量计数（疑似凭据掩码 1 处、IPv4/email 0、长 hex 0） | replay |
| `elf_report.json` | 包内 2 个 .so 的 ELF64：dynsym 全表、导出/导入、DT_NEEDED、JS*Proxy 类与方法（构建路径只记段数，不落值） | replay |
| `so_strings.json` | 2 个 .so 过滤后的可打印字符串（构建路径仅计数不落值） | replay |
| `installed_compare.json` | 笔上 md5 清单与预设 cert 对账；关键文件 sha256；jsapi_dump；进程 maps | replay |
| `pen_probe.sh` | 设备只读探针脚本（ssh stdin 在笔上执行；不写设备） | recorded |
| `pen_probe.txt` | 设备只读探针原始输出（计数/哈希/路径/进程） | recorded |
| `analyze_amr.py` | ZIP + JS atom 表解析、依赖图、图片/资产、关键词、端点、脱敏 | replay |
| `elf_scan.py` | 纯标准库 ELF64 解析（直接从 .amr 的 zip 读 .so，不落盘） | replay |
| `so_strings.py` | .so 可打印字符串筛选（排除符号/库名/构建路径/长串） | replay |
| `verify_installed.py` | 解析 pen_probe.txt 的 md5 清单并与 cert 对账 | replay |
| `summarize.py` | 生成 summary/audit/depgraph/kw_matrix/sensitive_scan | replay |
| `make_manifest.py` | 计算本目录产物 sha256，生成 manifest.json | replay |

## 3. 复现（replay）

原始 .amr 不入公开仓库。复现时先把 `8001736586947101.amr` 放到私有目录 `vault_evidence_raw/L5-25/`（相对仓库上溯三层），或设环境变量 `L525_AMR` 指向它，然后在本目录执行：

```
python3 analyze_amr.py
python3 elf_scan.py
python3 so_strings.py
python3 summarize.py
python3 make_manifest.py
```

设备对比（recorded，仅只读）：`pen_probe.txt` 由 `pen_probe.sh` 经 ssh stdin 在笔上执行得到；主机侧命令为 `ssh -i <key> -p <port> root@<pen-ip> 'sh -s' < pen_probe.sh`，不写设备、不改文件；随后 `python3 verify_installed.py`。重跑设备探针需另行授权，结果可能因设备状态变化而与 recorded 输出不同。

## 4. 方法与口径

- **JS atom 表**：每个 `.js.bin` 起始为 LEB128 头（version、count），随后 count 条 (头部 varint：len<<1 | wide 标志；UTF-8 或 UTF-16LE 字符串)。本包共解析 5 文件 / 2,349 atom / 38 条宽 atom（unique 37）。表后字节是 QuickJS 字节码，**未反编译**；端点/关键字扫描同时覆盖表后原始字节（仅输出安全计数/域名字面量）。
- **require 边**：atom 以 `./` 开头且以 `.js` 结尾 → 同包 `<name>.js.bin`。本包 2 条（index、useGuidePage 各指向 BackButton-e1e6dce0.js.bin）；`app.js.bin` 内裸 `./` 不构成边。与 L5-00 的「Youdao OpenEar 2 边」一致。
- **页面**：`app.js.bin` 的 atom 中 `pages/` 前缀项，共 3 条（pages/index/index.js、pages/page/page.vue、pages/page/UseGuidePage.js）。
- **图片引用**：atom 中形如 `images/<32hex>.(png|jpg)` 的精确匹配为 300 张；再对表后字节做同样正则得 304 张（全部命中盘内成员，0 缺失）。4 张仅出现在字节码常量区（未出现在 atom 表）。
- **ELF**：纯标准库解析 ELF64 的 section/dynsym/DT_NEEDED；Itanium 名字简单还原 class::method。`.so` 的 DT_RPATH 原值（厂商构建路径）**不输出**，只记录段数；字符串筛选脚本同样剔除构建路径串。
- **视野边界**：本包无 `falcon://` 字面量（与 L5-00 的 3 个无 falcon URI 的 app 之一一致）；无 `$service_proxy`；平台 JSAPI 的类归属以 L4-01 为准，本桶未重扫平台库。

## 5. 脱敏说明

- 文档与证据不写完整 SN、完整密钥/凭据值、内网地址、本机绝对路径、构建路径。
- `index.js.bin` 的 OpenAPI 字段（appId / dictpen_keyid / keyId / secretKey / params / timeout / useCookies / isOpenApi）相邻处发现 1 条疑似凭据字面量；已整体替换为 `[REDACTED]`，原值与前缀均未进入本证据包和卡片。该发现本身在卡片「安全与数据」节登记为需复核项。
- `.so` 中的构建路径串每个库 2 条，只计数不落值。
- 设备探针只读：仅列文件、大小、md5/sha256、进程 maps 命中数；未读取/未输出用户数据；`data/` 为空目录。

## 6. 已知限制（与卡片 unknowns 对应）

- 未打开小程序 UI、未操作按钮、未抓包、未反编译 QuickJS 字节码；生命周期/路由顺序与 native 桥调用方向均来自 atom 共现与字符串，运行期未验证。
- 设备 `/proc/260/comm=miniapp` 的 maps 对 appid 命中为 0 → 快照时该 app 的两个 .so 未被框架装载；无本应用页面时序/日志证据。
- 端点仅静态字面量 `hardware-os-server.youdao.com` + `/purchase/earphone/info`；请求拼接方式（含 `test:` 前缀含义）与签名步骤未证。
- `.so` 的 `JSYoudaoOpenEarProxy` 仅见 `OnGCCollect` 一个成员；其 JS 侧是否被调用、由谁调用未证。
