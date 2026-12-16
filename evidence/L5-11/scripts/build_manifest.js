const fs=require('fs'),path=require('path'),crypto=require('crypto');
const base=path.resolve(__dirname,'..');
const items=[
 ['atom_tables.json','replay','4 个 js.bin 的 QuickJS 原子表（50/56/64/209，合计 379 atom，宽字符 0）'],
 ['depgraph.json','replay','require 依赖图：4 节点 / 0 边 / 4 根 / 0 悬空；app.js pages 与 services 注册'],
 ['elf_report.json','replay','两个 .so 的 ELF64 全量解析：头/section/DT_NEEDED/dynsym/导入/JS*Proxy；构建 RPATH 已脱敏'],
 ['so_symbols.json','replay','导出符号按类分组（YDALAPI::YParentControlPrivate 40、YParentControlModule 23、YPARENTCONTROLCOMMON 6 等）'],
 ['jsapi_class_symbols.json','replay','JSParentControlProxy 类符号 26 个（构造/析构 + 12 JS 方法 + 7 信号处理器 + 2 生命周期）'],
 ['so_strings.json','replay','两个 .so 可读 ASCII 串（已剔除构建路径与 3 条 key= 值）'],
 ['so_literals.txt','replay','精选字面量：URL、API、DDL、日志、字段名（已脱敏）'],
 ['app_audit.json','replay','.amr 哈希、manifest 字段、cert 6 条重算、已安装 b/ 树 md5/size 对账'],
 ['app_stats.json','replay','本桶计数汇总（数字口径来源）'],
 ['cross_app_usage.json','replay','同批已有卡桶的 atom_tables 中 parentcontrol 词法命中（读时点）'],
 ['device_tree.txt','recorded','设备只读安装树探针输出（b/ 目录、data 空目录、miniapp 进程）'],
 ['device_installed.txt','recorded','设备 md5sum/size 探针输出（4 js.bin+manifest 与 .amr 同 md5，.so 摊平改名）'],
 ['device_live.txt','recorded','miniapp maps 含两个 parentcontrol .so；applog 目录规模'],
 ['device_dbschema.txt','recorded','parentcontrol.db / studytimespan.db 的 sqlite schema 与 pragma（不含行内容）'],
 ['device_dbcounts.txt','recorded','表行数（24 / 1）、YD_PEN_APP.log 命中数 22 与脱敏摘录'],
 ['device_logs.txt','recorded','YD_PEN_APP.log 中 parentcontrol 22 条命中摘录（设备名/用户前缀已脱敏）'],
 ['README.md','replay','方法、复现步骤、脱敏与局限'],
 ['scripts/parse_atoms.js','replay','QuickJS atom 表解析器（ver1 + leb128）'],
 ['scripts/depgraph.js','replay','require 边重建与 pages/services 提取'],
 ['scripts/elf_dump.js','replay','ELF64 解析器（dynsym/DT_NEEDED/JS*Proxy；RPATH 脱敏）'],
 ['scripts/symbols_scan.js','replay','导出符号按类分组'],
 ['scripts/api_table.js','replay','JSParentControlProxy 成员符号抽取'],
 ['scripts/strings_scan.js','replay','字符串扫描 + key=/构建路径脱敏'],
 ['scripts/literals_curated.js','replay','精选字面量输出'],
 ['scripts/build_audit.js','replay','manifest/cert/已安装树对账'],
 ['scripts/build_stats.js','replay','计数汇总'],
 ['scripts/cross_app_usage.js','replay','同批桶词法引用汇总'],
 ['scripts/build_manifest.js','replay','本 manifest 生成器'],
 ['scripts/probe_pen.sh','recorded','设备安装树只读探针（ssh stdin）'],
 ['scripts/probe_md5.sh','recorded','设备 md5sum/size 只读探针'],
 ['scripts/probe_live.sh','recorded','miniapp maps/applog 只读探针'],
 ['scripts/probe_dbschema.sh','recorded','sqlite schema 只读探针'],
 ['scripts/probe_dbcounts.sh','recorded','表行数与日志命中只读探针'],
 ['scripts/probe_logs.sh','recorded','YD_PEN_APP.log parentcontrol 行只读摘录']
];
const entries=[]; let i=0;
for(const [file,mode,desc] of items){
 const p=path.join(base,file); const b=fs.readFileSync(p); const sha=crypto.createHash('sha256').update(b).digest('hex');
 i++; entries.push({alias:'L5-11#'+i, eid:'E-'+sha.slice(0,12), file, bytes:b.length, sha256:sha, tier:'Tier 1', mode, desc});
}
const manifest={bucket:'L5-11', title:'家长管控', rubric:'A', snapshot:'SNAP-2026-12-15', generated:'2026-12-16', source:{appid:'8001671616562847', preset_amr:'oem/secondary/etc/miniapp/resources/presetpkgs/8001671616562847.amr', installed_tree:'/userdisk/secondary/miniapp/data/mini_app/pkg/8001671616562847/b'}, redaction:['不含完整 SN / 设备名 / 用户标识前缀','不含本机绝对路径与盘符路径；脚本用 __dirname','不含 pen-ip 与构建机路径（已替换为占位）','.so 内 3 条 key= 签名盐值已脱敏为 key=<redacted>','数据库只取 schema/pragma/行数，不取行内容'], entries};
fs.writeFileSync(path.join(base,'manifest.json'),JSON.stringify(manifest,null,1));
console.log('entries',entries.length); for(const e of entries) console.log(e.alias, e.eid, e.file, e.bytes);