'use strict';
// L5-38 amr 与设备安装树对比（文件/哈希/符号）
// usage: node compare_installed.js <amr_dir> <installed_dir> <elf_report.json> <out.txt>
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const [amrDir, devDir, elfPath, outTxt]=process.argv.slice(2);
if(!outTxt){console.error('usage');process.exit(2);}
const sha256=b=>crypto.createHash('sha256').update(b).digest('hex');
function walk(dir,base=dir){let a=[];for(const e of fs.readdirSync(dir,{withFileTypes:true})){const f=path.join(dir,e.name);if(e.isDirectory())a=a.concat(walk(f,base));else a.push(path.relative(base,f).split(path.sep).join('/'));}return a;}
const fa=walk(amrDir).sort(), fb=walk(devDir).sort();
const sa=new Set(fa), sb=new Set(fb);
const out=['L5-38 历史记录 — amr 预设包 vs 设备安装树（只读导出）',''];
out.push('amr 文件数='+fa.length+' 安装树文件数='+fb.length);
out.push('仅 amr 有: '+JSON.stringify(fa.filter(f=>!sb.has(f))));
out.push('仅安装树有: '+JSON.stringify(fb.filter(f=>!sa.has(f))));
let same=0; const diff=[];
for(const f of fa){ if(!sb.has(f)) continue; const ha=sha256(fs.readFileSync(path.join(amrDir,f))); const hb=sha256(fs.readFileSync(path.join(devDir,f))); if(ha===hb) same++; else diff.push(f+' amr='+ha.slice(0,16)+' dev='+hb.slice(0,16)); }
out.push('同名文件 sha256 相同='+same+' 不同='+diff.length); diff.forEach(d=>out.push('  DIFF '+d));
out.push('');
out.push('manifest: amr='+sha256(fs.readFileSync(path.join(amrDir,'manifest.json'))).slice(0,16)+' dev='+sha256(fs.readFileSync(path.join(devDir,'manifest.json'))).slice(0,16));
for(const f of ['app.js.bin','services/history.js.bin','list.js.bin','DictPenIndex-190fe936.js.bin','index.js.bin','ApolloIndex-6c18035c.js.bin']){
  out.push(f+': amr='+sha256(fs.readFileSync(path.join(amrDir,f))).slice(0,16)+' dev='+sha256(fs.readFileSync(path.join(devDir,f))).slice(0,16));
}
out.push('');
out.push('== .so 对比（ELF） ==');
if(elfPath&&fs.existsSync(elfPath)){
  const e=JSON.parse(fs.readFileSync(elfPath,'utf8'));
  const keys=Object.keys(e);
  for(const k of keys){ const r=e[k]; out.push(k+': size='+r.size+' sha256='+r.sha256); out.push('   SONAME='+r.soname+' NEEDED='+r.needed.length+' dynsym='+r.dynsymCount+' exported='+r.exportedCount+' exported_FUNC='+r.exportedFuncCount+' imported='+r.importedCount+' sections='+r.sections.length+' symtab='+r.symtabCount); out.push('   JSAPI='+JSON.stringify(Object.keys(r.jsapi).map(c=>c+'('+r.jsapi[c].length+')'))); }
  const a=e['libjsapi_history.so'], b=e['libjsapi_history_404547366.so'];
  if(a&&b){
    const ea=new Set(a.exportedNamed.map(x=>x.name)), eb=new Set(b.exportedNamed.map(x=>x.name));
    out.push('jsapi 导出符号集合: amr='+ea.size+' installed='+eb.size+' 共同='+Array.from(ea).filter(x=>eb.has(x)).length+' 仅amr='+Array.from(ea).filter(x=>!eb.has(x)).length+' 仅inst='+Array.from(eb).filter(x=>!ea.has(x)).length);
    out.push('jsapi JSHistoryProxy 方法: amr='+JSON.stringify(a.jsapi)+' inst='+JSON.stringify(b.jsapi));
  }
  const c=e['libbusiness_history.so'], d=e['libbusiness_history_404547366.so'];
  if(c&&d){
    const ea=new Set(c.exportedNamed.map(x=>x.name)), eb=new Set(d.exportedNamed.map(x=>x.name));
    out.push('business 导出符号集合: amr='+ea.size+' installed='+eb.size+' 共同='+Array.from(ea).filter(x=>eb.has(x)).length+' 仅amr='+Array.from(ea).filter(x=>!eb.has(x)).length+' 仅inst='+Array.from(eb).filter(x=>!ea.has(x)).length);
    const only=Array.from(eb).filter(x=>!ea.has(x)).slice(0,40);
    out.push('business 仅安装版有的导出（最多40）: '+only.join(', '));
  }
}
fs.writeFileSync(outTxt, out.join('\n'));
console.log(out.join('\n').slice(0,4000));
