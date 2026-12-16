const fs=require('fs');
const b=fs.readFileSync('_work/app/libs/arm64-orange/libjsapi_translator.so');
let runs=[],cur=[]; for(let i=0;i<b.length;i++){const c=b[i]; if(c>=32&&c<127)cur.push(c); else {if(cur.length>=5)runs.push(Buffer.from(cur).toString('latin1')); cur=[];}}
for(const k of ['jsapi','init_jsapis','register','JSTranslatorProxy','setObjectCreator','translator','Translator']){ const h=[...new Set(runs.filter(s=>s.includes(k)))]; console.log('## '+k+' ('+h.length+')'); console.log(h.slice(0,25).join('\n').slice(0,1500)); }