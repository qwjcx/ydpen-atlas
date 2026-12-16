const fs=require('fs');
const f='_work/app/libs/arm64-orange/libbusiness_translator.so';
const b=fs.readFileSync(f);
let runs=[],cur=[]; for(let i=0;i<b.length;i++){const c=b[i]; if(c>=32&&c<127)cur.push(c); else {if(cur.length>=4)runs.push(Buffer.from(cur).toString('latin1')); cur=[];}}
const kws=['sign','salt','key','secret','token','appKey','appSecret','imei','deviceid','deviceId','md5','sha1','hmac','AES','Authorization','Cookie','x-','X-','qwen','Qwen','nmt','NMT','/dictPlurilingualsearch','fanyidanapi','ocr_coco','from','to','lang','source','target','translate','Translate','dict','offline','online','离线','在线','小语种','语种'];
for(const k of kws){ const hits=runs.filter(s=>s.includes(k)); console.log(k+': '+hits.length+' strings; e.g. '+hits.slice(0,3).map(s=>s.slice(0,90)).join(' || ')); }