---
id: L4-06
layer: L4
title: amr 包 / manifest / cert 清单（libfalcon PMS）
rubric: B
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 库/API · .amr 容器格式、manifest.json 字段、cert 完整性清单与 libfalcon PMS 安装/校验链（静态 II）
owner: w4
reviewer: ""
evidence: evidence/L4-06/manifest.json
unknowns:
  - "深度为 II：未在设备上安装/升级任何小程序，也未取运行日志或抓包；安装/校验时序来自静态反汇编与字符串"
  - "未找到非对称签名校验：manifest 无签名字段，PMS 路径字符串无 signature/RSA/pubkey 引用；不排除其他层（下载通道、云端、PMS 之外）另有校验"
  - "verifyAmrContent/processArchLibs/miniUnzip 等在 .text 内无直接 BL 调用者，推断经函数指针/虚派发调用；直接调用边未解析"
  - "processArchLibs 把 libs/arm64-orange 摊平且已安装 .so 带 _841018504 后缀的精确规则未完全还原"
  - "appid 的 16 位十进制规则是样本归纳；反汇编仅见非空检查（cbz），manifest 解析处是否另有格式约束未证"
  - "cert 是否允许遗漏文件（代码是否逐文件强制覆盖）未知；42 个样本均只缺 manifest.json 与 icon"
  - "安装后的 PMS 状态文件（packages.json/preference.json，字符串提到）不在快照内，未取得"
  - "etc/pubkey.pem 的用途未证；libfalcon 的 PMS 字符串不引用它"
updated_at: 2026-12-15
---

# L4-06 · amr 包 / manifest / cert 清单（rubric B）

> 一句话：**.amr 是 ZIP；manifest.json 是 8 键清单；cert 是 {相对路径 → {size, md5}} 的完整性清单而不是签名**。39 个预设包 17,170 条 cert 在 .amr 内 **17,170/17,170** 全部复算一致；安装/校验实现位于 `libfalcon.so` 的 `JQuick::IotPackageManager`（PMS）。证据入口：[evidence/L4-06/manifest.json](../evidence/L4-06/manifest.json)，说明：[README.md](../evidence/L4-06/README.md)。

## 0. 关键结论

- 【确证】快照内 39 个预设 .amr（`etc/miniapp/resources/presetpkgs/` 2 个 + `oem/secondary/etc/miniapp/resources/presetpkgs/` 37 个）全部是 ZIP（deflate、Unix create_system=3），共 17,238 个成员 / 693,591,921 B；无 zip64、无重复名、无绝对路径或 `..`、无 CRC 错误（`evidence/L4-06/amr_scan.json`、`summary.json`）。
- 【确证】39/39 的 `manifest.json` 存在且 `appid` 与 .amr 文件名一致；顶层键集合只有两种：8 键（带 `icon`，29 个）与 7 键（无 `icon`，10 个）。字段为 `appName/version/appid/icon/quickjs/meta/props/cert`，没有 signature/sign/permissions/pages。
- 【确证】cert 是 `{相对路径: {size:int, md5:32位hex}}`；39 包共 **17,170** 条，`.amr` 内逐条重算 **size+md5 全部一致（17,170/17,170，0 缺失、0 不一致）**。cert 只排除 `manifest.json`（39 个）与顶层 icon（29 个：28 个 `app_icon.png` + 1 个 `camera.png`）；17,238 = 17,170 + 39 + 29。
- 【确证】校验实现：`libfalcon.so` 导出 `JQuick::IotPackageManager::verifyAmrContent`@0x620b00（1,388 B，引用 `cert`/`md5`/size/md5 错误串）、`processArchLibs`@0x620300、`executeInstallPackage`@0x6263b0（3,572 B）、`miniUnzip`@0x65a7e0。字符串链路：`[PMS]unzip amr failed.` → `manifest.json` → `[PMS]parse manifest.json failed.` → `[PMS]appid(%s) or version(%s) invalid.` → `[PMS]md5 check failed.` → `[PMS]processArchLibs failed.` → `[PMS]rename(%s, %s) failed, try CopyDir.` → `[PMS]install package (%s) success.`。
- 【推断】PMS 路径未发现非对称签名校验；cert 只提供 MD5 完整性。若攻击者可同时改写包内容与 manifest 的 cert，静态上无密码学屏障（MD5 不抗碰撞）。
- 【确证】拍照朗读 8001735023580768 的 .amr 内 **166/166** 条 cert 全部一致（含 2 条 `libs/arm64-orange/*.so`）；L5-24 的“164/166、2 条 .so 不一致”是**已安装 b/ 树**口径（推断为安装期摊平/改名为 `libs/*_841018504.so`），不是包损坏。两口径并列见 §5，并登记 Proposal。

## 1. 对象、哈希与证据口径

