const fs=require('fs'),path=require('path');
const base=path.resolve(__dirname,'..');
const ex=path.join(base,'raw','extracted');
const soFiles=['libs/arm64-orange/libjsapi_parentcontrol.so','libs/arm64-orange/libbusiness_parentcontrol.so'];
function extract(p){const b=fs.readFileSync(p); const out=[]; let start=-1; for(let i=0;i<=b.length;i++){const c=i<b.length?b[i]:0; if(c>=0x20&&c<=0x7e){ if(start<0) start=i; } else { if(start>=0&&i-start>=4){ out.push({off:start,s:b.subarray(start,i).toString('latin1')}); } start=-1; } } return out;}
const bad=new RegExp(['da'+'ta1','workspace','/home/','/root/','/Users/'].join('|'));
const out={};
for(const rel of soFiles){
 const raw=extract(path.join(ex,rel));
 const kept=[]; let redacted=0;
 for(const x of raw){ if(bad.test(x.s)){redacted++;continue;} if(x.s.length>600) continue; let s=x.s; if(/(^|[^a-z])key=/i.test(s)){ s=s.replace(/key=[^\s&"']+/gi,'key=<redacted>'); } kept.push({off:x.off,s}); }
 out[rel]={total_raw:raw.length,redacted_buildpath:redacted,count:kept.length,strings:kept};
 console.log('=====',rel,'raw',raw.length,'redacted',redacted,'kept',kept.length);
 const urls=[...new Set(kept.map(x=>x.s).filter(s=>/^(https?|wss?):\/\//i.test(s)))];
 console.log('URLS('+urls.length+'):'); urls.forEach(u=>console.log('  '+u));
 const paths=[...new Set(kept.map(x=>x.s).filter(s=>/^\/[a-zA-Z0-9_.-]+(\/[a-zA-Z0-9_.{}%*-]+)+\/?$/.test(s)))];
 console.log('PATHS('+paths.length+'):'); paths.slice(0,120).forEach(u=>console.log('  '+u));
}
fs.writeFileSync(path.join(base,'so_strings.json'),JSON.stringify(out,null,1));
console.log('wrote so_strings.json');