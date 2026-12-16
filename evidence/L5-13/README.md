# L5-13 全科知识点（8001677746544702）证据包

快照 SNAP-2026-12-15 · rubric A（应用/UI）· 深度 II（静态解剖 + 设备只读探针）· 本目录 Tier 1 公开脱敏证据。

## 1. 原料与口径

- 【确证】本包**不在** rootfs_x 的 39 个预设 .amr 中：服务器 rootfs_x 两处 presetpkgs（oem/secondary 37 个 + etc/miniapp 2 个）均无 8001677746544702.amr，rootfs_x 全树按 appid 搜索无命中；L4-06 `dump_vs_amr.json` 亦将它列入 `dump_only`。
- 【确证】因此本卡原料 = 设备安装树（只读）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8001677746544702/a`（145 文件），另有 `data/`（5 文件，259 MB，下载内容）。
- 【确证】安装目录 `a/` 经 tar 经 stdin 只读拉取（不在笔上写文件），在服务器工作区解包后由 `analyze_app.py` / `analyze_elf.py` 分析；分析产物下载至本目录。公开仓库**不收录**任何 .amr/.js.bin/.so/.png/.db 原始文件。
- 设备探针只读：`ssh ... 'sh -s' < device_probe.sh`（只跑 ls/du/sha256sum/cat/od/sqlite3 只读查询/ps/grep maps）。

## 2. 复现步骤

1. 在服务器工作区解包安装包副本：`analyze_app.py <pkg/a 目录> <out 目录>`、`analyze_elf.py <pkg/a/libs> <out 目录>`。
2. 设备探针：`ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < device_probe.sh > device_probe.txt`（Windows 重定向输出为 UTF-16LE，需转 UTF-8；探针输出设备主机名掩码为 `<pen-host>`）。
3. `node make_manifest.js` 生成 manifest.json（E-<sha256[:12]>、字节数、sha256）。
4. 复算校验：stats.json 的 files=145 / jsbin=23 / atoms=5986 / edges=60 / pages=12 与设备探针 `find a -type f | wc -l`=145 一致。

## 3. 关键结论

- 【确证】manifest 8 键（appName/version/appid/icon/quickjs/meta/props/cert）；appid 8001677746544702，appName 全科知识点，version 2.8.10，quickjs 20200705，meta.otaVersion 4.8.6；supportUnInstall=false；addDesktop 4 平台（coco/almond/x3s=true，apollo=false）；Icons 4 主题（popcorn/y03/y07/y02-1）。
- 【确证】cert 143 条 {size,md5}（23 .bin + 118 .png + 2 .so），size 合计 3,358,819 B。安装盘 145 文件：cert 中 141 条（23 bin + 118 png）存在且 size+md5 全对，0 失配；cert 的 2 条 .so（`libs/arm64-orange/lib*_multidisciplinary_study.so`，165,792 / 133,024 B）**不在盘上**；盘上 2 个 .so 为 `libs/lib*_multidisciplinary_study_1640466614.so`（233,760 / 294,152 B），名称、大小、md5 均不同。另盘上不在 cert 的还有 manifest.json、app_icon.png。
- 【确证】安装的 libjsapi .so 的 sha256 = `/userdisk/jsapi_dump/8001677746544702__libjsapi_multidisciplinary_study_1640466614.so` 的 sha256（98695c2801da…），mtime 分别为 2026-02-24 与 2026-12-15。
- 【确证】23 个 *.js.bin 全部在 a/ 根、0 嵌套；共 5,986 atom（版本全 1）；宽字符 atom 120 条 / 去重 70 条，分布于 16 个模块；require 边 60 条（`./X.js` → X.js.bin），0 悬空；入度 0 根 9 个（app.js.bin + 8 个页面入口）。
- 【确证】pages 12 项（5 .vue + 7 .js）；其中 4 个 .vue 设置/教材页被 index require（入度 1），其余 8 个页面入口为根。index.js.bin（150,989 B / 1,158 atom）内还内嵌 Updateresources/index.vue 与 indexY03.vue 两个资源更新视图（不在 pages 表）。
- 【确证】生命周期：app.js.bin 含 App/Page/onLaunch/onShow/onHide/onDestroy；7 个 .js 页面入口含 onLoad/onUnload/onShow/onHide/onNewOptions/pageShowing/pageHidden；5 个 Vue 页/组件（periodSetting、periodSettingY03、publisherPage、publisherPageY03、moremenuPage）只有 mounted/beforeDestroy；无 mixins、无 beforeVueInstantiate。
- 【确证】原生模块 2 个 .so（ELF64 AArch64 DYN，SONAME=自身文件名，RUNPATH 存在但不含构建路径）：libjsapi 294,152 B（dynsym 409；导出 282=227 FUNC+46 OBJ+9 其它；UND 127）与 libbusiness 233,760 B（dynsym 385；导出 276=218 FUNC+49 OBJ+9 其它；UND 109）。jsapi 导出 `multidisciplinary_study_module_init_jsapis`（20 B）与 `custom_init_jsapis`（28 B）。
- 【确证】唯一 JS 代理类 `JSMultidisciplinaryStudyProxy`：26 个 JS 可调（JQFunctionCallbackInfo&）+ 28 个其它（构造/OnGCCollect/initObserver + 25 个 on* 回调）。libbusiness 无 JS 类，导出类计数 YMultidisciplinaryModule=35、YMultidisciplinaryStudyDB=21，命名空间 std=94、YDALAPI=60、rapidjson=46。
- 【确证】JS→native 桥：manager 模块 atoms 同时含 `getmultidisciplinaryStudyManager`、`multidisciplinaryStudy`、`$service_proxy`、`multidisciplinary-study` 与全部 26 个 native 方法名；页面通过该 manager 调用（index 直接含 initSteup/checkFileExit/getDownloadStatus/resetDownloadStatus/startDownLoadRes 等）。
- 【确证】跨应用：3 个字面量 `falcon://8080252464522508/lookup`（查词翻译，manager）、`falcon://8001661999525016/video-service`（视频播放器，manager）、`falcon://8080282263329158/userCenter`（用户中心，userCenterManager）；navTo 8 模块，目标含 moremenuPage/unitpage/videoPage、falcon://UserCenter/unloggedPage、AncientPoems+/index；manager 内嵌 87 组 appid+名称常量表（含本包 8001677746544702 Multidisciplinary）。
- 【确证】端点（字符串）：libbusiness 含 `https://fanyidan.youdao.com/fanyidanapi/jiuke/config_info`（prod）与 `https://fanyiegg-test.youdao.com/fanyidanapi/jiuke/config_info`（test）；JS atom 中 http(s) URL 数为 0。设备 `data/multidisciplinary.txt`（700 B）是本地文件@CDN URL 的 4 行清单：ImgV2/V2 在 `ydlunacommon-cdn.nosdn.127.net`，db/VideoV2 在 `ydhardwarecommon.nosdn.127.net`；data 目录 259 MB。
- 【确证】SQL：libbusiness 字符串含 14 条以 select/update 开头的模板（13 条 select 模板 + 1 条 `update dat:` 日志串），均为 %s 拼接模板，无凭据值。
- 【确证】设备 `data/multidisciplinary.db` 13,574,144 B，sqlite3 只读查询：4 张表 multidisciplinaryTable / multidisciplinaryVideoTable / multidisciplinaryTeacherTable / multidisciplinaryTopicTable；schema 见 device_probe.txt；行数 16691 / 0 / 0 / 0。
- 【确证】进程 pid 222（/usr/bin/miniapp）maps 仅见 libfalcon.so、libquickjs.so；未映射本包 .so（探针时应用未加载）。未取得本应用运行日志。

