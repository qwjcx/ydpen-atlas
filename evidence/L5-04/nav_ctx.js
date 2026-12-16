const fs=require('fs');
const A=JSON.parse(fs.readFileSync('atom_tables.json','utf8'));
function ctx(mod,key,before=12,after=16){ const a=A[mod].atoms; a.forEach((x,i)=>{ if(x===key) console.log(mod+' @'+i+' '+key+': '+JSON.stringify(a.slice(Math.max(0,i-before),i+after)).slice(0,900)); }); }
ctx('index.js.bin','$npage'); ctx('index.js.bin','$page'); ctx('index.js.bin','navTo'); ctx('index.js.bin','falcon://8080282263329158/userCenter');
ctx('ResultDetail-395a2e9b.js.bin','BilingualPage'); ctx('ResultDetail-395a2e9b.js.bin','NetworkPage'); ctx('ResultDetail-395a2e9b.js.bin','PolyPhonePage'); ctx('ResultDetail-395a2e9b.js.bin','KoChDetailPage'); ctx('ResultDetail-395a2e9b.js.bin','ChKoDetailPage');
ctx('ResultDetail.js.bin','onLoad'); ctx('index.js.bin','onLoad');
console.log('--- $jump-like names in index ---'); const a=A['index.js.bin'].atoms; console.log(JSON.stringify(a.filter(x=>/page|jump|go\b|open|load|finish|back/i.test(x)&&x.length<40).slice(0,120)));