const fs=require('fs');
const j=JSON.parse(fs.readFileSync('elf_report.json','utf8'));
const r=Object.values(j).find(x=>x.soname==='libjsapi_translator.so');
const out=[];
for(const x of r.exported_named){ const m=x.name.match(/^_ZN17JSTranslatorProxy(\d+)([A-Za-z0-9_]+)E(.*)$/); if(m){ const ml=+m[1]; const meth=m[2].slice(0,ml); const rest=m[2].slice(ml)+m[3]; out.push({method:meth,api:/JQFunctionCallbackInfo/.test(rest),sym:x.name,size:x.size}); } }
out.sort((a,b)=>a.method.localeCompare(b.method));
console.log('total',out.length); for(const o of out) console.log((o.api?'API ':'SIG ')+o.method+' '+o.size+' '+o.sym);
fs.writeFileSync('jsapi_methods.json',JSON.stringify(out,null,1));