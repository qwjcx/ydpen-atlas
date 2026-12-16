const fs=require('fs');
const A=JSON.parse(fs.readFileSync('atom_tables.json','utf8'));
for(const [m,v] of Object.entries(A)){ const h=[...new Set(v.atoms.filter(a=>/secret|appkey|keyid|salt|sign|token|password|passwd|credential/i.test(a)))]; if(h.length) console.log(m, JSON.stringify(h.slice(0,20))); }
console.log('--- .so credential-like ---');
for(const f of ['libbusiness_translator.so','libjsapi_translator.so']){
  const b=fs.readFileSync('_work/app/libs/arm64-orange/'+f); const s=b.toString('latin1');
  let runs=[],cur=[]; for(let i=0;i<b.length;i++){const c=b[i]; if(c>=32&&c<127)cur.push(c); else {if(cur.length>=8)runs.push(Buffer.from(cur).toString('latin1')); cur=[];}}
  const cand=runs.filter(x=>/^[A-Za-z0-9+/_\-]{20,}={0,2}$/.test(x) && /[A-Z]/.test(x) && /[0-9]/.test(x) && /[a-z]/.test(x));
  console.log(f,'base64ish',cand.length, cand.slice(0,5).map(x=>'len'+x.length).join(','));
  const kws=['secret','secretKey','appSecret','accessKey','apiKey','apikey','clientSecret'];
  for(const k of kws){ const n=(s.match(new RegExp(k,'g'))||[]).length; if(n) console.log(' ',f,k,n); }
}