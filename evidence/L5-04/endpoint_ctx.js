const fs=require('fs');
const b=fs.readFileSync('_work/app/libs/arm64-orange/libbusiness_translator.so');
const s=b.toString('latin1');
for(const key of ['fanyidan','dictPlurilingualsearch','ocr_coco','feedback/add','translator_history.json','translator.db']){ let k=s.indexOf(key); if(k<0){console.log('MISSING',key);continue;} console.log('=== '+key+' @'+k); console.log(s.slice(Math.max(0,k-500), k+500).replace(/[^\x20-\x7e]+/g,' | ').slice(0,1200)); }