const fs=require('fs');
const b=fs.readFileSync('_work/app/libs/arm64-orange/libbusiness_translator.so');
const s=b.toString('latin1'); let i=0; while((i=s.indexOf('word VARCHAR(2048)',i))>=0){ const seg=s.slice(Math.max(0,i-300), i+500).replace(/[^\x20-\x7e]+/g,' | '); console.log('OFFSET',i,':',seg); i+=10; }
for(const key of ['translator_history','CREATE TABLE IF NOT EXISTS']){ let k=0; while((k=s.indexOf(key,k))>=0){ console.log('---',key,'@',k,':',s.slice(k, k+260).replace(/[^\x20-\x7e]+/g,' | ')); k+=key.length; if(k>0&&key==='translator_history') break; } }