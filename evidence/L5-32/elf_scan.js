#!/usr/bin/env node
// L5-32 rubric A: ELF64 static scan of the two bundled native libs.
// Input: Tier-0 unpacked app tree (outside public repo), env L532_TREE or default relative vault path.
// Outputs (this directory): elf_report.json, so_api_table.tsv, so_strings.json, so_overview.txt
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const OUT=__dirname;
const APP=process.env.L532_TREE||path.resolve(OUT,'..','..','..','vault_evidence_raw','L5-32','b');
const LIBS=path.join(APP,'libs');
const sha256=b=>crypto.createHash('sha256').update(b).digest('hex');
const md5=b=>crypto.createHash('md5').update(b).digest('hex');
function cstr(blob,o){if(o<0||o>=blob.length)return '';let e=blob.indexOf(0,o);if(e<0)e=blob.length;return blob.toString('utf8',o,e);}

// --- minimal Itanium demangler (nested names + common builtins) ---
const BUILTINS={v:'void',b:'bool',c:'char',a:'signed char',h:'unsigned char',s:'short',t:'unsigned short',i:'int',j:'unsigned int',l:'long',m:'unsigned long',x:'long long',y:'unsigned long long',f:'float',d:'double',e:'long double',w:'wchar_t',z:'...'};
function demangleName(s){
  if(!s.startsWith('_Z'))return null;
  let i=2; if(s[i]==='N'){let k=i+1;let parts=[];let ok=true;
    while(k<s.length&&s[k]!=='E'){let m=/^(\d+)/.exec(s.slice(k));if(!m){ok=false;break;}const len=+m[1];k+=m[1].length;parts.push(s.substr(k,len));k+=len;}
    if(!ok||s[k]!=='E')return null;
    let rest=s.slice(k+1);let args=null;
    if(rest.startsWith('v')){args='()';rest='';}
    else {args=parseTypes(rest);rest='';}
    return parts.join('::')+(args===null?'':args);
  }
  // non-nested _Z<len><name><types>
  let m=/^(\d+)/.exec(s.slice(i)); if(!m)return null; const len=+m[1]; i+=m[1].length; const name=s.substr(i,len); i+=len; const args=parseTypes(s.slice(i));
  return name+(args===null?'':args);
}
function parseTypes(s){let i=0;const out=[];
  function one(){ if(i>=s.length)return null; const c=s[i];
    if(c==='K'){i++;return 'const '+one();}
    if(c==='P'){i++;return one()+'*';}
    if(c==='R'){i++;return one()+'&';}
    if(c==='N'){i++;return one()+'&&';}
    if(c==='S'){ // substitutions like Ss, S_, S0_ ... give up
      return null;
    }
    if(c==='v'&&i+1===s.length){i++;return 'void';}
    const m=/^(\d+)/.exec(s.slice(i));
    if(m){const len=+m[1];i+=m[1].length;const n=s.substr(i,len);i+=len;return n;}
    if(BUILTINS[c]){i++;return BUILTINS[c];}
    return null;
  }
  while(i<s.length){const t=one();if(t===null)return null;out.push(t);}
  return out.length?'('+out.join(', ')+')':null;
}

