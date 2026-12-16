'use strict';
// Build evidence/L5-35/manifest.json (E-<sha256[:12]>). usage: node make_manifest.js <evidence_dir>
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const dir=process.argv[2];
if(!dir){console.error('usage: node make_manifest.js <evidence_dir>');process.exit(2);}
const sha256=b=>crypto.createHash('sha256').update(b).digest('hex');
const META=[
 ['atom_tables.json','36 个 js.bin 的 QuickJS atom 表（6,794 atom；宽字符 121/79 唯一/15 模块；构建源路径已掩码 <build-src>）'],
 ['stats.json','汇总计数（文件/字节/atom/依赖边/页面/JSAPI/服务契约/跨 app/安装树对比）'],
 ['app_audit.txt','manifest 7 键 / cert 159 条复算 / 文件分组 / amr 2.8.10 vs 安装 2.8.10 对比'],
 ['depgraph.json','require 依赖图：36 节点 / 147 边 / 10 根 / 28 未解析'],
 ['pages.json','app.js pages 8 项与入口映射、主题根组件分派（推断）'],
 ['hooks.txt','生命周期钩子 atom 存在性矩阵'],
 ['jsapi_matrix.txt','$falcon/$page/getXxxManager 等与 userCenter 服务契约字段/命令/事件、JSUserCenterProxy 31 方法出现矩阵 + BLE atom'],
 ['cross_app.txt','跨 app 消费者汇总（28 来源 / 26 命中 appid / 16 直接客户端 / 17 页面导航）'],
 ['cross_app_callers.json','跨 app 消费者分类明细（桶→模块/命令/事件/页面引用）'],
 ['endpoints.json','JS 与 .so 端点、参数、设备路径与脱敏记录'],
 ['so_summary.txt','4 个 ELF 摘要、NEEDED、JSUserCenterProxy 31 方法分类、YUSERCENTER 导出符号、amr vs 安装版'],
 ['so_strings_filtered.txt','amr 两个 .so 的脱敏字符串摘录（2 条高熵字面量掩码）'],
 ['device_probe.txt','设备只读探针输出（160 文件 md5、jsapi_dump、maps、日志行）'],
 ['device_probe.sh','设备只读探针脚本（ssh sh -s stdin；只读命令）'],
 ['analyze.js','静态解剖汇总脚本（生成 audit/depgraph/pages/hooks/jsapi/endpoints/so/stats）'],
 ['atoms.js','QuickJS 字节码 atom 表解析（leb128 版本/计数/atom 串）'],
 ['elf.js','纯 Node ELF64 解析与 Itanium 反修饰（dynsym、NEEDED、JS* 类方法）'],
 ['strings.js','ELF 可打印 ASCII 串抽取'],
 ['cross_app.js','跨 app 消费者分类扫描（evidence atom_tables + vault raw atoms_raw）'],
 ['make_manifest.js','生成本 manifest（E 编号 = sha256[:12]）'],
 ['README.md','方法、复现命令、结论、脱敏与限制'],
];
const listed=new Set(META.map(x=>x[0]));
const onDisk=fs.readdirSync(dir).filter(f=>f!=='manifest.json').sort();
for(const f of onDisk){if(!listed.has(f))META.push([f,'(未列出说明)']);}
const entries=[];let n=0;
for(const [file,desc] of META){const p=path.join(dir,file);if(!fs.existsSync(p)){console.log('SKIP missing',file);continue;}const b=fs.readFileSync(p);const h=sha256(b);n++;entries.push({alias:'L5-35#'+n,eid:'E-'+h.slice(0,12),file,bytes:b.length,sha256:h,tier:'Tier 1',mode:(file==='device_probe.txt'||file==='device_probe.sh')?'recorded':'replay',desc});}
const manifest={
 bucket:'L5-35',title:'个人中心',rubric:'A',snapshot:'SNAP-2026-12-15',generated:'2026-12-16',
 source:{appid:'8080282263329158',app_name:'个人中心',version:'2.8.10',installed_version:'2.8.10',preset_amr:'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080282263329158.amr',amr_sha256:'5fdec1ff160a7c8f49d1fe65468c94e33c93d49af717053025df881cb4debac3',amr_bytes:2327775,installed_dir:'/userdisk/secondary/miniapp/data/mini_app/pkg/8080282263329158/a',files_amr:160,files_installed:160},
 redaction:['构建源路径 atom 替换为 <build-src>；.so 含构建路径的行不收录','设备探针仅只读命令；无 SN/私钥/凭据值/内网 IP/本机绝对路径','.so 中 2 条高熵字面量整体掩码为 <secret-redacted>','原始 .amr、解包树、.so 二进制不入本目录（Tier 0 在私有 vault）'],
 entries
};
fs.writeFileSync(path.join(dir,'manifest.json'),JSON.stringify(manifest,null,2)+'\n');
console.log('entries',entries.length,'->',path.join(dir,'manifest.json'));
for(const e of entries)console.log(e.alias,e.eid,e.file,e.bytes);