| 对象（rootfs_x 相对路径） | 字节 | SHA-256 | 置信 |
|---|---:|---|---|
| `usr/lib/libfalcon.so` | 10,559,696 | `96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5` | 【确证】inventory、L3-01、本地副本一致 |
| `usr/bin/miniapp` | 6,032 | `79127860d5c0db7a7b58414cc3300773e23f347a57e3ad03c868eafbafd8961e` | 【确证】inventory；DT_NEEDED 含 libfalcon.so |
| `usr/bin/miniapp_cli` | 18,320 | `ae29e40181aa26280153bb2d7b10975e2779a3a157a323df5a0d2d73528fc6cb` | 【确证】inventory；字符串含 start/startService/uninstall {appId} |
| `usr/lib/libJQuickBase.so` | 100,248 | `a76d1ecb1823cf795bc80dcf501f9f1c6b5452e5119f868f4f8f1737db77021d` | 【确证】inventory |
| `etc/pubkey.pem` | 272 | `e2efbfdea82e535a52f62565b561c0baeadc4c52d3ce80eb8dd39b31835fb9c7` | 【确证】PEM 公钥（DER 162 B）；PMS 字符串无引用 → 用途【未知】 |
| 拍照朗读 .amr | 3,984,465 | `7cbe3365b17ad3276ba98d0a5500ee8c5ae53df494bf4c9ce21de091bd99a261` | 【确证】`amr_scan.json` |
| 拍照朗读 `manifest.json` | 21,271 | `5b4110289d3952dc52d06d2ea1b46050663ab2341729696d7d89752238e88d5b` | 【确证】`photo_manifest.json`；同 L5-24 §1 |

- 【确证】口径：39 个 .amr 的字节数、sha256、ZIP 成员、manifest、cert 全表见 `amr_table.tsv` 与 `amr_scan.json`（E-ccef52efc8c1 / E-20fb3d072e6e）。原始 .amr 属 Tier 0 固件内容，公开仓库不收录。
- 【确证】工具链：服务器 python3.12.3 + capstone 5.0.7 + pyelftools 0.33（反汇编/ELF）；本地 Python 3.14.6（zipfile/json 复算）。脚本均以路径参数接收 rootfs_x，不固化绝对路径。
- 【确证】深度 II 的原因：以上全为静态解析与只读快照；本轮未安装、未启动小程序、未取运行日志，不能给“安装/校验时序”的运行证据。III 需要一次受控安装/篡改实验的日志（命令、结果码、耗时）。

## 2. .amr 容器格式（ZIP）

| 属性 | 39 个预设包的实测 | 置信 |
|---|---|---|
| 魔数/容器 | `PK\x03\x04`，ZIP；全部成员压缩方法 8（deflate） | 【确证】39/39 |
| create_system | 3（Unix），flag_bits 含 data descriptor/UTF-8；无 zip64、无包注释 | 【确证】`summary.json` |
| 总量 | 39 文件 / 693,591,921 B；成员 17,238（最少 7，最多 2,627） | 【确证】 |
| 名称安全 | 重复名 0、绝对路径/`..` 0、反斜杠 0；`zipfile.testzip()` 全通过 | 【确证】 |
| 成员顶层分布 | `images/` 12,683、`assets/` 2,400、根 2,062、`libs/` 67、`services/` 15、`providers/` 11 | 【确证】跨 39 包求和 |
| 必备成员 | 每个包都有 `manifest.json`（39/39）；打包日期均为 2026-04-22（ZIP mtime） | 【确证】 |
| 根级内容 | `manifest.json`、若干 `*.js.bin`、可选 icon；`.so` 位于 `libs/<arch>/...` | 【确证】 |

- 【确证】拍照朗读包布局（168 成员）：`manifest.json` 1、`app_icon.png` 1、`.js.bin` 39（根）、`images/*.png` 125、`libs/arm64-orange/*.so` 2；ZIP 方法 deflate、Unix、无 zip64、无重复名、CRC 全通过。
- 【推断】“包根 = 解包目录根”：cert 路径与 ZIP 成员名逐字相同（17,170 条全部命中成员名），libfalcon 先 `miniUnzip` 再按 `manifest.json`/cert 相对路径访问（`executeInstallPackage` 字符串链）。
- 【确证】自建/改包 3 样本同构：`panel.amr` 10 成员 / 8 cert，`config_app.amr` 10/8，`ref_app.amr` 3/2；cert 路径全部能在 ZIP 内找到，未入 cert 的只有 `manifest.json` 与顶层 icon（证据 `custom_amr_check.json` E-56fee263c14d；样本为 Tier 0 输入，仅摘要公开）。

## 3. manifest.json 字段规格与 appid 规则

### 3.1 顶层字段（39 个预设包）

