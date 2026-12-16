# evidence/L5-12 · 学习营（appid 8001673244388308）

## 1. 数据源与方法
- 设备只读（snapshot SNAP-2026-12-15）：经 ssh stdin 脚本列出并 `tar cf -` 取回已安装树 `/userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308/a` 到 `raw/a`（813 文件 / 11,882,935 B），另有只读探针 `probe_tree.sh`。
- 预设包对照：`rootfs_x` 的 39 个 preset .amr 中含 `oem/secondary/etc/miniapp/resources/presetpkgs/8001673244388308.amr`（8,369,947 B，sha256 4e2c1808c3b978130da762b7162c40691692f9c15f98c41de4da2e20b7627741，813 成员，引 L4-06 amr_scan.json）；盘上 manifest.json 与 .amr 记录逐字节一致（sha256 1ceffc3b69a59fa977e3c6428c581b842c3c5d59d7d58d88aaec651847920b1e）。
- 工具：Node.js v26.15.0（自写 ELF64 / QuickJS atom 解析，见 elf_scan.mjs、build_evidence.mjs）；设备端 busybox tar、sqlite3（只查表名）。
- 深度 II：未反编译字节码、未启动 app、未取运行期日志/抓包；设备探针为 recorded，其余派生为 replay。

## 2. 复现步骤
```sh
sh fetch_a.sh <pen-ip> <ssh-key> 2222        # -> raw/a (不随公开证据包发布)
node elf_scan.mjs                            # -> elf_report.json
node build_evidence.mjs                      # -> stats/atom_tables/depgraph/pages/jsapi_usage/ui_strings/img_audit/so_endpoints/app_audit
node build_extras.mjs                        # -> appid_constants.json, device_probe.txt, so_endpoints 增加 sign 符号
node make_manifest.mjs                       # -> manifest.json
```

## 3. 口径
- atom 表：QuickJS 字节码头（版本字节=1 → leb128 原子数 → leb128 头 (len<<1)|is_wide → UTF-8 或 UTF-16LE），只读原子表，不解析对象区、不反编译。
- require 边：模块原子以 `./` 或 `../` 开头、以 `.js` 结尾 → 相对模块所在目录规范化 + `.bin` → 命中同包文件才计边（去重）。
- 页面实现映射：`app.js.bin` 中 `pages/...` 路由原子；`.vue` 路由用各模块 `__file`（src/**）后缀匹配到实现模块；`.js` 路由对应同名壳模块（含 `loadRootPage` 与三套主题组件 require）。
- JSAPI 使用面：仅统计「原子精确等于」模块字面量 / JS*Proxy 成员名的 JS 模块数，是词法下界，非运行期调用。
- JS*Proxy 成员：`.dynsym` 已定义 FUNC 符号 `_ZN<len>Class<len>Method...` 的前两个名字组件（含 OnGCCollect/initObserver 等非 JS 可调用成员）。
- 脱敏：剔除全部含构建机源码路径的字符串（源码目录与 .cpp 文件名串；本包 2 个 .so 共剔除 22 条：libbusiness 16、libjsapi 6）；不收录完整 SN、密钥、用户数据内容；数据目录只记文件计数/大小/表名。

## 4. 边界
- `raw/`（原始 a/ 树、.so 字符串转储、临时脚本）属 Tier 0 固件内容，不进入公开证据包，也不在 manifest.json 中登记。
- 设备端仅只读：列目录、du、find、ps、/proc/<pid>/maps、sqlite3 查 sqlite_master 表名；未读取任何表行/用户内容。
- 运行时行为（页面切换、钩子顺序、真实 HTTP 请求、SIG 签名值）一律【未知】。
