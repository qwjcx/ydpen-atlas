# L5-07 视频播放器 · 证据包（Tier 1 / 公开脱敏）

- bucket: L5-07　layer: L5　rubric: A　snapshot: SNAP-2026-12-15
- appid: `8001661999525016`　appName: `视频播放器`　version: `2.8.10`
- 原始物（私有，不随公开仓库分发）：快照 `rootfs_x` 的预设包
  `oem/secondary/etc/miniapp/resources/presetpkgs/8001661999525016.amr`（981,174 B，
  sha256 `35e7c91bb27d1e74931d300a9859943c68186de76b2650b0911d8a62958b151d`，85 个 ZIP 成员）。
  解包工作目录不落盘到本证据目录；本目录只保留脚本 + 脱敏后的派生输出。
- 设备只读探针对照：`device_probe.txt`（recorded）、`installed_compare.json`。

## 1. 方法（静态，不执行字节码）

1. `app_audit.py`：读 .amr（ZIP）成员表，解包到工作目录；解析 manifest，逐条重算 cert 的 size+md5（83/83 一致）；
   汇总文件分类、大小、非 PNG 文件的 md5/sha256。
2. `atom_table.py`：解析 8 个 `*.js.bin` 的 QuickJS 字节码 atom 表（version, atom_count, 逐条 varint 头 = 字符数<<1|is_wide），
   得 3,569 atom（宽字符 atom 314，其中 CJK 文案 34 条，其余为私用区图标字形）。
3. `scrub_atoms.py`：按 L5-24 同规则对 atom 做凭据形态脱敏（本包 0 命中）。
4. `depgraph.py`：以 `./x.js` / `../x.js` 相对引用 atom 且命中同包 `*.js.bin` 为 require 边 → 8 节点 / 7 边。
5. `elf_dump.py`：纯标准库 ELF64 解析（ELF 头、section、dynsym、DT_NEEDED、SONAME/RPATH/RUNPATH）。
   输出经 `finalize_data.py` 脱敏（构建机 RPATH 替换为 `<build-path-redacted>`）。
6. `finalize_data.py`：生成脱敏 ELF 报告、so_api 表（JS 回调方法 / C++ 方法分开）、宽 atom 文案、.so 关键词字符串、
   预设 vs 已安装 .so 差异。
7. `kw_matrix.py`：精确 atom 匹配的关键词→模块矩阵（生命周期/服务/代理/播放器/渲染/导航/埋点）。
8. `img_audit.py`：74 张 `images/*.png` 与 atom 引用逐一对账（引用数 74，无缺失、无未引用）。
9. `stats.py`：汇总计数与哈希。
10. 设备侧：仅只读 `ls/find/stat/md5sum/sha256sum/ps/grep /proc/<pid>/maps`，未修改设备状态（`device_probe.txt`）。

## 2. 复现命令（Windows / Python 3；cwd 任意；替换 <...> 为本地路径）

```powershell
$py='<PY>'; $amr='<preset>/8001661999525016.amr'; $w='<work>'; $ev='evidence/L5-07'
& $py $ev\app_audit.py $amr "$w\app" $ev\app_audit.json
& $py $ev\atom_table.py "$w\app" "$w\atoms_raw.json"
& $py $ev\scrub_atoms.py "$w\atoms_raw.json"
& $py $ev\depgraph.py "$w\atoms_raw.json" $ev\depgraph.json
& $py $ev\elf_dump.py "$w\app\libs\arm64-orange\libjsapi_softvideo.so" --json "$w\elf_raw.json"
# 设备 .so 经只读 ssh cat 取回到 "$w\installed_softvideo.so" 后再解析
& $py $ev\elf_dump.py "$w\installed_softvideo.so" --json "$w\elf_installed_raw.json"
& $py $ev\finalize_data.py $w $ev
& $py $ev\kw_matrix.py $ev\atom_tables.json | Set-Content $ev\kw_matrix.txt -Encoding UTF8
& $py $ev\img_audit.py "$w\app" $ev\atom_tables.json $ev\img_audit.json
& $py $ev\stats.py $ev
```

注：`atom_table.py` 产物先经 `scrub_atoms.py` 再复制为 `atom_tables.json`（由 `finalize_data.py` 完成）。

## 3. 关键结论（引 E 编号见 manifest.json）

- 包：AMR 981,174 B / 85 成员 / 解压 1,637,110 B = 8 `*.js.bin` + 75 PNG（74 images + app_icon）+ manifest.json + 1 个 `.so`；
  全 deflate、无 zip64、无注释、无重复名、testzip 通过。
