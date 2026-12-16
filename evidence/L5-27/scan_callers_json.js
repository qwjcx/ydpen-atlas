'use strict';
// 从 ../../<桶>/atom_tables.json 中检索直接引用 falcon://8080212246010681/wordbook 的外部 app（只读）。
// 在 evidence/L5-27/ 下运行：node scan_callers_json.js
const fs=require('fs'),path=require('path');
const base=path.resolve(__dirname, process.argv[2]||path.join('..','..'));
const needle='8080212246010681';
const urlRe=new RegExp('falcon://'+needle+'/wordbook');
const cov=JSON.parse(fs.readFileSync(path.resolve(base,'..','coverage.json'),'utf8'));
const buckets=Array.isArray(cov.buckets)?cov.buckets:Object.values(cov.buckets||{});
const titleOf=id=>{const x=buckets.find(b=>b.id===id);return x?x.title:'';};
const apps=[];
for(const b of fs.readdirSync(base)){
  const dir=path.join(base,b); let st; try{st=fs.statSync(dir);}catch(e){continue;} if(!st.isDirectory()) continue;
  for(const fn of fs.readdirSync(dir)){
    if(!/atom.*\.json$/i.test(fn) && fn!=='02_atoms.json') continue;
    let d; try{d=JSON.parse(fs.readFileSync(path.join(dir,fn),'utf8'));}catch(e){continue;}
    if(!d||typeof d!=='object') continue;
    for(const mod of Object.keys(d)){
      const v=d[mod]; if(!v||!Array.isArray(v.atoms)) continue;
      const at=v.atoms.map(x=>typeof x==='string'?x:x.s).filter(x=>typeof x==='string');
      const urls=at.filter(x=>urlRe.test(x));
      if(!urls.length) continue;
      apps.push({bucket:b,title:titleOf(b),evidence:path.posix.join('evidence',b,fn),module:mod,url:urls[0],
        commands:at.filter(x=>['containsItem','addToWordBook','deleteFromWordBook','loadItems','handleLoginStatusChanged'].includes(x)),
        events:at.filter(x=>['addWordFinish','deleteWordFinish','checkWordFinish','loadItemsFinished','loadIncItemsFinished'].includes(x)),
        has_service_proxy:at.includes('$service_proxy'), has_sendCommand:at.includes('sendCommand')});
    }
  }
}
fs.writeFileSync(path.join(__dirname,'cross_app_callers.json'), JSON.stringify({scanned:'evidence/*/atom_tables.json, 02_atoms.json', note:'只统计已存在 atom_tables 的桶；未覆盖尚无派生证据的桶', caller_count:apps.length, apps},null,1));
console.log(JSON.stringify({caller_count:apps.length, apps:apps.map(a=>a.bucket+' '+a.title+' '+a.module)},null,1));
