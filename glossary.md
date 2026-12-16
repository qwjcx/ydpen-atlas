# 术语表（glossary）
> 唯一写法，由整合编辑维护。作者写新术语前先查这里。

| 术语 | 唯一写法 | 说明 |
|---|---|---|
| 小程序 | 小程序 | 不要写 miniapp/�remix 混用 |
| 原生模块 | 原生模块（libjsapi_*.so） | 每个小程序随包的 .so 扩展 |
| 命名空间 | 命名空间 | JSAPI 里的 JS*Proxy 类，如 JSGlobalProxy |
| 包 | amr 包 | 小程序安装包（ZIP 容器） |
| 部件卡 | 部件卡 / 卡 | 一个桶的交付文档（docs/<id>.md） |
| 桶 | 桶（bucket） | 任务与所有权单元，编号如 L3-04 |
| 波次 | 波次（wave） | 并行批次 W0–W11 |
| 证据 ID | E-<sha256[:12]> | 全局唯一，内容寻址 |
| 证据三层 | Tier 0 私有 / Tier 1 公开脱敏 / Tier 2 卡片 | 见 SPEC §3 |
| 单一事实源 | 单一事实源 | numbers/glossary/conflicts/coverage |
| 闸门 | 闸门 G1–G6 | 见 SPEC §6 |
| rubric | rubric A–F | 六类深度标准 |
| 深度 | II 静态解剖 / III 运行证据 | 见 SPEC §2 |
| snapshot | snapshot id | 快照标识，如 SNAP-2026-12-15 |
| falcon | falcon | UI 运行时 libfalcon.so |
| js.bin | js.bin | 小程序内编译后的 QuickJS 模块 |
| cert | cert 清单 | manifest 内的 {size,md5} 完整性清单（不是签名） |
| 拍照朗读 | 拍照朗读（别名 PhotoAlbum） | appid 8001735023580768；appName=拍照朗读，常量表键 PhotoAlbum |
| guardian_run | guardian_run | 非原厂服务守护器（fork→exec→wait→sleep(1)→自重载）；本快照 14 实例 |
| RK3562_Orange_V0 | RK3562_Orange_V0 | get_pcba_version 实测板型（本机） |
| 防关机守卫 | antishutdown guard | 项目期临时措施 /userdisk/antishutdown.sh，项目后 antishutdown_off.sh 还原 |
| 硬件分区 | 硬件分区 | eMMC 内建分区：boot0 / boot1 / rpmb（L0-02 口径） |
| 软分区 / GPT 分区 | 软分区（GPT 分区） | mmcblk0p1–p12；勿与「硬件分区」混用（L0-02 口径） |
| rk817-bat | rk817-bat | dmesg 日志前缀（RK817 电池），不是平台设备名 |
| rk817-battery / rk817-charger | rk817-battery / rk817-charger | RK817 PMIC 派生的平台设备名 |
| rk808-rtc | rk808-rtc | RK817 PMIC 上注册的 RTC 设备名（rtc0） |
| driver_async_probe | driver_async_probe | 内核 cmdline 参数：按驱动名列表允许异步 probe（L1-02） |
| 文件级 bind | 文件级 bind | 用 mount --bind 对单个文件做的 bind 挂载（非整目录/分区）（L1-04） |
| 叠加挂载（叠挂） | 叠加挂载（叠挂） | 同一目标连续 bind 两次，在 mountinfo 中形成父子层（L1-04） |
| power_lost_test.sh（项目期已覆盖） | power_lost_test.sh（项目期钩子覆盖） | 原厂由 S99-auto-reboot source 的 rockchip-test 脚本；本快照与 live 均为 748 B 项目期钩子，非原厂（L2-05/L2-07） |
| skip_login.sh（项目期已覆盖） | skip_login.sh（项目期钩子覆盖） | 原厂由 S99_run_test_scripts 后台执行；本机 433 B 为项目期钩子（L2-05/L2-07） |
| 小P 搜题代理自启钩子 | 小P 搜题代理自启钩子 | power_lost_test.sh / skip_login.sh 中非原厂注入内容的描述性命名，非原始程序名（L2-07） |
| AvbABData | AvbABData | misc.img 偏移 0x800 的 32 B A/B 元数据结构（magic \0AB0，version 1.0；本机 32 B，非 40 B 变体）（L1-03） |
| ADB 开关方法 | JSystemInfoProxy.setAdbEnable / getAdbEnable | libjsapi_export_core.so dynsym 中属 JSystemInfoProxy，不属 JSGlobalProxy（L1-05） |
| YDAL 平台层 | YDAL 平台层 | 16 个 libyddal_*.so 与 5 个 libydhal_*.so 的合称（本卡范围）；L3-03 |
| YDALAPI | YDALAPI | libyddal 业务层命名空间前缀（L3-03） |
| YADAPTERAPI | YADAPTERAPI | libyddal 适配层命名空间前缀（L3-03） |
| YDALCOMMONAPI | YDALCOMMONAPI | libyddal 跨进程接口命名空间前缀（L3-03） |
| YDALBASEAPI | YDALBASEAPI | libyddal 基础层命名空间前缀（L3-03） |
| localdict | localdict（/userdisk/uresource/localdict） | 本地词典数据目录；位于 /userdisk，快照外（L3-08） |
| libyddal_base_dict | libyddal_base_dict | 查词引擎库 libyddal_base_dict.so，导出 YQueryDictEngine（L3-08） |
| 检索文本桶 | 检索文本桶 | L3-08（检索文本）桶的简称（L3-08） |
| jq 模块（jq 基础模块） | jq 模块（jq 基础模块） | libfalcon 内 QuickJS C 模块（13 个：fs/path/zip/sqlite3/util/http/storage/crypto/miniapp/wpa/network/net/process），默认导出；与全局 `http`/`storage`（93 组）不是同一对象（L4-04） |
| nvue ElmApi 元素 | nvue ElmApi 元素 | Vue 侧 12 个元素（Vue::_initElmApiCls 11 类 + VideoElmApiRegister 1 类）；与 JQuick::init_runtime 注册的 20 个底层组件标签不是同一集合（L4-03） |
| JScreenCastProxy | JScreenCastProxy | secondary 投屏类的正确写法（16 字符），不是 JSScreenCastProxy（L4-02，见 C-037） |
| UbusCenter（线程名） | UbusCenter | YUbusCenterPrivate 构造的脱管线程名（pthread_setname_np）；线程跑 uloop + ubus 接收（L4-07） |
| youdao_console_run | youdao_console_run | libydhal_base.so 导出的 shell 命令执行助手（system/popen 式）；ydubus_sender 经它执行 `ubus send <topic> <json>`（L4-07） |
| 网易云音乐（CloudMusic） | 网易云音乐（CloudMusic，appid 8001649731775833） | 仅已安装的 app，不在 39 个预设 .amr 内；常量表键 CloudMusic，appName 网易云音乐（L5-01） |
| mediaPlayerListProvider | mediaPlayerListProvider（CloudMusicMediaList） | 网易云音乐经 falcon://$appid/mediaPlayerListProvider 暴露的 CloudMusicMediaList ServiceProvider，对接 MediaPlayer（L5-01） |
| 背单词 | 背单词 = Reciter = youdao-reciter = reciter（≠ 背诵 L5-14） | appid 8001654057944134，appName 背单词；常量表键 Reciter；原生模块 MemWords（memWords），库 lib{jsapi,business}_reciter（L5-03） |
| 小语种翻译 | 小语种翻译 = Translator（appid 8001657101235091） | manifest appName 小语种翻译；内部常量表名 Translator（L5-04） |
| JSTranslatorProxy | JSTranslatorProxy | libjsapi_translator.so 导出类，32 个方法/信号（17 JQFunctionCallbackInfo API + 15 SIG/内部）（L5-04） |
| 语文同步学 | 语文同步学 = ChineseBook = chinesebook | appid 8001660789649766，appName 语文同步学；Constant 键 ChineseBook；theme-hermes-plus 主题标题为「背诵」（L5-06） |
| softvplayer | softvplayer | 视频播放器随包原生模块名（libjsapi_softvideo.so，JS 类 JSSoftVideoPlayerProxy）；与 core 的 cvplayer（JSCVPlayerProxy）不是同一模块（L5-07） |
| 有道输入法 | 有道输入法（别名 youdao-im） | appid 8001666679481944，manifest appName 有道输入法；包内日志/配置 atom 用 youdao-im（L5-08） |
| 录音服务 | 录音服务 = record-service（appid 8001670668055425） | 服务型小程序；services/record-service.js.bin；4 个原生模块 record/capt/speech/poemRecite（L5-10） |
| JSCaptProxy | JSCaptProxy | libjsapi_record.so 导出的 JS*Proxy（18 成员），写全名不简写（L5-10） |
| JSSpeechProxy | JSSpeechProxy | libjsapi_record.so 导出的 JS*Proxy（47 成员）（L5-10） |
| JSRecordProxy | JSRecordProxy | libjsapi_record.so 导出的 JS*Proxy（6 成员）（L5-10） |
| JSPoemReciteProxy | JSPoemReciteProxy | libjsapi_record.so 导出的 JS*Proxy（7 成员），含 setPoemReciteAppKeyAndSecret（L5-10） |
| CAPT | CAPT | 口语评测能力族（按 atom/符号名使用，L5-10） |
| WKP | WKP | 唤醒词能力族（startRemoteWkp/stopRemoteWkp/selfWkp*，L5-10） |
| 家长管控 | 家长管控（appid 8001671616562847） | manifest appName；无界面后台服务，连接 userCenter 并广播 native 管控结果（L5-11） |
| parentcontrol-service | parentcontrol-service（falcon://8001671616562847/parentcontrol-service） | 家长管控服务（L5-11） |
| JSParentControlProxy | JSParentControlProxy | libjsapi_parentcontrol.so 导出类：12 方法 / 8 信号名 / 21 成员（L5-11） |
| 学习营 | 学习营 = StudyGroup（appid 8001673244388308） | manifest appName=学习营；常量表键 StudyGroup（L5-12） |
| 祈愿树/树洞 | 祈愿树/树洞（treeHole） | 学习营模块（L5-12） |
| 同步学 | 同步学（syncStudy；provider=SyncStudyMediaList） | 学习营模块（L5-12） |
| 竞技场 | 竞技场（arena；JS 模块 studyGroupTrial） | 学习营模块（L5-12） |
| 学习中心服务 | 学习中心服务（learningCenter，appid 8001670662488112） | 学习营经 $service_proxy 连接的外部服务（L5-12） |
| 全科知识点 | 全科知识点 = Multidisciplinary = multidisciplinary-study（appid 8001677746544702） | JS 代理类 JSMultidisciplinaryStudyProxy；库 lib{jsapi,business}_multidisciplinary_study_*（L5-13） |
| 背诵 | 背诵 = text-memory（appid 8001678699362882，≠ 背单词 Reciter / ≠ 语文同步学） | appName=背诵；内部名 text-memory，日志前缀 youdao-text-memory（L5-14） |
| 听写 | 听写 = Dictation（appid 8001679380845889） | Constant 表名 Dictation；app.js youdao_dictation；原生模块 dictation（L5-15） |
| 查词问答 | 查词问答 = UniversalScan = universal-scan = universal_scan = universalscan（appid 8001684209830578） | Category SCAN_QA；页内文案「万能扫」；类 JSUniversalScanProxy（L5-16） |
| 53中高考 | 53中高考 = entrance-exam-sprint = entranceExamSprint（appid 8001689142645268） | JS 入口 getEntranceExamSprint（L5-17） |
| fl-richtext | fl-richtext | 富文本组件 index-3244a59e.js.bin（L5-17） |
| AI拍照 | AI拍照 = AiCamera（appid 8001699004677776） | manifest appName=AI拍照（L5-18） |
| aicamera 原生模块 | aicamera / aicamerautils（libjsapi_ai_camera.so / libbusiness_ai_camera.so） | JS 类 JSYAiCameraProxy / JSYAiCameraUtilsProxy（L5-18） |
| 小P老师 | 小P老师 = littleP = LittleP（appid 8001707294117702；≠ 小P控制台 8001788800000012） | JS 类 JSLittlePProxy；日志前缀 little-p=（L5-19） |
| wenet pipeline | wenet pipeline（wenet-quant-12elayers） | L6-03 ASR pipeline：12 层 encoder + 2 层 decoder + CTC 头 |
| speechasr.json | speechasr.json | 在线 ASR 凭据配置，值不公开（L6-03） |
| Fontsyd | Fontsyd | TTS 模型/前端数据根目录 Fontsyd/model/（L6-04） |
| libytts.so | libytts.so | TTS 引擎库，导出 tts_preInit/tts_init/push_text/tts_get_wave 等（L6-04） |
| TTS 前端（frontend） | TTS 前端（frontend） | Fontsyd/model/frontend/ 下 69 文件（FST/MeCab/NPZ 等，L6-04） |
| tts.bin | tts.bin | /userdisk/uresource/localdict/tts.bin，XOR 0x41 可解码的音素/读音表（live 127 B，L6-04） |
| patch.txt.bin | patch.txt.bin | frontend/patch.txt.bin，XOR 0x41 可解码的读音修正表（968 B，L6-04） |
| HiEcho | HiEcho = Hi Echo = hiEcho = YHIECHO（appid 8001712908385557） | manifest appName=Hi Echo；原生模块 hiEcho，JS 类 JSHiEchoProxy / JSHttpProxy，库 lib{jsapi,business}_hiecho.so（L5-20） |
| 数学同步学 | 数学同步学 = MathBook = mathbook（appid 8001730445555047） | manifest appName=数学同步学；原生模块 mathbook，JS 类 JSMathBookProxy，业务类 YMathBookModule；L5-00 分类 MATHBOOK（L5-21） |
| 新课标学习 | 新课标学习 = newtextbook = NewTextBook（appid 8001732611320145） | 原生模块 newtextbook，JS 类 JSNewTextbookProxy，库 lib{jsapi,business}_newtextbook.so；日志前缀 youdao-textbook- / youdao-text-book- / youdao-new-text-book-；lw=newtextbook；常量键 DtTextBook；服务提供者 NewTextBookMediaList；≠ 语文同步学 ChineseBook（L5-06）、≠ 背单词 Reciter（L5-03）、≠ 背诵 text-memory（L5-14）（L5-22） |
| 语文写作 | 语文写作 = ChineseArticle = chinese-article（appid 8001733817189797） | manifest appName=语文写作；原生模块 ChineseArticle，JS 类 JSChineseArticleProxy，库 lib{jsapi,business}_chinese_article.so（L5-23） |
| YoudaoOpenEar | YoudaoOpenEar = Youdao OpenEar = youdao_openear（appid 8001736586947101） | manifest appName=Youdao OpenEar；原生库 libjsapi_youdao_openear.so / libbusiness_youdao_openear.so，JS 类 JSYoudaoOpenEarProxy（L5-25） |
| 单词本 | 单词本 = WordBook = Wordbook = wordbook = youdao-word-book（appid 8080212246010681） | manifest appName=单词本；常量表名称 WordBook；原生模块 Wordbook，JS 类 JSWordBookProxy，库 lib{jsapi,business}_wordbook_*；对外服务 falcon://8080212246010681/wordbook；JS 侧 wordbookManager ≠ 跨 app 的 wordBookManager（L5-27） |
| 英语同步学 | 英语同步学 = TextBook = textbook（appid 8080212335092787） | manifest appName=英语同步学；Constant 键 TextBook，原生模块/库 textbook，JS 类 JSTextbookProxy，app atom youdao-textbook；≠ 新课标学习 NewTextBook（L5-28） |
| 英语写作 | 英语写作（别名 写作指导；appid 8080212680903142） | manifest appName=英语写作；local_packages_secondary.json Name=写作指导；≈ article 原生模块（L5-29） |
| article 原生模块 | article（libjsapi_article.so / libbusiness_article.so） | 英语写作的 JS 类 JSArticleProxy / Article，模块名 article，11 方法 + 10 信号（L5-29） |
| Finshed（信号名拼写变体） | Finshed（保留原拼写） | 英语写作的信号名原拼写，如 rawEssayFinshed / grammarProblemsFinshed / wordsRecommendedFinshed / scoreInstructionsFinshed；勿改为 Finished（L5-29） |
| 跟读 | 跟读 = RepeatAfter = youdao-repeat-after（appid 8080212693101341） | manifest appName=跟读；app.js setCurrentAppId('RepeatAfter')，atom youdao-repeat-after；纯 JS 包 0 .so（L5-30） |
| vhuman | vhuman（libvhumanoffline.so 离线数字人引擎 + oem/YoudaoDictPen/output/vhuman/ 数据目录） | wenet ASR + Wav2Lip 口型视频；非声纹/说话人识别（L6-06） |
| 下拉菜单 | 下拉菜单 = TopPanel = youdao-top-panel（appid 8080222501178405） | manifest appName=下拉菜单；Constant 键 TopPanel，内部名 youdao-top-panel；0 个 .so，安装态 257 文件与预设逐字节一致（L5-31） |
| EasayChecker（常量表原拼写） | EasayChecker（保留原拼写） | 常量表对 8080212680903142（英语写作）的内部名原拼写；引用 L5-29/L5-31 的 86 组 (appid, name) 表，勿改为 EasyChecker（L5-31） |
| 听力精选 | 听力精选 = LISTENING = youdao-listening（appid 8080232418330628） | manifest appName=听力精选；内部名 LISTENING/youdao-listening；原生库 lib{jsapi,business}_listening_*.so；设备仅安装槽 b/、无预设 .amr（L5-32） |
| YdListenManager（ydListenManager / getYdListenManager） | YdListenManager（JS getter getYdListenManager；对应 JSYdListenProxy，内部名 YdListen） | libjsapi_listening 导出 5 个 JS*Proxy 类之一（JSYdListenProxy）；JS 侧 getYdListenManager 出现于 36 个模块；ydListenManager-*.js.bin 为叶子包装（L5-32） |
| 拼读 | 拼读 = Spell（appid 8080262605498742） | manifest appName=拼读；内部名 Spell，atom youdao-spell；原生模块 spell，JS 类 JSSpellProxy，业务类 YSpellManager；库 lib{jsapi,business}_spell.so；服务 falcon://8080262605498742/spell（L5-33） |
| 设置 | 设置 = Settings（appid 8080272425914438） | manifest appName=设置；Constant/常量表名 Settings；原生模块 settings，JS 类 JSSettingsProxy（44 方法），business 主类 YDICTMANAGER；库 lib{jsapi,business}_settings.so；C-041 配对 8080272425914438→Settings（L5-34） |
| 个人中心 | 个人中心 = UserCenter（appid 8080282263329158） | manifest appName=个人中心；常量表名 UserCenter；库 libjsapi_user_center.so / libbusiness_user_center.so；JSUserCenterProxy / YUserCenterManager（L5-35） |
| userCenter 服务 | userCenter（falcon://8080282263329158/userCenter） | 个人中心对外服务：3 命令（isLogin/queryUserInfo/logout）+ 9 事件 + 9 字段；外部客户端经 $service_proxy tokenSet→onConnected 连接（L5-35） |
| JSUserCenterProxy | JSUserCenterProxy | libjsapi_user_center.so 导出类，31 方法（8 动作 + 9 属性 + 12 回调 + 2 生命周期）（L5-35） |
| YUserCenterManager | YUserCenterManager | libbusiness_user_center.so 的 YUSERCENTER 业务类；导出 34 个去重 YUSERCENTER 符号，负责登录态/二维码/Cookie/HTTP（L5-35） |
| unloggedPage | unloggedPage（UserCenter/unloggedPage） | 个人中心未登录页；17 个桶含 UserCenter/unloggedPage 导航（L5-35） |
| 验证引导 | 验证引导 = Verify = youdao-verify（appid 8080282888534774） | manifest appName=验证引导；L5-00 category=GUIDE/system_app=true；app.js atom youdao-verify；JSAPI 模块 verify，类 JSVerifyProxy；库 libjsapi_verify.so / libbusiness_verify.so（L5-36） |
| verify 模块 | verify（JSAPI 模块名） | libjsapi_verify.so 经 custom_init_jsapis 注册的 QuickJS C 模块，类 JSVerifyProxy；暴露 startVerify/startMockVerify/unloginPageBackButtonClicked，信号 verifyStateChanged(int)（L5-36） |
| 喜马拉雅少儿 | 喜马拉雅少儿 = XMLY（appid 8080292001695606） | manifest appName=喜马拉雅少儿（version 5.1.10）；baseInfo 内嵌内部名 XMLY；仅设备已安装槽 a/、无预设 .amr；安装期改名库 libjsapi_xmly_arm64-orange_20250609_111742_1071317784.so（L5-37） |
| xmlyNativeSDK / xmlyDownload / xmlyPlayer | xmlyNativeSDK / xmlyDownload / xmlyPlayer（三个 JS 可见模块名） | 喜马拉雅少儿 .so 内模块名字符串；4 个模块 init 符号（custom_init_jsapis + xm_download / xm_media_player / xm_mediaplayer_medialist）；代理类 XmJSMediaPlayerProxy（7）/ XmJSDownloadProxy（22）；逐一对应为推断（L5-37） |
| 历史记录 | 历史记录 = History = history（appid 8080292157485624） | manifest appName=历史记录；分类 HISTORY；原生模块名 history、JS 类 JSHistoryProxy；库 lib{jsapi,business}_history_*.so；对外服务 history（falcon://8080292157485624/history）；数据库 /userdisk/database/history.db 表 table_history；注意与各 app 自带「历史/最近搜索」页面区分，后者不是本 app（L5-38） |
| 环境分组口径 | prod / test / inner / corp / third-party/CDN | prod=*.youdao.com 无 test/inner/corp 标记；test=-test/-test2/.site/chat-dictpen/test-stream；inner=*.inner.youdao.com；corp=*.corp.youdao.com；third-party/CDN=ximalaya、netease/127.net CDN；以 L7-01 §1/§2 为准（L7-01） |
| YLogSpy | YLogSpy | 上报核心（非独立进程）：libyddal_business_core.so 的 YStartupModulePrivate::initLogSpy(@0x106318) 与 initLogSpyForLearningTrack(@0x106db0) 注册两个 tag；引擎在 libyddal_base_core.so（ILogSpyEntity，builder 16 方法，默认 interval=200 / sendTimeout=10000 / maxPacity=100）；队列满落缓存（L7-05） |
| rlogs | rlogs（YLogSpy tag） | YLogSpy 的日志上报 tag：端点 https://rlogs.youdao.com/ + rlog.php，缓存 /userdata/DictPenData/.logSpyCache_rlogs（L7-05） |
| learningTrack | learningTrack（YLogSpy tag） | YLogSpy 的学习记录上报 tag：端点 https://hd-learning-record-server{,-test}.youdao.com/ + event/report 与 event/batch/report；enableSign("hardware-listen-apollo", 值已脱敏)（L7-05） |
| api-monitor | api-monitor | 崩溃/日志 multipart 上报：YUploadAppLogModulePrivate::upload_crash_api_monitor(@0xe1d18) 8×cpr::Part POST https://dict.youdao.com/monitor/api-monitor；条目字段 system_crash/wifi/api 等（L7-05） |
| luna-nos | luna-nos | 上传端点 https://luna-nos.youdao.com/client/upload：upload_crash_dmp/uploadApplog；sign=StrUtils::toHex(key+dictpen+coco+ms) 为推断，值已脱敏（L7-05） |
| CTEI / YCteiReporter | CTEI（YCteiReporter） | YCteiReporter::report GET http://typdm.tydevice.com/，携带 CTEI/MAC/IP/LINK/FWVER/VER/DATE（L7-05） |
| ziplog4DictPen | ziplog4DictPen | YUploadAppLogModulePrivate::zipUploadDir 将 log/img/oid/oral/math 五类打包后 POST egg.youdao.com/.../ziplog4DictPen；9 字段查询串 sn/reportTime/salt/sign/zipType/softwareVersion/result/row/yid（L7-05） |
| sdk-log / YLogSpyGzipEntity | sdk-log（YLogSpyGzipEntity） | http://sdk-log.youdao.com/gz-log/dict_pen；YLogSpyGzipEntity::doGzipUpload 名义上由 build(tag,true) 实例化，但 rootfs_x 未检出该调用点（L7-05） |
| zlog 配置口径 | zlog 配置（oem 4 + usr 11 = 15） | 全树 zlog 配置 15 份（usr 11 + oem 4），与 l1_05_zlog_configs=15 一致；任务说明中的 4 份仅指 oem/YoudaoDictPen/output/configs 应用级配置，勿写成全树 4 份（L7-05） |
| $service_proxy | $service_proxy | falcon 跨 app 服务客户端代理；35/38 app 含 falcon://、34/38 含 $service_proxy；是否经 ServiceStack::startService 及运行期可达性未测（L8-01/L8-04） |
| execShell | JSGlobalProxy::execShell | libjsapi_export_core.so @0x8900c（524 B）→ YDALBASEAPI::YShell::exec（libyddal_base_core.so @0xcf948，648 B）→ popen(cmd,"r")+fread/pclose；miniapp 进程 uid=0，app 级权限门未知；与 JSystemInfoProxy 的 ADB 开关分列（L8-02） |
| YShell | YDALBASEAPI::YShell::exec | libyddal_base_core.so @0xcf948（648 B）；直接 popen(cmd,"r")+fread/pclose，未见额外命令包装（L8-02） |
| JSProcess | jq::JSProcess::exec | libfalcon @0x77e710（11,780 B）；openpty+fork+chdir+waitpid，无沙箱调用；jq 基础模块 process.exec，与 execShell 不同实现（L8-02） |
| JSPackageManager | JSPackageManager（pm） | libfalcon 包管理类；pm.installPackage/removePackage 入口先调 JSPackageManager::checkPermission()，为 0 走 Permission denied.；OnCtor 从 PackageInfo+0x108 布尔位写入 this+0x120（L8-01） |
| JSPackageManager::checkPermission | JSPackageManager::checkPermission | pm 安装/卸载门控（ldrb w0,[x0,#0x120]; ret 8 B）；该位语义与哪些 app 为 true 未知；勿与 falcon::JSAms::checkPermission 混用（L8-01） |
| falcon::JSAms::checkPermission | falcon::JSAms::checkPermission | libfalcon 导出（0x2eb090，884 B）；静态 BL/PLT 调用者为 0、无 permissionIds/权限串引用；不得据符号名认定 $am 有权限检查（L8-01） |
| permissionIds | permissionIds（SharedPreferences） | 跨 app 共享存储允许列表；仅见 get/setSharedJsonContent 引用与拒绝串 %s doesn't have the permission to access %s: %s；写入者/默认值/appid 绑定未知（L8-01） |
| ServiceStack | ServiceStack（libfalcon） | 跨 app 服务栈；ServiceStack::startService @0x5f8fc0 要求 Phone appid 8001729069392689 特例或 cfg.json 的 debugger.enable 与 debugger.debug_service 均为 true，否则 not authorized；startProvider 无对应门控（L8-01） |
| debugger.debug_service | /etc/miniapp/resources/cfg.json 的 debugger.debug_service | startService 第二道配置位；出厂与 live cfg 仅 debugger.enable=true、无 debug_service，JsonValue::bool_value 缺省 false → 静态判定拒绝（L8-01） |
| ubus / ubus.sock | ubus（ubusd / ubus.sock） | ubusd 监听 /var/run/ubus/ubus.sock（STREAM 0666 root:root）；31 个 yd_* 发送主题、4 个 uevent 接收主题；libubus 导出 ubus_register_acl 但未见 ACL 注册；live 2026-12-16 02:17 后异常见 C-039（L4-07/L8-01/L8-02/L8-04） |
| dbus | dbus（system bus） | /var/run/dbus/system_bus_socket 0777；dbus-daemon --system 以 uid 1000 运行；BlueZ（org.bluez）经 bt-manager 使用；配置 EXTERNAL 身份握手，policy 实际效果未审（L8-01/L8-04） |
| adbd | adbd（ADB 守护） | /usr/bin/adbd（133,832 B，0755，sha12 8ebfaf069bef）；无 /usr/bin/adb；默认关（/etc/init.d/.usb_config 仅 usb_mtp_en）；S98usbdevice 在 ADB_EN=on 时以 root 拉起；adbd_auth.sh 未见调用者（L8-02） |
| DbgCmdViews | DbgCmdViews | libfalcon 的调试命令组（captureFB/setDebugApp/setRenderConfig/setDebugService/capture 等）；是否即 miniapp TCP 9307 的处理器未经抓包/反编译确认（L8-04） |
| miniapp TCP 9307 | miniapp 9307（0.0.0.0:9307） | 原厂默认监听：miniapp（uid 0，fd61/inode 9254）全接口 TCP 9307；用途推断为调试服务，协议/鉴权/可达性未知（L8-04 NET-1） |
| remount_rw | remount_rw（debug.cfg） | /userdata/cfg/debug.cfg（112 B）键；=1 时 remount_diskpart 将 / 与 /oem 重挂 rw；save_core 控制 core dump 到 /userdisk/corefile（L8-04/L8-01） |
| CapData | CapData | /userdata/DictPenData/CapData；含 FailedOcr/FailedOcr_autoUpload/NotOidData；run* 启动建目录，CaptureFrame 用 NotOidData；FailedOcr_autoUpload 88 文件（2,125,168 B，86 yuyv + 2 bmp）是否为项目期产物未知，未读内容（X-01） |
| loginCookie | loginCookie（/userdata/cfg/loginCookie） | 设备实测 140 B、2 行；与 libbusiness_user_center 串 /userdata/DictPenData/logincookie（该路径实测不存在）区分（X-01/L7-04） |
| ota_mgr | ota_mgr | root 常驻 OTA 守护（47,336 B，sha12 f66d73eb37ba）；S50launcher/guardian_run 拉起 runOtaMgr→ota_mgr；ubus 主题 yd_ota_mgr.control；动作表 15 项（id 0–13、15；id 14 缺失），table@VA 0x1b0c0、dispatch 0x6d28、response 0x57c4（X-02） |
| update_engine | update_engine（/tmp/install_ota/update_engine） | 102,024 B，sha12 f74a0a30c138；由 ota_download 以 ab_update 或 recovery 参数拉起，写 misc/分区；导入 84 符号，crypto 相关仅 MD5_Final/MD5_Init/MD5_Update，无 RSA/ECDSA/SHA/EVP；含串 md5 : not support sign image.（X-02） |
| ADUPS | ADUPS（libdmgr.so.1） | OTA 云端客户端：18 条 FOTA/keepAlive URL + 2 条 statisticsData URL + 主机字面量 iotapi.abupdate.com；v2 /register/<productId> 与 /product/<productId>/<token>/ota/checkVersion 实测明文 HTTP:80；sign 算法（create_signature_data）未反汇编到寄存器级（X-02） |
| ota_pkg_status | ota_pkg_status | ota_shm_data +0x09（u8）；0=空闲；非 0 时电源脚本阻止休眠/关机（X-02/L0-09） |
| ota_dl_status | ota_dl_status | ota_shm_data +0x0b（u8）；recovery=2、avb_update=1（X-02） |
| prog（ota_mgr 响应进度键） | prog | ota_mgr 响应中的进度键名，非 progress（X-02） |
| check_download_file_md5 | check_download_file_md5 | ota_mgr 内部函数/日志标签（恰 25 字符）；不是凭据，也不是控制动作；用于纠正 L7-04 0x9046 的 <REDACTED-CRED len=25> 误标（X-02） |
| iotapi.abupdate.com | iotapi.abupdate.com | ADUPS v2 生产主机；实测明文 HTTP:80（/register/<productId>、/product/<productId>/<token>/ota/checkVersion）；L7-04 原端点表未列（X-02） |
| ota_shm_data | ota_shm_data | /userdata/cfg/ota_shm_data（8192 B）：+0x09 ota_pkg_status、+0x0a 阶段字节（语义未知）、+0x0b ota_dl_status、+0x0c float 下载进度、+0x10 float 安装进度、+0x1c 版本串、+0x2c md5 串（X-02/L2-07） |
| ResourceManager | ResourceManager | 资源可下载更新的执行者（推断；/usr/bin/ResourceManager 206,944 B aarch64 PIE，25 NEEDED）。串含 hw-package-manager 生产/测试端点、/front/getPackageList 与 getPackageInfoArray、包分片字段 package_*/part_list/order/url/md5/byte_size、isonline、inner_version、resourceClass/resourcePath、remount rw/ro /uresource、落点 /userdisk/uresource/ 与 /oem/.../localdict/localsound；live 日志 Idle→CheckUpdate→getOnlineResourceInfoList→No update requirement→Idle；uresource mtime 见 2026-02-24 批量 56 文件 + 4 次补丁（X-03） |
| hw-package-manager | hw-package-manager | 包管理端点主机 hw-package-manager.youdao.com（生产/测试两份，路径 /package）；ResourceManager 串还含 /front/getPackageList、/front/getPackageInfoArray；不是独立进程名（X-03） |
| best2002 / BES2600 | BES2600（best2002 固件前缀） | Wi-Fi/BT 芯片 BES2600：SDIO vendor 0xbe57、device 0x2002，驱动 bes2600.ko→bes2600_wlan，参数 no_dpd=1、fw_type=0；best2002_fw_sdio.bin 为实际加载固件；三变体 best2002_fw_boot_sdio.bin、best2002_fw_sdio_btrf.bin、best2002_fw_sdio_nosignal.bin 未加载（X-05） |
| hynitron / cst3240 | hynitron（cst3240 触摸） | 触摸驱动 hynitron_touch.ko：内嵌 10 个 cst*_fw OBJECT 合计 175,160 B（含 cst3240_fw 16,352 B），无 request_firmware 串与外部固件文件；boot dmesg chip 0x3240/project 0x530c/fw 0x1000007/checksum 0xdb326876 → 校验和相等 → update_judge fail,no need to update firmware；hynfwupdate 未暴露，仅 /sys/kernel/touchscreen/tp_suspend（X-05） |
| AW883xx | AW883xx | Awinic AW883xx 智能 PA：usr/lib/firmware/aw883xx_acf.bin 56,147 B（Awinic/AW88394）在盘；load_module.sh:60 insmod snd-soc-aw883xx.ko，但该 .ko 属 17 个缺失模块之一；live 无 /sys/module/snd_soc_aw883xx、kallsyms aw883=0；本机仅 RK817 codec 在用，按孤儿固件登记（X-05） |
| AW8680X | AW8680X | Awinic 压力/压感 AFE：三固件 aw8680x_flash_app.bin 18,876 B、aw8680x_flash_boot.bin 3,640 B、aw8680x_sram.bin 3,032 B（合计 25,548 B）；hal-press 串指向 i2c 0-005c 的 aw8680x_sensor；本机无 i2c 0-005c、无驱动、kallsyms aw8680=0、firmware_class path 为空 → 未加载（X-05） |
| mdev | mdev | busybox mdev：本机热插拔真实执行者（非 udev）；S01systeminit 在约 0.92 s 设 /proc/sys/kernel/hotplug=/sbin/mdev 并执行 mdev -s；/etc/mdev.conf 190 B、0666、3 条规则；live /dev/input/event0..9 与 /dev/bes2600 均 0666；udevd 未运行，31 个 udev .rules 休眠（X-06） |
| check_user_space.sh | /usr/bin/check_user_space.sh | 由 S99crond 以 root 每 2 分钟（*/2）执行；/userdata 使用率 >90%（Dictpen2.0 为 50%）时批量删/截断 core、kernel_panic*、applog、CapData（X-06） |
| watch_ntpd.sh | watch_ntpd.sh | NTP 轮询脚本（S49ntp 调用）：WATCH_SECONDS=480；无 ntpd 且 ping 成功，或 wlan0 无 IP 时触发 ntpd -gq；无常驻 ntpd（X-06） |
| S99crond | /etc/init.d/S99crond | sha12 a1daf6cae717：写 2 行 crontab（*/2 check_user_space.sh、*/1 hwclock -w）并启动 busybox crond；/var/spool 为 ../tmp 软链；crontab /var/spool/cron/crontabs/root 0600、106 B（X-06） |
| IQ JSON | IQ JSON（/etc/iqfiles） | 14 个摄像头 3A 调参 JSON（5,363,854 B，非固件），顶层 7 键 sensor_calib/module_calib/main_scene/main_scene_len/uapi/uapi_len/sys_static_cfg；与两路 sensor 同名 4 个（sc2356 三变体 + gc05a2）；librkaiq.so 命名模板 %s_%s_%s.json，DT module/lens=default → 推断加载 sc2356_default_default.json 与 gc05a2_default_default.json（无运行日志确证）（X-05） |
| Buildroot rk3562_orange_defconfig | Buildroot rk3562_orange_defconfig | 产品 rootfs 用户态 Buildroot 主线：Buildroot 2021.11（buildroot 串 ab3d153740；GCC 11.3.0 工具链串 -g2da3584d01），defconfig rockchip_rk3562_orange_defconfig；29 个 ELF 为 GCC 11.3.0；与 os-release 及 rootfs manifest.xml（196 project/195 revision）交叉吻合（X-04/C7） |
| Orange_Package | Orange_Package | 产品构建根最后一段：<build-root>/workspace/Orange_Package/…；50/1,068 个 ELF、265 次命中（25 产品自有 + 25 Buildroot 用户态）；推断用户态同树编出；非设备运行路径（X-04） |
| PMS | PMS（libfalcon IotPackageManager） | libfalcon 内 JQuick::IotPackageManager 及安装/校验链的简称（日志前缀 [PMS]）；verifyAmrContent@0x620b00 按 cert 逐条查存在/size/md5，processArchLibs@0x620300 做 archLibs→temps→libs 重排；不引用 etc/pubkey.pem；未见非对称验签（L4-06） |
| <build-root> | <build-root> | 构建路径掩码 token，指产品构建根（如 <build-root>/workspace/Orange_Package/…）；不记录真实主机路径；与 <buildroot-out>、<ci-root> 同属掩码写法（X-04） |
| FIT signature 节点 has_value=false | has_value=false（FIT signature 节点） | 5/5 个 FIT（boot_a/b、uboot_a/b、recovery）configurations 均带 signature 子节点（algo=sha256,rsa2048、key-name-hint=dev；boot/recovery 另带 padding=pss），但均无 value（has_value=false），即「带签名模板未签值」；U-Boot 是否强制验签未证（X-04） |
| repo manifest | repo manifest（rootfs manifest.xml） | rootfs 内 manifest.xml 的 repo 清单：196 project、195 个不同 revision；136 项 upstream 指向 dictpen_release_4.8.6、1 项 4.8.7；用于与 os-release/构建串交叉（X-04） |
| build-id 重复组 | build-id 重复组 | .note.gnu.build-id 唯一重复值 7a71567a4cfb…：oem/YoudaoDictPen/output/libs/librknnrt.so（4,892,776 B）与 usr/lib/librknnrt.so（4,892,656 B）；同 build-id 但字节/sha256 不同（差 120 B），实际加载哪份未知（X-04） |
| best2002_fw_sdio.bin | best2002_fw_sdio.bin | BES2600 实际加载固件：usr/lib/firmware/best2002_fw_sdio.bin 250,076 B（sha256 4b56e7ad1483328c…），fw_type 0，版本串 Dec 30 2024 17:09:41 e333c3675；约 1.990 s 加载、2.195 s 下载成功；三变体未加载（X-05） |
| bes2600_factory.txt | bes2600_factory.txt | 运行时 TX 校准数据：/data/cfg/bes2600_factory.txt 600 B（sha256 72bd88cd…，0644），由 S40network 每次启动从 /dev/mmcblk0p3 偏移 20000 拷贝 600 B 生成；rootfs 模板 /usr/lib/firmware/bes2600_factory.txt 549 B（sha256 955e479bb5baf41c…）；字段语义未全确认（X-05） |
| bes2600_dpd_golden.bin | bes2600_dpd_golden.bin | 运行时 DPD 数据：/data/cfg/bes2600_dpd_golden.bin 16,384 B（0400，sha256 cdc3d97f…），与 /data/cfg/bes2600_dpd.bin 同哈希；与 /lib/firmware/bes2600_dpd.bin 模板（sha256 d184a2aa…）不同；runWpas 在 dpd_flag 存在时用 /userdata/cfg/bes2600_dpd.bin 覆盖；初始生成来源未定位（X-05） |
| cst3240_fw | cst3240_fw | hynitron_touch.ko 内嵌的触摸固件 OBJECT（16,352 B；10 个 cst*_fw 对象合计 175,160 B）；boot dmesg chip 0x3240/checksum 0xdb326876 与对象校验和相等 → 无需更新固件（X-05） |
| aw8680x_sensor | aw8680x_sensor | hal-press 串指向的未装配压力/压感 AFE 驱动名（/sys/bus/i2c/drivers/aw8680x_sensor/0-005c/…）；本机 i2c 无 0-005c、无该驱动、kallsyms aw8680=0；三固件未加载（X-05） |
| 安装期 .so 重链接（install-time relink） | 安装期 .so 重链接（install-time relink） | 小程序安装后 .so 被摊平到 libs/、加 _<hash> 后缀并改写 SONAME/NEEDED/RUNPATH、体积增大的现象；机制归因 processArchLibs 为推断，生成式未知；包内 cert 仍记原路径（C4/C-004） |
