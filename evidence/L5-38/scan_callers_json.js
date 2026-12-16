'use strict';
// 从 ../<桶>/atom_tables.json（evidence 目录）检索直接引用 falcon://8080292157485624/history 的外部 app（只读）。
// 在 evidence/L5-38/ 下运行：node scan_callers_json.js [evidence_dir]
const fs=require('fs'),path=require('path');
const base=process.argv[2]?path.resolve(process.argv[2]):path.resolve(__dirname,'..');
const needle='8080292157485624';
const urlRe=new RegExp('falcon://'+needle+'/history');
const cov=JSON.parse(fs.readFileSync(path.resolve(base,'..','coverage.json'),'utf8'));
const buckets=Array.isArray(cov.buckets)?cov.buckets:Object.values(cov.buckets||{});
const titleOf=id=>{const x=buckets.find(b=>b.id===id);return x?x.title:'';};
const apps=[]; const bucketsWithAppid=new Set(); const appidTableRefs=[]; const bucketsScanned=new Set();
for(const b of fs.readdirSync(base)){
  if(b==='L5-38') continue;
  const dir=path.join(base,b); let st; try{st=fs.statSync(dir);}catch(e){continue;} if(!st.isDirectory()) continue;
  for(const fn of fs.readdirSync(dir)){
    if(!/atom.*\.json$/i.test(fn)) continue;
    let d; try{d=JSON.parse(fs.readFileSync(path.join(dir,fn),'utf8'));}catch(e){continue;}
    if(!d||typeof d!=='object') continue;
    bucketsScanned.add(b);
    for(const mod of Object.keys(d)){
      const v=d[mod]; if(!v||!Array.isArray(v.atoms)) continue;
      const at=v.atoms.map(x=>typeof x==='string'?x:x.s).filter(x=>typeof x==='string');
      if(at.includes(needle)){
        bucketsWithAppid.add(b);
        const i=at.indexOf(needle);
        appidTableRefs.push({bucket:b,title:titleOf(b),evidence:path.posix.join('evidence',b,fn),module:mod,context:at.slice(Math.max(0,i-2),i+3),has_sendCommand:at.includes('sendCommand'),has_service_proxy:at.includes('$service_proxy')});
      }
      const urls=at.filter(x=>urlRe.test(x));
      if(urls.length){
        apps.push({bucket:b,title:titleOf(b),evidence:path.posix.join('evidence',b,fn),module:mod,url:urls[0],
          commands:at.filter(x=>['addHistory','containHistory','removeHistory','removeAll'].includes(x)),
          events:at.filter(x=>['loadHistoryFinish','clearHistoryFinish','removeHistoryFinish','addHistoryFinish','checkHistoryFinish'].includes(x)),
          has_service_proxy:at.includes('$service_proxy'), has_sendCommand:at.includes('sendCommand')});
      }
    }
  }
}
fs.writeFileSync(path.join(__dirname,'cross_app_callers.json'), JSON.stringify({
  scanned:'evidence/<桶>/atom_tables.json（只读）；已扫描桶数='+bucketsScanned.size,
  note:'只统计已存在 atom_tables 的桶；未覆盖尚无派生证据的桶。其它桶出现 appid 字面量仅作共享常量表（appid→History 名称映射）项，不代表调用；addHistory 原子在其它桶 0 命中。',
  url_pattern:'falcon://'+needle+'/history',
  url_match_count:apps.length,
  callers:apps,
  appid_literal_buckets:bucketsWithAppid.size,
  appid_literal_refs:appidTableRefs
},null,1));
console.log(JSON.stringify({buckets_scanned:bucketsScanned.size,url_match_count:apps.length,appid_literal_buckets:bucketsWithAppid.size},null,1));
