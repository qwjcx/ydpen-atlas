# L5-15 听写 · 证据包（Tier 1 / 公开脱敏）

- bucket: L5-15　layer: L5　rubric: A　snapshot: SNAP-2026-12-15
- appid: 8001679380845889　appName: 听写　version: 2.8.10
- 原始物（只读）：rootfs_x 预设包 oem/secondary/etc/miniapp/resources/presetpkgs/8001679380845889.amr
  （ZIP；8,527,787 B；sha256 dd86d5d0d1d99dc6bc62fdcd20db6f13e88889a981eba77385e349f3df852985；396 成员）。
- 本目录只含 Tier 1 公开脱敏产物（脚本 + 摘录 + 汇总）；不复制原始二进制/固件/图片。

## 1. 方法（静态，不执行字节码）

1. unpack_amr.py：校验 .amr 为 ZIP（396 文件成员、无目录项、单压缩法 deflate、无 zip64），解包到临时目录并记录 zip_info.json。
2. app_audit.py：manifest / cert 逐条 size+md5 对账，按扩展名与目录汇总文件数和字节数。
3. atom_table.py：按 QuickJS 字节码 atom 表格式解析 79 个 *.js.bin（version=1），得 17,241 atom（宽字符 457 / 去重 255 / 41 个模块含宽 atom）。
4. scrub_atoms.py：只掩码凭据形态 atom（本包 1 处，近 keyId/secretKey）；不掩码 appid、页面名与 camelCase 标识符。
5. depgraph.py：以 ./X.js atom 命中同包 *.js.bin 重建 require 图（79 节点 / 410 边 / 30 根 / 1 条悬空 ./）。
6. pages.py + pages_table.py：从 app.js.bin 顺序 atom 还原 pages 表（29 项，前后各跟 name atom，首项无 name 取 index），并附入口模块统计。
7. hooks.py：精确 atom 匹配生命周期/选项/渲染钩子。
8. elf_dump.py：纯标准库 ELF64 解析（ELF 头/section/DT_NEEDED/dynsym 全表/JS* 类方法/导入）。
9. jsapi_table.py + jsapi_atom_refs.py：JSDictationProxy 65 个方法按签名分类；与 JS atom 精确匹配得调用点下界。
10. so_strings.py + sql_audit.py：.so 可打印字符串摘录（端点/路径/SQL/模块注册串），SQL 计数与表名统计。
11. images_audit.py：图片文件与 atom 字面引用对账。
12. constant_audit.py：Constant 模块 appid->name 常量表（87 项）与 falcon:// 服务串。
13. stats.py：汇总为 final_stats.json。
14. device_compare.py：预设 .so 与设备安装树 .so 的符号/JSAPI/NEEDED 对账（输入为只读设备抓回的 ELF 解析，原始 .so 不提交）。
15. probe_pen.sh：设备只读探针（经 ssh stdin 执行；不写设备）。

## 2. 复现命令（python3；cwd 任意，路径用占位符）

    python3 evidence/L5-15/unpack_amr.py <amr> <scratch>/b --json evidence/L5-15/zip_info.json
    python3 evidence/L5-15/app_audit.py <scratch>/b <scratch>/app_audit.json evidence/L5-15/app_audit.txt
    python3 evidence/L5-15/atom_table.py <scratch>/b evidence/L5-15/atom_tables.json
    python3 evidence/L5-15/scrub_atoms.py evidence/L5-15/atom_tables.json
    python3 evidence/L5-15/depgraph.py evidence/L5-15/atom_tables.json evidence/L5-15/depgraph.json
    python3 evidence/L5-15/pages.py evidence/L5-15/atom_tables.json evidence/L5-15/pages.json
    python3 evidence/L5-15/pages_table.py <scratch>/b evidence/L5-15/atom_tables.json evidence/L5-15/depgraph.json evidence/L5-15/pages.json evidence/L5-15/pages_table.json
    python3 evidence/L5-15/hooks.py evidence/L5-15/atom_tables.json evidence/L5-15/hooks.json
    python3 evidence/L5-15/elf_dump.py <scratch>/b/libs/arm64-orange/libjsapi_dictation.so <scratch>/b/libs/arm64-orange/libbusiness_dictation.so --json evidence/L5-15/elf_report.json
    python3 evidence/L5-15/so_strings.py evidence/L5-15/so_strings.json evidence/L5-15/so_strings.txt <scratch>/b/libs/arm64-orange/libjsapi_dictation.so <scratch>/b/libs/arm64-orange/libbusiness_dictation.so
    python3 evidence/L5-15/sql_audit.py evidence/L5-15/sql_audit.json <scratch>/b/libs/arm64-orange/libjsapi_dictation.so <scratch>/b/libs/arm64-orange/libbusiness_dictation.so
    python3 evidence/L5-15/jsapi_table.py evidence/L5-15/elf_report.json evidence/L5-15/jsapi_table.json evidence/L5-15/jsapi_table.txt
    python3 evidence/L5-15/jsapi_atom_refs.py evidence/L5-15/atom_tables.json evidence/L5-15/jsapi_table.json evidence/L5-15/jsapi_atom_refs.json
    python3 evidence/L5-15/images_audit.py <scratch>/b evidence/L5-15/atom_tables.json evidence/L5-15/images_audit.json
    python3 evidence/L5-15/constant_audit.py evidence/L5-15/atom_tables.json evidence/L5-15/constant_audit.json
    python3 evidence/L5-15/stats.py <scratch>/b evidence/L5-15/atom_tables.json evidence/L5-15/depgraph.json evidence/L5-15/pages.json evidence/L5-15/hooks.json evidence/L5-15/elf_report.json evidence/L5-15/images_audit.json evidence/L5-15/constant_audit.json evidence/L5-15/zip_info.json evidence/L5-15/final_stats.json
    # 脱敏（若从原始 .so/设备输出重新生成）
    python3 evidence/L5-15/scrub_evidence.py evidence/L5-15/elf_report.json evidence/L5-15/so_strings.json evidence/L5-15/so_strings.txt
    # 设备只读探针（记录式；不写设备）
    ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < evidence/L5-15/probe_pen.sh > evidence/L5-15/device_probe.txt

