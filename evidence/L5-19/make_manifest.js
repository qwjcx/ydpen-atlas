const fs=require('fs'),crypto=require('crypto'),path=require('path');
const dir=__dirname;
const order=[
 ['atom_tables.json','replay','168 个 js.bin 的 QuickJS atom 表（34,610 atom；宽 1,194 条/去重 1,049；凭据 atom 已掩码）'],
 ['depgraph.json','replay','依赖图：168 节点 / 849 条 ./X.js 边，入度/出度/根（17）'],
 ['elf_report.json','replay','两个 .so 的 ELF 头/section/NEEDED/dynsym 全量（readelf 2.42 + c++filt；RPATH 值不导出）'],
 ['app_audit.txt','replay','预设包 manifest/cert/文件清单对账（2,625/2,625 一致）'],
 ['pages.json','replay','app.js.bin pages 表 16 项与入口文件映射'],
 ['ui_strings.json','replay','1,194 条 UTF-16LE 宽 atom（去重 1,049）按模块'],
 ['img_audit.json','replay','1,970 images + 485 assets 与 atom 引用对账'],
 ['kw_matrix.txt','replay','77 个关键词→模块矩阵'],
 ['stats.json','replay','汇总计数与哈希'],
 ['jsapi_methods.json','replay','JSLittlePProxy 方法分类：4 JS 可调 / 11 内部回调 + plain 导出'],
 ['business_classes.json','replay','libbusiness_littlep.so 导出符号按类汇总与方法名'],
 ['so_strings_filtered.txt','replay','两个 .so 的 URL/SQL/路径/文件名/模块桥提示（已去构建路径）'],
 ['so_strings_probe.json','replay','两个 .so 的 URL、绝对路径与协议关键词字符串（已过滤构建路径）'],
 ['so_path_context.json','replay','7 条端点路径邻近 ±900B 字符串上下文（凭据已掩码）'],
 ['device_probe.txt','recorded','设备只读探针 1：pkg 目录/安装树/进程 maps（SN 文件名已去除）'],
 ['device_probe2.txt','recorded','设备只读探针 2：b/ 树计数、manifest md5、.so sha256、data 汇总'],
 ['installed_vs_preset.json','replay','预设 vs 设备 .so 对比（大小/符号集/NEEDED/SONAME/RPATH→RUNPATH）'],
 ['installed_manifest_compare.txt','replay','预设 2.8.10 vs 设备 2.8.11 manifest/cert 差异（+20/-18/~8）'],
 ['preset_business_elf.json','replay','elf_lite 解析的预设 libbusiness_littlep.so（section/dynsym，RPATH 已脱敏）'],
 ['preset_jsapi_elf.json','replay','elf_lite 解析的预设 libjsapi_littlep.so（section/dynsym，RPATH 已脱敏）'],
 ['inst_business_elf.json','replay','elf_lite 解析的设备 libbusiness_littlep_974791622.so'],
 ['inst_jsapi_elf.json','replay','elf_lite 解析的设备 libjsapi_littlep_974791622.so'],
 ['analyze_app.py','replay','静态解剖脚本（manifest/atom/依赖图/pages/资源/矩阵）'],
 ['srv_zip_inspect.py','replay','服务器只读 ZIP 结构/manifest 检查脚本'],
 ['srv_zip_inspect.out','replay','ZIP 结构/manifest 检查输出（2,627 成员、cert 2,625）'],
 ['srv_elf_analyze.py','replay','服务器端 ELF/dynsym/JS API/字符串采集脚本'],
 ['decode_elf_payload.py','replay','解码 base64 ELF 载荷为 elf_report/jsapi_methods/business_classes/strings'],
 ['srv_so_strings_probe.py','replay','服务器端 .so URL/路径/协议字符串采集脚本'],
 ['decode_str_payload.py','replay','解码字符串载荷为 so_strings_probe.json'],
 ['srv_so_ctx_probe.py','replay','服务器端端点路径邻近字符串采集脚本'],
 ['decode_ctx_payload.py','replay','解码路径上下文载荷为 so_path_context.json'],
 ['compare_manifests.py','replay','2.8.10 vs 2.8.11 manifest/cert 对比脚本'],
 ['elf_lite.py','replay','纯 Python ELF64 解析器（section/dynamic/dynsym）'],
 ['compare_inst_elf.py','replay','预设 vs 设备 ELF 对比脚本'],
 ['installed_vs_preset.py','replay','生成 installed_vs_preset.json 的汇总脚本'],
 ['device_probe_phase1.sh','replay','设备只读探针脚本 1（ssh sh -s stdin）'],
 ['device_probe_phase2.sh','replay','设备只读探针脚本 2（b/ 树与 .so 哈希）'],
 ['redact_evidence.py','replay','证据脱敏脚本（凭据 atom/构建路径/SN 文件名/凭据模式）'],
 ['README.md','replay','方法、复现命令、关键结论、脱敏与限制'],
 ['make_manifest.js','replay','生成本 manifest（E 编号 = sha256[:12]，路径用 __dirname）'],
 ['asset_breakdown.py','replay','资源分布重算脚本（按 top/ext 与 assets 子目录）'],
 ['asset_breakdown.txt','replay','资源分布重算输出（assets 子目录计数/字节；音频与 GIF 清单）'],
];
const entries=[]; let i=1;
for(const [file,mode,desc] of order){
  const p=path.join(dir,file); const b=fs.readFileSync(p); const sha=crypto.createHash('sha256').update(b).digest('hex');
  entries.push({alias:'L5-19#'+i, eid:'E-'+sha.slice(0,12), file, bytes:b.length, sha256:sha, tier:'Tier 1', mode, desc}); i++;
}
const man={bucket:'L5-19',title:'小P老师',rubric:'A',snapshot:'SNAP-2026-12-15',generated:'2026-12-16',
 source:{appid:'8001707294117702', app_name:'小P老师', version:'2.8.10', preset_amr:'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001707294117702.amr', amr_sha256:'e5a9686659f4f553b9454eeffc85bd729a5ba78645385d23b844bf4c8dc883fe', amr_bytes:82771797, unpacked_dir_hint:'rootfs_x 预设包（临时工作目录解包，未复制进公开仓库）', device_installed:'/userdisk/secondary/miniapp/data/mini_app/pkg/8001707294117702/b/ (v2.8.11, readonly probe)'},
 redaction:['JS atom：24+ hex / 20+ 混合字母数字掩码；dictpen_keyid/secretKey 值 atom 置 [REDACTED]','.so：不导出含构建路径的行；rpath/runpath 值替换为 <build-path-redacted>','设备探针：含完整 SN 的相机文件名行已删除；无本机绝对路径/无内网 IP/无凭据值','every manifest path is relative to this directory (__dirname)'],
 entries};
fs.writeFileSync(path.join(dir,'manifest.json'), JSON.stringify(man,null,1),'utf8');
console.log('entries',entries.length); for(const e of entries) console.log(e.alias,e.eid,e.file,e.bytes);


