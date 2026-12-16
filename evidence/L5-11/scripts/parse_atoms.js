const fs=require('fs'),path=require('path'),crypto=require('crypto');
const base=path.resolve(__dirname,'..');
const ex=path.join(base,'raw','extracted');
function leb(d,i){let v=0,sh=0;for(;;){const b=d[i++];v|=(b&0x7f)<<sh;if(!(b&0x80))break;sh+=7;if(sh>35)throw new Error('leb too long');}return [v,i];}
function parseAtoms(p){const d=fs.readFileSync(p);let i=0;const [ver,i2]=leb(d,i);i=i2;let [cnt,i3]=leb(d,i);i=i3;const atoms=[];const ver2=[];for(let k=0;k<cnt;k++){const [h,i4]=leb(d,i);i=i4;const wide=h&1;const ln=h>>1;let s;if(wide){s=d.subarray(i,i+2*ln).toString('utf16le');i+=2*ln;}else{s=d.subarray(i,i+ln).toString('utf8');i+=ln;}atoms.push({w:wide?1:0,s});}return {version:ver,count:cnt,table_end:i,size:d.length,atoms};}
function walk(dir,rel=''){let out=[];for(const e of fs.readdirSync(dir,{withFileTypes:true})){const r=rel?rel+'/'+e.name:e.name;if(e.isDirectory())out=out.concat(walk(path.join(dir,e.name),r));else out.push(r);}return out;}
const files=walk(ex).filter(f=>f.endsWith('.js.bin')).sort();
const res={};
for(const f of files){const p=path.join(ex,f);const d=fs.readFileSync(p);const a=parseAtoms(p);res[f]={sha256:crypto.createHash('sha256').update(d).digest('hex'),bytes:d.length,version:a.version,atom_count:a.count,wide_count:a.atoms.filter(x=>x.w).length,table_end:a.table_end,atoms:a.atoms};console.log(f,'ver='+a.version,'atoms='+a.count,'wide='+res[f].wide_count,'end='+a.table_end,'size='+a.size);}
fs.writeFileSync(path.join(base,'atom_tables.json'),JSON.stringify(res,null,1));
console.log('--- service atoms ---');
for(const x of res['services/parentcontrol-service.js.bin'].atoms) console.log((x.w?'W ':'A ')+x.s);