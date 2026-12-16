const fs=require('fs'),path=require('path'),crypto=require('crypto');
const base=path.resolve(__dirname,'..');
const ex=path.join(base,'raw','extracted');
const soFiles=['libs/arm64-orange/libjsapi_parentcontrol.so','libs/arm64-orange/libbusiness_parentcontrol.so'];
const STT={0:'NOTYPE',1:'OBJECT',2:'FUNC',3:'SECTION',4:'FILE',6:'TLS',10:'IFUNC'};
const STB={0:'LOCAL',1:'GLOBAL',2:'WEAK'};
const SHT={0:'NULL',1:'PROGBITS',2:'SYMTAB',3:'STRTAB',4:'RELA',5:'HASH',6:'DYNAMIC',7:'NOTE',8:'NOBITS',9:'REL',11:'DYNSYM',14:'INIT_ARRAY',15:'FINI_ARRAY',16:'PREINIT_ARRAY'};
function cstr(b,off){let e=off;while(e<b.length&&b[e]!==0)e++;return b.subarray(off,e).toString('latin1');}
function parseElf(p){
 const b=fs.readFileSync(p);
 const ident=b.subarray(0,16).toString('hex');
 const ei_class=b[4], ei_data=b[5];
 const e_type=b.readUInt16LE(16), e_machine=b.readUInt16LE(18);
 const e_shoff=Number(b.readBigUInt64LE(0x28));
 const e_shentsize=b.readUInt16LE(0x3a), e_shnum=b.readUInt16LE(0x3c), e_shstrndx=b.readUInt16LE(0x3e);
 const secs=[];
 for(let i=0;i<e_shnum;i++){const o=e_shoff+i*e_shentsize; secs.push({i,nameoff:b.readUInt32LE(o),typ:b.readUInt32LE(o+4),flags:Number(b.readBigUInt64LE(o+8)),addr:Number(b.readBigUInt64LE(o+16)),offset:Number(b.readBigUInt64LE(o+24)),size:Number(b.readBigUInt64LE(o+32)),link:b.readUInt32LE(o+40),info:b.readUInt32LE(o+44),align:Number(b.readBigUInt64LE(o+48)),entsize:Number(b.readBigUInt64LE(o+56))});}
 const shstr=secs[e_shstrndx];
 for(const s of secs) s.name=cstr(b,shstr.offset+s.nameoff);
 function symtab(sec){const strsec=secs[sec.link]; const out=[]; const n=Math.floor(sec.size/sec.entsize); for(let k=0;k<n;k++){const o=sec.offset+k*sec.entsize; const st_name=b.readUInt32LE(o); const st_info=b[o+4], st_other=b[o+5], st_shndx=b.readUInt16LE(o+6); const st_value=Number(b.readBigUInt64LE(o+8)); const st_size=Number(b.readBigUInt64LE(o+16)); out.push({name:st_name?cstr(b,strsec.offset+st_name):'',bind:st_info>>4,type:st_info&0xf,vis:st_other&3,shndx:st_shndx,value:st_value,size:st_size});} return out;}
 let dynsym=[],symtabS=[];
 for(const s of secs){ if(s.typ===11) dynsym=symtab(s); if(s.typ===2) symtabS=symtab(s);}
 const dyn=[]; for(const s of secs){ if(s.typ===6){ for(let k=0;k<s.size/16;k++){ dyn.push([Number(b.readBigInt64LE(s.offset+k*16)), Number(b.readBigUInt64LE(s.offset+k*16+8))]); } } }
 const strtab=secs.find(s=>s.name==='.dynstr');
 const needed=[]; let rpath=[],runpath=[]; let soname=null;
 for(const [tag,val] of dyn){ if(tag===0) break; if(tag===1) needed.push(cstr(b,strtab.offset+val)); else if(tag===14) soname=cstr(b,strtab.offset+val); else if(tag===15) rpath.push(cstr(b,strtab.offset+val)); else if(tag===29) runpath.push(cstr(b,strtab.offset+val)); }
 const BP=new RegExp('^(/'+'da'+'ta1/'+')|workspace|/home/'); function scrub(a){return a.map(x=>BP.test(x)?'<build-path-redacted>':x);} rpath=scrub(rpath); runpath=scrub(runpath); if(rpath.includes('<build-path-redacted>')) rpath=['<build-path-redacted> (count '+rpath.length+')']; return {size:b.length, sha256:crypto.createHash('sha256').update(b).digest('hex'), ident, ei_class, ei_data, e_type, e_machine, secs, dynsym, symtab_count:symtabS.length, needed, soname, rpath, runpath};
}
function splitMangled(sym){ if(!sym.startsWith('_ZN')) return null; let i=3; const comps=[]; while(i<sym.length&&sym[i]!=='E'){ let j=i; while(j<sym.length&&sym[j]>='0'&&sym[j]<='9') j++; if(j===i) break; const ln=parseInt(sym.slice(i,j),10); comps.push(sym.slice(j,j+ln)); i=j+ln; } return comps.length>=2?comps:null; }
const report={};
for(const rel of soFiles){
 const abs=path.join(ex,rel); const r=parseElf(abs);
 const ds=r.dynsym; const classes={}; const others={};
 for(const s of ds){ const c=splitMangled(s.name); if(c){ if(c[0].startsWith('JS')){ (classes[c[0]]=classes[c[0]]||new Set()).add(c[1]); } else { others[c[0]]=(others[c[0]]||0)+1; } } }
 const exp=ds.filter(s=>s.shndx!==0); const und=ds.filter(s=>s.shndx===0&&s.name);
 r.summary={dynsym:ds.length, exported:exp.length, exported_func:exp.filter(s=>(s.type&0xf)===2).length, imported:und.length, js_classes:Object.keys(classes).length, js_methods:Object.values(classes).reduce((a,s)=>a+s.size,0)};
 r.jsapi={}; for(const c of Object.keys(classes).sort()) r.jsapi[c]=[...classes[c]].sort();
 r.jsapi_nonJS=Object.entries(others).sort((a,b)=>b[1]-a[1]).slice(0,30);
 r.exported_named=exp.filter(s=>s.name).map(s=>({name:s.name,type:STT[s.type&0xf]||String(s.type),bind:STB[s.bind]||String(s.bind),size:s.size,value:s.value}));
 r.imported=[...new Set(und.map(s=>s.name))].sort();
 report[rel]=r;
 console.log('=== '+rel+' groups '+r.summary.exported+' und '+r.summary.imported+' bytes '+r.size);
 console.log('  sha256 '+r.sha256);
 console.log('  ELF class='+r.ei_class+' data='+r.ei_data+' type='+r.e_type+' machine='+r.e_machine);
 console.log('  SONAME='+r.soname+' RPATH='+JSON.stringify(r.rpath)+' RUNPATH='+JSON.stringify(r.runpath));
 console.log('  NEEDED('+r.needed.length+') '+r.needed.join(', '));
 console.log('  sections '+r.secs.length+' symtab_count '+r.symtab_count);
 console.log('  dynsym '+r.summary.dynsym+' exported '+r.summary.exported+' exported_FUNC '+r.summary.exported_func+' imported '+r.summary.imported);
 console.log('  JS classes '+r.summary.js_classes+' methods '+r.summary.js_methods);
 for(const c of Object.keys(r.jsapi)) console.log('    '+c+' ('+r.jsapi[c].length+'): '+r.jsapi[c].join(', '));
 console.log('  nonJS top: '+JSON.stringify(r.jsapi_nonJS.slice(0,15)));
}
fs.writeFileSync(path.join(base,'elf_report.json'),JSON.stringify(report,null,1));
console.log('wrote elf_report.json');