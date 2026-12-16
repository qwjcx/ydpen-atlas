
// Build evidence/L5-00/manifest.json with content-addressed ids. Usage: node build_manifest.js
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const H=__dirname, BUCKET='L5-00';
const desc={
 'README.md':'证据包说明：口径、复现步骤、产物、限制与脱敏',
 'pen_stats.sh':'设备只读采集：38 app 的 du -sk、活动目录条目、libs 清单、扩展名计数',
 'pen_bins.sh':'设备只读导出：38 app 的 manifest.json 与 *.js.bin（tar 流；二进制不落证据包）',
 'sanitize_stats.js':'将设备原始统计中的非 .so libs 文件名替换为 [redacted-non-so]',
 'pen_stats.txt':'脱敏后的设备统计原文（76KB）',
 'analyze_apps.js':'主分析脚本（manifest/原子表/require 图/页面/生命周期/JSAPI/导航）',
 'derive_jsapi.js':'类限定 JSAPI 使用面派生（模块字面量、唯一驼峰成员名）',
 'derive_structure.js':'主题/Vue/__file/webpack 等结构标记统计',
 'derive_aggregates.js':'聚合汇总 -> aggregates.json',
 'build_manifest.js':'生成本 manifest.json',
 'apps.json':'38 app 逐项派生数据（不含清单原件与原子全文）',
 'apps_table.tsv':'38 app 目录表（appid/名称/版本/分类/大小/js.bin/边/页面/.so）',
 'framework_summary.json':'跨 app 总量（2164 bin / 55,066,059 B / 483,217 atoms / 11,573 边 / 526 页面）',
 'jsapi_usage.json':'逐 app JSAPI 词法命中与聚合（含口径限制）',
 'jsapi_class_table.json':'26 个 JS*Proxy 类的类限定命中表（core 16 + secondary 10）',
 'depgraph_all.json':'逐 app 模块依赖图（节点/边/根/悬空；require 边重建）',
 'pages.json':'逐 app 页面数组（app.js.bin 的 pages 原子）与 app.js require',
 'lifecycle.json':'逐 app 生命周期钩子、框架命令、Vue 标记的模块计数',
 'nav.json':'逐 app falcon:// 原子、navTo、$service_proxy 与目标计数',
 'structure_summary.json':'主题/multi-instance/render/__file 等结构统计',
 'aggregates.json':'文档引用的聚合数字（edges/pages/lifecycle/nav/resources）',
 'numbers_refs.json':'本卡引用的 numbers.json 键对账（一致 / MISMATCH→Proposal）'
};
const order=Object.keys(desc);
let i=0; const entries=[];
for(const f of order){ const p=path.join(H,f); if(!fs.existsSync(p)){console.error('missing',f);process.exit(1);} const b=fs.readFileSync(p); const sha=crypto.createHash('sha256').update(b).digest('hex'); i++; entries.push({alias:'L5-00#'+i,id:'E-'+sha.slice(0,12),file:f,bytes:b.length,sha256:sha,tier:'Tier 1',mode:(f.endsWith('.sh')?'replay':(f.endsWith('.json')||f.endsWith('.tsv')||f==='pen_stats.txt')?'recorded':'replay'),description:desc[f]}); }
const manifest={bucket:BUCKET,title:'应用通用框架',rubric:'A',snapshot:'SNAP-2026-12-15',generated:'2026-12-15',source:{name:'38 installed miniapp package dirs + framework libraries (refs L3-01..L4-07)',device_path:'/userdisk/secondary/miniapp/data/mini_app/pkg',in_repo:false,note:'固件/应用包原件属 Tier 0，公开证据包只含派生统计与脚本'},toolchain:{node:process.version,python:'引用前序卡（3.12/3.14）'},redaction:'无本机绝对路径、设备 SN、密钥值、设备 IP、CRT/KEY 文件名；仅派生统计',entries};
fs.writeFileSync(path.join(H,'manifest.json'),JSON.stringify(manifest,null,1));
console.log(entries.map(e=>e.alias+' '+e.id+' '+e.file+' '+e.bytes).join('\n'));
