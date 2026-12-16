# L8-01 权限模型审计 · 证据包（evidence/L8-01）

- 桶：L8-01（rubric F，快照 SNAP-2026-12-15）。本目录全部为 Tier 1 公开脱敏证据；不含 .amr/.so/固件二进制本体、不含设备 SN、不含内网 IP、不含本机绝对路径。
- 静态基线：服务器 rootfs_x（system_a.img erofs 解包树）只读分析；运行态补充：2026-12-16 14:20 CST 对同一台笔的一次只读 ssh 探针（uptime 22333 s，内核 5.10.160）；非快照镜像本身，卡内以「live」单独注明。
- 锚定哈希：`usr/lib/libfalcon.so` 10,559,696 B，sha256 `96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5`；`libjsapi_export_core.so` sha256 `88ed844a911d7c0b318808fb6109fd8159563ebfba36978ecab678167c572535`；`libjsapi_export.so` sha256 `ad52c12f83c15a077e3f2521432b0d11d41aed4c2c78d2c008f24ca43cc7a4fb`。
- 工具链：服务器 python3.12.3 + pyelftools 0.33 + capstone 5.0.7；本地 PowerShell 5.1 聚合脚本。所有脚本以参数/相对路径定位，不含盘符路径或主机地址。

## 文件说明

| 文件 | 说明 |
|---|---|
| `permission_surfaces.tsv` | 16 行权限面矩阵：域/对象/机制/出厂默认/证据/置信（卡内表的数据源，供 L8-04 复用）。 |
| `manifest_perm_scan.json` | rootfs_x 两处 presetpkgs 共 39 个 .amr 的 manifest.json 键统计：顶层 8 键、props 16 键；permissions/sign 类顶层键 0 个。 |
| `libfalcon_perm_model.json` | libfalcon.so 权限相关静态分析：符号表、字符串 xref、JSPackageManager::checkPermission/installPackage/removePackage、ServiceStack::startService 授权窗口、JsonBool 默认值、共享存储 permissionIds、$am/closeApp 拒绝串、JSAPI 装载串与 cfg.json。 |
| `jsapi_export_capability.json` | 系统 JSAPI 导出面：core/secondary 的 module_init_jsapis 符号、*Proxy 类名、permission 子串命中 0、setAdbEnable 存在性。 |
| `app_permissions_live.txt` | 笔上只读探针输出（已脱敏）：miniapp 进程凭据、挂载、目录/文件模式、非 root 属主计数、常规世界可写计数、SUID 清单、JSAPI 目录、socket 模式、cfg.json debugger 段。 |
| `cross_app_services.json` | 对 evidence/L5-* 原子表与 cross_app*.json 的 `falcon://<appid>/<service>` 词法聚合（按 L5 桶去重）；页面路由（index/unloggedPage）另列。 |
| `scripts/collect_manifest_perms_remote.py` | 复现 manifest_perm_scan.json（输入：rootfs_x 路径）。 |
| `scripts/libfalcon_perm_model_remote.py` | 复现 libfalcon_perm_model.json（输入：libfalcon.so 路径）。 |
| `scripts/jsapi_exports_remote.py` | 复现 jsapi_export_capability.json（输入：core/secondary 两个 .so 路径）。 |
| `scripts/probe_pen.sh` | 复现 app_permissions_live.txt（只读；`ssh ... 'sh -s' < probe_pen.sh`）。 |
| `scripts/aggregate_cross_app.ps1` | 复现 cross_app_services.json（cwd 任意，脚本按 $PSScriptRoot 定位仓库）。 |

## 复现（占位符：<key> <port> <user> <server> <rootfs_x> <pen-ip>）

