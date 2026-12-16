# 词典笔全系统解剖 · 总目录（index）

> 状态（2026-12-16）：**100/100 桶 reviewed**（depth 全 II）+ **7 篇跨层综合章**；全库 check_gate --hash PASS、脱敏扫描 0 命中。
> 快照 SNAP-2026-12-15；设备 X7（RK3562 / 4×A53 / 992 MB / 固件 2.8.11）。L5-26 小P控制台（自装研究件）已按用户裁定剔除，见 coverage.json 的 meta.excluded。

## 先看这个
- **[MINDMAP.html](MINDMAP.html)** — 超大整体思维导图（离线自包含、可折叠可搜索，底层 → 顶层）
- **[MINDMAP.md](MINDMAP.md)** — 同内容 markmap 兼容大纲
- **[README.md](README.md)** — 项目说明 / 目录结构 / 复算方法 / 许可
- **[docs/cross/](docs/cross/)** — 7 篇跨层综合章（见文末）

## 规范与台账
- [SPEC.md](SPEC.md) — 深度 rubric、证据模型、front-matter、闸门、脱敏红线
- [numbers.json](numbers.json) — 单一数字口径
- [glossary.md](glossary.md) — 术语唯一写法
- [conflicts.md](conflicts.md) — 冲突台账（允许 open）
- [coverage.json](coverage.json) — 100 桶状态 + 波次 + 章节
- [evidence_index.json](evidence_index.json) — 2,421 条 E-ID 全局索引
- [inventory.json](inventory.json) — 根文件系统全量清单（4,035 文件 + 1,114 链接）

## 部件卡（100 张）

### L0 硬件与 SoC（10）

- [L0-01 SoC与总线](docs/L0-01-SoC与总线.md) — rubric C · depth II
- [L0-02 存储(eMMC/分区)](docs/L0-02-存储.md) — rubric C · depth II
- [L0-03 显示与触摸](docs/L0-03-显示与触摸.md) — rubric C · depth II
- [L0-04 摄像头A·扫描头](docs/L0-04-摄像头A-扫描头.md) — rubric C · depth II
- [L0-05 摄像头B·拍照](docs/L0-05-摄像头B-拍照.md) — rubric C · depth II
- [L0-06 音频](docs/L0-06-音频.md) — rubric C · depth II
- [L0-07 传感器与按键](docs/L0-07-传感器与按键.md) — rubric C · depth II
- [L0-08 无线与蜂窝](docs/L0-08-无线与蜂窝.md) — rubric C · depth II
- [L0-09 电源与电池](docs/L0-09-电源与电池.md) — rubric C · depth II
- [L0-10 设备树与驱动映射](docs/L0-10-设备树与驱动映射.md) — rubric C · depth II

### L1 引导与内核（5）

- [L1-01 引导链](docs/L1-01-引导链.md) — rubric F · depth II
- [L1-02 cmdline与内核模块](docs/L1-02-cmdline与内核模块.md) — rubric F · depth II
- [L1-03 A/B与recovery](docs/L1-03-A-B与recovery.md) — rubric F · depth II
- [L1-04 文件系统与挂载](docs/L1-04-文件系统与挂载.md) — rubric F · depth II
- [L1-05 调试与日志接口](docs/L1-05-调试与日志接口.md) — rubric F · depth II

### L2 系统运行（7）

- [L2-01 init体系与init.d脚本](docs/L2-01-init体系与init.d脚本.md) — rubric F · depth II
- [L2-02 guardian_run守护模型](docs/L2-02-guardian_run守护模型.md) — rubric F · depth II
- [L2-03 run*服务(7个)](docs/L2-03-run星服务.md) — rubric F · depth II
- [L2-04 常驻进程逐个](docs/L2-04-常驻进程.md) — rubric F · depth II
- [L2-05 启动时序与自启](docs/L2-05-启动时序与自启.md) — rubric F · depth II
- [L2-06 用户权限与进程模型](docs/L2-06-用户权限与进程模型.md) — rubric F · depth II
- [L2-07 工厂测试调试模式](docs/L2-07-工厂测试调试模式.md) — rubric F · depth II

### L3 系统库（9）

