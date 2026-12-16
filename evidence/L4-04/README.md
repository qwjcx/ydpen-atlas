# L4-04 · jq 模块（rubric B）证据包

- 快照：SNAP-2026-12-15
- 对象：`libfalcon.so`（设备 `/usr/lib/libfalcon.so`）
- SHA-256：`96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5`
- 大小：10,559,696 B（`.dynsym` 有名符号 19,828，其中 jq 命名空间已定义 270）
- 深度：II（纯静态；未在设备上运行 JS、未调用任何模块方法）

## 1. 复现步骤

在仓库根目录执行（把 `<so>` 换成本地只读的 libfalcon.so 副本；不放入公开仓库）：

```powershell
python evidence/L4-04/analyze_jq.py <so> evidence/L4-04
python evidence/L4-04/find_callers.py <so> evidence/L4-04/jq_callers.json 75e3e0 760070 76dae0 78bb20
python evidence/L4-04/xref_scan.py <so> evidence/L4-04/jq_xrefs.json 75e3e0 760070 76dae0 78a000 7a9510
python evidence/L4-04/trace_registry.py <so> evidence/L4-04/jq_registry_chain.json
python evidence/L4-04/trace_registration.py <so> evidence/L4-04/jq_registration_events.json
python evidence/L4-04/build_tables.py evidence/L4-04
python evidence/L4-04/build_manifest.py evidence/L4-04
```

工具链：Python 3.14.6 + capstone 5.0.7（本地 Windows）；服务器只读探测用 readelf / python3（capstone）。`probe_loadqjsmodule.py` 为服务器侧只读复现脚本（路径参数化，见 `server_probe_notes.md`）。

## 2. 文件与用途

| 文件 | 用途 |
|---|---|
| analyze_jq.py | 主分析器：ELF、jq 命名空间符号、逐函数字符串引用（ADRP/ADD/LDR、数据指针解引用、MOVZ/MOVK 内联）、BL 目标 |
| jq_symbols.tsv | 270 个 jq 定义符号 + 合成项 `local_0x78a000_storage_registration`（地址/大小/绑定/类型/命名） |
| jq_class_counts.tsv | 270 个 jq 符号按首命名空间组件的计数（79 组件，与 L3-01 jq 分组一致） |
| jq_string_refs.json | 94 个 jq 函数命中的字符串引用（pc/目标/方式/字符串） |
| jq_inline_strings.json | MOVZ/MOVK 内联字符串（少数；多数为长串前缀噪声） |
| jq_calls.json | 每个 jq 函数的 BL 目标（地址 + 最近 dynsym 名） |
| plt_map.json | 7,067 个 PLT 桩 → 导入符号名（用于把 BL 目标换名） |
| find_callers.py / jq_callers.json | 指定目标地址的 .text BL/B 调用者扫描（jq init 全部 0 命中，表示经函数指针/注册表而非直接调用） |
| xref_scan.py / jq_xrefs.json / jq_thunk_xrefs.json | ADRP/ADR+ADD 函数指针引用扫描 |
| trace_registry.py / jq_registry_chain.json | 13 条注册链：register_jq_jsapi → registerCModuleLoader 桩 → wrapper → JS_NewCModule(cmod_init) → jq::*_init |
| trace_registration.py / jq_registration_events.json | 逐 init 的 JS 注册事件流（atom 名 + set_accessor / set_promise / set_fn / set_class_prop / set_int_const / js_set_prop_str） |
| build_tables.py | 由以上证据生成 jq_modules.tsv / jq_members.tsv / jq_security_boundaries.tsv / jq_verify_report.json |
| probe_loadqjsmodule.py / server_probe_notes.md | libjsapi_proxy 的 falcon::loadQJSModule 只读探测与摘录（脱敏） |
| manifest.json | 内容寻址清单（E-<sha256[:12]>） |

## 3. 关键结论（摘要；详见卡片）