- manifest：8 顶层键；appName=视频播放器，version=2.8.10，appid=8001661999525016，quickjs 20200705/bigNum=false，
  otaVersion=4.8.6；props.page_rotation_sku(y03/y05/y07: index/screenCast=270)、supportUnInstall=false、addDesktop 10 键全 false。
- cert：83 条（8 bin + 74 png + 1 so），逐条 size+md5 83/83 一致；app_icon.png 与 manifest.json 不在 cert。
- 页面：app.js.bin pages 数组 2 项 —— `pages/index/index.js`、`pages/screenCast/index.js`；对应入口模块 index.js.bin / screenCast.js.bin。
  index 页含 index.vue + apolloIndex.vue + softVideoPlayer.vue + 5 个自有组件；screenCast 页 1 个 .vue。
- 依赖图：8 节点 / 7 边；根 5 个（app、index、screenCast、services/video-service、providers/video-player）；
  入度：globalManager-842ef7f6=3、Constant-2d727919=2、back-ec59a8fd=2。
- 生命周期：app 级 beforeVueInstantiate/onLoad/onUnload/onShow/onHide/onChangeLocale/onLaunch/onDestroy；
  页面 pageShowing/pageHidden；Vue created/mounted/beforeDestroy；服务/提供者 onCreate/onNewOptions/onConnected/onDisconnected/onCommand。
- 原生库：随包 `libs/arm64-orange/libjsapi_softvideo.so`（169,880 B，ELF64 AArch64，stripped，dynsym 571/导出 400/导入 170）。
  模块名 `softvplayer`，JS 类 `JSSoftVideoPlayerProxy`；8 个 JS 回调方法（setVideoInfo/setImageDataBuffer/start/stop/pause/play/resume/seek）；
  12 个 C++ 方法（init/uninit/audio_thread/video_thread/streamDecoder/streamComponentOpen/flushQueue/openAudioDevice/tryOpenAudioDevice/closeAudioDevice/stop/OnGCCollect）；
  字符串另有 8 个信号名（onSizeChange/onDrawFrame/onPosition/onError/onInfo/onState/onComplete/onResume，推断为 JQObjectTemplate::Set 注册）。
  导入 FFmpeg（avformat/avcodec/avutil/swresample 系列）与 YDALAPI::YAudioModule（11 个符号）、QuickJS 宿主 API 14 个。
- JS→native 桥：index.js 经 `$service_proxy` 取 getCVPlayerManager（core 的 cvplayer 模块，JSCVPlayerProxy，见 L4-02 §4.7）、
  getVideoManager（videoPlayer 模块）、getSoundPlayerManager、getBrightnessManager 等；软解路径经 `softvplayer` + canvas 2D + setImageDataBuffer。
- 跨应用/进程：index 以 `falcon://8001661999525016/video-service` 连接本应用 Service；service 的 onCommand(startVideoPlayer) 用 navTo 跳 `falcon://…/index`；
  provider 上有 `falcon://<appid>/video`；网络对话框跳 `falcon://Settings/wifi`（Settings=8080282263329158）；投屏跳 screenCast 页（multi-instance）。
- 端点：JS atom 与 .so 中**没有** http(s)/ws 业务端点；仅 .so 内有两个 w3.org XML 命名空间与 1 个 bit.ly 文档短链（vue-i18n 警告文案）。
  .so 的网络能力为 FFmpeg avformat（libavformat/libavcodec/libssl/libcurl 等 66 个 DT_NEEDED）。
- 已安装树（笔上，只读）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8001661999525016/a/`（安装目录 a），85 文件；
  8 个 js.bin 与 manifest 的 md5 与预设一致；但盘上 `.so` 为 `libs/libjsapi_softvideo_1957935931.so`（237,608 B，sha256 b94fafff…），
  与预设 .so（169,880 B）不同，也不匹配同包 manifest cert 的 so 条目；miniapp(pid 222) 的 maps 中已映射该 .so（6 行）。详见 installed_compare.json。

## 4. 脱敏与限制

- 已剔除构建机绝对 RPATH（ELF 报告里替换为 `<build-path-redacted>`）、本机绝对路径、设备 IP。
- 无完整设备 SN、无凭据值（atom 中 0 个凭据形态命中）。
- 未执行字节码、未打开小程序/未操作 UI；运行证据止于「设备包哈希一致 + miniapp 进程已 map 该 .so」，
  卡片深度自评收在 **II**（关键主张的页面切换时序 / 钩子触发 / 桥调用参数未取得运行日志）。