| 键 | 类型 | 出现 | 取值/说明 | 置信 |
|---|---|---|---|---|
| `appName` | string | 39/39 | 应用显示名（如“拍照朗读”“桌面”） | 【确证】 |
| `version` | string | 39/39 | 预设包全为 `2.8.10`；已安装 dump 有 2.8.11 / 2.23.1（§7） | 【确证】 |
| `appid` | string | 39/39 | 16 位十进制，全部等于 .amr 文件名去扩展名 | 【确证】39/39 |
| `icon` | string，可选 | 29/39 | `app_icon.png` 28 个；`camera.png` 1 个（8001699004677776）；10 个无此键 | 【确证】 |
| `quickjs` | object | 39/39 | 全为 `{"version":"20200705","bigNum":false}` | 【确证】 |
| `meta` | object | 39/39 | 全为 `{"otaVersion":"4.8.6"}` | 【确证】 |
| `props` | object | 39/39 | 见 3.2；键高度可变 | 【确证】 |
| `cert` | object | 39/39 | 完整性清单，见 §4 | 【确证】 |

- 【确证】39 个包没有任何 `permissions`/`sign`/`signature`/`signatureInfo`/`pages`/`entry` 键；顶层键集合严格只有两种（有无 `icon`）。页面清单在 JS 侧（见 [L5-24](L5-24-拍照朗读.md) §2）。
- 【确证】字段可选性在样本层面成立：自建 `panel.amr`/`config_app.amr` 无 `meta`/`props`；`ref_app.amr` 还无 `icon`；dump 中非预设的 8001788800000012 也无 `meta`/`props`（见 §7）。【未知】libfalcon 对缺失字段的容忍边界未逐项测。
- 【推断】`icon` 指向的文件不在 cert，且在 ZIP 内真实存在（29/29）；`manifest.json` 自身也从不入 cert。

### 3.2 `props` 出现频次（39 个包）

| props 键 | 包数 | 置信 |
|---|---:|---|
| `addDesktop` | 39 | 【确证】每包 2–23 个 `*_platform` 键；25 个包至少 1 个 true |
| `supportUnInstall` | 38 | 【确证】8001736586947101 无此键 |
| `Icons` | 22 | 【确证】主题→图标路径映射；拍照朗读为空对象 `{}` |
| `supportCleanUp` | 9 | 【确证】 |
| `AppTitle` | 4 | 【确证】 |
| `page_rotation` / `page_rotation_sku` | 3 / 2 | 【确证】 |
| `forbidGoHomeButtonClickBack` | 2 | 【确证】 |
| `Bootup` / `ExcludePreloadSKU` / `Preload` / `cleanUpThreshold` / `forbidGoHomeBySwipe` / `enableCorrectionFeature` / `extraCleanupDirectories` / `extraCleanupFiles` | 各 1 | 【确证】 |

### 3.3 appid 规则

- 【确证】合并样本 46 个去重 appid（dump 38 ∪ 预设 .amr 39 ∪ 自建 3）**全部匹配 `^8[0-9]{15}$`**（16 位十进制、首位 8）；39 个预设包前缀：`800` 24 个、`808` 15 个。全部是字符串类型。
- 【确证】39/39 预设包：`manifest.appid == .amr 文件名（去 .amr）`。三份 `local_packages*.json` 的 PackageList 分别为 2/33/8 条；primary 2 个与 secondary 33 个 id 均能在同名 .amr 对上，thirdparty 的 8 条中有 1 条（8001650875810195）在快照无对应 .amr。
- 【确证（静态）】libfalcon 有串 `[PMS]appid(%s) or version(%s) invalid.`@0x886df0；`executeInstallPackage` 在 0x626930/0x626940 对两个字符串指针做 `cbz`（判空）后走到该日志 → 至少检查非空。
- 【推断】“16 位数字”是生态约定而非 manifest 解析处的硬格式校验：该路径未见正则/长度比较串；如后续运行实验证实格式校验，请更新此条。
- 【确证】存在文件名/appId 一致性告警串 `[PrimaryStartup]bootStrap installApp warning!!!!! appId(%s, amr:%s) not match.`@0x859848（`PrimaryStartup::install_system_app`，0x2f1de0，4,768 B）；【推断】其比较对象为安装项 appId 与 amr 包标识，不匹配只告警不中止。
- 【确证】PackageList 不是 .amr 全集：`local_packages_secondary.json` 列 33 条，但该目录有 37 个 .amr；4 个未列入（8001680085293935、8001680774523517、8080212483527402、8080272808953200）。`local_packages_thirdparty.json` 列 8 条，其中 8001650875810195 在快照无对应 .amr。【推断】PackageList 是预装/展示顺序层，磁盘 .amr 另由启动逻辑扫描。

## 4. cert 完整性清单

### 4.1 格式

