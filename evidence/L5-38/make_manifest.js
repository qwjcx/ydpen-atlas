'use strict';
// 生成 evidence/L5-38/manifest.json：E 编号 = sha256[:12]；文件路径相对本目录（__dirname）。
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const dir=__dirname;
const desc={
 'atom_tables.json':['replay','13 个 js.bin 的 QuickJS atom 表（3,222 atom；宽字符 33/30 唯一；构建源路径 atom 替换 <build-src>）'],
 'stats.json':['replay','汇总计数（文件/字节/atom/宽字符/依赖边/页面/JSAPI/端点）'],
 'app_audit.txt':['replay','manifest 8 键 / cert 81 条复算 / 文件分组 / amr 与安装树 83 文件对比'],
 'depgraph.json':['replay','依赖图：13 节点 / 21 条 require 边 / 6 根 / 18 条未解析（17 共享源码已掩码 + "./"）'],
 'pages.json':['replay','app.js.bin pages 4 项与入口映射、index.js.bin 的 themeName 分派'],
 'hooks.txt':['replay','生命周期钩子 atom 存在性矩阵（App/Page/Service/共享 UI 组件）'],
 'jsapi_matrix.txt':['replay','JS 侧 $falcon/$service_proxy/navTo 与 native JSHistoryProxy 14 方法名出现矩阵'],
 'cross_app.txt':['replay','本 app 向外的 falcon:// 上下文、$service_proxy 消费者、对外 history 服务'],
 'cross_app_callers.json':['replay','扫描 evidence 桶的 atom_tables.json 得到的外部 history 服务调用方（0）与 appid 字面量命中（共享常量表）'],
 'endpoints.json':['replay','.so URL/路径/签名模板字段（凭据字面量不计入）'],
 'so_summary.txt':['replay','4 个 aarch64 ELF 摘要、dynsym/导出/导入计数、JSHistoryProxy 14 方法全表、YHistory* 类方法'],
 'so_strings_filtered.txt':['replay','4 个 .so 的脱敏非 mangled 字符串摘录（构建路径与凭据字面量整行剔除）'],
 'so_tables.txt':['replay','table_history schema 与全部 SQL（.so 字面量 + 设备实测）'],
 'compare_installed.txt':['replay','amr vs 安装树：83 文件/哈希/符号对比'],
 'device_probe.txt':['recorded','设备只读探针输出（安装树 a/、库哈希、history.db schema、maps、日志引用；主机名已掩码）'],
 'device_probe.sh':['replay','设备只读探针脚本（ssh sh -s stdin；只读命令）'],
 'analyze.js':['replay','静态解剖主脚本（atom 表/depgraph/pages/hooks/jsapi/cross-app/endpoints/ELF 摘要/stats）'],
 'elf.js':['replay','纯 Node ELF64 解析与 Itanium 反修饰（dynsym、DT_NEEDED、JS* 类方法）'],
 'atoms.js':['replay','QuickJS 字节码 atom 表解析（leb128 版本/计数/atom 串）'],
 'strings.js':['replay','.so 可打印 ASCII 串抽取（去重）'],
 'finalize.js':['replay','生成过滤字符串/表 schema/设备探针脱敏文本'],
 'compare_installed.js':['replay','amr 与安装树文件/ELF 导出符号对比脚本'],
 'scan_callers_json.js':['replay','从 atlas evidence 桶 atom_tables 检索 history 服务外部调用方'],
 'README.md':['replay','方法、复现命令、关键结论、脱敏与限制'],
 'make_manifest.js':['replay','生成本 manifest（E 编号 = sha256[:12]）']
};
const order=['atom_tables.json','stats.json','app_audit.txt','depgraph.json','pages.json','hooks.txt','jsapi_matrix.txt','cross_app.txt','cross_app_callers.json','endpoints.json','so_summary.txt','so_strings_filtered.txt','so_tables.txt','compare_installed.txt','device_probe.txt','device_probe.sh','analyze.js','elf.js','atoms.js','strings.js','finalize.js','compare_installed.js','scan_callers_json.js','README.md','make_manifest.js'];
const entries=[]; let n=0;
for(const f of order){
  const p=path.join(dir,f); if(!fs.existsSync(p)){ console.error('missing',f); process.exit(1); }
  const b=fs.readFileSync(p); const h=crypto.createHash('sha256').update(b).digest('hex');
  n++;
  entries.push({alias:'L5-38#'+n,eid:'E-'+h.slice(0,12),file:f,bytes:b.length,sha256:h,tier:'Tier 1',mode:(desc[f]||['replay',''])[0],desc:(desc[f]||['',''])[1]});
}
const m={bucket:'L5-38',title:'历史记录',rubric:'A',snapshot:'SNAP-2026-12-15',generated:'2026-12-16',
 source:{appid:'8080292157485624',app_name:'历史记录',version:'2.8.10',installed_version:'2.8.10',preset_amr:'rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080292157485624.amr',amr_sha256:'f1e1d6e3f4dee1261997c28dab4fba5490b9336a384de6b26a0995402d1b45fe',amr_bytes:1545029,installed_dir:'/userdisk/secondary/miniapp/data/mini_app/pkg/8080292157485624/a',files_amr:83,files_installed:83},
 redaction:['构建源路径 atom 替换为 <build-src>；含构建机路径的 .so 字符串整行不收录','libbusiness_history.so 内嵌凭据字面量整行剔除、不留指纹','设备主机名掩码 <pen-host>；未读 history.db 数据行','长 hex/alnum token 掩码；无 SN/私钥/凭据值/内网 IP/本机绝对路径','原始 .amr、解包树、.so 二进制不入本目录（Tier 0 留在私有 vault）'],
 entries};
fs.writeFileSync(path.join(dir,'manifest.json'), JSON.stringify(m,null,1));
console.log('entries',entries.length); for(const e of entries) console.log(e.alias,e.eid,e.file,e.bytes);
