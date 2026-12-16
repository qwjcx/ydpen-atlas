#!/usr/bin/env node
// Raw-byte endpoint scan for L5-32: all *.js.bin (incl. post-atom-table bytecode) + both .so.
// Output: net_scan.json (URL/domain hits after masking token-like runs; no bins copied).
const fs=require('fs'),path=require('path');
const OUT=__dirname; const APP=process.env.L532_TREE||path.resolve(OUT,'..','..','..','vault_evidence_raw','L5-32','b');
const urlRe=/https?:\/\/[A-Za-z0-9._~:\/?#\[\]@!$&'()*+,;=%-]{4,}/g;
const hostRe=/\b(?:[a-z0-9-]+\.)+(?:com|cn|net|org|io)\b/g;
function mask(s){return s.replace(/[A-Za-z0-9_\-]{28,}/g,t=>t.slice(0,3)+'****').replace(/\b[a-z0-9-]+\.corp\./g,'****.corp.');}
function walk(d,rel,acc){for(const f of fs.readdirSync(d).sort()){const p=path.join(d,f),r=rel?rel+'/'+f:f;const st=fs.statSync(p);if(st.isDirectory())walk(p,r,acc);else acc.push({rel:r,full:p,size:st.size});}}
const all=[];walk(APP,'',all);
const urls={},hosts={},perFile={};let scanned=0,bytes=0,strings=0;
for(const f of all.filter(x=>x.rel.endsWith('.js.bin')||x.rel.endsWith('.so'))){
  const d=fs.readFileSync(f.full); scanned++; bytes+=d.length; const t=d.toString('latin1');
  let hitU=0,hitH=0; let m;
  while((m=urlRe.exec(t))){const u=mask(m[0].slice(0,200));urls[u]=(urls[u]||0)+1;hitU++;}
  while((m=hostRe.exec(t))){const h=mask(m[0].toLowerCase());hosts[h]=(hosts[h]||0)+1;hitH++;}
  if(hitU||hitH)perFile[f.rel]={urls:hitU,hosts:hitH};
}
const json={bucket:'L5-32',scanned_files:scanned,scanned_bytes:bytes,url_hits:Object.values(urls).reduce((a,b)=>a+b,0),host_hits:Object.values(hosts).reduce((a,b)=>a+b,0),unique_urls:Object.keys(urls).length,unique_hosts:Object.keys(hosts).length,urls,hosts,per_file:perFile};
fs.writeFileSync(path.join(OUT,'net_scan.json'),JSON.stringify(json,null,1));
console.log(JSON.stringify({scanned_files:scanned,scanned_bytes:bytes,url_hits:json.url_hits,host_hits:json.host_hits,unique_urls:json.unique_urls,unique_hosts:json.unique_hosts}));
console.log('URLS:',Object.keys(urls).slice(0,40).join(' | '));console.log('HOSTS:',Object.keys(hosts).slice(0,40).join(' | '));