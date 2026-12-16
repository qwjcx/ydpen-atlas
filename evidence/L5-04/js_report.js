const fs=require('fs');
const A=JSON.parse(fs.readFileSync('atom_tables.json','utf8'));
const mods=Object.keys(A);
const pua=s=>[...s].every(c=>{const p=c.codePointAt(0);return p>=0xE000&&p<=0xF8FF;});
const ui={}; for(const m of mods){ const w=[...new Set(A[m].wide.filter(s=>{ if(pua(s))return false; const t=s.trim(); return t.length>=2 && /[\u4e00-\u9fff]/.test(t); }))]; ui[m]=w; }
fs.writeFileSync('ui_strings.json',JSON.stringify(ui,null,1));
for(const m of mods){ console.log('## '+m+' ui='+ui[m].length+' total_wide='+A[m].wide.length); if(ui[m].length) console.log('  '+ui[m].slice(0,25).join(' | ').slice(0,400)); }
const allAtoms=new Set(); for(const m of mods) for(const a of A[m].atoms) allAtoms.add(a);
const refs=new Set(); for(const a of allAtoms){ const mm=a.match(/images\/[0-9a-f]{32}\.png/gi); if(mm) mm.forEach(x=>refs.add(x)); }
const disk=fs.readdirSync('_work/app/images').map(f=>'images/'+f);
console.log('## IMG disk',disk.length,'refs',refs.size,'missing',[...refs].filter(x=>!fs.existsSync('_work/app/'+x)).length,'unref',disk.filter(x=>!refs.has(x)).length);
fs.writeFileSync('img_audit.json',JSON.stringify({disk:disk.length,refs:refs.size,missing:[...refs].filter(x=>!fs.existsSync('_work/app/'+x)),unreferenced:disk.filter(x=>!refs.has(x)),referenced:[...refs].sort()},null,1));
console.log('## VUE FILES'); const vf=new Set(), sc=new Set(); for(const m of mods){ for(const a of A[m].atoms){ if(/\.vue$/.test(a)) vf.add(a); } for(const a of A[m].wide.concat(A[m].atoms)){ const mm=a.match(/^data-v-[0-9a-f]{8}$/); if(mm) sc.add(a); } }
console.log('vue files',vf.size,'scope ids',sc.size); console.log([...vf].sort().join('\n').slice(0,4000));
fs.writeFileSync('vue_scope.json',JSON.stringify({vue:[...vf].sort(),scope:[...sc].sort()},null,1));
const nav=[]; for(const m of mods){ const h=A[m].atoms.filter(a=>/falcon:\/\/|navTo|\$jump|navigate|^8\d{15}$|^appid$/i.test(a)); if(h.length) nav.push([m,h]); }
console.log('## NAV'); for(const [m,h] of nav) console.log(m+': '+JSON.stringify(h).slice(0,600));
const ep=[]; for(const m of mods){ const h=A[m].atoms.filter(a=>/https?:\/\/|youdao\.com|fanyidan|\/api\/|dictPlurilingual/i.test(a)); if(h.length) ep.push([m,h]); }
console.log('## URL ATOMS'); console.log(JSON.stringify(ep).slice(0,1500));
const appids=new Set(); for(const a of allAtoms){ const mm=a.match(/^80\d{13}$/); if(mm) appids.add(a); } console.log('## APPIDS',JSON.stringify([...appids]));