- 【确证】`cert` 是 JSON object：键 = 相对包根的路径（POSIX 分隔）；值 = 恰含两个键 `{"size": int, "md5": 32位小写hex}`。39/39 包、17,170 条全部同构；17,170/17,170 的 md5 串格式合法。
- 【确证】路径全部相对、无前导 `/`、无 `..`、无反斜杠、无重复；全部 17,170 条都能在对应 ZIP 成员里找到（0 缺失）。
- 【确证】size 合计 767,803,329 B（cert 声明值；17,170 条逐条与解压后成员字节数一致，0 不一致；md5 同样 0 不一致）。
- 【确证】它不是 X.509/不是签名：没有 PEM/DER 头、没有公钥/签名字段；glossary 已定义“cert 清单 = manifest 内的 {size,md5} 完整性清单（不是签名）”。

### 4.2 规模与构成（39 个预设包）

| 指标 | 数值 | 置信 |
|---|---:|---|
| cert 条目总数 | 17,170（每包最少 6、最多 2,625） | 【确证】 |
| 逐条 size+md5 通过 | 17,170 / 17,170（0 不一致、0 缺失） | 【确证】 |
| cert 未覆盖成员 | `manifest.json` ×39 + icon ×29（28 `app_icon.png` + 1 `camera.png`） | 【确证】 |
| 成员核算 | 17,238 = 17,170 cert + 39 manifest + 29 icon；29 包 = cert+2，10 包 = cert+1 | 【确证】 |
| 扩展名分布 | png 14,893；bin 2,020；jpg 99；so 67；gif 65；mp3 22；wav 2；jpeg 1；`.DS_Store` 1 | 【确证】 |
| 路径形态 | 相对路径；根级文件与 `images/`、`assets/`、`libs/`、`services/`、`providers/` 等子目录并存（ZIP 成员顶层统计见 §2） | 【确证】 |

- 【确证】cert 不筛文件类型：除 js.bin/图片/so 外，还登记了 mp3/wav/gif/jpg/`.DS_Store`；`custom_amr_check.json` 的 3 个自建样本里还出现 `.sh`、`.crt`、`.key`、无扩展的 arm64 ELF（仅计数，不含文件名/内容）。
- 【确证】3 个自建/改包样本的 cert 同样满足“成员 = cert + manifest +（可选）icon”，cert 路径 0 缺失（8/8、8/8、2/2）。
- 【推断】cert 覆盖规则是打包器生成的：打包器把除 `manifest.json` 与 icon 外的全部成员写入 cert；libfalcon 只对 cert 中列出的条目逐条校验（代码是否额外检查“ZIP 中未列出的文件”未证，见 unknowns）。

## 5. 拍照朗读：166 条 cert 的两种口径（连接 L5-24）

| 口径 | 对象 | 结果 | 证据 |
|---|---|---|---|
| 包内（本卡） | `8001735023580768.amr` 的 ZIP 成员 | cert **166** 条（39 bin + 125 png + 2 so），size+md5 **166/166 一致**；另有 `manifest.json` + `app_icon.png` 不在 cert | `amr_scan.json`（E-ccef52efc8c1）；`photo_manifest.json`（E-5b4110289d39） |
| 已安装树（L5-24） | 设备包目录 `b/` 的 168 个文件 | cert 164 条与盘上一致；2 条 `libs/arm64-orange/lib*_photograph_reading.so` 路径在盘上不存在，盘上实际为摊平改名的 `libs/lib*_photograph_reading_841018504.so` | `evidence/L5-24/app_audit.txt`（L5-24#4）、`so_cert_check.txt`（L5-24#5） |

- 【确证】两口径的对象不同（包内 ZIP vs 已安装 b/ 树），.amr 本身自洽（166/166）；【推断】差异来自安装后的 libs 重排（见下条）。
- 【确证】libfalcon `JQuick::processArchLibs`@0x620300（1,192 B）引用字符串 `libs/`（0x886230）、`__templibs`（0x8867c0）、`extract arch libs from %s`（0x8867d0）、`[PMS]processArchLibs rename archLibs to temps failed`（0x886828）与 `[PMS]processArchLibs rename archLibs to libs failed`（0x8867f0）；`executeInstallPackage` 在失败时打印 `[PMS]processArchLibs failed.`@0x886e30。→ 安装阶段会重排架构库目录，解释了“包内路径 vs 盘上路径”差异【推断】；`_841018504` 后缀的具体生成式未还原【未知】。
- 【确证】numbers.json 现值为 `app_8001735023580768_cert_entries=166`、`cert_matched=164`、`cert_so_mismatch=2`、`images=125`。其中 164/2 是已安装树口径；本卡不修改 numbers.json，按 §10 写 Proposal 增补包内口径。

## 6. 安装/校验链：libfalcon PMS（rubric B）

### 6.1 ELF 元数据与导出示数

