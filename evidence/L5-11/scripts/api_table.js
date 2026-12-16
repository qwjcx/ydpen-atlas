const fs=require('fs'),path=require('path');
const rep=JSON.parse(fs.readFileSync(path.join(__dirname,'..','elf_report.json'),'utf8'));
const rel='libs/arm64-orange/libjsapi_parentcontrol.so';
const r=rep[rel];
const out=[];
for(const s of r.exported_named){
 if(!/^_ZNK?20JSParentControlProxy/.test(s.name)) continue;
 const m=s.name.replace(/^_ZN?K?|^_ZNK/,'');
 out.push({mangled:s.name,type:s.type,size:s.size});
}
console.log('count',out.length);
for(const o of out) console.log(o.type,o.size,o.mangled);
console.log('--- JQObjectTemplate Set signal instantiations ---');
for(const s of r.exported_named){ if(/JQObjectTemplate3SetI20JSParentControlProxy/.test(s.name) && s.type==='FUNC') console.log(s.size, s.name.slice(0,200)); }
console.log('--- JQFunctionTemplate SetProtoMethod instantiations ---');
for(const s of r.exported_named){ if(/SetProtoMethodI20JSParentControlProxy/.test(s.name)) console.log(s.type, s.size, s.name.slice(0,200)); }
fs.writeFileSync(path.join(__dirname,'..','jsapi_class_symbols.json'),JSON.stringify(out,null,1));