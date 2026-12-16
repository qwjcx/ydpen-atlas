import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import { fileURLToPath } from 'url';
const __dirname = path.dirname(fileURLToPath(import.meta.url));

function demangleSimple(sym){
  if(!sym.startsWith('_ZN')) return null;
  let i=3, parts=[];
  while(i<sym.length){
    if(!/[0-9]/.test(sym[i])) break;
    let j=i; while(j<sym.length && /[0-9]/.test(sym[j])) j++;
    const n=parseInt(sym.slice(i,j),10);
    parts.push(sym.slice(j,j+n)); i=j+n;
  }
  return parts;
}

export function scanElf(file){
  const b = fs.readFileSync(file);
  if(b.toString('latin1',0,4)!=='\x7fELF') throw new Error('not elf: '+file);
  const cls=b[4], etype=b.readUInt16LE(16), mach=b.readUInt16LE(18);
  const shoff=Number(b.readBigUInt64LE(40));
  const shentsize=b.readUInt16LE(58), shnum=b.readUInt16LE(60), shstrndx=b.readUInt16LE(62);
  const secs=[];
  for(let i=0;i<shnum;i++){
    const o=shoff+i*shentsize;
    secs.push({nameOff:b.readUInt32LE(o),type:b.readUInt32LE(o+4),flags:Number(b.readBigUInt64LE(o+8)),
      addr:Number(b.readBigUInt64LE(o+16)),off:Number(b.readBigUInt64LE(o+24)),
      size:Number(b.readBigUInt64LE(o+32)),link:b.readUInt32LE(o+40),info:b.readUInt32LE(o+44),
      align:Number(b.readBigUInt64LE(o+48)),entsize:Number(b.readBigUInt64LE(o+56))});
  }
  const shstr=secs[shstrndx];
  const cstr=(base,off)=>{let e=off; while(b[base+e]!==0) e++; return b.toString('utf8',base+off,base+e);};
  for(const s of secs) s.name = cstr(shstr.off, s.nameOff);
  const secByName = Object.fromEntries(secs.map(s=>[s.name,s]));
  const dynsym = secByName['.dynsym'];
  const dynstr = secs[dynsym.link];
  const syms=[];
  for(let i=0;i<dynsym.size/dynsym.entsize;i++){
    const o=dynsym.off+i*dynsym.entsize;
    const stName=b.readUInt32LE(o), stInfo=b[o+4], stOther=b[o+5], stShndx=b.readUInt16LE(o+6);
    const stValue=Number(b.readBigUInt64LE(o+8)), stSize=Number(b.readBigUInt64LE(o+16));
    if(!stName) continue;
    syms.push({name:cstr(dynstr.off, stName), bind:stInfo>>4, type:stInfo&0xf, shndx:stShndx, value:stValue, size:stSize});
  }
  const dyn = secByName['.dynamic'];
  const needed=[], rpaths=[]; let soname='';
  if(dyn){
    for(let o=dyn.off; o<dyn.off+dyn.size; o+=16){
      const tag=Number(b.readBigInt64LE(o)), val=Number(b.readBigUInt64LE(o+8));
      if(tag===0) break;
      if(tag===1) needed.push(cstr(dynstr.off,val));
      else if(tag===14) soname=cstr(dynstr.off,val);
      else if(tag===15||tag===29) rpaths.push(cstr(dynstr.off,val));
    }
  }
  const defined=syms.filter(s=>s.shndx!==0), undef=syms.filter(s=>s.shndx===0);
  const types={}; for(const s of defined){ types[s.type]=(types[s.type]||0)+1; }
  const buildId = (()=>{ const s=secByName['.note.gnu.build-id']; if(!s) return null; const hex=b.toString('hex', s.off+s.size-20, s.off+s.size); return hex; })();
  const proxies={};
  for(const s of defined){
    if(s.type!==2) continue;
    const parts=demangleSimple(s.name);
    if(!parts || parts.length<2) continue;
    if(!/^JS\w+Proxy$/.test(parts[0])) continue;
    (proxies[parts[0]] ||= []).push({name:parts[1], symbol:s.name, value:s.value, size:s.size});
  }
  for(const k of Object.keys(proxies)) proxies[k].sort((a,b)=>a.name.localeCompare(b.name));
  const sha256=crypto.createHash('sha256').update(b).digest('hex');
  const md5=crypto.createHash('md5').update(b).digest('hex');
  return {
    file: path.basename(file), size:b.length, sha256, md5,
    elf:{cls, etype, mach},
    soname, runpath: rpaths.join(':')||null,
    needed_count: needed.length, needed,
    sections_of_interest: secs.filter(s=>['.dynsym','.rela.dyn','.rela.plt','.text','.rodata','.data','.bss','.init_array','.dynamic'].includes(s.name)).map(s=>({name:s.name,type:s.type,addr:s.addr,off:s.off,size:s.size,entsize:s.entsize})),
    dynsym_total: syms.length, defined: defined.length, undefined: undef.length, defined_types: types,
    defined_syms: defined.map(s=>({name:s.name, type:s.type, bind:s.bind, value:s.value, size:s.size})),
    undef_syms: [...new Set(undef.map(s=>s.name))].sort(),
    js_proxy_classes: proxies,
    build_id_end: buildId
  };
}

if(process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const dir=path.join(__dirname,'raw','a','libs');
  const out={};
  for(const f of fs.readdirSync(dir).filter(x=>x.endsWith('.so')).sort()){
    out[f]=scanElf(path.join(dir,f));
  }
  fs.writeFileSync(path.join(__dirname,'elf_report.json'), JSON.stringify(out,null,1));
  for(const [k,v] of Object.entries(out)){
    console.log(k, v.size, v.sha256.slice(0,12), 'dynsym', v.dynsym_total, 'defined', v.defined, 'undef', v.undefined, 'needed', v.needed_count, 'proxies', Object.keys(v.js_proxy_classes).map(c=>c+':'+v.js_proxy_classes[c].length).join(', '));
  }
}
