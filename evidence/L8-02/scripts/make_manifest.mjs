import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import { fileURLToPath } from 'url';
const DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DESC = {
  'EVIDENCE.md': ['doc','recorded','本桶证据说明：采集条件、方法、规模、重放、脱敏与局限'],
  '01_elf_exec_imports.tsv': ['output','replayable','230 个含执行族/ubus 导入或关注名单 ELF：路径/字节/sha12/dynsym 计数/导入符号'],
  '02_script_inventory.tsv': ['output','replayable','268 个 #! 脚本：路径/字节/sha12/权限/行数/shebang'],
  '03_script_hits_vendor.tsv': ['output','replayable','厂商脚本高危关键词命中（剔除 perl 工具链/rockchip-test）'],
  '04_elf_cmd_strings.tsv': ['output','replayable','关注 ELF 的命令串命中：ubus 命令/update_engine/sh -c/sys_config/adb'],
  '05_config_consumers.tsv': ['output','replayable','厂商脚本对 sys_config/wpas/debug.cfg/usb_config/bt/ota 的消费行'],
  '06_jsapi_key_exports.tsv': ['output','replayable','libjsapi_export* 执行/文件/ADB 相关导出符号（地址/大小）'],
  '07_env_channel_inventory.tsv': ['output','replayable','通道×调用方×身份鉴权×可控输入×风险 合成清单（防御性）'],
  '08_scan_summary.json': ['output','replayable','扫描计数、导入 tally、init.d/mode 表、jq 探针、ubus 导入方'],
  'jsapi_execshell_disasm.json': ['output','replayable','JSGlobalProxy execShell/createFile/createDirectory/reboot/removeStartupScanFile 反汇编 BL 解析'],
  'yshell_exec_disasm.json': ['output','replayable','YDALBASEAPI::YShell::exec 调用解析（open/popen/fread/pclose）'],
  'console_run_disasm.json': ['output','replayable','youdao_console_run 调用解析（system + popen 式分支）'],
  'yshell_defs.json': ['output','replayable','YShell/execShell 定义定位（libyddal_base_core.so @0xcf948 等）'],
  'scan_bundle.json': ['output','replayable','扫描原始 JSON（供复算）'],
  'scripts/scan_exec_surfaces.py': ['script','replayable','服务器只读扫描脚本（ROOTFS_X 由环境传入）'],
  'scripts/probe_jsapi_execshell.py': ['script','replayable','JSAPI execShell 反汇编探针（TARGET 由环境传入）'],
  'scripts/probe_func.py': ['script','replayable','通用函数反汇编+BL 解析探针'],
  'scripts/find_defined_symbols.py': ['script','replayable','全树 dynsym 定义符号定位'],
  'scripts/build_evidence.mjs': ['script','replayable','本地汇总脚本：bundle -> TSV/JSON'],
  'scripts/make_manifest.mjs': ['script','replayable','清单生成脚本（sha256 -> E-id）'],
};
function walk(d){let o=[];for(const fn of fs.readdirSync(d)){const p=path.join(d,fn);const st=fs.statSync(p);if(st.isDirectory())o=o.concat(walk(p));else if(fn!=='manifest.json')o.push(p);}return o;}
const entries=[];
for(const p of walk(DIR).sort()){
  const rel=path.relative(DIR,p).split(path.sep).join('/');
  if(rel==='scripts/scan_stderr.txt' && fs.statSync(p).size===0){continue;}
  const buf=fs.readFileSync(p);
  const sha=crypto.createHash('sha256').update(buf).digest('hex');
  const d=DESC[rel]||['output','replayable','附加证据'];
  entries.push({id:'E-'+sha.slice(0,12),sha256:sha,path:'evidence/L8-02/'+rel,kind:d[0],tier:'Tier1',replay:d[1],size:buf.length,description:d[2]});
}
const m={
  bucket:'L8-02', title:'命令执行通道', rubric:'F', snapshot:'SNAP-2026-12-15',
  generated_at:'2026-12-16',
  capture:{
    source:'server extracted system_a erofs tree <rootfs_x> (static, SNAP-2026-12-15); read-only; no device writes',
    method:'Python 3.12.3 + pyelftools (.dynsym/.rela.plt) + capstone ARM64 BL resolution; walk all file types; local Node.js aggregation',
    scale:'files walked 5149 (regular 4035 + symlinks 1114); ELF magic 1069; scripts 268; /etc/init.d entries 24'
  },
  redaction:'no SN/IP/hostname/hardcoded credential; adbd_auth.sh MD5 value excluded (<md5-redacted>); server path as <rootfs_x>; file ids are sha256[:12]',
  address_rule:'证据 ID = E-<sha256[:12]>；sha256 为文件整文件哈希；path 相对仓库根',
  entries
};
fs.writeFileSync(path.join(DIR,'manifest.json'),JSON.stringify(m,null,1)+'\n');
console.log('entries',entries.length); for(const e of entries) console.log(e.id,e.path,e.size);
