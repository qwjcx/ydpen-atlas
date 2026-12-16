const fs=require('fs');
const pk=JSON.parse(fs.readFileSync('elf_report.json','utf8'));
const inst=JSON.parse(fs.readFileSync('inst_elf.json','utf8'));
const pkv=Object.values(pk), inv=Object.values(inst);
function secmap(r){const m={}; for(const s of r.secs) m[s.name]=s.size; return m;}
for(const p of pkv){ const q=inv.find(x=>x.soname.replace('_1100381711','')===p.soname); if(!q){console.log('no match for',p.soname);continue;}
  const pm=secmap(p), qm=secmap(q); console.log('==',p.soname,'->',q.soname, p.size,'->',q.size);
  for(const k of new Set([...Object.keys(pm),...Object.keys(qm)])){ if(pm[k]!==qm[k]) console.log('  sec',k,pm[k],'->',qm[k]); }
  const pn=new Set(p.exported_named.map(x=>x.name)), qn=new Set(q.exported_named.map(x=>x.name));
  let onlyP=0,onlyQ=0; for(const n of pn) if(!qn.has(n)) onlyP++; for(const n of qn) if(!pn.has(n)) onlyQ++;
  console.log('  exported name diff pkg-only',onlyP,'inst-only',onlyQ);
  const pimp=new Set(p.imported), qimp=new Set(q.imported); let a=0,b=0; for(const n of pimp) if(!qimp.has(n)) a++; for(const n of qimp) if(!pimp.has(n)) b++;
  console.log('  imported diff pkg-only',a,'inst-only',b);
}