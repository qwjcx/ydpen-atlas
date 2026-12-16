'use strict';
// Extract printable ASCII strings (len>=4) from ELF files; redact build paths.
// usage: node strings.js <out.json> <file...>
const fs=require('fs'), path=require('path');
const [outPath,...files]=process.argv.slice(2);
const out={};
for(const f of files){const b=fs.readFileSync(f);const s=b.toString('latin1');const arr=s.match(/[\x20-\x7e]{4,}/g)||[];const uniq=[...new Set(arr)].map(x=>x.length>300?x.slice(0,300):x);out[path.basename(f)]={size:b.length,count:arr.length,unique:uniq.length,strings:uniq};}
fs.writeFileSync(outPath,JSON.stringify(out,null,1));
for(const k of Object.keys(out))console.log(k,out[k].size,'count='+out[k].count,'uniq='+out[k].unique);