## 4. 脱敏

- JS atom 脱敏钩子：24+ 位 hex、20+ 位混合大小写字母数字（命中 8 条，掩码为前 2 字符 + `****`）；构建源路径（`../` 前缀 / 源码仓名，命中 19 条，掩码为 `<build-src>/<文件名>`）。
- .so 字符串：构建机绝对路径（C++ 源文件路径）已替换为 `<redacted-build-path>/<文件名>`；RPATH 值不导出，仅记 flag；URL 查询串里的 key/sign/token=value 形参掩码。
- 设备探针输出：主机名替换为 `<pen-host>`；不导出完整 SN、私钥、凭据值；本卡与证据不含本机绝对路径、不含内网 IP。
- 未做反编译、未打开应用、未抓包、未修改设备（只在 /tmp 读取打包 tar）。

## 5. 限制

- 深度 II：JS 字节码未反编译，require 方向与桥调用语义为 atom 共现推断；页面切换/钩子时序/JSAPI 返回值无运行证据。
- cert 的 2 条 .so 与安装盘 2 个 .so 名称+大小+md5 不同（已提案登记冲突）；成因（安装期重排/重打包/后续升级）未裁定。
- 38 张 images/*.png 未被 atom 静态引用（运行期动态拼接或废弃资源未核实）；3 张 assets PNG 与 Icons 表对应。
- 设备 data/*.dat 为内容资源（非代码），只取头部字节与 db schema；未读内容行、未解析 .dat 格式。
- 本包不在预设 .amr 中，故无 L4-06 amr_scan 的 ZIP 成员/cert 对账条目可交叉引用（L4-06 仅 dump_only 摘要）。

## 6. 文件索引

见 manifest.json 的 entries（别名 → E 编号 → sha256 → 描述）。脚本与数据均为 Tier 1、可复算（replay）；device_probe.txt 为 recorded（设备只读探针输出）。