- [L3-01 libfalcon · 小程序 UI 运行时](docs/L3-01-libfalcon.md) — rubric B · depth II
- [L3-02 libquickjs · 小程序 QuickJS 引擎](docs/L3-02-libquickjs.md) — rubric B · depth II
- [L3-03 libyddal 平台层 · YDAL/YADAPTER/YDALCOMMON 与 ydhal](docs/L3-03-libyddal平台层.md) — rubric B · depth II
- [L3-04 引擎库(8) · OCR/ASR/TTS/NMT/LLM/vhuman/模糊搜索](docs/L3-04-引擎库.md) — rubric B · depth II
- [L3-05 图像库](docs/L3-05-图像库.md) — rubric B · depth II
- [L3-06 音频前端](docs/L3-06-音频前端.md) — rubric B · depth II
- [L3-07 网络库](docs/L3-07-网络库.md) — rubric B · depth II
- [L3-08 检索文本 · 词典检索与文本处理库](docs/L3-08-检索文本.md) — rubric B · depth II
- [L3-09 /usr/lib全清点](docs/L3-09-usr-lib全清点.md) — rubric B · depth II

### L4 运行时与 API（7）

- [L4-01 JSAPI_core](docs/L4-01-JSAPI_core.md) — rubric B · depth II
- [L4-02 JSAPI_secondary](docs/L4-02-JSAPI_secondary.md) — rubric B · depth II
- [L4-03 falcon_API事件样式](docs/L4-03-falcon_API事件样式.md) — rubric B · depth II
- [L4-04 jq模块](docs/L4-04-jq模块.md) — rubric B · depth II
- [L4-05 页面栈与路由](docs/L4-05-页面栈与路由.md) — rubric B · depth II
- [L4-06 amr 包 / manifest / cert 清单（libfalcon PMS）](docs/L4-06-amr_manifest_cert.md) — rubric B · depth II
- [L4-07 IPC线程模型](docs/L4-07-IPC线程模型.md) — rubric B · depth II

### L5 应用（38）

- [L5-00 应用通用框架](docs/L5-00-应用通用框架.md) — rubric A · depth II
- [L5-01 网易云音乐](docs/L5-01-网易云音乐.md) — rubric A · depth II
- [L5-02 播放器](docs/L5-02-播放器.md) — rubric A · depth II
- [L5-03 背单词](docs/L5-03-背单词.md) — rubric A · depth II
- [L5-04 小语种翻译](docs/L5-04-小语种翻译.md) — rubric A · depth II
- [L5-05 应用商店](docs/L5-05-应用商店.md) — rubric A · depth II
- [L5-06 语文同步学](docs/L5-06-语文同步学.md) — rubric A · depth II
- [L5-07 视频播放器](docs/L5-07-视频播放器.md) — rubric A · depth II
- [L5-08 有道输入法](docs/L5-08-有道输入法.md) — rubric A · depth II
- [L5-09 有道云盘](docs/L5-09-有道云盘.md) — rubric A · depth II
- [L5-10 录音服务](docs/L5-10-录音服务.md) — rubric A · depth II
- [L5-11 家长管控](docs/L5-11-家长管控.md) — rubric A · depth II
- [L5-12 学习营](docs/L5-12-学习营.md) — rubric A · depth II
- [L5-13 全科知识点](docs/L5-13-全科知识点.md) — rubric A · depth II
- [L5-14 背诵](docs/L5-14-背诵.md) — rubric A · depth II
- [L5-15 听写](docs/L5-15-听写.md) — rubric A · depth II
- [L5-16 查词问答](docs/L5-16-查词问答.md) — rubric A · depth II
- [L5-17 53中高考](docs/L5-17-53中高考.md) — rubric A · depth II
- [L5-18 AI拍照](docs/L5-18-AI拍照.md) — rubric A · depth II
- [L5-19 小P老师](docs/L5-19-小P老师.md) — rubric A · depth II
- [L5-20 HiEcho](docs/L5-20-HiEcho.md) — rubric A · depth II
- [L5-21 数学同步学](docs/L5-21-数学同步学.md) — rubric A · depth II
- [L5-22 新课标学习](docs/L5-22-新课标学习.md) — rubric A · depth II
- [L5-23 语文写作](docs/L5-23-语文写作.md) — rubric A · depth II
- [L5-24 拍照朗读](docs/L5-24-拍照朗读.md) — rubric A · depth II
- [L5-25 YoudaoOpenEar](docs/L5-25-YoudaoOpenEar.md) — rubric A · depth II
- [L5-27 单词本](docs/L5-27-单词本.md) — rubric A · depth II
- [L5-28 英语同步学](docs/L5-28-英语同步学.md) — rubric A · depth II
- [L5-29 英语写作](docs/L5-29-英语写作.md) — rubric A · depth II
- [L5-30 跟读](docs/L5-30-跟读.md) — rubric A · depth II
- [L5-31 下拉菜单](docs/L5-31-下拉菜单.md) — rubric A · depth II
- [L5-32 听力精选](docs/L5-32-听力精选.md) — rubric A · depth II
- [L5-33 拼读](docs/L5-33-拼读.md) — rubric A · depth II
- [L5-34 设置](docs/L5-34-设置.md) — rubric A · depth II
- [L5-35 个人中心](docs/L5-35-个人中心.md) — rubric A · depth II
- [L5-36 验证引导](docs/L5-36-验证引导.md) — rubric A · depth II
- [L5-37 喜马拉雅少儿](docs/L5-37-喜马拉雅少儿.md) — rubric A · depth II
- [L5-38 历史记录](docs/L5-38-历史记录.md) — rubric A · depth II