1. 调用链：`falcon::JSModuleLoader::qjs_module_loader`(0x615480) → `falcon::loadQJSModule`（libjsapi_proxy.so，0x82540，查全局 map）→ libfalcon 的 13 个 wrapper（例如 fs=0x75e360）→ `JS_NewCModule(ctx,name,cmod_init)` + `JS_AddModuleExport(ctx,m,"default")` → cmod_init（例如 fs=0x75fcc0）→ `jq::JSModuleEnv::CreateModule(ctx,m,name)` → `jq::<name>_init(env)` → `jqutil::JQModuleEnv::setModuleExportDone`。JS 侧 13 个入口名即 ES 模块名 fs/path/zip/sqlite3/util/http/storage/crypto/miniapp/wpa/network/net/process，默认导出（default）是该模块对象/实例。
2. 注册点是 `register_jq_jsapi`@0x75e3e0：12 次 `bl registerCModuleLoader` + 1 次尾调用（process）。`storage_init`@0x78bb20 是 4 B 尾跳 `b 0x78a000`，实际注册体 0x78a000–0x78ac90。
3. 成员表逐项来自注册事件流（字符串 + JQ 注册 API 类型）；与 L3-01 §10.3 的 69 项对账：
   - crypto 的 `md5`/`sha256` 不是模块成员：crypto_init 只注册 `Hash`（类）、`base64Encode`、`base64Decode`；md5/sha256 是 `JSHash::OnCtor` 的构造参数比较串。Hash 原型方法 5 个：update/digest/hexdigest/hashFile/updateFile。
   - miniapp 的 JS 名是属性 `dataDir/appid/appDir/topApp`（SetAccessor）；L3-01 列的 getAppDir/getAppid/getDataDir/getTopApp 是 C++ getter 符号名。
   - sqlite3 的 `path` 是 `Database` 的 accessor（JSDatabase::pathGetter），不是 Statement 成员。Statement 9 方法 + Database 4 方法 + Database.path = 14。
   - fs 的 `Dirent.name` accessor（JSDirent::nameGetter，atom "name"）未计进 L3-01 的 14。
   - 结论：按 L3-01 同一计数口径（含 accessor，不含类构造器/常量）可回原 68 项（69 − 2 + 1）；不补 Dirent.name 则 67。暴露的类构造器 5 个（zip.ZipFile、sqlite3.Database、crypto.Hash、wpa.WpaMonitor、net.Socket）+ 常量 4 个（ZIP_*）另计；env 内登记类：sqlite3.Statement、ChildProcess、DirentClass。
4. 安全边界要点：
   - fs 只有 exists/readFile/readdir/stat 调用 `jq::Sandbox::changePath`；`mkdir`/`rm`/`statfs` 不经沙箱（直接用入参路径）。
   - sqlite3.open 经 changePath + ensureFileDir（`:memory:` 例外）；exec 走 sqlite3_exec 任意 SQL。
   - zip.extractall 的目标目录经 changePath，zip 包路径不经沙箱；miniUnzip 是否校验 ../ 未定位。
   - http 走 libcurl（GET/POST/HEAD/OPTIONS/PATCH 等），无域名白名单；download 的 outPath 不经 Sandbox。
   - crypto.Hash 仅 md5/sha256；hashFile/updateFile 直接 fopen 任意路径（不经 Sandbox）。
   - wpa.WpaMonitor.doCommand → WpaClient::doStringCommand 原样下发 wpa 控制命令；startWpaMonitorManager 接受任意 socket 路径字符串。
   - net.Socket：任意 host/port 的 TCP/UDP（options{host,port,type}，type 含 'udp'），无 TLS 字符串。
   - process.exec：openpty + fork + chdir + waitpid，options: maxBuffer/cwd/argv0/timeout/killSignal/env，PATH 默认 /bin:/usr/bin，无 sandbox 调用。
   - network.getStatus：check_internet_connection 对 8.8.8.8:53 做 socket/connect/select/getsockopt，返回字符串 connect / disconnect。
   - 13 个模块在进程级全局注册，未见按 appid 的模块白名单。

## 4. 局限

- 全部为静态证据（II）；未运行 JS，未验证运行时权限/可用性（例如小程序沙箱是否禁止 require('process')）。
- 内联字符串启发式存在前缀噪声，未用于成员表。
- `register_jq_jsapi` 的调用者未定位（只有导出符号，.text/.got/.rela 引用 0 命中）。
- 未导出局部函数的边界由最近导出符号推断（storage 体 0x78a000–0x78ac90 由下一条导出符号 0x78ac90 定界）。