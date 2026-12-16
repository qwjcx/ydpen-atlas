const fs=require('fs'),crypto=require('crypto'),path=require('path');
const dir=__dirname;
const order=[
 ['amr_audit.txt','replay','.amr 容器审计：313 成员、解压 14,289,655 B、sha256、cert 312/312 一致'],
 ['app_audit.txt','replay','manifest/cert/文件清单对账输出（312/312 一致；manifest.json 不在 cert）'],
 ['atom_tables.json','replay','12 个 js.bin 的 QuickJS atom 表（4,599 atom；UTF-16LE/CJK 82 条/去重 60；凭据 atom 已掩码）'],
 ['depgraph.json','replay','依赖图：12 节点 / 14 条 ./X.js 边（0 悬空），入度/出度/根'],
 ['pages.json','replay','app.js.bin pages 表 6 项与入口文件映射'],
 ['ui_strings.json','replay','82 条 UTF-16LE 宽 atom（去重 60）按模块'],
 ['img_audit.json','replay','298 images + 2 assets 与 atom 引用对账'],
 ['kw_matrix.txt','replay','70 个关键词→模块矩阵'],
 ['hooks_matrix.txt','replay','生命周期钩子→模块矩阵'],
 ['proxy_api.json','replay','index.js.bin 内 record-service 客户端 75 名 / mediaPlayerService 客户端 55 名序列'],
 ['cred_scan.txt','replay','凭据扫描：appkey/appSecret 相邻 atom 掩码（只记元数据，不落值）'],
 ['stats.json','replay','汇总计数与哈希'],
 ['analyze_app.py','replay','静态解剖脚本（manifest/atom/依赖图/页面/资源/矩阵/钩子/凭据）'],
 ['amr_audit.py','replay','.amr ZIP 容器审计脚本'],
 ['device_probe.sh','replay','设备只读探针脚本（ssh sh -s stdin；不写设备）'],
 ['device_probe.txt','recorded','设备只读探针记录（安装树 313 文件、聚合 md5、进程 maps）'],
 ['README.md','replay','方法、复现命令、关键结论、脱敏与限制'],
 ['make_manifest.js','replay','生成本 manifest（E 编号 = sha256[:12]；目录用 __dirname）'],
];
const entries=[]; let i=1;
for(const [file,mode,desc] of order){
  const p=path.join(dir,file); const b=fs.readFileSync(p); const sha=crypto.createHash('sha256').update(b).digest('hex');
  entries.push({alias:'L5-14#'+i, eid:'E-'+sha.slice(0,12), file, bytes:b.length, sha256:sha, tier:'Tier 1', mode, desc}); i++;
}
const man={bucket:'L5-14',title:'背诵',rubric:'A',snapshot:'SNAP-2026-12-15',generated:'2026-12-16',
 source:{appid:'8001678699362882', app_name:'背诵', version:'2.8.10', internal_name:'text-memory', preset_amr:'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001678699362882.amr', amr_sha256:'1f294c443ba9c4e02ad161f2195469525931b80884104286c086257e19f79755', amr_bytes:13514822, unpacked_dir_hint:'rootfs_x 预设包（分析在本地/服务器临时工作区解包，未复制进公开仓库）', device_installed:'/userdisk/secondary/miniapp/data/mini_app/pkg/8001678699362882/'},
 redaction:['JS atom 脱敏钩子：24+ hex / 20+ 混合字母数字 atom 掩码；appkey/appSecret 相邻 atom 一律掩码（命中 3 条元数据）','无 .so，故无 RPATH/构建路径','无设备 SN/主机名、无私钥、无凭据值、无本机绝对路径（地址统一 <pen-ip>）'],
 entries};
fs.writeFileSync(path.join(dir,'manifest.json'), JSON.stringify(man,null,1),'utf8');
console.log('entries',entries.length); for(const e of entries) console.log(e.alias,e.eid,e.file,e.bytes);
