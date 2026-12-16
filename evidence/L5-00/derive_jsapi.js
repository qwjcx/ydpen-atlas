
// Class-qualified JSAPI usage table for L5-00. Usage: node derive_jsapi.js
const fs=require('fs'), path=require('path');
const HERE=__dirname, EV=path.resolve(HERE,'..');
const ju=JSON.parse(fs.readFileSync(path.join(HERE,'jsapi_usage.json'),'utf8'));
const camel=s=>/[a-z][A-Z]/.test(s);
const name2cls={};
const add=(cls,members)=>{for(const m of members){name2cls[m]=name2cls[m]||new Set();name2cls[m].add(cls);}};
const coreMeta={},secMeta={};
for(const l of fs.readFileSync(EV+'/L4-01/core_members.tsv','utf8').split(/\r?\n/).slice(1)){if(!l)continue;const c=l.split('\t');if(c[1]==='lifecycle')continue;if(!coreMeta[c[0]])coreMeta[c[0]]={module:(ju.vocab.core_module_map[c[0]]||{}).module,members:new Set()};coreMeta[c[0]].members.add(c[2]);}
for(const [cls,v] of Object.entries(coreMeta)) add(cls,v.members);
const sc=JSON.parse(fs.readFileSync(EV+'/L4-02/raw/libjsapi_export_methods_classified.json','utf8'));
for(const [cls,mod] of Object.entries(ju.vocab.sec_module_map)){const ms=(sc[cls]||{}).jq_methods||[];secMeta[cls]={module:mod,members:new Set(ms)};add(cls,ms);}
const uniqueMember={};
for(const [cls,v] of Object.entries({...coreMeta,...secMeta})) uniqueMember[cls]=[...v.members].filter(m=>camel(m)&&name2cls[m].size===1).sort();
const per=ju.summary.per_app;
function rowsFor(meta,kind){
 const rows=[];
 for(const [cls,v] of Object.entries(meta)){
  const um=uniqueMember[cls]; let appsU=0; const appMap={};
  for(const [id,j] of Object.entries(per)){const bag=kind==='core'?(j.core_members[cls]?j.core_members[cls].members:[]):(j.sec_members[cls]?j.sec_members[cls].members:[]); const hits=um.filter(m=>bag.includes(m)); if(hits.length)appsU++; for(const m of hits)(appMap[m]=appMap[m]||[]).push(id);}
  const modApps=Object.keys(per).filter(id=>per[id].module_literals.includes(v.module));
  rows.push({class:cls,module:v.module,vocab_members:v.members.size,unique_camel:um.length,apps_unique_camel:appsU,apps_module_literal:modApps.length,top_unique_members:Object.entries(appMap).sort((a,b)=>b[1].length-a[1].length).slice(0,10).map(([m,ids])=>({member:m,apps:ids.length}))});
 }
 return rows;
}
const coreRows=rowsFor(coreMeta,'core'), secRows=rowsFor(secMeta,'sec');
const shared=Object.entries(name2cls).filter(([m,s])=>s.size>1).map(([m,s])=>m+'('+s.size+')');
fs.writeFileSync(path.join(HERE,'jsapi_class_table.json'),JSON.stringify({method:'lexical atom hits over 38 installed apps; unique_camel = camelCase member name occurring in exactly one Proxy class vocabulary; apps_module_literal = apps whose atom set contains the exact registered module-name atom',core:coreRows,secondary:secRows,shared_names:shared},null,1));
console.log('core',coreRows.map(r=>r.class+': modLit='+r.apps_module_literal+' uniqCamelApps='+r.apps_unique_camel).join(' | '));
console.log('sec',secRows.map(r=>r.class+': modLit='+r.apps_module_literal+' uniqCamelApps='+r.apps_unique_camel).join(' | '));