- 【确证】`libfalcon.so`：ELF64、AArch64、`ET_DYN`、soname `libfalcon.so`；10,559,696 B；`.text` 0x28c3f0（6,069,316 B），`.rodata` 0x856050（440,224 B）；SHA-256 见 §1（与 L3-01 同一哈希）。
- 【确证】`.dynsym` 有名符号 19,828：定义 GLOBAL 10,330 + WEAK 8,464 = 18,794，另有 GNU_UNIQUE 26 个（合计 18,820，与 numbers.json `falcon_export_symbols` 注记一致）；未定义 1,008。本卡范围内匹配 `Package|PMS|installPackage|verifyPackageInstallPath|processArchLibs|miniUnzip` 的已定义导出 163 条（含 typeinfo/vtable/BoundFunction 模板；全表在 `pms_analysis.json` E-ea9bec736d3b 的 `exported_pms_symbols`）。
- 【确证】DT_NEEDED 24 项，含 `libquickjs.so`、`libJQuickBase.so`、`libjsapi_proxy.so`、`libsqlite3.so.0`、`libcpr.so`、`libdrm.so.2`、`libcurl.so.4`、GStreamer 系、`libz.so.1` 等。反向依赖：`usr/bin/miniapp`（6,032 B）导入 `falcon_entry` 并 DT_NEEDED `libfalcon.so`；设备只读快照中仅 miniapp 进程映射 libfalcon（L3-01）。

### 6.2 关键导出函数（PMS，全部【确证】为 .dynsym 中已定义函数）

| 地址 | 大小 | 符号/作用 |
|---|---:|---|
| 0x62e420 | 2,868 | `pm::JSPackageManager::installPackage(JQAsyncCallbackInfo&)` — JS 侧异步安装入口 |
| 0x621290 | 284 | `JQuick::IotPackageManager::installPackage(...)` |
| 0x61f410 | 484 | `IotPackageManager::installPackageSync(...)` |
| 0x6271b0 | 200 | `IotPackageManager::installPackageDirect(...)` |
| 0x6263b0 | 3,572 | `IotPackageManager::executeInstallPackage(...)` — 解包/解析/校验/落地主函数 |
| 0x620b00 | 1,388 | `IotPackageManager::verifyAmrContent(std::string const&, JQuick::Json const&)` — cert 校验 |
| 0x620300 | 1,192 | `JQuick::processArchLibs(std::string const&)` — 架构库重排 |
| 0x6200c0 | 344 | `JQuick::verifyPackageInstallPath(std::string const&, bool)` — 安装路径校验 |
| 0x65a7e0 | 272 | `miniUnzip` — 解压（错误串 `miniUnzip error %d`@0x8b6038） |
| 0x6219b0 | 476 | `IotPackageManager::executeGc(std::string const&)` — `[PMS]gc(%s) path(%s)` |
| 0x2f1de0 | 4,768 | `falcon::PrimaryStartup::install_system_app(...)` — 预装系统 app |
| 0x2f6d60 | 3,144 | `falcon::SecondaryStartup::install_preset_apps()` — 预装第二包列表 |
| 0x7e14e0 | 3,892 | `PkgUploadViews::install(HttpCtx&)` — 引用 `data/download/tmp.amr`@0x8b8310 |

其余：`IotPackageManager::init` 0x625180、`loadInstalledPackages` 0x624840、`getPackageInfo` 0x621b90、`getPackageByCategory` 0x6209c0、`executeRemovePackage` 0x625f70、`removePackageDirect` 0x6262e0、`getSecondInstalledPackages` 0x622fb0、`pm::JSPackageManager::installPackage` 0x62e420 等（全表见 `pms_analysis.json`）。

### 6.3 关键调用链（字符串 + 引用 + 反汇编）

```
[JS/CLI] pm::JSPackageManager::installPackage @0x62e420
   └─(推断) IotPackageManager::installPackage @0x621290
        └─ installPackageSync @0x61f410 → installPackageDirect @0x6271b0
             └─ executeInstallPackage @0x6263b0
                  ├─ miniUnzip @0x65a7e0                [PMS]unzip amr failed.
                  ├─ 读 manifest.json                   [PMS]parse manifest.json failed.
                  ├─ 校验 appid/version 非空            [PMS]appid(%s) or version(%s) invalid.
                  ├─ verifyAmrContent @0x620b00         cert/{size,md5} → [PMS]md5 check failed.
                  ├─ processArchLibs @0x620300          libs/ + __templibs 重命名
                  └─ rename/CopyDir 到安装路径          [PMS]rename(%s, %s) failed, try CopyDir.
```