function parseElf(file){
  const d=fs.readFileSync(file);
  if(!(d[0]===0x7f&&d[1]===0x45&&d[2]===0x4c&&d[3]===0x46))throw new Error('not ELF');
  const cls=d[4], dataenc=d[5];
  const machine=d.readUInt16LE(0x12), etype=d.readUInt16LE(0x10);
  const shoff=Number(d.readBigUInt64LE(0x28));
  const shentsize=d.readUInt16LE(0x3a), shnum=d.readUInt16LE(0x3c), shstrndx=d.readUInt16LE(0x3e);
  const secs=[];
  for(let i=0;i<shnum;i++){const o=shoff+i*shentsize;
    secs.push({name_off:d.readUInt32LE(o),typ:d.readUInt32LE(o+4),flags:d.readBigUInt64LE(o+8),addr:d.readBigUInt64LE(o+16),offset:d.readBigUInt64LE(o+24),size:d.readBigUInt64LE(o+32),link:d.readUInt32LE(o+40),info:d.readUInt32LE(o+44),align:d.readBigUInt64LE(o+48),entsize:d.readBigUInt64LE(o+56)});
  }
  const shstr=secs[shstrndx]; const shs=d.slice(Number(shstr.offset),Number(shstr.offset+shstr.size));
  for(const s of secs)s.name=cstr(shs,s.name_off);
  const by={}; for(const s of secs)by[s.name]=s;
  function readSyms(secName){ const sec=by[secName]; if(!sec)return null; const str=secs[sec.link]; const blob=d.slice(Number(str.offset),Number(str.offset+str.size)); const ents=Number(sec.entsize)||24; const n=Number(sec.size)/ents; const rows=[];
    for(let i=0;i<n;i++){const o=Number(sec.offset)+i*ents; const st_name=d.readUInt32LE(o), st_info=d[o+4], st_other=d[o+5], st_shndx=d.readUInt16LE(o+6), st_value=d.readBigUInt64LE(o+8), st_size=d.readBigUInt64LE(o+16);
      const name=st_name?cstr(blob,st_name):''; rows.push({i,name,bind:st_info>>4,typ:st_info&0xf,vis:st_other&3,shndx:st_shndx,value:'0x'+st_value.toString(16),size:Number(st_size)});}
    return rows; }
  const dynsym=readSyms('.dynsym')||[]; const symtab=readSyms('.symtab')||[];
  let soname='',needed=[],rpath_present=false,runpath_present=false;
  const dyn=by['.dynamic'];
  if(dyn){const dynstr=secs[dyn.link];const dblob=d.slice(Number(dynstr.offset),Number(dynstr.offset+dynstr.size));
    for(let o=Number(dyn.offset);o<Number(dyn.offset+dyn.size);o+=16){const tag=Number(d.readBigInt64LE(o));const val=Number(d.readBigUInt64LE(o+8));if(tag===0)break;
      if(tag===1)needed.push(cstr(dblob,val)); if(tag===14)soname=cstr(dblob,val); if(tag===15)rpath_present=true; if(tag===29)runpath_present=true;}}
  return {d, meta:{size:d.length,sha256:sha256(d),md5:md5(d),elf_class:cls===2?'ELF64':'other',data:'LE',machine,etype,soname,dt_needed:needed,rpath_present,runpath_present,
    section_names:secs.filter(s=>s.size>0n).map(s=>s.name), section_count:secs.length,
    has_symtab:!!by['.symtab'], dynsym_count:dynsym.length, symtab_count:symtab.length,
    gnu_hash:!!by['.gnu.hash'], gnu_verdef:!!by['.gnu.version_d'], text_size:by['.text']?Number(by['.text'].size):null,
    rodata_size:by['.rodata']?Number(by['.rodata'].size):null}, dynsym, symtab};
}

