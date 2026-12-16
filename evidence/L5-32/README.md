# evidence/L5-32 听力精选（appid 8080232418330628）

W8 桶 L5-32 的公开脱敏证据包（rubric A）。**不含** .amr、解包树、.so 等 Tier-0 原始二进制；原始树仅在私有 vault `vault_evidence_raw/L5-32/`。

## 1. 原始物与范围

| 项 | 值 |
|---|---|
| 来源 | 设备已安装树（只读 ssh stdin 脚本 + busybox tar 流式取回） |
| 设备路径 | `/userdisk/secondary/miniapp/data/mini_app/pkg/8080232418330628/b/`（槽位 b；a/ 不存在） |
| 预设 .amr | 未找到（服务端 data/rootfs_x 无该 appid 的 .amr；设备 find *.amr 命中 0） |
| 文件数 / 字节 | 624 / 26,052,639 B（bin 224、png 396、gif 1、so 2、json 1） |
| manifest | 77,764 B，sha256 `408ba567bd6566d01aec5196e7b03a4522b5525ce5ba82399595c01d61b56419` |
| libs | `libjsapi_listening_1027747295.so` 2,543,192 B；`libbusiness_listening_1027747295.so` 2,890,112 B |
| 设备侧核对 | device_probe.txt：manifest/libs sha256 与取回树一致；jsapi_dump 副本 md5 与包内一致；探针时 appid 在 /proc/260/maps 命中 14 行 |

## 2. 文件索引（E 编号见 manifest.json；桶内别名 L5-32#n）

| 文件 | 内容 | 模式 |
|---|---|---|
| `stats.json` | 汇总：文件/manifest/cert 对账/atom/依赖图/页面/hook/vue/主题/libs | replay |
| `app_audit.txt` | 关键数字对账文本（哈希、cert、atom、图、页面、getter） | replay |
| `atom_tables.json` | 224 个 `*.js.bin` 的 QuickJS atom 表（53,144 atom，宽字符 677；密钥样与绝对路径已清洗） | replay |
| `depgraph.json` | require 依赖图：224 节点 / 1,579 条唯一边 / 0 悬空 / 31 根（口径同 L5-00） | replay |
| `pages.json` | app.js.bin 的 24 条 pages 路由、相邻 name atom、route→module 候选 | replay |
| `hooks.json` | 生命周期/framework 钩子分模块命中与计数 | replay |
| `ui_strings.json` | 宽字符 CJK 原子去重 211 条（含所在模块） | replay |
| `img_audit.json` | images/ 382 文件、assets/ 14 文件、引用对账、未引用图 | replay |
| `jsapi_usage.json` | JS 侧 `$service_proxy` / get*Manager / 服务字面量 / 原生方法名 atom 命中 | replay |
| `cross_app_ids.json` | falcon:// 服务 URL 与 16 位 appid→coverage 标题映射 | replay |
| `kw_matrix.txt` | 关键词矩阵（每词命中模块数） | replay |
| `net_scan.json` | 226 个文件的原始字节端点扫描（16 URL / 10 host；含测试/生产域名与 API 路径；对内网测试主机名做掩码） | replay |
| `net_scan.js` | 原始字节 URL/域名扫描器（覆盖 atom 表之后的字节码与 .so） | replay |
| `elf_report.json` | 两个 .so 的 ELF64 解析：section/DT_NEEDED/dynsym/导出类分组/JSProxy 方法/信号/导入 | replay |
| `so_api_table.tsv` | 两个 .so 的 dynsym 全表（5,443 导出 + 562 导入，含 demangle 结果） | replay |
| `so_overview.txt` | 两个 .so 的概览（哈希、needed、导出计数、JS 类列表） | replay |
| `so_strings.json` | 两个 .so 过滤后可打印字符串（跳过构建路径；含疑似令牌掩码） | replay |
| `device_probe.sh` | 设备只读探针脚本（ssh stdin；不写设备） | recorded |
| `device_probe.txt` | 设备只读探针输出（计数/哈希/进程 maps 命中/目录清单，不含用户数据内容） | recorded |
| `analyze_app.js` | 主分析器（manifest/cert/atom/依赖图/页面/hook/vue/图/字符串/JSAPI/跨应用） | replay |
| `elf_scan.js` | ELF64 解析器与字符串筛选（纯 Node 标准库） | replay |
| `make_manifest.js` | 生成本目录 manifest.json（sha256→E 编号） | replay |

