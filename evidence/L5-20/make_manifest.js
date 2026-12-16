// make_manifest.js - build manifest.json for L5-20 (run: node make_manifest.js)
const fs=require('fs'),crypto=require('crypto'),path=require('path');
const dir=__dirname;
const order=[
 ['atom_tables.json','replay','57 个 js.bin 的 QuickJS atom 表（13,678 atom；宽 220 条/去重 121；凭据模式已掩码）'],
 ['depgraph.json','replay','依赖图：57 节点 / 242 条 ./X.js 边，入度/出度/根（19）'],
 ['elf_report.json','replay','两个 .so 的 ELF 头/section/NEEDED/dynsym 全量（readelf 2.42 + c++filt；RPATH 值不导出）'],
 ['app_audit.txt','replay','预设包 manifest/cert/文件清单对账（cert 807/807 一致）'],
 ['pages.json','replay','app.js.bin pages 表 14 项与入口文件映射'],
 ['ui_strings.json','replay','220 条 UTF-16LE 宽 atom（去重 121）按模块'],
 ['img_audit.json','replay','743 images + 5 assets 与 atom 引用对账（706/743 图片被引用，0 缺失）'],
 ['kw_matrix.txt','replay','93 个关键词→模块矩阵'],
 ['stats.json','replay','汇总计数与哈希（含 module_summary）'],
 ['stats_extra.json','replay','派生计数：页面入口 atom 占比、assets 完整引用、hiEcho 桥 atom 分布、根因'],
 ['jsapi_methods.json','replay','JSHiEchoProxy / JSHttpProxy 方法分类与 plain 导出（custom_init_jsapis 等）'],
 ['business_classes.json','replay','libbusiness_hiecho.so 导出符号按类汇总与方法名（YHIECHO 28 / YDALBASEAPI 16）'],
 ['so_strings_filtered.txt','replay','两个 .so 的 URL/SQL/路径/文件名/模块桥提示（构建路径行已去除）'],
 ['so_strings_probe.json','replay','两个 .so 的 URL、绝对路径与协议关键词字符串（已过滤构建路径）'],
 ['so_path_context.json','replay','端点/URL 邻近 ±700B 字符串上下文（凭据已掩码）'],
 ['so_strings_all_libbusiness_hiecho.txt','replay','libbusiness 可读字符串（去 mangled；构建路径行已去除；凭据已掩码）'],
 ['so_strings_all_libjsapi_hiecho.txt','replay','libjsapi 可读字符串（去 mangled；凭据已掩码）'],
 ['device_probe.txt','recorded','设备只读探针：安装树/文件计数/so 大小/manifest 与 app.js md5/进程 maps'],
 ['README.md','replay','方法、复现命令、关键结论、脱敏与限制'],
 ['analyze_app.py','replay','静态解剖脚本（manifest/atom/依赖图/pages/资源/关键词矩阵）'],
 ['srv_zip_inspect.py','replay','服务器只读 ZIP 结构/manifest 检查脚本'],
 ['srv_zip_inspect.out','replay','ZIP 结构/manifest 检查输出（809 成员、cert 807、0 失配）'],
 ['srv_unpack.py','replay','服务器临时目录解包脚本（解包树不入库）'],
 ['srv_elf_analyze.py','replay','服务器端 ELF/dynsym/JS API/字符串采集脚本'],
 ['decode_elf_payload.js','replay','解码 base64 ELF 载荷为 elf_report/jsapi_methods/business_classes/strings'],
 ['srv_so_strings_probe.py','replay','服务器端 .so URL/路径/协议字符串采集脚本'],
 ['srv_so_ctx_probe.py','replay','服务器端端点/URL 邻近字符串采集脚本'],
 ['srv_so_allstrings.py','replay','服务器端两个 .so 可读字符串采集脚本'],
 ['decode_str_payload.js','replay','解码字符串与路径上下文载荷为 so_strings_probe.json / so_path_context.json'],
 ['decode_all.js','replay','解码可读字符串载荷为 so_strings_all_*.txt'],
 ['post_stats.js','replay','派生计数脚本（__dirname）→ stats_extra.json'],
 ['redact_evidence.js','replay','证据脱敏脚本（长混合串/@# 令牌/构建路径行）'],
 ['device_probe.sh','replay','设备只读探针脚本（ssh sh -s stdin）'],
 ['make_manifest.js','replay','生成本 manifest（E 编号 = sha256[:12]，路径用 __dirname）'],
];
const entries=[]; let i=1;
for(const [file,mode,desc] of order){
 const p=path.join(dir,file); const b=fs.readFileSync(p); const sha=crypto.createHash('sha256').update(b).digest('hex');
 entries.push({alias:'L5-20#'+i, eid:'E-'+sha.slice(0,12), file, bytes:b.length, sha256:sha, tier:'Tier 1', mode, desc}); i++;
}
const man={bucket:'L5-20',title:'HiEcho',rubric:'A',snapshot:'SNAP-2026-12-15',generated:'2026-12-16',
 source:{appid:'8001712908385557', app_name:'Hi Echo', version:'2.8.10', preset_amr:'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001712908385557.amr', amr_sha256:'a1c1df1f61c09a272d810b0632e727cde8458a895159bd4251c7dffb0b40d346', amr_bytes:177054107, unpacked_dir_hint:'rootfs_x 预设包（服务器临时工作目录解包，未复制进公开仓库）', device_installed:'/userdisk/secondary/miniapp/data/mini_app/pkg/8001712908385557/b/ (v2.8.10, readonly probe)'},
 redaction:['JS atom：24+ hex / 20+ 混合字母数字掩码','.so：不导出含构建路径的行；长随机凭据串与 @/# 令牌置 [REDACTED]；rpath 值不入库','设备探针只记计数/大小/hash，不导出文件名列表、无 SN','脚本路径用 __dirname；无本机绝对路径/无内网 IP/无凭据值'],
 entries};
fs.writeFileSync(path.join(dir,'manifest.json'), JSON.stringify(man,null,1),'utf8');
console.log('entries',entries.length); for(const e of entries) console.log(e.alias,e.eid,e.file,e.bytes);