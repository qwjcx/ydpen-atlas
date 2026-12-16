const fs=require('fs');
const files=['libbusiness_translator.so','libjsapi_translator.so'].map(f=>'_work/app/libs/arm64-orange/'+f);
for(const f of files){
  const b=fs.readFileSync(f);
  const runs=[]; let cur=[];
  for(let i=0;i<b.length;i++){ const c=b[i]; if(c>=32&&c<127){cur.push(c);} else { if(cur.length>=6) runs.push(Buffer.from(cur).toString('latin1')); cur=[]; } }
  if(cur.length>=6) runs.push(Buffer.from(cur).toString('latin1'));
  console.log('==', f.split('/').pop(), 'strings>=6:', runs.length);
  const urls=[...new Set(runs.filter(s=>/https?:\/\//.test(s)).map(s=>s.replace(/[\u0000-\u001f]/g,'')))].slice(0,80);
  console.log('URLS:', urls.length); urls.forEach(u=>console.log('  ', u.slice(0,200)));
  const hosts=[...new Set(runs.flatMap(s=>{const m=s.match(/([a-z0-9-]+\.)+(com|cn|net|org|io|cc|top|xyz)(?![a-z])/ig)||[]; return m;}))];
  console.log('HOSTS:', hosts.slice(0,60).join(', '));
  const apis=[...new Set(runs.filter(s=>/^\/[a-z_]*(translate|trans|nmt|ocr|dict|query|api)[a-z_\/0-9-]*$/i.test(s)))].slice(0,60);
  console.log('APIPATHS:', apis.join(', '));
  const models=[...new Set(runs.filter(s=>/qwen|nmt|\.rknn|model|\.bin$|\.dat$|encrypt|libmini|translate/i.test(s)&&s.length<100))].slice(0,120);
  console.log('MODELISH:', models.join(' | '));
}