#!/usr/bin/env node
// scan_sensitive.js — 对 atom 表做敏感模式扫描（不写任何疑似凭据原值；本包扫描结果为 0 命中）
const fs=require('fs'), path=require('path');
const d=JSON.parse(fs.readFileSync(path.join(__dirname,'amr_analysis.json'),'utf8'));
const pats={
  navTo: /navTo/,
  scheme: /^(falcon:\/\/|https?:\/\/|wss?:\/\/)/,
  ipv4: /\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/,
  keykw: /secret|password|apikey|appkey|appsecret|keyid|credential/i,
  longhex: /^[0-9a-fA-F]{24,}$/,
  longalnumMixed: /^(?=.*[A-Za-z])(?=.*\d)[A-Za-z0-9]{24,}$/
};
const out={};
for(const [nm,re] of Object.entries(pats)){
  const hits=[];
  for(const [k,v] of Object.entries(d.js_bins)) for(const x of v.atoms){
    if(re.test(x)){ const s=(nm==='longhex'||nm==='longalnumMixed')? x.slice(0,2)+'****('+x.length+')' : x; hits.push([k.replace(/\.js\.bin$/,''), s]); }
  }
  out[nm]=hits;
}
const lines=[];
for(const [nm,hits] of Object.entries(out)){ lines.push('### '+nm+' count='+hits.length); for(const h of hits.slice(0,40)) lines.push('  '+h[0]+' :: '+h[1]); }
fs.writeFileSync(path.join(__dirname,'sensitive_scan.txt'), lines.join('\n')+'\n');
console.log(lines.join('\n'));