### L6 模型与数据（8）

- [L6-01 NMT-LLM](docs/L6-01-NMT-LLM.md) — rubric D · depth II
- [L6-02 Transformer NMT](docs/L6-02-Transformer-NMT.md) — rubric D · depth II
- [L6-03 ASR](docs/L6-03-ASR.md) — rubric D · depth II
- [L6-04 TTS 模型与数据](docs/L6-04-TTS.md) — rubric D · depth II
- [L6-05 OCR 模型与数据](docs/L6-05-OCR.md) — rubric D · depth II
- [L6-06 vhuman](docs/L6-06-vhuman.md) — rubric D · depth II
- [L6-07 localdict · 本地离线词典数据](docs/L6-07-localdict.md) — rubric D · depth II
- [L6-08 configs与推理调用链](docs/L6-08-configs与推理调用链.md) — rubric D · depth II

### L7 云端与协议（5）

- [L7-01 域名与端点](docs/L7-01-域名与端点.md) — rubric E · depth II
- [L7-02 四套签名栈](docs/L7-02-四套签名栈.md) — rubric E · depth II
- [L7-03 生产测试开关](docs/L7-03-生产测试开关.md) — rubric E · depth II
- [L7-04 协议细节](docs/L7-04-协议细节.md) — rubric E · depth II
- [L7-05 上报与埋点](docs/L7-05-上报与埋点.md) — rubric E · depth II

### L8 安全（5）

- [L8-01 权限模型审计](docs/L8-01-权限模型审计.md) — rubric F · depth II
- [L8-02 命令执行通道](docs/L8-02-命令执行通道.md) — rubric F · depth II
- [L8-03 凭据硬编码态](docs/L8-03-凭据硬编码态.md) — rubric F · depth II
- [L8-04 攻击面矩阵](docs/L8-04-攻击面矩阵.md) — rubric F · depth II
- [L8-05 披露建议](docs/L8-05-披露建议.md) — rubric F · depth II

### X 横切（6）

- [X-01 用户数据与持久化](docs/X-01-用户数据与持久化.md) — rubric D · depth II
- [X-02 OTA更新安装](docs/X-02-OTA更新安装.md) — rubric F · depth II
- [X-03 资源与本地化](docs/X-03-资源与本地化.md) — rubric D · depth II
- [X-04 构建与溯源](docs/X-04-构建与溯源.md) — rubric B · depth II
- [X-05 外设固件](docs/X-05-外设固件.md) — rubric C · depth II
- [X-06 init以外脚本与自动化](docs/X-06-init以外脚本与自动化.md) — rubric F · depth II

## 跨层综合章（7）

- [C1-启动链到UI](docs/cross/C1-启动链到UI.md)
- [C2-扫描OCR翻译TTS](docs/cross/C2-扫描OCR翻译TTS.md)
- [C3-云端请求与签名生命周期](docs/cross/C3-云端请求与签名生命周期.md)
- [C4-更新与回滚](docs/cross/C4-更新与回滚.md)
- [C5-数据与持久化](docs/cross/C5-数据与持久化.md)
- [C6-安全边界](docs/cross/C6-安全边界.md)
- [C7-构建与溯源](docs/cross/C7-构建与溯源.md)

## 工具（tools/）

- check_gate.py --hash 结构闸门 + front-matter 13 字段 + E-ID 解析 + manifest sha256 复算
- numbers_check.py / conflicts_lint.py / coverage_report.py 台账 lint
- redact_scan.py 脱敏扫描（正则，无字面量密钥）
- evidence_index.py 重建全局证据索引
- gen_mindmap.py 重建 MINDMAP.md / MINDMAP.html / report/mindmap-data.json
- gen_index.py 重建本文件
- 另有 manifest_audit.py、elf_jsapi.py、strings_scan.py、dump_rootfs.sh、dump_device.sh 等

