// L6-08 evidence builder: writes 01_config_inventory.tsv, 06_model_config_summary.json, manifest.json
// All paths are derived from __dirname (no absolute host paths).
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const dir = path.resolve(__dirname, '..');
const bucket = 'L6-08';
const rows = [
  ['oem/YoudaoDictPen/output/ocr/rk3562.cfg','1030','d5e42df54b7e76de83b9b7696ebddafc0179fd84e49f3a4da1865b4688525f47','libyocr.so; libYoudaoStitch.so','OCR 路由：7 键 12 个互异 .rknn 名 = 在盘 10 + 不在盘 2（ocr_model_standard）'],
  ['oem/YoudaoDictPen/output/asr/conf.json','2302','1e210e300889329ae3b009cc1aaadc2bcfe8ecb44fbdde0b3c7573bea71ddaa0','libyasr2.so; SoundRecord 日志 Start LoadConf','ASR：system.am_thread_num=3；models[0]=wenet-quant-12elayers/pipeline；options 38 项'],
  ['oem/YoudaoDictPen/output/tts/Fontsyd/model/conf.json','8647','a45577518f005eedd979d759d3ce5e087abae99868e98242960f586ecdb5fffb','libytts.so; SoundPlayer 串 /oem/.../tts/Fontsyd/model','TTS：system.model_description=v1.0.11_3562；models[] 6 音色 × 5 路径 = 30 rknn；options 20 项'],
  ['oem/YoudaoDictPen/output/vhuman/conf.json','2294','b11df4bb854040beb38043c78598b2ba27605380fb39e12637217863007f44d6','libvhumanoffline.so; libjsapi_export.so 串 /oem/.../vhuman','vhuman：models[0]（ASR 同构，22 options）+ video_stage 10 + rtmp_stage 6'],
  ['oem/YoudaoDictPen/output/nmt/transformer_c2e/model.cfg','341','555e58a823191c5226d00cdeba3797f0e236abd8ac27c8b41f60dbe896f8d86c','无 ELF 字面命中 transformer_c2e；libyddal_base_nmt.so 串 /oem/.../nmt/（目录名推断拼接）','Transformer NMT c2e：14 键（model-path/beam-width=1/version=20220322 等）'],
  ['oem/YoudaoDictPen/output/nmt/transformer_c2e/checklist','1307','36ad937f276e8b878c7c4b349074e85e3f737789a6e1eaed839c985c2292f16a','—','c2e md5 完整性清单（20 条，L6-02）'],
  ['oem/YoudaoDictPen/output/nmt/transformer_e2c/','no-cfg','-','—','e2c 仅 model.bin/model.dat/checklist，无 model.cfg（L6-02）'],
  ['oem/YoudaoDictPen/output/nmt/llmModel/model.cfg','64','72d64a4075952c0b49c5e2f6cee0bc27dfd86f4dd04215ba2c52aa8d88eed6a1','libmini-llm.so（/model.cfg；SimpleConfig::loadFile 见 L3-04）','LLM：model-path=model.npz；tokenizer-path=tokenizer.txt；num-threads=8'],
  ['oem/YoudaoDictPen/output/nmt/llmModel/tokenizer.txt','2029087','b709b23575b3ade39f7cd9e5b02c9d45ccd79882495ac1a3b555e2adec9598f1','libmini-llm.so（tokenizer-path 推断）','216,730 行 = 4 头 + 108,968 词表 + 107,758 merges（L6-01）'],
  ['oem/YoudaoDictPen/output/configs/zlog_miniapp.conf','394','9762bdd59ae8972f1f2b420b70cd92d6047ad59b18ebba80f7b5576891a536b8','libfalcon.so; libyddal_business_core.so','zlog：kernel-format 文本，strict init=true；WARN→syslog+stdout'],
  ['oem/YoudaoDictPen/output/configs/zlog_soundplayer.conf','398','234c2dea2b26e0085d7669a980a0c3db9355cafdc6c1d207bdff59af6d89c2fb','SoundPlayer','zlog（SoundPlayer）'],
  ['oem/YoudaoDictPen/output/configs/zlog_soundrecord.conf','398','b52abbaeff26be947cf9354ef6970f65e7d0f7f5322ed851bd66447bfbbdcabd','SoundRecord','zlog（SoundRecord）'],
  ['oem/YoudaoDictPen/output/configs/zlog_resourcemanager.conf','402','aa26561cd5465db946b6804dddb6927bf3d2d6712b20d2812e474e18fa41b378','ResourceManager','zlog（ResourceManager）'],
  ['oem/YoudaoDictPen/output/configs/yd_dbus_session.conf','645','54861d0dfa32847fcad882237caba57b64cfe2008f7bd0ab02e0aa81beeec6c0','未在扫描的 670 ELF 或 etc/usr 脚本串中命中引用','D-Bus session bus 配置（listen unix:tmpdir=/tmp；宽松 policy）；使用方未知'],
  ['oem/YoudaoDictPen/output/configs/poemrecite/poemrecite.json','87','98cec8c5a72c6bc5e67deb7f8b252aa01899216a22ca6e2e88620808caedab5a','SoundRecord','仅 appKey/appSecret 两键；值已 [REDACTED]'],
  ['oem/YoudaoDictPen/output/configs/speechasr/speechasr.json','79','1eb60e3bb7204e8fae416e44c9d42fcac6381f5ceab4e6b395d34b9747fe4b6a','SoundRecord','仅 appKey/appSecret 两键；值已 [REDACTED]'],
  ['oem/YoudaoDictPen/output/configs/bf.bin','192','706fbccc5de8377feede9d0cf9eadddc279f148960d96e4082814148327588d7','libyddal_adapter.so（精确路径串）','192 B 混淆二进制；单字节 XOR 明文未解'],
  ['oem/YoudaoDictPen/output/configs/youdao_afe_lim.bin','160','8451e483b2f096b80f4dd6c7b7fa4dfbe5bf338a101c4b4bd1bd252016860368','libyddal_adapter.so（精确路径串）','160 B 混淆二进制；AFE 限幅配置（语义推断）'],
  ['oem/YoudaoDictPen/output/configs/audiogain/youdao_player_lim.bin','115','f6a5f4f22492c011866f81d9b49451d6fe37d9023bea2781cdd69789976329e1','SoundPlayer（精确路径串）','115 B 混淆二进制；播放增益限幅配置（语义推断）'],
  ['etc/miniapp/resources/cfg.json','734','ab2a55442e73a8a237eb43bb262772d7804a36cde37a1b58091fe58e9ccbeb22','libfalcon.so（精确路径串）','miniapp 运行配置：screen 960x266/direction 270、fb0、debugger/crash_report enable、cache 容量'],
  ['etc/miniapp/resources/env.json','4','d914176fd50bd7f565700006a31aa97b79d3ad17cee20c8e5ff2061d5cb74817','未命中','内容为 {}'],
  ['etc/miniapp/resources/local_packages.json','567','3f92fd415e5ae1e109ce8e37169eab408a9d6c0f5727d84ec929b4e7d14ad8c2','libfalcon.so（精确路径串）','version 4.8.7；PackageList 2 项（桌面/查词翻译）'],
  ['oem/secondary/etc/miniapp/resources/local_packages.json','8594','df95109dd22dde5a9562c7d25d82c4e9805159302801256f777b992ede7987c0','libfalcon.so（精确路径串）','secondary 预设包清单（8,594 B；与 primary 分域）'],
  ['etc/miniapp/resources/local_deviceinfo.json','92','fc8dafb84305b178862d2998168a0d344b7dbf756973809d6465a76786cdb3ac','未命中','4 键 product_key/product_secret/device_name/device_secret 均为空串'],
  ['oem/YoudaoDictPen/output/localdict（→/userdisk/uresource/localdict）','n/a','n/a','libyddal_base_dict.so（路径由调用方传入）; libytts.so 串 .../localdict/tts.bin','无 conf 文件；117 项词典数据 + tts.bin（127 B，live sha 759608…）；patchV2.bin 由 libyddal_base_nmt.so 串命'],
  ['(missing) oem/YoudaoDictPen/output/configs/soundeffect/se_speaker_mode.conf','absent','-','SoundPlayer 字符串精确路径','快照与 inventory 无 soundeffect/（0 命中）；运行期是否存在未知']
];
let tsv = 'path\tbytes\tsha256\treferenced_by\tnote\n';
for (const r of rows) tsv += r.join('\t') + '\n';
fs.writeFileSync(path.join(dir, '01_config_inventory.tsv'), tsv, 'utf8');
const summary = {
  bucket, snapshot: 'SNAP-2026-12-15', generated_at: '2026-12-15',
  scope_note: '跨模型配置与调用链汇总；字段细节以 L6-01..07 卡为准；进程/线程为本次只读 /proc 采样（非推理样例）',
  layers: ['app/JS', 'JSAPI .so', 'libyddal', 'engine .so', 'runtime', 'hardware/process'],
  npu: { driver: 'rknpu 0.9.1 (L0-01)', device_nodes: ['/dev/dri/card1', '/dev/dri/renderD129'], opp_hz: [300000000,400000000,500000000,600000000,700000000,800000000], runtime_map_copy: 'oem/YoudaoDictPen/output/libs/librknnrt.so (observed in miniapp and SoundPlayer maps)', usr_lib_copy: 'usr/lib/librknnrt.so (not mapped by these two processes in this sample)' },
  engines: [
    { id:'OCR', model_dir:'oem/YoudaoDictPen/output/ocr', conf:['oem/YoudaoDictPen/output/ocr/rk3562.cfg'], loader_strings:['libyocr.so','libYoudaoStitch.so'], engine:'libyocr.so', wrapper:'libYoudaoStitch.so (imports yocr_*; no DT_NEEDED)', upstream:['libyddal_business_core.so -> libYoudaoStitch.so -> libyocr.so','libjsapi_export_core.so NEEDED libyocr.so (no direct import, L3-04)'], process:'miniapp', rknn:'yes (libyocr.so NEEDED librknnrt.so)', threads:'not verified', models:'10 *.rknn.encrypt on disk; cfg lists 12 names (2 absent); labels label.skq.23377/23500' },
    { id:'ASR', model_dir:'oem/YoudaoDictPen/output/asr', conf:['oem/YoudaoDictPen/output/asr/conf.json'], loader_strings:['libyasr2.so'], engine:'libyasr2.so', wrapper:null, upstream:['JSSpeechProxy (libjsapi_record.so, record-service app) -> YSpeechModule/YRecordCenter -> common_soundrecord -> YShmSync/ubus -> SoundRecord process','SoundRecord imports 12 ydasroffline:: symbols (L3-04)'], process:'SoundRecord', rknn:'no (no librknnrt DT_NEEDED; not mapped in SoundRecord; uses libgomp + ncnn cnnblock)', threads:'conf system.am_thread_num=3; log shows decode_thread_func (L6-03)', models:'model-weight.npz (293 npy), cnnblock/model.param+model.model, words.txt, 4gram.bin; TLG.fst/hotwords.txt/homophone TSV absent' },
    { id:'TTS', model_dir:'oem/YoudaoDictPen/output/tts/Fontsyd/model', conf:['oem/YoudaoDictPen/output/tts/Fontsyd/model/conf.json'], loader_strings:['libytts.so','SoundPlayer'], engine:'libytts.so', wrapper:null, upstream:['JSSoundPlayerProxy.playTts (libjsapi_export_core.so) -> YDALAPI::YSoundPlayerModule -> common_soundplayer -> YShmSync + ubus -> SoundPlayer process (L3-03/L4-01)','SoundPlayer imports tts_preInit/tts_init/push_text/tts_get_wave/synth_stop/tts_release (L3-04)'], process:'SoundPlayer', rknn:'yes (libytts.so NEEDED librknnrt.so; SoundPlayer maps both)', threads:'conf options acoustic_thread=1, vocoder_thread=1; SoundPlayer runtime thread names include sp_read_shm/sp_data_monito', models:'6 voices x 5 rknn = 30 (all on disk); frontend 69 files; localdict/tts.bin 127 B live' },
    { id:'NMT-LLM', model_dir:'oem/YoudaoDictPen/output/nmt/llmModel', conf:['oem/YoudaoDictPen/output/nmt/llmModel/model.cfg'], loader_strings:['libmini-llm.so (/model.cfg)','libyddal_base_nmt.so (/oem/.../nmt/, /llmModel/)'], engine:'libmini-llm.so', wrapper:'libqwen2translate.so (NEEDED libmini-llm.so; imports 6 MiniLLM symbols per L3-04)', upstream:['JSGlobalProxy.translate (core, token hit) / localAiTrans -> libyddal_business_core.so -> libyddal_base_nmt.so -> libqwen2translate.so -> libmini-llm.so','libyddal_base_nmt.so also NEEDED libmini-nmt.so and libmini-llm.so directly'], process:'miniapp', rknn:'no (libmini-llm.so NEEDED only libstdc++/libm/libgcc_s/libc/ld; no librknnrt mapped in its DT_NEEDED chain)', threads:'conf num-threads=8 (whether applied unverified); libyddal_base_nmt has localTransThreadFunc', models:'model.npz 273,048,446 B / 628 npy (24 layers, hidden 1024, vocab 108,968, AWQ 4-bit); tokenizer.txt 2,029,087 B' },
    { id:'Transformer-NMT', model_dir:'oem/YoudaoDictPen/output/nmt/transformer_c2e', conf:['oem/YoudaoDictPen/output/nmt/transformer_c2e/model.cfg'], loader_strings:['no ELF literal transformer_c2e/transformer_e2c (0 hits)','libmini-nmt.so strings: model.npz/YBBENCI/trans.codec; libqwen2translate.so: model.dat/YBBENCI'], engine:'libmini-nmt.so; libqwen2translate.so', wrapper:'libyddal_base_nmt.so (YAsyncLocalTranslator)', upstream:['libyddal_base_nmt.so -> libmini-nmt.so (imports Init/Destroy/interrupt/updatePatch/TranslatorParas)','libyddal_base_nmt.so -> libqwen2translate.so (imports 5 symbols)'], process:'miniapp', rknn:'no DT_NEEDED (libmini-nmt NEEDED 5: z/m/gcc_s/c/ld); strings mention NPU model implementation but no rknnrt/rknn_init strings', threads:'libyddal_base_nmt.so exports YAsyncLocalTranslatorPrivate::localTransThreadFunc', models:'c2e 21 files (model.cfg 341 B + model-140000-qsh64.bin 53,283,520 B + vocabs/codec/lang_resource); e2c 3 files (no cfg)' },
    { id:'vhuman', model_dir:'oem/YoudaoDictPen/output/vhuman', conf:['oem/YoudaoDictPen/output/vhuman/conf.json'], loader_strings:['libvhumanoffline.so','libjsapi_export.so (/oem/.../vhuman)'], engine:'libvhumanoffline.so', wrapper:null, upstream:['libjsapi_export.so (secondary) vhuman_module_init_jsapis -> JSProxyVHuman -> imports 12 vhumanoffline:: symbols (L6-06/L3-04)'], process:'miniapp', rknn:'yes (libvhumanoffline.so NEEDED librknnrt.so + libgomp; miniapp maps both)', threads:'conf system.am_thread_num=3; rtmp_stage workers_num=2', models:'vhuman_96x96_fp16.rknn (24,769,639 B), model-weight-hash.npz (204 npy), frames_weight_h256_w256.npz (150 npy), cnnblock 2 files' },
    { id:'localdict', model_dir:'oem/YoudaoDictPen/output/localdict -> /userdisk/uresource/localdict', conf:[], loader_strings:['libyddal_base_dict.so (receives path; symbol-level)','libfuzzy_search.so','libytts.so (tts.bin)','libyddal_base_nmt.so (patchV2.bin string)'], engine:'libyddal_base_dict.so', wrapper:'libfuzzy_search.so', upstream:['libyddal_business_core.so (YDictQueryConnectionPrivate) -> libyddal_base_dict.so (YQueryDictEngine) -> libfuzzy_search.so','libyddal_base_nmt.so string /oem/.../localdict/patchV2.bin'], process:'miniapp (libyddal_base_dict + libfuzzy_search mapped); libfuzzy_search also mapped in SoundRecord/SoundPlayer', rknn:'no', threads:'not verified', models:'no conf; 117 data files (100 .dat + 6 numeric + 6 .verify + 5 other) + tts.bin 127 B; 4 samples decoded (XOR+zlib)' }
  ]
};
fs.writeFileSync(path.join(dir, '06_model_config_summary.json'), JSON.stringify(summary, null, 2), 'utf8');
// manifest: hash every file except manifest.json and temporary _raw_*
const desc = {
  '01_config_inventory.tsv':'26 个配置/数据入口：路径、字节、sha256、引用者（ELF/进程字符串）、要点',
  '02_config_contents.txt':'配置原文摘录：sha256 表、miniapp cfg/local_packages、4 份 zlog、yd_dbus_session、poemrecite/speechasr（凭据 [REDACTED]）、rk3562.cfg、两份 model.cfg、3 份 .bin 前 192 B hex、asr/tts/vhuman conf.json 全文',
  '03_elf_config_refs.txt':'670 个 ELF 扫描：36 个配置/模型/rknn 串的命中文件表 + 17 个关键 ELF 的 DT_NEEDED 过滤结果',
  '04_elf_config_strings.txt':'配置相关可打印串上下文（精确路径、构建源码路径已 [build-source-path-redacted]）',
  '05_pen_process_probe.txt':'笔上只读 /proc 采样：miniapp(260,47 线程)/SoundPlayer(366,10 线程)/SoundRecord(798,14 线程) 的线程名、映射引擎库、rknn 路径、SysV shm 7 段、/dev/shm 14 sem',
  '06_model_config_summary.json':'跨模型结构化汇总：7 引擎的 conf、加载者字符串、上游链、进程、rknn 依赖、线程/模型摘要 + NPU 运行时',
  'README.md':'证据包说明、口径、复现入口',
  'scripts/collect_configs.sh':'服务器只读采集配置原文与 sha256（argv 传 rootfs 根）',
  'scripts/probe_pen.sh':'笔只读 /proc 采样脚本（stdin sh -s）',
  'scripts/scan_config_refs.py':'服务器只读 ELF 配置串/DT_NEEDED 扫描',
  'scripts/scan_config_strings.py':'服务器只读 ELF 配置串上下文扫描',
  'scripts/normalize_evidence.js':'把原始采集输出脱敏/归一为公开证据',
  'scripts/build_evidence.js':'生成 01/06 与 manifest（__dirname 相对路径）'
};
function walk(d, base){ let out=[]; for(const n of fs.readdirSync(d)){ const p=path.join(d,n); if(p === path.join(dir,'manifest.json') || n.startsWith('_raw')) continue; const st=fs.statSync(p); if(st.isDirectory()) out=out.concat(walk(p, base)); else out.push(path.relative(base, p).split(path.sep).join('/')); } return out; }
const base = path.resolve(dir, '..', '..');
const files = walk(dir, base).sort();
const items = files.map(rel => { const buf = fs.readFileSync(path.join(base, rel)); const sha = crypto.createHash('sha256').update(buf).digest('hex'); const b = path.basename(rel); return { id: 'E-' + sha.slice(0,12), sha256: sha, size_bytes: buf.length, path: rel, description: desc[rel.replace(/^evidence\/L6-08\//,'')] || b, replay: /scripts\//.test(rel) ? 'replay' : 'recorded' }; });
const manifest = { bucket, title:'L6-08 configs与推理调用链', snapshot:'SNAP-2026-12-15', generated_at:'2026-12-15', tier:'Tier 1 公开脱敏摘录', note:'只读采集；不含模型权重、固件、凭据原值、设备 SN、本机/服务器主机地址与构建绝对路径；.bin 仅前 192 B hex；speechasr/poemrecite 凭据值已 [REDACTED]。Tier 0 原始物不入本仓库。', capture_method:'read-only ssh (server rootfs_x cat/sha256sum/python3) + pen stdin sh (/proc, /proc/sysvipc/shm, /dev/shm) + 交叉引用 L0-01/L3-03/L3-04/L4-07/L6-01..07', items };
fs.writeFileSync(path.join(dir, 'manifest.json'), JSON.stringify(manifest, null, 2), 'utf8');
console.log('items', items.length, 'manifest written');