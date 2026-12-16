const fs=require('fs'),path=require('path');const d=__dirname;
const raw=fs.readFileSync(path.join(d,'_all.b64'),'utf8').replace(/\s+/g,'');
const j=JSON.parse(Buffer.from(raw,'base64').toString('utf8'));
for (const [k,v] of Object.entries(j)) { fs.writeFileSync(path.join(d,'so_strings_all_'+k.replace('.so','')+'.txt'), v.join('\n')); console.log(k, v.length); }
fs.unlinkSync(path.join(d,'_all.b64'));
console.log('--- jsapi strings ---'); console.log(j['libjsapi_hiecho.so'].join(' | ').slice(0,7000));