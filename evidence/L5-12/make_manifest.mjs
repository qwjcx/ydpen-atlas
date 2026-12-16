import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import { fileURLToPath } from 'url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const DESC = [
 ['stats.json','本桶计数汇总：文件/字节/js.bin/atom/require 边/页/图片/cert/UI 文案'],
 ['atom_tables.json','97 个 js.bin 的 QuickJS atom 表（20571 atom，宽字符 372）'],
 ['depgraph.json','require 依赖图：97 节点 / 548 边 / 27 根 / 0 悬空'],
 ['pages.json','25 条页面路由 → 实现模块 / 主题壳（dictpen·apollo·y06）映射'],
 ['jsapi_usage.json','本 app JS*Proxy 成员在 JS atom 中的引用面（104/234）+ 框架模块字面量 + 基础设施 atom'],
 ['ui_strings.json','54 个模块的宽字符中文 UI 文案 371 条'],
 ['img_audit.json','图片对账：盘上 713（png 655/jpg 56/gif 1/jpeg 1），atom 引用 189'],
 ['so_endpoints.json','两个 .so 的可读串提取：URL、39 条 /studygroup API、47 张表、注册串、init 导出、签名符号名'],
 ['elf_report.json','两个 .so 的 ELF64 全量解析：段/DT_NEEDED/dynsym 全表/6 个 JS*Proxy 类成员'],
 ['app_audit.txt','manifest/cert 对盘上逐条 size+md5 对账（811 条，809 一致，2 条 .so 路径改名）'],
 ['appid_constants.json','Constant 模块内 87 组 appid↔别名（含自身 StudyGroup）'],
 ['device_probe.txt','设备只读探针（recorded）：安装树/数据目录/studygroup.db 413696 B/47 张表名/进程映射'],
 ['README.md','方法、复现步骤、口径与保密边界'],
 ['elf_scan.mjs','脚本：ELF64 解析器（dynsym/NEEDED/RUNPATH/JS*Proxy 成员）'],
 ['build_evidence.mjs','脚本：atom 解析、require 图、页面映射、JSAPI 使用面、图片对账、.so 串提取、stats'],
 ['build_extras.mjs','脚本：appid 常量表、签名符号名、device_probe.txt'],
 ['make_manifest.mjs','脚本：生成本 manifest.json'],
 ['fetch_a.sh','脚本：设备只读 tar 取回 a/ 树到 raw/a（需传 pen-ip 与密钥路径）'],
 ['probe_tree.sh','脚本：设备只读探针（ls/du/find/ps/maps/表名）']
];
const entries=[]; let i=1;
for(const [file,desc] of DESC){
  const b=fs.readFileSync(path.join(HERE,file));
  const sha=crypto.createHash('sha256').update(b).digest('hex');
  const mode = file.endsWith('.sh') ? 'recorded' : (file==='device_probe.txt' ? 'recorded' : 'replay');
  entries.push({alias:'L5-12#'+(i++), eid:'E-'+sha.slice(0,12), file, bytes:b.length, sha256:sha, tier:'Tier 1', mode, desc});
}
const manifest={
 bucket:'L5-12', title:'学习营', rubric:'A', snapshot:'SNAP-2026-12-15', generated:'2026-12-16',
 source:{
  appid:'8001673244388308',
  installed_tree:'/userdisk/secondary/miniapp/data/mini_app/pkg/8001673244388308/a (fetched read-only via ssh tar; kept in raw/a, not published)',
  preset_amr:'oem/secondary/etc/miniapp/resources/presetpkgs/8001673244388308.amr (8,369,947 B, sha256 4e2c1808c3b9..., 813 members; matches installed manifest.json sha256 1ceffc3b69a5...)'
 },
 redaction:[
  '无完整 SN / 无设备 IP（<pen-ip>）/ 无本机绝对路径',
  '.so 内构建机源码路径串已剔除（22 条）',
  'device_probe 只含路径/大小/计数/表名，不含表行与用户内容',
  '未收录任何密钥/凭据值；仅保留签名字段与函数符号名'
 ],
 entries
};
fs.writeFileSync(path.join(HERE,'manifest.json'), JSON.stringify(manifest,null,1));
console.log('entries', entries.length);
for(const e of entries) console.log(e.alias, e.eid, e.file, e.bytes);