注：app_audit.py 的第二个参数是中间 JSON（本包提交的是 app_audit.txt；final_stats.json 为汇总）。device_compare.py 的输入为预设 elf_report.json 与设备 .so 的 ELF 解析（device_so_compare.json 为对账结论；设备原始 .so 不在公开仓库）。

## 3. 关键结论

- 包：396 文件 / 10,930,105 B；79 js.bin（2,027,957 B）+ 309 png + 5 jpg + 2 so + manifest.json；cert 394 条全部 size+md5 一致；app_icon.png 与 manifest.json 不在 cert。
- manifest：8 顶层键；appName 听写 / version 2.8.10 / appid 8001679380845889 / quickjs 20200705 bigNum=false / meta.otaVersion 4.8.6；props.addDesktop 10 平台 7 true；Icons 11 项。
- 页面：app.js.bin pages 表 29 项（28 项带 name atom，index 取文件名），29 个入口模块全部在包内且入度为 0；其中 y06 主题页 11 个、y05 主题页 1 个；ApolloBookList 以 components/apollo/ApolloBookList.vue 注册为页面。
- 依赖图：79 节点 / 410 边 / 30 根（app + 29 页面入口）/ 0 悬空有效边（仅 app.js.bin 的独立 "./" atom 未计边）；入度前三 VerticalScroller(28)、background_y05(28)、CloseToolButton(24)；出度前三 apolloIndex(26)、wordInput(22)、dictpenIndex(21)。
- 生命周期：app 级 atom beforeVueInstantiate/onLaunch/onShow/onHide/onDestroy；onNewOptions/onLoad/onUnload 各 8 模块，pageShowing/pageHidden 各 12 模块，created 18、mounted 34、beforeDestroy 38、render 62、_scopeId 61。
- 原生模块：libjsapi_dictation.so 374,680 B（sha256 bd47ccd9…），JSDictationProxy 65 个方法 = 30 同步 + 8 异步 + 25 回调/信号 + 2 内部（initObserver/OnGCCollect），另有 5 个 ctor/dtor 符号；模块注册导出 dictation_module_init_jsapis + custom_init_jsapis；导入 12 个 JS_* QuickJS API。
- libbusiness_dictation.so 546,728 B（sha256 0c127189…），无 JS 类；YDALAPI::YDictationModule/YDictationDatabase/YDictationHttpModule 等；含 45 条 SQL（CREATE 5 / SELECT 25 / UPDATE 7 / DELETE 8），涉及 9 张 table_* 表。
- 端点/路径：https://hardware-os-server(-test).youdao.com（jsapi）、https://ai-bookcenter(-test).youdao.com/（business）；JS 侧 httpbridge 路径 /dictation/word/study/llm/pic 与 /result；文件路径 /userdisk/resource/Dictation/、/userdisk/miniapp/config/dictationTag.json、/userdisk/Music/、database/dictation.db。
- 服务桥：$service_proxy 5 模块；falcon://8001670662488112/learningCenter（apolloIndex）、falcon://8080282263329158/userCenter（userCenterManager）、falcon://8080252464522508/lookup（wordInput）；Constant 表 87 个 appid->name 对（含 8001679380845889 -> Dictation）。
- 资源：images/ 160 文件全部被引用（156 个精确 atom + 4 个 url(...) 内嵌）；主题图标 11/11 全路径 atom；assets/images/td_images 142 文件只有 6 个目录前缀 atom（按主题动态拼接，逐文件映射未确认）。
- 设备安装态（只读探针，recorded）：/userdisk/secondary/miniapp/data/mini_app/pkg/8001679380845889/b 396 文件；manifest sha256 与预设一致；app.js.bin md5 与 cert 一致；两 .so 被改名为 lib*_dictation_350458406.so（635,168 / 728,088 B），dynsym 名称集合/JSAPI/NEEDED 数量与预设完全一致，仅 SONAME/NEEDED 指向的 business 名、RPATH->RUNPATH 与体积不同；miniapp pid 222 映有 libquickjs/libfalcon，但 dictation 库映射=0（未打开）；data/Dictation/database/dictation.db 356,352 B；无含 dictation 的日志。

## 4. 脱敏与限制

- 已移除构建机绝对构建路径（RPATH 作为 <build-path> 脱敏，不导出）、本机/服务器路径与设备 LAN 地址；.so 中 1 处疑似口令字面量已掩码；JS atom 中 1 处 keyId 形态凭据已掩码（前 2 位 + ****，仅为与既有桶一致的最小标识）。
- 本包不含完整 SN、私钥、固件镜像、原始 .amr/.so/.js.bin/.png。
- 深度收在 II：未打开小程序，未取页面切换/生命周期/JSAPI 运行时日志，无抓包；页面路由选择、桥调用语义为 atom 共现推断。
- 设备侧 .so 为何/何时被重命名与增肥（同 W5 多桶现象）未裁定，已按冲突提案登记（见卡片 §Proposal）。
