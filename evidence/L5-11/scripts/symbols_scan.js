const fs=require('fs'),path=require('path');
const rep=JSON.parse(fs.readFileSync(path.join(__dirname,'..','elf_report.json'),'utf8'));
function parts(sym){ let i=3; if(sym[i]==='K') i++; const comps=[]; while(i<sym.length&&sym[i]!=='E'){ let j=i; while(j<sym.length&&sym[j]>='0'&&sym[j]<='9') j++; if(j===i) break; const ln=parseInt(sym.slice(i,j),10); if(!isFinite(ln)||j+ln>sym.length) break; comps.push(sym.slice(j,j+ln)); i=j+ln; } return comps; }
const out={};
for(const rel of Object.keys(rep)){
 const r=rep[rel]; const cls={};
 for(const s of r.exported_named){ if(!s.name||!s.name.startsWith('_ZN')) continue; const p=parts(s.name); if(p.length<2) continue; const c=p.slice(0,-1).join('::'); (cls[c]=cls[c]||[]).push({m:p[p.length-1],type:s.type,size:s.size,value:s.value}); }
 out[rel]={classes:{},nonmangled:r.exported_named.filter(s=>!s.name.startsWith('_Z')&&s.name).map(s=>s.name)};
 for(const c of Object.keys(cls).sort()) out[rel].classes[c]=cls[c];
 console.log('#### '+rel);
 for(const [c,ms] of Object.entries(cls).sort((a,b)=>b[1].length-a[1].length)){ if(/^std::|^rapidjson|^JQuick|^JQ|^unsigned|^_/i.test(c)) continue; if(ms.length<1) continue; console.log('  '+c+' ('+ms.length+'): '+ms.map(x=>x.m).join(', ')); }
 console.log('  nonmangled exports: '+out[rel].nonmangled.join(', '));
}
fs.writeFileSync(path.join(__dirname,'..','so_symbols.json'),JSON.stringify(out,null,1));