- 【推断】上图为静态链：符号名、字符串与引用点均为【确证】，但 `bl_callers.json` 显示 `verifyAmrContent`、`processArchLibs`、`miniUnzip`、`installPackageDirect`、`installPackageSync`、`executeInstallPackage` 在 `.text` 内**没有直接 BL 调用者**（扫描结果为空，仅 0x61f050/0x61f240/0x61f140/0x61e2f0 等有 BL 调用者），故它们经函数指针/虚表/回调间接进入；边序由错误串顺序与函数布局推断，未做运行验证。
- 【确证】`executeInstallPackage` 引用的串（地址见 §6.4）：begin、empty filepath、file not exist、unzip amr failed、manifest.json、parse manifest.json failed、appid/version invalid、installPath is empty、md5 check failed、libs/、processArchLibs failed、rename…CopyDir、success/failed。结合引用点指令地址（begin 0x626428、manifest 0x626548、parse failed 0x6265a4、unzip failed 0x6267c0、appid invalid 0x626948、md5 check failed 0x626b60、processArchLibs failed 0x626e40、rename CopyDir 0x626ef8），【推断】执行次序为：判空/存在 → 解压 → 读并解析 manifest.json → 校验 appid/version → cert 校验 → processArchLibs → rename/CopyDir 落地。
- 【确证】`verifyAmrContent` 引用串：`cert`（0x8868a8，在函数入口 0x620b44 处取键）、`md5`（0x620bdc 处）、`[PMS]%s not exist`@0x8868b0、`[PMS]%s size = %d, not equal describe size %d`@0x8868c8、`[PMS]%s md5 = %s, not equal describe md5 %s`@0x886900。→ 对 cert 中每个条目依次检查“文件存在 / size / md5”【推断，字符串与引用为确证】。
- 【确证】`processArchLibs` 引用串：`libs/`（0x886230）、`__templibs`（0x8867c0）、`extract arch libs from %s`（0x8867d0）、`[PMS]processArchLibs rename archLibs to temps failed`（0x886828）、`[PMS]processArchLibs rename archLibs to libs failed`（0x8867f0）；表明它在安装目录做架构库目录的两步 rename（archLibs → temps → libs）【确证字符串；精确规则推断】。
- 【确证】`SecondaryStartup::install_preset_apps`@0x2f6d60 引用 `[SecondaryStartup]PMS Second Package List is empty, install.`@0x859fc8；`PrimaryStartup::install_system_app`@0x2f1de0 引用 `[PrimaryStartup]bootStrap installApp warning!!!!! appId(%s, amr:%s) not match.`@0x859848 与 `... installApp failed. appId(%s) path(%s) ret:%d`@0x8597d0；另有 `[APP_UPD] ...` 更新串（appid/版本检查、startDownload/installUpdate）与 `data/download/tmp.amr`（`PkgUploadViews::install`）。

### 6.4 字符串证据表（libfalcon.so，全部【确证】）

| 地址 | 字符串 | 归属 |
|---|---|---|
| 0x886d28 | `[PMS]install package (%s) begin.` | executeInstallPackage |
| 0x886d58 | `[PMS]empty filepath.` | executeInstallPackage |
| 0x886d70 | `[PMS]file not exist.` | executeInstallPackage |
| 0x886d88 | `[PMS]unzip amr failed.` | executeInstallPackage |
| 0x886da0 | `manifest.json` | executeInstallPackage |
| 0x886db0 | `[PMS]parse manifest.json failed.` | executeInstallPackage |
| 0x886df0 | `[PMS]appid(%s) or version(%s) invalid.` | executeInstallPackage |
| 0x886e18 | `[PMS]md5 check failed.` | executeInstallPackage |
| 0x886e30 | `[PMS]processArchLibs failed.` | executeInstallPackage |
| 0x886e60 | `[PMS]installPath is empty.` | executeInstallPackage |
| 0x886e80 | `[PMS]rename(%s, %s) failed, try CopyDir.` | executeInstallPackage |
| 0x886eb0 | `[PMS]install package(%s) failed, res=%d.` | executeInstallPackage |
| 0x886ee0 | `[PMS]install package (%s) success.` | executeInstallPackage |
| 0x8868a8 | `cert` | verifyAmrContent |
| 0x8868f8 | `md5` | verifyAmrContent |
| 0x8868b0 | `[PMS]%s not exist` | verifyAmrContent |
| 0x8868c8 | `[PMS]%s size = %d, not equal describe size %d` | verifyAmrContent |
| 0x886900 | `[PMS]%s md5 = %s, not equal describe md5 %s` | verifyAmrContent |
| 0x886230 | `libs/` | processArchLibs |
| 0x8867c0 | `__templibs` | processArchLibs |
| 0x8867f0 | `[PMS]processArchLibs rename archLibs to libs failed` | processArchLibs |
| 0x886828 | `[PMS]processArchLibs rename archLibs to temps failed` | processArchLibs |
| 0x8867d0 | `extract arch libs from %s` | processArchLibs |
| 0x859848 | `[PrimaryStartup]bootStrap installApp warning!!!!! appId(%s, amr:%s) not match.` | PrimaryStartup::install_system_app |
| 0x8597d0 | `[PrimaryStartup]bootStrap installApp failed. appId(%s) path(%s) ret:%d` | PrimaryStartup::install_system_app |
| 0x859fc8 | `[SecondaryStartup]PMS Second Package List is empty, install.` | SecondaryStartup::install_preset_apps |
| 0x8b8310 | `data/download/tmp.amr` | PkgUploadViews::install |
| 0x8b6038 | `miniUnzip error %d` | miniUnzip 调用方 |

