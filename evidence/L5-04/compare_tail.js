const fs=require('fs');
const pk=JSON.parse(fs.readFileSync('elf_report.json','utf8'));
const inst=JSON.parse(fs.readFileSync('inst_elf.json','utf8'));
function last(r){ let e=0; for(const s of r.secs){ if(s.typ!==8 && s.size>0) e=Math.max(e,s.offset+s.size); } return e; }
for(const p of Object.values(pk)){ const q=Object.values(inst).find(x=>x.soname.replace('_1100381711','')===p.soname);
  console.log(p.soname,'pkg size',p.size,'lastSecEnd',last(p),'tail',p.size-last(p),'| inst size',q.size,'lastSecEnd',last(q),'tail',q.size-last(q));
  const printSections=(r,label)=>console.log(label, r.secs.filter(s=>s.typ!==8).map(s=>s.name+':'+s.size).join(' '));
  printSections(p,'PKG'); printSections(q,'INST');
}