const files=fs.readdirSync(LIBS).filter(f=>f.endsWith('.so')).sort();
const report={bucket:'L5-32', generated_by:'elf_scan.js', libs:{}, summary:{}};
const apiRows=['lib\tidx\tbind\ttype\tshndx\tvalue\tsize\tname\tdemangled'];
let strDump={};
for(const f of files){
  const {d,dynsym,meta}=parseElf(path.join(LIBS,f));
  const named=dynsym.filter(r=>r.name);
  const def=named.filter(r=>r.shndx!==0);
  const undef=named.filter(r=>r.shndx===0);
  for(const r of def){r.demangled=demangleName(r.name)||'';}
  for(const r of undef){r.demangled=demangleName(r.name)||'';}
  const classes={}; const other=[];
  for(const r of def){ if(!r.demangled){other.push(r);continue;} const m=/^([A-Za-z_][A-Za-z0-9_]*(::[A-Za-z_0-9]+)*)::([~A-Za-z_][A-Za-z0-9_]*)(\(|$)/.exec(r.demangled); if(m){const cls=m[1]; (classes[cls]=classes[cls]||{methods:[],count:0}); classes[cls].methods.push(r.demangled); classes[cls].count++; } else other.push(r); }
  const jsClasses=Object.keys(classes).filter(c=>/^JS/.test(c)||/Proxy/.test(c)).sort();
  const jsDetail={}; const jsBreak={}; for(const c of jsClasses){jsDetail[c]=classes[c].methods.slice().sort(); const br={async:[],sync:[],signals:[],lifecycle:[]}; for(const m of jsDetail[c]){const nm=m.split('::').pop().replace(/\(.*$/,''); if(/CallbackInfo/.test(m)){ if(/Async/.test(m))br.async.push(nm); else br.sync.push(nm);} else if(/^(OnGCCollect|initObserver)$/.test(nm))br.lifecycle.push(nm); else br.signals.push(nm);} jsBreak[c]=br;}
  const imports=undef.map(r=>r.name).sort();
  const neededCounts={}; for(const n of meta.dt_needed) neededCounts[n]=true;
  // counts of exported symbol types
  const defTypes={}; for(const r of def)defTypes[r.typ]=(defTypes[r.typ]||0)+1;
  const bindCounts={}; for(const r of def){bindCounts[r.bind]=(bindCounts[r.bind]||0)+1;}
  report.libs[f]={meta, defined_named:def.length, defined_funcs:def.filter(r=>r.typ===2).length, defined_objects:def.filter(r=>r.typ===1).length,
    undefined_named:undef.length, classes_count:Object.keys(classes).length, classes:Object.fromEntries(Object.entries(classes).sort((a,b)=>b[1].count-a[1].count).map(([k,v])=>[k,{count:v.count,methods:v.methods.slice().sort()}])),
    js_classes:jsClasses, js_classes_detail:jsDetail, js_classes_breakdown:jsBreak, module_init_exports:def.filter(r=>/init_jsapis|_module_init$/.test(r.name)).map(r=>r.name).sort(), other_defined:other.slice(0,400),
    exports:def.map(r=>({name:r.name,demangled:r.demangled,typ:r.typ,bind:r.bind,size:r.size,value:r.value})).sort((a,b)=>a.name.localeCompare(b.name)),
    imports};
  for(const r of named)apiRows.push([f,r.i,r.bind,r.typ,(r.shndx===0?'UND':r.shndx),r.value,r.size,r.name,r.demangled||''].join('\t'));
  // strings
  const win=d.toString('latin1'); const re=/[\x20-\x7e]{6,}/g; const strs=[]; let m; let buildPaths=0;
  while((m=re.exec(win))){ let s=m[0]; if(/(?:\/home\/|\/root\/|\/Users\/|\/data1\/hardware\/|\/workspace\/|\/jenkins\/|(?:^|[^A-Za-z0-9_])[A-Za-z]:[\\/])/.test(s)){buildPaths++;continue;} strs.push(s); }
  // secret masking incl. token-like runs
  const MASK=(s)=>s.replace(/[A-Za-z0-9_\-]{24,}/g,(t)=>/^[0-9a-fA-F]{24,}$/.test(t)||/^[A-Za-z0-9_\-]{24,}$/.test(t)&&/[A-Z]/.test(t)&&/[a-z]/.test(t)&&/[0-9]/.test(t)?t.slice(0,2)+'****':t);
  const uniq=[...new Set(strs.map(MASK).map(x=>x.replace(/\b[a-z0-9-]+\.corp\./g,'****.corp.')))];
  strDump[f]={count:uniq.length, build_paths_skipped:buildPaths, strings:uniq};
  delete report.libs[f]._;
}
report.summary={libs:files.length, defined_named_total:Object.values(report.libs).reduce((s,x)=>s+x.defined_named,0), undefined_named_total:Object.values(report.libs).reduce((s,x)=>s+x.undefined_named,0),
  js_classes_total:Object.values(report.libs).reduce((s,x)=>s+x.js_classes.length,0), classes_total:Object.values(report.libs).reduce((s,x)=>s+x.classes_count,0)};
fs.writeFileSync(path.join(OUT,'elf_report.json'),JSON.stringify(report,null,1));
fs.writeFileSync(path.join(OUT,'so_api_table.tsv'),apiRows.join('\n')+'\n');
fs.writeFileSync(path.join(OUT,'so_strings.json'),JSON.stringify(strDump,null,1));
const ov=[]; ov.push('L5-32 bundled native libs: '+files.join(', '));
for(const f of files){const x=report.libs[f]; ov.push('');
  ov.push('['+f+'] size='+x.meta.size+' sha256='+x.meta.sha256+' md5='+x.meta.md5);
  ov.push(' soname='+x.meta.soname+' needed='+x.meta.dt_needed.join(',')+' rpath_present='+x.meta.rpath_present+' runpath_present='+x.meta.runpath_present);
  ov.push(' dynsym='+x.meta.dynsym_count+' defined_named='+x.defined_named+' (func='+x.defined_funcs+', obj='+x.defined_objects+') undefined_named='+x.undefined_named+' classes='+x.classes_count);
  ov.push(' JS*Proxy classes ('+x.js_classes.length+'): '+x.js_classes.join(', '));
}
fs.writeFileSync(path.join(OUT,'so_overview.txt'),ov.join('\n')+'\n');
console.log(JSON.stringify(report.summary.files?report.summary:report.summary));
for(const f of files){const x=report.libs[f];console.log(f, 'def',x.defined_named,'undef',x.undefined_named,'classes',x.classes_count,'jsClasses',x.js_classes.length, 'dynsym',x.meta.dynsym_count,'needed',x.meta.dt_needed.join(','),'soname',x.meta.soname);}
