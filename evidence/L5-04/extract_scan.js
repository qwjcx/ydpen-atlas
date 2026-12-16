const fs=require('fs');
const src='../L4-06/amr_scan.json';
const txt=fs.readFileSync(src,'utf8').replace(/^\uFEFF/,'');
console.log('bytes',txt.length,'lines',txt.split('\n').length,'head',JSON.stringify(txt.slice(0,80)));
let arr=[];
try { const j=JSON.parse(txt); arr=Array.isArray(j)?j:(j.apps||j.items||[]); } catch(e1) {
  for(const line of txt.split('\n')) { const s=line.trim(); if(!s) continue; try{ arr.push(JSON.parse(s)); }catch(e2){} }
}
console.log('arrlen',arr.length);
const a=arr.find(x=>JSON.stringify(x).includes('8001657101235091'));
if(!a){console.log('notfound');process.exit(0);}
fs.writeFileSync('amr_scan_entry.json',JSON.stringify(a,null,1));
console.log('found',a.rel,a.file_size,a.sha256);
console.log('zip',JSON.stringify(a.zip));
console.log('manifest',JSON.stringify(a.manifest));
console.log('cert',JSON.stringify(a.cert));
console.log('cov',JSON.stringify(a.coverage),'verify',JSON.stringify(a.verify));