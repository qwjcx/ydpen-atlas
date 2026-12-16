const fs=require('fs');
const A=JSON.parse(fs.readFileSync('atom_tables.json','utf8'));
const mods=Object.keys(A);
for(const k of ['$jump','$npage','$page','closePage','back','navTo','BilingualPage','NetworkPage','ResultDetail','PolyPhonePage','KoChDetailPage','ChKoDetailPage','DictTypePolyPhone','DtKoToChDetail','DtChToKoDetail','page','index']){
  const hit=mods.filter(m=>A[m].atoms.includes(k)); console.log(k+' ['+hit.length+']: '+hit.map(x=>x.replace('.js.bin','')).join(', '));
}
console.log('--- keyword sub /jump|navTo|router/i atoms per module ---');
for(const m of mods){ const h=[...new Set(A[m].atoms.filter(a=>/^\$?(jump|navTo|navigate|router|routeTo)/i.test(a)||/navigate/i.test(a)))]; if(h.length) console.log(m+': '+JSON.stringify(h)); }
console.log('--- index atoms around ResultDetail ---'); const a=A['index.js.bin'].atoms; a.forEach((x,i)=>{ if(x==='ResultDetail'||x==='PolyPhonePage'||x==='KoChDetailPage'||x==='ChKoDetailPage'||x==='BilingualPage'||x==='NetworkPage') console.log(i,x,JSON.stringify(a.slice(Math.max(0,i-6),i+8)).slice(0,400)); });