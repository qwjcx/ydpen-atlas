const fs=require('fs'),crypto=require('crypto'),path=require('path');
const dir=__dirname;
const order=[
 ['atom_tables.json','replay','23 个 js.bin 的 QuickJS atom 表（5,986 atom；宽字符 120 条/去重 70 条；脱敏钩子命中 8 条掩码、构建源路径 19 条掩码）'],
 ['depgraph.json','replay','依赖图：23 节点 / 60 条 ./X.js 边，入度/出度/根 9'],
 ['pages.json','replay','app.js.bin pages 表 12 项与入口映射'],
 ['app_audit.txt','replay','manifest/cert/145 文件对账、cert .so 与盘上 .so 比较、逐文件清单'],
 ['elf_report.json','replay','两个 .so 的 ELF 头/section/NEEDED/dynsym 全量（含 demangled）'],
 ['jsapi_methods.json','replay','JSMultidisciplinaryStudyProxy 26 JS 方法/28 其它符号、模块初始化导出'],
 ['ui_strings.json','replay','120 条 UTF-16LE 宽 atom（去重 70）按模块'],
 ['img_audit.json','replay','115 images + 3 assets 与 atom 引用对账（77 引用/38 未引用）'],
 ['kw_matrix.txt','replay','关键词→模块矩阵（含 lifecycle/bridge/theme 词）'],
 ['stats.json','replay','汇总计数、hook 计数与模块表、哈希'],
 ['so_strings_filtered.txt','replay','两个 .so 的 URL/SQL/路径(构建路径已掩码)/中文串摘录'],
 ['endpoints_js.json','replay','JS atom 中 http(s) 字面量（0 条）'],
 ['endpoints_so.json','replay','两个 .so 的 URL 字符串表（各 4/2 条，含 W3C 命名空间）'],
 ['device_probe.txt','recorded','设备只读探针输出（安装树/哈希/数据目录/db schema/进程 maps；主机名已掩码）'],
 ['device_probe.sh','replay','设备只读探针脚本（ssh sh -s stdin）'],
 ['analyze_app.py','replay','静态解剖脚本（可复算 #1-#4,#7-#10）'],
 ['analyze_elf.py','replay','ELF/dynsym/JS API/字符串脚本（可复算 #5,#6,#11,#13）'],
 ['README.md','replay','方法、复现命令、关键结论、脱敏与限制'],
 ['make_manifest.js','replay','生成本 manifest（E 编号 = sha256[:12]；目录用 __dirname）'],
];
const entries=[]; let i=1;
for(const [file,mode,desc] of order){
  const p=path.join(dir,file); const b=fs.readFileSync(p); const sha=crypto.createHash('sha256').update(b).digest('hex');
  entries.push({alias:'L5-13#'+i, eid:'E-'+sha.slice(0,12), file, bytes:b.length, sha256:sha, tier:'Tier 1', mode, desc}); i++;
}
const man={bucket:'L5-13',title:'全科知识点',rubric:'A',snapshot:'SNAP-2026-12-15',generated:'2026-12-16',
 source:{appid:'8001677746544702', app_name:'全科知识点', version:'2.8.10', preset_amr:null,
  source_note:'不在 rootfs_x 39 个预设 .amr 中（L4-06 dump_vs_amr.json 列为 dump_only）；分析基于设备安装树只读副本，原始包未入公开仓库',
  installed_dir:'/userdisk/secondary/miniapp/data/mini_app/pkg/8001677746544702/a',
  installed_data_dir:'/userdisk/secondary/miniapp/data/mini_app/pkg/8001677746544702/data',
  manifest_sha256:'9c413552822b15addf7e6137778905b22e6d48e3a33ae744d7ea793913c2bc5f',
  files_installed:145},
 redaction:['JS atom 脱敏钩子：24+ hex / 20+ 混合字母数字，命中 8 条已掩码','构建源路径 atom（../ 前缀/源码仓名）命中 19 条，已掩码为 <build-src>/<文件名>','.so 构建机路径替换为 <redacted-build-path>/<文件名>；RPATH 值不导出','设备主机名掩码为 <pen-host>；无 SN、无私钥、无凭据值、无本机绝对路径、无内网 IP'],
 entries};
fs.writeFileSync(path.join(dir,'manifest.json'), JSON.stringify(man,null,1),'utf8');
console.log('entries',entries.length); for(const e of entries) console.log(e.alias,e.eid,e.file,e.bytes,e.mode);