## 7. 变体与版本差异

### 7.1 快照预设包 vs 已安装树 manifest dump（38 段）

- 【确证】dump（38 段，`dump/manifests.txt`，Tier 0）与本快照 39 个 .amr 内 manifest 对账（`dump_vs_amr.json` E-e8d8d976b23f）：33 个 appid 重合，其中 **28 个字节级完全相同**；5 个不同，均为 dump 版本较新：
  - 8001650599023931 播放器：2.8.11（dump）vs 2.8.10（预设），cert 387 = 387；
  - 8001657592345846 应用商店：2.23.1 vs 2.8.10，cert 143 vs 133（+10）；
  - 8001707294117702 小P老师：2.8.11 vs 2.8.10，cert 2627 vs 2625（+2）；
  - 8080212246010681 单词本：2.8.11 vs 2.8.10，cert 170 = 170；
  - 8080272425914438 设置：2.8.11 vs 2.8.10，cert 488 = 488。
- 【确证】5 个仅 dump 有：8001649731775833、8001677746544702、8001689142645268、8001788800000012、8080292001695606；6 个仅 .amr 有：8001680085293935、8001680774523517、8080212483527402、8080222437664451、8080252464522508、8080272808953200。→ .amr 预设与已安装集合不是同一集合【确证】。
- 【确证】预设 39 包版本/ota/quickjs 完全一致：version 2.8.10、meta.otaVersion 4.8.6、quickjs 20200705 / bigNum=false。已安装 dump 的版本可不同，且 cert 条目数可随版本增加（上表 2 例）。
- 【确证】dump 中非预设的 8001788800000012（小P控制台 v3.2.0）：manifest 只有 `appName/version/appid/icon/quickjs/cert`（无 `meta`/`props`）；cert 23 条，类型为 js 2、png 4、crt 4、key 4、so 1、arm64 1、sh 7。→ cert 是类型无关的文件清单，连私钥/证书文件也可入列（文件名与内容不收录）。【推断】格式层不阻止应用携带密钥类文件；这是安全观察，是否构成风险取决于安装源信任。

### 7.2 自建/改包样本（Tier 0 输入的摘要）

| 样本 | appid | version | 成员 | cert | 顶层键 | 置信 |
|---|---|---|---|---|---|---|
| panel.amr | 8001788800000012 | 1.0.0 | 10 | 8 | appName,version,appid,icon,quickjs,cert | 【确证】 |
| config_app.amr | 8001788800000010 | 1.0.0 | 10 | 8 | 同上（无 meta/props） | 【确证】 |
| ref_app.amr | 8001792669600001 | 0.2.38 | 3 | 2 | appName,version,appid,quickjs,cert（无 icon） | 【确证】 |

- 【确证】三样本 cert 条目全部在 ZIP 内；未入 cert 的只有 manifest.json 与 icon。→ 与预设包同一打包约定（样本数 42/42）。

## 8. 安全边界观察

- 【确证】manifest 没有 signature/sign 等字段；`verifyAmrContent`/PMS 字符串只出现 size 与 md5；libfalcon 的 .dynsym/字符串里有 mbedtls（TLS 与 RSA 函数名），但本卡反汇编的 PMS 关键函数中未见对 RSA/签名校验函数的已解析调用（间接调用边未完全解析）。
- 【推断】AMR 安装的完整性保障 = MD5+size 清单：能防传输/解压损坏与未同步修改 manifest 的篡改；不防“连同 manifest 一起重写”的攻击者（无签名、MD5 无抗碰撞性）。如需强信任，应由下载通道/云端签名另行保证（本桶无证据）。
- 【确证】`etc/pubkey.pem` 存在（272 B，PEM 公钥）；libfalcon 字符串中无 `pubkey.pem` 引用；其用途【未知】。
- 【确证】安装源：`PrimaryStartup::install_system_app`、`SecondaryStartup::install_preset_apps`、`PkgUploadViews::install`（`data/download/tmp.amr`）与 `[APP_UPD]` 更新串同时在 libfalcon 内；【推断】预装/上传/OTA 三条路径最终都可能进入同一 PMS 安装函数，但各路径的信任级别未验证。
- 【确证】包索引 PackageList 与实际 .amr 不完全一致（§3.3 的 4 个未列出 + 1 个列而未装）；【推断】不能把 PackageList 当作系统包全集。

