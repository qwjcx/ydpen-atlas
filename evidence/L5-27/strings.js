'use strict';
const fs=require('fs'), crypto=require('crypto');
const args=process.argv.slice(2);
const outdir=args[0]; const files=args.slice(1);
fs.mkdirSync(outdir,{recursive:true});
const SENS=/[A-Za-z0-9+/=_-]{32,}/; // long token-ish
function extract(b){ const out=[]; let s=''; for(let i=0;i<=b.length;i++){ const c=i<b.length?b[i]:0; if(c>=0x20&&c<0x7f){ s+=String.fromCharCode(c); } else { if(s.length>=5) out.push(s); s=''; } } return out; }
const report={};
for(const f of files){
  const name=f.split(/[\\/]/).pop();
  const b=fs.readFileSync(f);
  const strs=extract(b);
  const uniq=Array.from(new Set(strs));
  report[name]={size:b.length, sha256:crypto.createHash('sha256').update(b).digest('hex'), strings_total:strs.length, strings_unique:uniq.length};
  fs.writeFileSync(outdir+'/'+name+'.strings.txt', uniq.join('\n'));
  console.log(name, 'size', b.length, 'strings', strs.length, 'unique', uniq.length);
}
fs.writeFileSync(outdir+'/strings_summary.json', JSON.stringify(report,null,1));
