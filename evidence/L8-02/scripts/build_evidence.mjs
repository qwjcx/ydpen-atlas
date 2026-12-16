import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const b = JSON.parse(fs.readFileSync(path.join(DIR,'scan_bundle.json'),'utf8'));

const EXEC = new Set(['system','popen','pclose','execl','execlp','execle','execv','execvp','execvpe','execve','execveat','posix_spawn','posix_spawnp','fork','vfork','daemon','wordexp','dlopen','dlsym']);
const NOISE = /perl5|\/perl|json_pp|pod2|h2ph|xsubpp|splain|prove|perlivp|enc2xs|cpan|corelist|instmodsh|zipdetails|ptar|shasum|streamzip|h2xs|mk_cmds|compile_et|encode|perlbug|perldoc|pl2pm|piconv|encguess|podchecker|rockchip-test/;

// 01 elf exec imports
let out = ['#path\tbytes\tsha12\tdefined\tundefined\texec_imports\texec_defined'];
for (const r of b.elf_rows) {
  out.push([r.path, r.bytes, r.sha12, r.def, r.und, (r.exec_imports||[]).join(','), (r.exec_defined||[]).join(',')].join('\t'));
}
fs.writeFileSync(path.join(DIR,'01_elf_exec_imports.tsv'), out.join('\n')+'\n');

// 02 scripts inventory
out = ['#path\tbytes\tsha12\tmode\tlines\tshebang'];
for (const r of b.scripts_rows) out.push([r.path, r.bytes, r.sha12, r.mode, r.lines, r.shebang].join('\t'));
fs.writeFileSync(path.join(DIR,'02_script_inventory.tsv'), out.join('\n')+'\n');

// 03 script hits vendor only
const vendorHits = b.script_hits.filter(h=>!NOISE.test(h.path));
out = ['#tag\tpath:line\ttext'];
for (const h of vendorHits) out.push([h.tag, h.path+':'+h.line, h.text].join('\t'));
fs.writeFileSync(path.join(DIR,'03_script_hits_vendor.tsv'), out.join('\n')+'\n');

// 04 elf command strings
out = ['#tag\tpath\ttext'];
for (const c of b.cmd_strings) out.push([c.tag, c.path, c.text.replace(/\t/g,' ')].join('\t'));
fs.writeFileSync(path.join(DIR,'04_elf_cmd_strings.tsv'), out.join('\n')+'\n');

// 05 config consumers
out = ['#tag\tpath:line\ttext'];
for (const c of b.config_lines) out.push([c.tag, c.path+':'+c.line, c.text].join('\t'));
fs.writeFileSync(path.join(DIR,'05_config_consumers.tsv'), out.join('\n')+'\n');

// 06 jsapi key exports (meaningful only)
const KEY = /execShell|setAdbEnable|getAdbEnable|createFile|createDirectory|removeStartupScanFile|resetFactory|rebootER|powerOff|JSProcess|JSFsModule|JSHttp|JSDatabase|JSBlueToothProxy6remove|onRemoveDevice|onStartDownload|setDownloadPause/;
const jr = b.jsapi_rows.filter(r=>KEY.test(r.symbol));
out = ['#path\tsymbol\taddr\tsize'];
for (const r of jr) out.push([r.path, r.symbol, r.addr, r.size].join('\t'));
fs.writeFileSync(path.join(DIR,'06_jsapi_key_exports.tsv'), out.join('\n')+'\n');

// 08 summary json
const tally = {};
for (const r of b.elf_rows) for (const s of (r.exec_imports||[])) tally[s]=(tally[s]||0)+1;
const withExecFam = b.elf_rows.filter(r=>(r.exec_imports||[]).some(s=>EXEC.has(s))).length;
const withConsole = b.elf_rows.filter(r=>(r.exec_imports||[]).includes('youdao_console_run')).length;
const ubusImporters = b.elf_rows.filter(r=>(r.exec_imports||[]).some(s=>s.startsWith('ubus_'))).map(r=>r.path);
const hitTags = {}; for (const h of b.script_hits) hitTags[h.tag]=(hitTags[h.tag]||0)+1;
const vendorTag = {}; for (const h of vendorHits) vendorTag[h.tag]=(vendorTag[h.tag]||0)+1;
const cfgTags = {}; for (const c of b.config_lines) cfgTags[c.tag]=(cfgTags[c.tag]||0)+1;
const summary = {
  meta: b.meta,
  counts: {
    files_walked: b.meta.files_walked, symlinks: b.meta.symlinks, regular_files: b.meta.files_walked - b.meta.symlinks,
    elf_magic_files: b.meta.elf_count, elf_with_dynsym_exec_rows: b.elf_rows.length,
    elf_with_exec_family_import: withExecFam, elf_importing_youdao_console_run: withConsole,
    scripts_total: b.meta.script_count, initd_entries: b.initd.length, initd_executable: b.initd.filter(x=>x.mode==='0755').length,
    jsapi_libs_scanned: b.jsapi_libs.length, jsapi_key_rows: jr.length, jq_probe_symbols: b.jq_probe.length,
    script_hit_tags_all: hitTags, script_hit_tags_vendor: vendorTag, config_consumer_tags: cfgTags,
  },
  import_tally: tally,
  youdao_console_run_importers: b.elf_rows.filter(r=>(r.exec_imports||[]).includes('youdao_console_run')).map(r=>r.path),
  ubus_importers: ubusImporters,
  jq_probe: b.jq_probe,
  initd: b.initd,
  mode_rows: b.mode_rows,
};
fs.writeFileSync(path.join(DIR,'08_scan_summary.json'), JSON.stringify(summary, null, 1));
console.log(JSON.stringify(summary.counts, null, 1));
console.log('execfam ELFs', withExecFam, 'console', withConsole, 'jsapi_key_rows', jr.length);
console.log('import_tally', JSON.stringify(tally));
