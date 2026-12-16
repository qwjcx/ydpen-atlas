const fs=require('fs');
const A=JSON.parse(fs.readFileSync('atom_tables.json','utf8'));
const mods=Object.keys(A);
function find(re){ const out={}; for(const m of mods){ const hits=[...new Set(A[m].atoms.filter(a=>re.test(a)))]; if(hits.length) out[m]=hits.slice(0,120); } return out; }
console.log('== /translate|Translate|Trans|trans/ =='); console.log(JSON.stringify(find(/trans/i),null,1).slice(0,5000));
console.log('== /^JS|Proxy|javaScript|jsapi|native|Native/ =='); console.log(JSON.stringify(find(/^JS|Proxy|jsapi|native/i),null,1).slice(0,5000));
console.log('== /toast|online|Online|ocr|Ocr|OCR|userCenter|soundPlayer|SoundPlayer/ =='); console.log(JSON.stringify(find(/toast|online|ocr|usercenter|soundplayer/i),null,1).slice(0,6000));