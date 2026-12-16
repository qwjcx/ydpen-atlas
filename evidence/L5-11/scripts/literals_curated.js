const fs=require('fs'),path=require('path');
const base=path.resolve(__dirname,'..');
const d=JSON.parse(fs.readFileSync(path.join(base,'so_strings.json'),'utf8'));
const out=[];
for(const rel of Object.keys(d)){
 const seen=new Set(); const kept=[];
 for(const x of d[rel].strings){ let s=x.s; if(seen.has(s)) continue; seen.add(s);
   if(/^_Z|^__|^St\d|^N\d|^ZN|^ZTS|^ZT|^ZNI|^ZTV/.test(s)) continue;
   if(s.length>240) continue;
   if(!/[a-z]{3,}/.test(s)) continue;
   if(/^[A-Za-z0-9+\/]{40,}={0,2}$/.test(s)) continue;
   kept.push(s);
 }
 out.push('##### '+rel+'  ('+kept.length+' curated strings of '+d[rel].count+')'); out.push(...kept); out.push('');
}
fs.writeFileSync(path.join(base,'so_literals.txt'),out.join('\n'));
console.log('lines',out.length);
console.log(out.slice(0,5).join('\n'));