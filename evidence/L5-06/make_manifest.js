const fs=require('fs'),crypto=require('crypto'),path=require('path');
const dir=__dirname;
const order=[
 ['atom_tables.json','replay','88 个 js.bin 的 QuickJS atom 表（20,335 atom；宽字符 393 条/去重 272 条；脱敏钩子 0 命中）'],
 ['depgraph.json','replay','依赖图：88 节点 / 467 条 ./X.js 边，入度/出度/根'],
 ['elf_report.json','replay','两个 .so 的 ELF 头/section/NEEDED/dynsym 全量（含 demangled）'],
 ['app_audit.txt','replay','manifest/cert/文件清单对账输出（588/588 一致）'],
 ['pages.json','replay','app.js.bin pages 表 23 项与入口文件映射'],
 ['ui_strings.json','replay','393 条 UTF-16LE 宽 atom（去重 272）按模块'],
 ['img_audit.json','replay','472 images + 26 assets 与 atom 引用对账'],
 ['kw_matrix.txt','replay','49 个关键词→模块矩阵'],
 ['stats.json','replay','汇总计数与哈希'],
 ['jsapi_methods.json','replay','JSChineseBookProxy 44 JS 方法/36 回调、JSMediaListProxy 39 方法、模块初始化导出'],
 ['so_strings_filtered.txt','replay','两个 .so 的域名（4）/SQL（38）/路径/文件名摘录（已去构建路径）'],
 ['device_probe.txt','recorded','设备只读探针记录（安装树/so 哈希/进程 maps）'],
 ['README.md','replay','方法、复现命令、关键结论、脱敏与限制'],
 ['analyze_app.py','replay','静态解剖脚本（manifest/atom/依赖图/页面/资源/矩阵）'],
 ['analyze_elf.py','replay','ELF/dynsym/JS API/字符串脚本'],
 ['device_probe_phase1.sh','replay','设备只读探针脚本（ssh sh -s stdin）'],
 ['make_manifest.js','replay','生成本 manifest（E 编号 = sha256[:12]；目录用 __dirname）'],
];
const entries=[]; let i=1;
for(const [file,mode,desc] of order){
  const p=path.join(dir,file); const b=fs.readFileSync(p); const sha=crypto.createHash('sha256').update(b).digest('hex');
  entries.push({alias:'L5-06#'+i, eid:'E-'+sha.slice(0,12), file, bytes:b.length, sha256:sha, tier:'Tier 1', mode, desc}); i++;
}
const man={bucket:'L5-06',title:'语文同步学',rubric:'A',snapshot:'SNAP-2026-12-15',generated:'2026-12-16',
 source:{appid:'8001660789649766', app_name:'语文同步学', version:'2.8.10', preset_amr:'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001660789649766.amr', amr_sha256:'b66e2875550f131384e545124f38ac7252026393985832e576d6b7780af37be7', amr_bytes:12323519, unpacked_dir_hint:'rootfs_x 预设包（分析在服务器工作区解包，未复制进公开仓库）', device_installed:'/userdisk/secondary/miniapp/data/mini_app/pkg/8001660789649766/'},
 redaction:['JS atom 脱敏钩子：24+ hex / 20+ 混合字母数字 atom 掩码（命中 0）','.so 的 RPATH 与 .cpp 源路径共 6+2 个构建路径串不导出','无设备 SN、无私钥、无凭据值、无本机绝对路径'],
 entries};
fs.writeFileSync(path.join(dir,'manifest.json'), JSON.stringify(man,null,1),'utf8');
console.log('entries',entries.length); for(const e of entries) console.log(e.alias,e.eid,e.file,e.bytes);