## 9. 未知与深度判定

- 深度 **II**：关键主张（容器/清单/完整性清单/校验函数/字符串）均可静态复算；但没有一次运行期安装/篡改实验的日志、耗时、返回码，因此达不到 III。
- 未决：PMS 之外是否另有签名；间接调用边；`_841018504` 后缀生成式；manifest 字段强校验边界；cert 是否强制覆盖全部成员；安装后状态文件（`packages.json`/`preference.json`）不在快照；`pubkey.pem` 用途。

## 10. Proposal（不改单一事实源）

Proposal: numbers.json 新增 `l4_06_preset_amr_total = 39`、`l4_06_preset_amr_bytes = 693591921`、`l4_06_preset_amr_zip_members = 17238`、`l4_06_preset_amr_cert_entries = 17170`、`l4_06_preset_amr_cert_md5_ok = 17170`（source: evidence/L4-06/summary.json；method: zipfile 扫描 rootfs_x 两处 presetpkgs 并逐条重算 size+md5；snapshot: SNAP-2026-12-15）。

Proposal: numbers.json 中 `app_8001735023580768_cert_matched = 164` 与 `cert_so_mismatch = 2` 需注记口径为「已安装 b/ 树」；建议新增 `app_8001735023580768_cert_matched_amr = 166`（source: evidence/L4-06/amr_scan.json；method: 读取 8001735023580768.amr 的 166 条 cert 并逐条重算；snapshot: SNAP-2026-12-15）。

Proposal: conflicts.md C-004 建议更新/关闭：amr 包内 166/166 条 cert 与 ZIP 成员一致（含 2 条 `libs/arm64-orange/*.so`）；已安装树 2 条 .so 的差异来自 libfalcon `processArchLibs` 的安装期重排/改名（证据 evidence/L4-06/amr_scan.json、pms_disasm.json；status 由整合编辑裁定）。

Proposal: numbers.json 新增 `l4_06_photo_amr_sha256 = 7cbe3365b17ad3276ba98d0a5500ee8c5ae53df494bf4c9ce21de091bd99a261`、`l4_06_appid_samples_total = 46`（46 个去重 appid 全部匹配 `^8[0-9]{15}$`；source: evidence/L4-06/amr_scan.json、dump_vs_amr.json、custom_amr_check.json；snapshot 同上）。

## 11. 证据索引（evidence/L4-06/manifest.json）

| 证据 ID | 文件 | 说明 |
|---|---|---|
| E-6e698c9ee6dd | README.md | 复现命令、期望值、限制 |
| E-ccef52efc8c1 | amr_scan.json | 39 个 .amr 全量扫描（含拍照朗读 166 条 cert 全表） |
| E-20fb3d072e6e | amr_table.tsv | 39 行清单（appid/名称/版本/大小/sha256/成员/cert/校验） |
| E-3a56201a94d9 | summary.json | 复算基线（39/17238/17170/0 不一致…） |
| E-5b4110289d39 | photo_manifest.json | 拍照朗读 manifest.json 原文 |
| E-ea9bec736d3b | pms_analysis.json | ELF 元数据、导出 PMS 符号、xref、关键函数引用 |
| E-a2d171100690 | pms_disasm.json | 关键函数 BL 目标与字符串引用指令窗口 |
| E-97e481dba205 | pms_windows.json | cert/md5/processArchLibs 指令窗口 |
| E-42c178f814f6 | bl_callers.json | 间接调用检查（若干目标 0 个直接 BL 调用者） |
| E-e8d8d976b23f | dump_vs_amr.json | 已安装 dump 与 .amr manifest 对账 |
| E-56fee263c14d | custom_amr_check.json | 3 个自建/改包样本结构对照 |
| E-3f92fd415e5a / E-df95109dd22d / E-ce54ceef1db8 | local_packages_primary/secondary/thirdparty.json | 三份 PackageList（2/33/8 条） |
| E-fa01337318dd / E-bb73b2044a78 / E-d18e30fa522f / E-eaf18931ef2e / E-c75acfe1f14a / E-e5b7e93b7cf9 | *_remote.py | 服务器端复现脚本（参数为 rootfs_x / libfalcon 路径；addrcheck_remote.py 核对 .rodata 串地址） |
| E-1fb91cd2a4e0 / E-b37f369fd447 / E-fe2c4e9f6981 / E-c951bbf1c770 | summarize_amr.py / dump_vs_amr.py / custom_amr_check.py / build_manifest.py | 本地复算与 manifest 生成 |

跨卡引用：[L3-01 libfalcon](../docs/L3-01-libfalcon.md)（ELF/导出全表、反向依赖）、[L5-24 拍照朗读](../docs/L5-24-拍照朗读.md)（应用内 cert 对账 L5-24#4/#5）、glossary「cert 清单」。
