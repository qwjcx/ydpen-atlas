# L5-08 · 有道输入法（appid 8001666679481944）证据包

Tier 1 公开脱敏证据。快照 SNAP-2026-12-15。所有数字可由本目录脚本从源 .amr 复算（源 .amr 为 Tier 0 固件内容，不随公开仓库分发）。

## 1. 原料

| 项 | 值 |
|---|---|
| 预设包（rootfs_x 相对路径） | `oem/secondary/etc/miniapp/resources/presetpkgs/8001666679481944.amr` |
| 字节 / sha256 | 668,185 B / `2874f4b15a4427e29c0d5ec0ab50ac60dccd7e0f055beda114b86be552051b34` |
| 容器 | ZIP（deflate，Unix create_system=3，314 成员，无重复/越界名/zip64，CRC 通过） |
| manifest.json | 39,863 B，sha256 `6cd636d8ccd18fda79eed548a3e5d3e9f27e6cc00dc9bd8dab415a983de36189` |
| 设备已安装树 | `/userdisk/secondary/miniapp/data/mini_app/pkg/8001666679481944/a`（314 文件，data/ 0 文件） |
| 设备已安装校验 | 313/313 cert md5 全部一致；manifest.json sha256 与 .amr 内一致（verify_installed.json） |

## 2. 方法

- `analyze_amr.py`：在服务器上以只读方式打开 .amr，用 `zipfile` 读取成员，解析 manifest/cert、55 个 `*.js.bin` 的 QuickJS atom 表（版本 20200705 格式），构建 `./X.js` require 图、图片引用、关键词矩阵、__file/_scopeId。任何疑似凭据 atom 会被掩码（本包 0 命中）。输出 `amr_analysis.json`。
- `platform_jsapi.py`：读取 rootfs_x 的 `etc/miniapp/jsapis/libjsapi_export_core.so` dynsym，用 `c++filt` 还原与 JS 侧 6 个管理器相关的 JS*Proxy 类方法（`platform_jsapi.json`）。
- `platform_ime_probe.py`：只读扫描 `usr/lib/libfalcon.so` 中 IME 引擎符号与词典路径引用，及 `ime_res` 两词典文件的 size/sha256（`platform_ime_probe.txt`）。
- `cert_map.json`：从 .amr manifest 抽取的 cert（313 条 {size,md5}）。
- `verify_installed.js`：对比 `pen_probe.txt` 中设备 `md5sum` 列表与 cert（313/313），并核对 manifest sha256。
- `summarize.js` / `make_outputs.js` / `atoms_kw.js` / `scan_sensitive.js`：本地 Node 汇总（summary.json、audit.txt、depgraph.txt、kw_matrix.txt、sensitive_scan.txt）。
- 设备只读探针：`pen_readonly.sh`、`pen_logcount.sh`、`pen_probe_pkgs.sh` 经 stdin 送入设备 shell（**不写设备**；只做 ls/find/md5sum/sha256sum/ps/grep -c）。

## 3. 复现命令（脱敏占位符）

```powershell
# 服务器静态解剖（只读；<server> 为分析服务器，key 为本地密钥路径）
Get-Content -Raw evidence/L5-08/analyze_amr.py | ssh -i <key> -p 50964 ydpen@<server> "sudo python3 - <rootfs_x>/oem/secondary/etc/miniapp/resources/presetpkgs/8001666679481944.amr -" > amr_analysis.json
Get-Content -Raw evidence/L5-08/platform_jsapi.py | ssh -i <key> -p 50964 ydpen@<server> "sudo python3 - <rootfs_x>" > platform_jsapi.json
Get-Content -Raw evidence/L5-08/platform_ime_probe.py | ssh -i <key> -p 50964 ydpen@<server> "sudo python3 - <rootfs_x>" > platform_ime_probe.txt

# 设备只读探针（<pen-ip> 为词典笔地址）
Get-Content -Raw evidence/L5-08/pen_readonly.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s" > pen_probe.txt

# 本地复算
node verify_installed.js; node summarize.js; node make_outputs.js; node atoms_kw.js; node scan_sensitive.js
```

说明：`analyze_amr.py` 输出 JSON 到 stdout（OUT='-'），stderr 有一行摘要；重定向保存后若工具写入 UTF-8 BOM，需要先剥 BOM 再 JSON.parse。`verify_installed.js` 依赖同目录 `cert_map.json` 与 `pen_probe.txt`。

## 4. 关键结论（数字口径）