## 3. 复现

原始树不入公开仓库。复现时把设备取回树放在 `vault_evidence_raw/L5-32/b/`（或设环境变量 `L532_TREE` 指向它），然后在本目录执行：

```
node analyze_app.js
node elf_scan.js
node make_manifest.js
```

注意：`analyze_app.js` 的 cross_app_ids 步骤读取 `../../coverage.json`（L5-00 口径的 appid→标题映射），缺失时该映射为空，其余输出不受影响。
设备探针（recorded）须另行授权后以 `ssh -i <key> -p <port> root@<pen-ip> 'sh -s' < device_probe.sh` 只读执行。

## 4. 方法与口径

- **JS atom 表**：每个 `.js.bin` 以 LEB128 头（version、count）+ count 条 (len<<1|wide, bytes) 解析；UTF-8 或 UTF-16LE。共 224 文件 / 53,144 atom / 677 宽 atom。表后字节为 QuickJS 字节码，**未反编译**。
- **require 边**：atom 以 `.js` 结尾且以 `./` 或 `../` 开头 → `posix.normalize(dirname(src)+atom+'.bin')`，去重、跳过自指；与 L5-00 `apps.json`（1,579 边 / 31 根 / 0 悬空）逐项一致。
- **页面**：`app.js.bin` 中匹配 `^pages/.+\.(js|vue)$` 的 atom，24 条；另取相邻 atom 作 name 候选，并列出 24 个入度 0 的根模块（名称一一对应，但**未反编译确认**路由→模块绑定）。
- **cert 对账**：manifest.cert 622 条逐条重算 size+md5；620 条一致；2 条 `.so` 条目（`libs/arm64-orange/lib*_listening.so`）在盘上不存在，而盘上是安装期改名的 `libs/lib*_listening_1027747295.so`（size/md5 均不同）。
- **ELF**：纯 Node 标准库解析 ELF64 section/dynsym/DT_NEEDED；Itanium 名字做轻量 demangle（模板参数等未完全还原，原始名保留在 TSV）。`DT_RPATH` 原值不输出，只记布尔。
- **端点**：atom 表内无 http(s) URL；改由 `net_scan.js` 对 224 个 js.bin + 2 个 .so 的**原始字节**扫描 `https?://…` 与域名；另从 `so_strings.json` 提取 `/listenResource`、`/apollo`、`/xima`、`/music/yun` 等 API 路径串。`.corp.` 内网测试主机名做首段掩码。
- **字符串**：`.so` 中连续可打印 ASCII ≥6；命中 `/home|/root|/Users|/data1/hardware|/workspace|/jenkins/` 或 Windows 盘符的串只计数不落值；24 字符以上纯十六进制/混合令牌掩码为前两位+`****`。
- **脱敏**：atom 中 `../..` 前缀的共享组件源标记归一为 `<src>/…`；疑似密钥样 atom 掩码；不写本机绝对路径、内网 IP、SN、凭据值、构建路径。

## 5. 已知限制

- 未打开小程序、未抓包、未反编译 QuickJS 字节码：页面切换顺序、生命周期触发时序、JS→native 调用实参与返回值均只有静态 atom/符号证据，深度止于 II。
- 探针时刻（只读）该 app 在 `/proc/260/maps` 有 14 行命中，但未采集任何运行日志/抓包。
- 原生 .so 的 DT_NEEDED 是编译期依赖清单（含大量全框架库），不等于运行期全部装载；maps 仅命中 listening 两个库相关行 14 行。
- 包内未发现 http(s) 端点或域名；网络请求地址与签名在 `libyddal_business_core`/云端，本包内不可见。