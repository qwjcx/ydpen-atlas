// L6-08 evidence normalizer: convert raw collection dumps to sanitized public evidence files.
// Optional argv[2] = rootfs path prefix to strip (default: derives nothing, only regex-free replacements).
const fs = require('fs');
const path = require('path');
const dir = path.resolve(__dirname, '..');
function rd(n){ return fs.readFileSync(path.join(dir, n), 'utf8').replace(/^\uFEFF/, ''); }
const rootPrefix = process.argv[2] || '';
function clean(t){
  if (rootPrefix) t = t.split(rootPrefix.replace(/\/+$/,'') + '/').join('<rootfs_x>/');
  t = t.replace(/\/data1\/hardware\/workspace\/[^\r\n]*/g, '<build-source-path-redacted>');
  return t;
}
let cfg = clean(rd('_raw_configs.txt'));
fs.writeFileSync(path.join(dir, '02_config_contents.txt'), cfg, 'utf8');
let elf = rd('_raw_elf.txt');
elf = elf.replace(/^[^#]*# ELF candidates scanned:/, '# ELF candidates scanned:');
elf = clean(elf);
fs.writeFileSync(path.join(dir, '03_elf_config_refs.txt'), elf, 'utf8');
let strs = clean(rd('_raw_strings.txt'));
fs.writeFileSync(path.join(dir, '04_elf_config_strings.txt'), strs, 'utf8');
let pen = rd('_raw_pen.txt');
const cut = pen.indexOf('===== /userdata/shm');
if (cut > 0) pen = pen.slice(0, cut);
pen = pen.replace(/\r/g,'');
pen = '# read-only pen probe (stdin sh -s); pid values are this sample only\n' + pen;
fs.writeFileSync(path.join(dir, '05_pen_process_probe.txt'), pen, 'utf8');
console.log('ok', cfg.length, elf.length, strs.length, pen.length);