- .amr：314 成员 = 55 `.js.bin` + 258 PNG + manifest.json；members 解压合计 1,131,331 B；**无 libs/、无 .so**。
- manifest：7 顶层键（无 icon）；appName=有道输入法，version=2.8.10，appid=8001666679481944，quickjs 20200705/bigNum=false，otaVersion=4.8.6；props 仅 3 键（supportUnInstall=false、addDesktop 13 平台全 false、page_rotation.index=inherit）。
- cert：313 条 = 55 bin + 258 png，size+md5 逐条复算 313/313 一致；manifest.json 自身不在 cert；包内没有 cert 之外的文件。设备已安装 313 条 md5 亦全部一致。
- JS：55 文件 / 625,180 B / 7,748 atom / 129 宽字符 atom（分布于 10 模块）/ 0 掩码；require 边 107，节点 55，单根 `app.js.bin`（全连通），唯一悬空 atom 为 app-f6c5992e 的 `./` 拼接残片。
- 图片：258 张 PNG / 466,288 B，全部被 atom 引用（258/258），无缺失/未引用；36 模块引用图片，RecordingStatus 94 张最多。
- 页面：pages 数组候选唯一 `pages/index/index.js`；实现分布：index.vue、apolloIndex.vue、page/InputPage.vue、exam/ExamInputPage.vue（在 app-f6c5992e 内）与 y03/InputPage.vue（InputPage-edcb4340）、apollo/InputPage.vue（InputPage-7470766b）等；推断按主题选择实现。
- 源码：86 个 `.vue` 结尾 atom（15 个共享 yd-dictpen-haasui commons + 69 个 src/ 本地路径 + 2 个裸文件名 Toast.vue / VolumeAdjustToast.vue）；84 个 `data-v-*` 作用域哈希；27 个 `theme-*` atom。
- 平台 JSAPI（不在包内）：libjsapi_export_core.so dynsym 3,192（非空名 3,189）；与本 app 相关的 6 个 Proxy 类：JSGlobalProxy、JSBrightnessProxy、JSButtonEventModuleProxy、JSSoundPlayerProxy、JSVolumenessProxy、JSLogManagerProxy。
- 输入法引擎在平台层：libfalcon.so dynsym 19,831；含 ime_pinyin 符号组（`_ZN10ime_pinyin` 250 个）、im::FalconIMPanel (23)、IMPanelRoot (6)、FalconIMApp (8)、greenui::InputMethodImpl (10)/InputMethodProxy (14)；字符串引用 `/etc/miniapp/resources/ime_res/lib64/dict_pinyin.dat`（偏移 8759168，1 处）与 `data/mini_app/user_dict.dat`（偏移 8759224，1 处），未引用 lib/ 版本；三个 IME 回调名 `im.confirm/im.clear/im.delete/im.searchWord/im.append` 同在附近。
- 词典：lib64/dict_pinyin.dat 1,071,858 B sha256 dc1663…；lib/dict_pinyin.dat 180,914 B sha256 714da7…；设备运行时 sha256 与 rootfs_x 一致（pen_probe.txt）。设备上未找到 user_dict.dat（find maxdepth 7，0 命中）。
- 无 `navTo`、无 IPv4/URL 明文、无长 hex/alnum 凭据常量；仅 3 条 falcon:// 服务字面量（lookup、record-service）。设备 /userdata/miniapp/data/mini_app/pkg 只有 2 个包：8080222437664451（桌面）与 8080252464522508（查词翻译）；8001670668055425 在 /userdisk 侧为“录音服务”；8001670042434355 设备未发现。
- 设备 YD_PEN_APP.log.* 中 appid 有命中（26/85/46/0/0/0/0/20/179/178 条），但 `youdao-im===pageShowing/pageHidden/apolloIndex===pageShowing` 与 `editClosed` 精确计数均为 0；未取得运行期生命周期证据。

## 5. 脱敏

- 文档/证据不写完整 SN、不写完整凭据值、不写本机绝对路径、不写内网 IP、不写构建路径。
- atom 表中的疑似凭据由 `analyze_amr.py` 的 scrub 规则掩码（本包 0 命中）；`scan_sensitive.js` 二次扫描（navTo 0、IPv4 0、长 hex 0、长混合 alnum 0；keykw 仅 1 个方法名 `setPoemReciteAppKeyAndSecret`）。
- 未读取用户输入内容/词库条目；仅文件清单、大小、哈希、进程与端口/服务字面量。

## 6. 限制

- JS 字节码未反编译；方法体、主题选择布尔式、事件传递方向均为 atom 共现推断。
- 未打开/操作设备 UI，未抓包；深度止于 II（静态解剖 + 设备文件一致性）。III 需要：页面切换/生命周期日志、native 桥调用时序、服务通信抓包（脱敏）。
- 8001670042434355 的设备归属、user_dict.dat 的实际路径与生成时机、lib/dict_pinyin.dat 的消费方均未确认（后者与 L3-08 一致）。
