'use strict';
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const args=process.argv.slice(2);
const root=args[0];
if(!root){console.error('usage: node atoms.js <unpacked_dir> [out.json]');process.exit(2);}
const out=args[1];
function leb(d,i){let v=0,sh=0;for(;;){const b=d[i++];v|=(b&0x7f)<<sh;if(!(b&0x80))break;sh+=7;if(sh>35)throw new Error('leb too long');}return [v,i];}
function parseAtoms(p){const d=fs.readFileSync(p);let i=0;let ver;let cnt;[ver,i]=leb(d,i);[cnt,i]=leb(d,i);const atoms=[];for(let k=0;k<cnt;k++){let h;[h,i]=leb(d,i);const ln=h>>1,wide=h&1;if(wide){const s=d.subarray(i,i+2*ln).toString('utf16le');i+=2*ln;atoms.push({w:1,s});}else{const s=d.subarray(i,i+ln).toString('utf8');i+=ln;atoms.push({w:0,s});}}return {version:ver,count:cnt,atoms,end:i,size:d.length};}
function walk(dir,base){let a=[];for(const e of fs.readdirSync(dir,{withFileTypes:true})){const f=path.join(dir,e.name);if(e.isDirectory())a=a.concat(walk(f,base));else a.push(path.relative(base,f).split(path.sep).join('/'));}return a;}
const files=walk(root,root).filter(f=>f.endsWith('.js.bin')).sort();
const res={};let fails=[];
for(const rel of files){try{const r=parseAtoms(path.join(root,rel));res[rel]={version:r.version,count:r.count,table_end:r.end,size:r.size,atoms:r.atoms.map(a=>({w:a.w,s:a.s}))};}catch(e){fails.push([rel,String(e)]);}}
console.log('files',files.length,'parsed',Object.keys(res).length,'fails',JSON.stringify(fails));
let ta=0,tw=0;const allw=new Set();
for(const rel of Object.keys(res)){const r=res[rel];ta+=r.count;for(const a of r.atoms){if(a.w){tw++;allw.add(a.s);}}}
console.log('atoms',ta,'wide_occurrences',tw,'wide_unique',allw.size);
if(out) fs.writeFileSync(out,JSON.stringify(res,null,1));
