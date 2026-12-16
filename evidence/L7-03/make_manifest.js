// L7-03: compute sha256 / E-id for evidence artifacts and write manifest.json
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const D='L7-03';
const items=[
 ['scan_switches.py','replay','Tier1','replay','read-only scanner: rootfs_x ELF + .amr members for USE_* env switches, switch tokens, test/corp URLs (QuickJS atom length repair; sn= redacted).'],
 ['switch_hits.json','replay','Tier1','replay','scanner output: inverted maps env_switches/tokens/test_urls/plain_http_urls/corp_strings with source list (relative paths only).'],
 ['summarize_scan.js','replay','Tier1','replay','local summarizer for switch_hits.json -> switch_summary.txt.'],
 ['switch_summary.txt','replay','Tier1','replay','human-readable rollup of env names, tokens, test URLs, plain-http URLs and corp strings.'],
 ['build_matrix.js','replay','Tier1','replay','builds per-library switch matrix from switch_hits.json + docs/L5-00 appid->name table.'],
 ['switch_matrix.tsv','replay','Tier1','replay','51 rows: per-app/per-lib env switches, switch tokens, test URLs and corp hosts.'],
 ['switch_matrix_summary.json','replay','Tier1','replay','summary stats, token file counts, per-app and system-lib detail.'],
 ['disasm_env_switch.py','replay','Tier1','replay','AArch64 capstone disassembler (ELF64 dynsym + PLT relocation annotation) for YEnvironment/JSGlobalProxy/YMathBookCommon switch functions.'],
 ['disasm_env_switch.txt','replay','Tier1','replay','disassembly: usingTestUrl/usingDevUrl/contains/value/setValue, isUsingTestMode, getMathBookTestUrl/formatMathBookUrl/shouldUseTestServer.'],
 ['probe_pen_env.sh','replay','Tier1','replay','read-only pen probe script: scan /proc/*/environ for USE_* names (values never printed).'],
 ['pen_env_probe.txt','recorded','Tier1','recorded','pen probe output: 159 readable processes, 0 with USE_* vars; pid1 matched names empty.'],
 ['probe_pen_syscfg.sh','replay','Tier1','replay','read-only pen probe script: list sys_config.conf and debug.cfg keys with values masked.'],
 ['pen_sys_config_probe.txt','recorded','Tier1','recorded','pen probe output: sys_config.conf 231 B / 15 keys, 0 test|env|url keys; debug.cfg 112 B save_* keys only.'],
 ['notes.md','recorded','Tier1','recorded','method, scope, redaction, limitations, replay commands and cross-card relations.'],
 ['make_manifest.js','replay','Tier1','replay','manifest generator: sha256/E-id computation for evidence/L7-03 artifacts.'],
];
const arts=items.map(([file,replay,tag,replayTag,desc],i)=>{
  const buf=fs.readFileSync(path.join(__dirname,file));
  const sha=crypto.createHash('sha256').update(buf).digest('hex');
  return {alias:D+'#'+(i+1), id:'E-'+sha.slice(0,12), path:'evidence/L7-03/'+file, sha256:sha, bytes:buf.length, replay, tags:[tag,replayTag], description:desc};
});
const man={bucket:D, snapshot:'SNAP-2026-12-15', schema:'L7-03 manifest v1', note:'E-<sha256[:12]> 指向 evidence/L7-03/ 下的公开脱敏加工产物；Tier 0 原始 ELF/AMR 未落盘，仅以服务端只读扫描派生文本。', updated_at:'2026-12-15', artifacts:arts};
fs.writeFileSync(path.join(__dirname,'manifest.json'), JSON.stringify(man,null,2)+'\n','utf8');
for(const a of arts) console.log(a.alias, a.id, a.bytes, a.path.split('/').pop());