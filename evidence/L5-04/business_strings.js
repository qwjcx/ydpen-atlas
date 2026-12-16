const fs=require('fs');
const b=fs.readFileSync('_work/app/libs/arm64-orange/libbusiness_translator.so');
let runs=[],cur=[]; for(let i=0;i<b.length;i++){const c=b[i]; if(c>=32&&c<127)cur.push(c); else {if(cur.length>=5)runs.push(Buffer.from(cur).toString('latin1')); cur=[];}}
console.log('== SQL strings =='); [...new Set(runs.filter(s=>/CREATE TABLE|INSERT INTO|SELECT .* FROM|sqlite|translator_history|favorite/i.test(s)))].slice(0,30).forEach(s=>console.log(' ',s.slice(0,400)));
console.log('== other notable =='); [...new Set(runs.filter(s=>/qwen|Qwen|nmt|NMT|dictname|langAdapter|ppl|translate_engine|engine|offline|online|ocr_coco|dictPlurilingualsearch/i.test(s)))].slice(0,60).forEach(s=>console.log(' ',s.slice(0,160)));
const j=JSON.parse(fs.readFileSync('elf_report.json','utf8'));
const r=Object.values(j).find(x=>x.soname==='libbusiness_translator.so');
const cls={}; for(const x of r.exported_named){ const m=x.name.match(/^_ZN7YDALAPI(\d+)([A-Za-z0-9_]+)/); if(!m) continue; const n=+m[1]; const name=m[2].slice(0,n); cls[name]=cls[name]||new Set(); let rest=m[2].slice(n); const mm=rest.match(/^(\d+)([A-Za-z0-9_]+)/); if(mm){ cls[name].add(mm[2].slice(0,+mm[1])); } }
console.log('== YDALAPI classes =='); for(const [k,v] of Object.entries(cls)) console.log(k+' ('+v.size+'): '+[...v].sort().join(', ').slice(0,1200));