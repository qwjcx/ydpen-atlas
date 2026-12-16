'use strict';
// 生成 L5-27/manifest.json：E 编号 = sha256[:12]；路径相对本目录（__dirname）。
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const dir=__dirname;
const desc={
 'atom_tables.json':['replay','55 个 js.bin 的 QuickJS atom 表（9,990 atom；宽字符 107/71 唯一；构建源路径 atom 已替换 <build-src>）'],
 'stats.json':['replay','汇总计数（文件/字节/atom/宽字符/依赖边/页面/JSAPI/端点/服务命令与事件/调用方）'],
 'app_audit.txt':['replay','manifest 8 键 / cert 170 条复算 / 文件分组 / amr 2.8.10 vs 安装 2.8.11 对比'],
 'depgraph.json':['replay','依赖图：55 节点 / 173 条 require 边 / 8 根 / 30 条未解析（外部共享 UI 已掩码 + "./"）'],
 'pages.json':['replay','app.js.bin pages 6 项与入口映射、入口壳 index.js.bin 的 themeName 分派'],
 'hooks.txt':['replay','生命周期钩子 atom 存在性矩阵（app/index/simulator 与 Vue 组件）'],
 'jsapi_matrix.txt':['replay','JS 侧 $falcon/$service_proxy/navTo 等与 native JSWordBookProxy 46 方法名出现矩阵'],
 'cross_app.txt':['replay','本 app 向外的 falcon:// 通道、$service_proxy 消费者、外部 wordbook 服务调用方'],
 'cross_app_callers.json':['replay','扫描 ../../<桶>/atom_tables.json 得到的 5 个外部调用方及其命令/事件集合'],
 'endpoints.json':['replay','JS atom URL（仅 Vue 文案）与 .so URL / 协议片段'],
 'so_summary.txt':['replay','4 个 aarch64 ELF 摘要、dynsym/导出/导入计数、JSWordBookProxy 46 方法全表与分类'],
 'so_strings_filtered.txt':['replay','两个 amr .so 的脱敏非 mangled 字符串摘录（端点/SQL/路径/同步日志/PDF 导出/JSAPI 日志）'],
 'so_tables.txt':['replay','wordbook.db 三类表 schema（.so 内嵌 + 设备实测，用户 tag 已掩码）'],
 'compare_installed.txt':['replay','amr 2.8.10 与安装 2.8.11 的 172 文件/哈希/符号对比'],
 'device_probe.txt':['recorded','设备只读探针输出（安装树/库哈希/db schema/进程 maps/日志引用；主机名与用户 tag 已掩码）'],
 'device_probe.sh':['replay','设备只读探针脚本（ssh sh -s stdin；只读命令）'],
 'analyze.js':['replay','静态解剖主脚本（可复算 atom 表/depgraph/pages/hooks/jsapi/cross-app/endpoints/ELF 摘要/stats）'],
 'elf.js':['replay','纯 Node ELF64 解析与 Itanium 反修饰（dynsym、DT_NEEDED、JS* 类方法）'],
 'atoms.js':['replay','QuickJS 字节码 atom 表解析（leb128 版本/计数/atom 串）'],
 'strings.js':['replay','.so 可打印 ASCII 串抽取（去重）'],
 'finalize.js':['replay','生成过滤字符串/SQL 表/安装对比/设备探针脱敏文本'],
 'scan_callers_json.js':['replay','从 atlas evidence 桶的 atom_tables 检索 wordbook 服务调用方'],
 'README.md':['replay','方法、复现命令、关键结论、脱敏与限制'],
 'make_manifest.js':['replay','生成本 manifest（E 编号 = sha256[:12]）']
};
const order=['atom_tables.json','stats.json','app_audit.txt','depgraph.json','pages.json','hooks.txt','jsapi_matrix.txt','cross_app.txt','cross_app_callers.json','endpoints.json','so_summary.txt','so_strings_filtered.txt','so_tables.txt','compare_installed.txt','device_probe.txt','device_probe.sh','analyze.js','elf.js','atoms.js','strings.js','finalize.js','scan_callers_json.js','README.md','make_manifest.js'];
const entries=[]; let n=0;
for(const f of order){
  const p=path.join(dir,f); if(!fs.existsSync(p)){ console.error('missing',f); process.exit(1); }
  const b=fs.readFileSync(p); const h=crypto.createHash('sha256').update(b).digest('hex');
  n++;
  entries.push({alias:'L5-27#'+n,eid:'E-'+h.slice(0,12),file:f,bytes:b.length,sha256:h,tier:'Tier 1',mode:(desc[f]||['replay',''])[0],desc:(desc[f]||['',''])[1]});
}
const m={bucket:'L5-27',title:'单词本',rubric:'A',snapshot:'SNAP-2026-12-15',generated:'2026-12-16',
 source:{appid:'8080212246010681',app_name:'单词本',version:'2.8.10',installed_version:'2.8.11',preset_amr:'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080212246010681.amr',amr_sha256:'e3387b1589c450ff86a3aaf89fc30c2c35b7f60378ee5cb427dd1b9d88dd0d42',amr_bytes:3320438,installed_dir:'/userdisk/secondary/miniapp/data/mini_app/pkg/8080212246010681/b',files_amr:172,files_installed:172},
 redaction:['构建源路径 atom 替换为 <build-src>；.so 含构建路径的行不收录','设备主机名掩码 <pen-host>；wordbook.db 用户 tag 掩码 <user-tag>','长 hex/alnum token 掩码；无 SN/私钥/凭据值/内网 IP/本机绝对路径','原始 .amr、解包树、.so 二进制不入本目录（Tier 0 留在私有 vault）'],
 entries};
fs.writeFileSync(path.join(dir,'manifest.json'), JSON.stringify(m,null,1));
console.log('entries',entries.length); for(const e of entries) console.log(e.alias,e.eid,e.file,e.bytes);
