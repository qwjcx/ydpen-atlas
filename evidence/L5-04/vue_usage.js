const fs=require('fs');
const A=JSON.parse(fs.readFileSync('atom_tables.json','utf8'));
const mods=Object.keys(A);
const vf=JSON.parse(fs.readFileSync('vue_scope.json','utf8')).vue;
for(const f of vf){ const hit=mods.filter(m=>A[m].atoms.includes(f)); if(hit.length) console.log(f+' -> '+hit.map(x=>x.replace('.js.bin','')).join(', ')); }
console.log('---- navTo context index ----'); const a=A['index.js.bin'].atoms; a.forEach((x,i)=>{ if(x==='navTo'||x==='falcon://') console.log(i, JSON.stringify(a.slice(Math.max(0,i-12),i+18))); });
console.log('---- navTo context ResultDetail ----'); const r=A['ResultDetail-395a2e9b.js.bin'].atoms; r.forEach((x,i)=>{ if(x==='navTo') console.log(i, JSON.stringify(r.slice(Math.max(0,i-15),i+20))); });
console.log('---- SoundButton atoms sample ----'); console.log(JSON.stringify(A['SoundButton-c6d22f70.js.bin'].atoms.slice(0,120)).slice(0,1800));
console.log('---- SoundButton vue refs ----'); console.log(mods.filter(m=>A[m].atoms.includes('src/components/SoundButton.vue')).join(','));