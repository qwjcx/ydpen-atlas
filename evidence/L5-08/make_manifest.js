#!/usr/bin/env node
// make_manifest.js — 为本目录所有文件（除 manifest.json）生成内容寻址条目 L5-08#n / E-<sha256[:12]>
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const d=__dirname;
const desc={
 'amr_analysis.json':'replay',
 'summary.json':'replay',
 'depgraph.txt':'replay',
 'kw_matrix.txt':'replay',
 'audit.txt':'replay',
 'cert_map.json':'replay',
 'verify_installed.json':'replay',
 'pen_probe.txt':'recorded',
 'platform_jsapi.json':'replay',
 'platform_ime_probe.txt':'replay',
 'sensitive_scan.txt':'replay',
 'log_marker_counts.txt':'recorded',
 'README.md':'replay',
};
const order=['amr_analysis.json','summary.json','depgraph.txt','kw_matrix.txt','audit.txt','cert_map.json','verify_installed.json','platform_jsapi.json','platform_ime_probe.txt','sensitive_scan.txt','pen_probe.txt','log_marker_counts.txt','README.md'];
const all=fs.readdirSync(d).filter(f=>f!=='manifest.json' && fs.statSync(path.join(d,f)).isFile());
const files=[...order.filter(f=>all.includes(f)), ...all.filter(f=>!order.includes(f)).sort()];
const textDesc={
 'amr_analysis.json':'8001666679481944.amr 只读解剖结果：ZIP/manifest/cert/55 个 js.bin 的 atom 表/依赖图/图片引用/关键词（已脱敏）',
 'summary.json':'汇总计数、主题集合、getter 映射、平台 JSAPI 口径、设备校验结果、55 模块表',
 'depgraph.txt':'JS 依赖图：55 节点 / 107 条 ./X.js 边、根与悬空 atom',
 'kw_matrix.txt':'atom 精确匹配关键词矩阵（生命周期/管理器/导航/主题/IME）',
 'audit.txt':'manifest/cert/资源/安装校验关键数字对账文本',
 'cert_map.json':'manifest.json 中 cert 的 313 条 {size,md5} 抽取（完整性清单，非签名）',
 'verify_installed.json':'设备已安装树 313/313 cert md5 命中；manifest sha256 与 .amr 一致',
 'platform_jsapi.json':'libjsapi_export_core.so 中 6 个 JS*Proxy 类的 demangle 方法全表',
 'platform_ime_probe.txt':'libfalcon.so 的 IME 引擎符号/词典引用上下文；ime_res 词典 size+sha256；libjsapi_export_core 类计数',
 'sensitive_scan.txt':'atom 敏感模式扫描：navTo/IPv4/长随机串 0；仅服务 URI 与 1 个方法名',
 'pen_probe.txt':'设备只读探针（stdout）：挂载、安装树 314 文件与 md5 全表、manifest/app.js sha256、ime_res 哈希、进程/maps、日志文件名',
 'log_marker_counts.txt':'设备 YD_PEN_APP.log.* 中 youdao-im 生命周期标记与 appid 的计数（仅计数，不读内容）',
 'analyze_amr.py':'复现脚本：只读解析 .amr（ZIP/manifest/cert/QuickJS atom 表/依赖图/图片/scrub）',
 'platform_jsapi.py':'复现脚本：libjsapi_export_core.so dynsym → c++filt → 按类分组',
 'platform_ime_probe.py':'复现脚本：libfalcon.so IME 符号与 dict_pinyin.dat 引用扫描',
 'verify_installed.js':'复现脚本：pen_probe.txt md5 列表 ↔ cert_map.json 对账',
 'summarize.js':'复现脚本：由 amr_analysis/platform_jsapi/verify_installed 生成 summary.json',
 'make_outputs.js':'复现脚本：生成 audit.txt 与 depgraph.txt',
 'atoms_kw.js':'复现脚本：生成 kw_matrix.txt',
 'scan_sensitive.js':'复现脚本：生成 sensitive_scan.txt',
 'pen_readonly.sh':'设备只读探针脚本（stdin 送入设备；不写设备）',
 'pen_logcount.sh':'设备日志计数脚本（只 grep -c，不输出日志内容）',
 'pen_probe_pkgs.sh':'设备相关 appid 存在性与 appName 只读探测脚本',
 'README.md':'证据说明：原料、方法、复现命令、关键结论、脱敏与限制',
};
const entries=files.map((f,i)=>{ const b=fs.readFileSync(path.join(d,f)); const h=crypto.createHash('sha256').update(b).digest('hex'); return {alias:'L5-08#'+(i+1), eid:'E-'+h.slice(0,12), file:f, bytes:b.length, sha256:h, tier:'Tier 1', mode: f.endsWith('.sh')||f==='pen_probe.txt'||f==='log_marker_counts.txt'?'recorded':'replay', desc:textDesc[f]||'复现脚本/派生输出'}; });
const m={bucket:'L5-08', title:'有道输入法', rubric:'A', snapshot:'SNAP-2026-12-15', generated:'2026-12-15',
 source:{appid:'8001666679481944', amr:'oem/secondary/etc/miniapp/resources/presetpkgs/8001666679481944.amr', amr_bytes:668185, amr_sha256:'2874f4b15a4427e29c0d5ec0ab50ac60dccd7e0f055beda114b86be552051b34', installed_tree_device:'/userdisk/secondary/miniapp/data/mini_app/pkg/8001666679481944/a'}, 
 redaction:['无完整 SN/凭据值/内网 IP/本机绝对路径/构建路径','atom 疑似凭据按前2位+**** 掩码（本包 0 命中）','设备探针只读，仅文件清单/大小/哈希/进程/计数'],
 entries};
fs.writeFileSync(path.join(d,'manifest.json'), JSON.stringify(m,null,1)+'\n');
console.log('entries',entries.length); for(const e of entries) console.log(e.alias, e.eid, e.file, e.bytes);