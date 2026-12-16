'use strict';
const fs=require('fs'), crypto=require('crypto');
const args=process.argv.slice(2);
if(args.length<2){console.error('usage: node elf.js <out.json> <lib1.so> [lib2.so ...]');process.exit(2);}
const outp=args[0]; const files=args.slice(1);
const SHT={0:'NULL',1:'PROGBITS',2:'SYMTAB',3:'STRTAB',4:'RELA',5:'HASH',6:'DYNAMIC',7:'NOTE',8:'NOBITS',9:'REL',11:'DYNSYM',14:'INIT_ARRAY',15:'FINI_ARRAY',16:'PREINIT_ARRAY'};
const STB={0:'LOCAL',1:'GLOBAL',2:'WEAK'}, STT={0:'NOTYPE',1:'OBJECT',2:'FUNC',3:'SECTION',4:'FILE',6:'TLS',10:'IFUNC'};
function cstr(b,off){let e=off;while(e<b.length&&b[e]!==0)e++;return b.subarray(off,e).toString('latin1');}
function demangle(sym){
  if(!sym.startsWith('_Z')) return null;
  let i=sym.startsWith('_ZN')?3:2; const comps=[];
  while(i<sym.length&&sym[i]!=='E'){
    let j=i; while(j<sym.length&&sym[j]>='0'&&sym[j]<='9') j++;
    if(j===i) break;
    const n=parseInt(sym.slice(i,j),10); comps.push(sym.slice(j,j+n)); i=j+n;
  }
  return comps.length>=2?comps:null;
}
function parse(path){
  const b=fs.readFileSync(path);
  const ident=b.subarray(0,16).toString('hex');
  const eiClass=b[4], eiData=b[5];
  const eType=b.readUInt16LE(16), eMachine=b.readUInt16LE(18);
  const is64=eiClass===2;
  let eShoff,eShentsize,eShnum,eShstrndx;
  if(is64){ eShoff=Number(b.readBigUInt64LE(0x28)); eShentsize=b.readUInt16LE(0x3A); eShnum=b.readUInt16LE(0x3C); eShstrndx=b.readUInt16LE(0x3E);}
  else { eShoff=b.readUInt32LE(0x20); eShentsize=b.readUInt16LE(0x2E); eShnum=b.readUInt16LE(0x30); eShstrndx=b.readUInt16LE(0x32);}
  const secs=[];
  for(let k=0;k<eShnum;k++){
    const o=eShoff+k*eShentsize; let s;
    if(is64){ s={i:k,nameoff:b.readUInt32LE(o),typ:b.readUInt32LE(o+4),flags:Number(b.readBigUInt64LE(o+8)),addr:Number(b.readBigUInt64LE(o+16)),offset:Number(b.readBigUInt64LE(o+24)),size:Number(b.readBigUInt64LE(o+32)),link:b.readUInt32LE(o+40),info:b.readUInt32LE(o+44),align:Number(b.readBigUInt64LE(o+48)),entsize:Number(b.readBigUInt64LE(o+56))};}
    else { s={i:k,nameoff:b.readUInt32LE(o),typ:b.readUInt32LE(o+4),flags:b.readUInt32LE(o+8),addr:b.readUInt32LE(o+12),offset:b.readUInt32LE(o+16),size:b.readUInt32LE(o+20),link:b.readUInt32LE(o+24),info:b.readUInt32LE(o+28),align:b.readUInt32LE(o+32),entsize:b.readUInt32LE(o+36)};}
    secs.push(s);
  }
  const shstr=secs[eShstrndx];
  for(const s of secs) s.name=cstr(b,shstr.offset+s.nameoff);
  const symtab=(sec)=>{const out=[]; const strsec=secs[sec.link]; if(!sec.entsize) return out; for(let k=0;k<Math.floor(sec.size/sec.entsize);k++){const o=sec.offset+k*sec.entsize; let nameOff,info,other,shndx,value,size; if(is64){nameOff=b.readUInt32LE(o);info=b[o+4];other=b[o+5];shndx=b.readUInt16LE(o+6);value=Number(b.readBigUInt64LE(o+8));size=Number(b.readBigUInt64LE(o+16));} else {nameOff=b.readUInt32LE(o);value=b.readUInt32LE(o+4);size=b.readUInt32LE(o+8);info=b[o+12];other=b[o+13];shndx=b.readUInt16LE(o+14);} const name=nameOff?cstr(b,strsec.offset+nameOff):''; out.push({name,bind:info>>4,type:info&0xf,vis:other&3,shndx,value,size});} return out;};
  let dynsym=[],symtabS=[];
  for(const s of secs){ if(s.typ===11) dynsym=symtab(s); if(s.typ===2) symtabS=symtab(s); }
  const dyn=[];
  for(const s of secs){ if(s.typ===6){ for(let k=0;k<Math.floor(s.size/(is64?16:8));k++){ const o=s.offset+k*(is64?16:8); let tag,val; if(is64){tag=Number(b.readBigInt64LE(o)); val=Number(b.readBigUInt64LE(o+8));} else {tag=b.readInt32LE(o); val=b.readUInt32LE(o+4);} dyn.push([tag,val]); } } }
  const strtab=secs.find(s=>s.name==='.dynstr');
  const needed=[]; let soname=null; const rpath=[]; const runpath=[];
  for(const [tag,val] of dyn){ if(tag===0) break; if(tag===1&&strtab) needed.push(cstr(b,strtab.offset+val)); if(tag===14&&strtab) soname=cstr(b,strtab.offset+val); if(tag===15&&strtab) rpath.push(cstr(b,strtab.offset+val)); if(tag===29&&strtab) runpath.push(cstr(b,strtab.offset+val)); }
  const exp=dynsym.filter(s=>s.shndx!==0), und=dynsym.filter(s=>s.shndx===0&&s.name);
  const classes={}; const others={};
  for(const s of exp){ const c=demangle(s.name); if(c){ if(c[0].startsWith('JS')){ (classes[c[0]]=classes[c[0]]||new Set()).add(c[1]); } else { others[c[0]]=(others[c[0]]||0)+1; } } }
  const cls={}; for(const k of Object.keys(classes).sort()) cls[k]=Array.from(classes[k]).sort();
  return {size:b.length, sha256:crypto.createHash('sha256').update(b).digest('hex'), ident, eiClass, eiData, eType, eMachine, is64:is64, sections:secs.map(s=>({name:s.name,typ:SHT[s.typ]||String(s.typ),size:s.size,addr:s.addr,offset:s.offset})), needed, soname, rpathRedacted:rpath.length?'<redacted-build-path>':[], runpathRedacted:runpath.length?'<redacted-build-path>':[], dynsymCount:dynsym.length, symtabCount:symtabS.length, exportedCount:exp.length, exportedFuncCount:exp.filter(s=>(s.type&0xf)===2).length, importedCount:und.length, jsapi:cls, jsapiMethods:Object.values(cls).reduce((a,v)=>a+v.length,0), nonJsMangledTop:Object.entries(others).sort((a,b)=>b[1]-a[1]).slice(0,12), exportedNamed:exp.filter(s=>s.name).map(s=>({name:s.name,type:STT[s.type&0xf]||String(s.type),bind:STB[s.bind]||String(s.bind),size:s.size})), imported:Array.from(new Set(und.map(s=>s.name))).sort()};
}
const report={};
for(const f of files){ const r=parse(f); report[f.split(/[\\/]/).pop()]=r; console.log('=== '+f.split(/[\\/]/).pop()); console.log(' size',r.size,'sha256',r.sha256.slice(0,16)); console.log(' ident',r.ident,'class',r.eiClass,'data',r.eiData,'type',r.eType,'machine',r.eMachine); console.log(' SONAME',r.soname,'NEEDED',JSON.stringify(r.needed)); console.log(' sections',r.sections.length,'dynsym',r.dynsymCount,'exported',r.exportedCount,'funcs',r.exportedFuncCount,'imported',r.importedCount); console.log(' JSAPI classes',Object.keys(r.jsapi).length,'methods',r.jsapiMethods); for(const k of Object.keys(r.jsapi)) console.log('   ',k+'('+r.jsapi[k].length+'):',r.jsapi[k].join(', ')); }
fs.writeFileSync(outp, JSON.stringify(report,null,1));
console.log('JSON ->',outp);