```sh
# 1) 39 个预设包 manifest 权限键扫描（服务器只读）
ssh -i <key> -p <port> <user>@<server> "sudo python3 - <rootfs_x>" < scripts/collect_manifest_perms_remote.py > manifest_perm_scan.json
# 2) libfalcon 权限模型静态分析（服务器只读）
ssh -i <key> -p <port> <user>@<server> "sudo python3 - <rootfs_x>/usr/lib/libfalcon.so" < scripts/libfalcon_perm_model_remote.py > libfalcon_perm_model.json
# 3) 系统 JSAPI 导出面（服务器只读）
ssh -i <key> -p <port> <user>@<server> "sudo python3 - <rootfs_x>/etc/miniapp/jsapis/libjsapi_export_core.so <rootfs_x>/oem/secondary/etc/miniapp/jsapis/libjsapi_export.so" < scripts/jsapi_exports_remote.py > jsapi_export_capability.json
# 4) 笔上只读探针（不写设备）
ssh -i <key> -p 2222 root@<pen-ip> "sh -s" < scripts/probe_pen.sh > app_permissions_live.txt
# 5) 跨 app 服务 URI 词法聚合（本地 PowerShell）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/aggregate_cross_app.ps1
```

## 期望值（复算基线）

- manifest_perm_scan：amr_files=39、manifests_parsed=39、permissions_top_key_present=0；顶层键 appName/appid/cert/icon(29)/meta/props/quickjs/version；props 共 16 键，permission 类关键词仅命中 extraCleanupDirectories/extraCleanupFiles（清理路径配置，非权限声明）。
- libfalcon_perm_model：JSPackageManager::checkPermission = `ldrb w0,[x0,#0x120]; ret`；installPackage/removePackage 入口调用同一 PLT（GOT 0xa0dc78 → checkPermission）并在 false 时走 `Permission denied.`；ServiceStack::startService 引用 `startService(%s, %s) not authorized`、`debug_service`、`enable`、`Package not found` 与 appid `8001729069392689`；JsonValue::bool_value 为 `mov w0,#0; ret`；permissionIds 仅在 SharedPreferences get/setSharedJsonContent 的 xref 中出现。
- jsapi_export_capability：core 17 个 module_init_jsapis 符号（含 JHeadSetInfoProxy；numbers 口径 16 个 JS* 类/493 成员），secondary 12 个 module_init 符号（numbers 口径 10 类/122 成员）；两库 permission 子串命中 0；core 含 setAdbEnable。
- app_permissions_live：miniapp uid=0、CapEff/CapBnd=000001ffffffffff、NoNewPrivs=0；根 erofs ro；根常规世界可写 2（/etc/mdev.conf、/tmp）；/userdisk/secondary 世界可写 0；/userdata 世界可写 49；pkg 下非 root 属主 0；SUID 9 / SGID 0；miniapp-dbg.socket 0755 root。
- cross_app_services：userCenter 21 桶（词法；L5-35 精确直接客户端 16 桶）、parentcontrol-service 14、mediaPlayerService 13、lookup 11、learningCenter 8、record-service 8、points-service 6、wordbook 6、video-service 5、spell 4、appStore 3。

## 限制与脱敏

- 未在设备上安装/卸载 app、未切换 ADB、未启动/连接 falcon 服务、未打开小程序、未写任何设备文件；所有运行期连锁结论均为静态推断并标【推断】/【未知】。
- `JSPackageManager::OnCtor` 从 PackageInfo+0x108 取布尔位写入 +0x120，该字段语义未从 PMS 持久化格式还原，哪些 app 为 true 未测。
- ServiceStack::startService 的 cfg.json 门控在出厂 cfg（debugger.enable=true、无 debug_service 键）下的运行期效果未知：$service_proxy 是否走 startService、是否存在其它绕过路径未验证；本卡不改设备配置验证。
- 共享存储 permissionIds 的写入者与默认权限未还原（仅证明 xref 与拒绝串）。
- live 探针日期晚于快照；/userdisk 根目录存在项目期工作文件（world-writable 计数 10 条），已排除于原厂基线判断，仅统计计数、不列名；/userdata 49 条世界可写明细未归类。
- 所有证据不含完整 SN、密钥/凭据值、内网地址、主机名、本机绝对路径、构建路径。
