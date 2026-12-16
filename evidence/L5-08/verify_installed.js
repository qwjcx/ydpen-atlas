#!/usr/bin/env node
// verify_installed.js — 对比 pen_probe.txt 的已安装文件 md5 与 cert_map.json（.amr manifest cert）
const fs=require('fs'), path=require('path');
const dir=__dirname;
const cert=JSON.parse(fs.readFileSync(path.join(dir,'cert_map.json'),'utf8'));
const txt=fs.readFileSync(path.join(dir,'pen_probe.txt'),'utf8').split(/\r?\n/);
let inMd5=false, md5={}, sha={};
for(const line of txt){
  if(line.startsWith('=== ALL_MD5')){inMd5=true; continue;}
  if(inMd5 && line.startsWith('=== ')){inMd5=false; continue;}
  if(inMd5){ const m=line.match(/^([0-9a-f]{32})\s+\.\/(.+)$/); if(m) md5[m[2]]=m[1]; }
  const s=line.match(/^([0-9a-f]{64})\s+\S*\/a\/(manifest\.json|app\.js\.bin)$/); if(s) sha[s[2]]=s[1];
}
const keys=Object.keys(cert).sort();
let ok=0, bad=[], missing=[];
for(const k of keys){ if(!(k in md5)) missing.push(k); else if(md5[k]===cert[k].md5) ok++; else bad.push(k); }
const extra=Object.keys(md5).filter(k=>k!=='manifest.json' && !(k in cert));
const out={cert_entries:keys.length, installed_md5_lines:Object.keys(md5).length, matched:ok, mismatched:bad, missing, extra_not_in_cert:extra, manifest_md5_in_pen:md5['manifest.json']||null, manifest_sha256_in_pen:sha['manifest.json']||null, app_js_sha256_in_pen:sha['app.js.bin']||null};
console.log(JSON.stringify(out,null,1));
fs.writeFileSync(path.join(dir,'verify_installed.json'), JSON.stringify(out,null,1)+'\n');
if(bad.length||missing.length||extra.length) process.exit(1);