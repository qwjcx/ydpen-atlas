#!/usr/bin/env node
// Build evidence/L5-32/manifest.json: sha256 -> EID (E-<first12>), alias L5-32#n, file relative to atlas root.
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const OUT=__dirname; const ROOT=path.resolve(OUT,'..','..');
const DESC={
 'stats.json':'L5-32 汇总统计（文件/manifest/cert 对账/atom/依赖图/页面/vue/主题/libs）',
 'app_audit.txt':'关键数字对账文本（sha256、cert、atom、图、页面、getter）',
 'atom_tables.json':'224 个 js.bin 的 QuickJS atom 表（53,144 atom，677 宽；路径与密钥样 atom 已清洗）',
 'depgraph.json':'require 依赖图：224 节点 / 1,579 条唯一边 / 0 悬空 / 31 根',
 'pages.json':'app.js.bin 的 24 条 pages 路由与相邻 name atom、根模块候选',
 'hooks.json':'生命周期与 framework 钩子命中（分模块）',
 'ui_strings.json':'CJK 宽字符 UI 字符串 211 条（去重，含所在模块）',
 'img_audit.json':'images/ 与 assets/ 清单、引用对账、未引用图',
 'jsapi_usage.json':'JS 侧 $service_proxy / get*Manager / 原生代理方法名原子命中',
 'cross_app_ids.json':'falcon:// 服务 URL 与 16 位 appid 映射',
 'kw_matrix.txt':'关键词×模块命中矩阵',
 'net_scan.json':'原始字节端点扫描：16 URL / 10 主机 / API 路径（内网测试主机名已掩码）',
 'net_scan.js':'原始字节 URL/域名扫描器',
 'elf_report.json':'两个 .so 的 ELF64 报告（dynsym/导出类/JSProxy 方法/信号/DT_NEEDED）',
 'so_api_table.tsv':'两个 .so 的 dynsym 全表（导出+导入，含 demangle）',
 'so_overview.txt':'两个 .so 概览（哈希、needed、导出计数、JS 类）',
 'so_strings.json':'两个 .so 过滤后可打印字符串（跳过构建路径；令牌掩码）',
 'device_probe.txt':'设备只读探针输出（记录，不含用户数据内容）',
 'device_probe.sh':'设备只读探针脚本（ssh stdin）',
 'analyze_app.js':'主分析器（可重放）',
 'elf_scan.js':'ELF64 解析与字符串筛选（可重放）',
 'make_manifest.js':'本 manifest 生成器（可重放）',
 'README.md':'证据包说明（来源、索引、复现、口径、限制）'
};
const order=['stats.json','app_audit.txt','atom_tables.json','depgraph.json','pages.json','hooks.json','ui_strings.json','img_audit.json','jsapi_usage.json','cross_app_ids.json','kw_matrix.txt','net_scan.json','net_scan.js','elf_report.json','so_api_table.tsv','so_overview.txt','so_strings.json','device_probe.txt','device_probe.sh','analyze_app.js','elf_scan.js','make_manifest.js','README.md'];
const files=fs.readdirSync(OUT).filter(f=>f!=='manifest.json');
const extra=files.filter(f=>!order.includes(f)&&!f.startsWith('.'));
const all=[...order.filter(f=>fs.existsSync(path.join(OUT,f))),...extra];
const entries=[]; let i=0;
for(const f of all){const buf=fs.readFileSync(path.join(OUT,f));const sha=crypto.createHash('sha256').update(buf).digest('hex');i++;
 entries.push({alias:'L5-32#'+i, eid:'E-'+sha.slice(0,12), file:'evidence/L5-32/'+f, bytes:buf.length, sha256:sha, tier:'Tier 1', mode:(f==='device_probe.txt'?'recorded':'replay'), desc:DESC[f]||f});}
const stats=fs.existsSync(path.join(OUT,'stats.json'))?JSON.parse(fs.readFileSync(path.join(OUT,'stats.json'),'utf8')):{};
const manifest={bucket:'L5-32', title:'听力精选', rubric:'A', snapshot:'SNAP-2026-12-15', generated:'2026-12-16', appid:'8080232418330628', version:'2.8.10',
 source:{device_installed_slot:'/userdisk/secondary/miniapp/data/mini_app/pkg/8080232418330628/b/', preset_amr:null, preset_amr_note:'该 appid 未在 rootfs_x 预设包中找到；仅设备已安装树', unpacked_scratch_only:true, manifest_sha256:stats.manifest&&stats.manifest.sha256, libs:stats.libs},
 redaction:['atom 中疑似密钥样（≥24 hex / ≥20 混合字母数字）掩码为前两位+****','共享组件源标记 ../ 前缀归一为 <src>/','.so 字符串跳过构建路径/本机路径，只计数','不写本机绝对路径、内网 IP、设备 SN、凭据值、原始二进制'],
 entries};
fs.writeFileSync(path.join(OUT,'manifest.json'),JSON.stringify(manifest,null,1));
console.log('manifest entries='+entries.length+' first='+entries[0].eid+' last='+entries[entries.length-1].eid);