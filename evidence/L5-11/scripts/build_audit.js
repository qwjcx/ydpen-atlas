const fs=require('fs'),path=require('path'),crypto=require('crypto');
const base=path.resolve(__dirname,'..');
const ex=path.join(base,'raw','extracted');
const amr=path.join(base,'raw','8001671616562847.amr');
const manifest=JSON.parse(fs.readFileSync(path.join(ex,'manifest.json'),'utf8'));
function walk(d,rel=''){let o=[];for(const e of fs.readdirSync(d,{withFileTypes:true})){const r=rel?rel+'/'+e.name:e.name;if(e.isDirectory())o=o.concat(walk(path.join(d,e.name),r));else o.push(r);}return o;}
const files=walk(ex).sort();
const computed={};
for(const f of files){const b=fs.readFileSync(path.join(ex,f));computed[f]={size:b.length,md5:crypto.createHash('md5').update(b).digest('hex'),sha256:crypto.createHash('sha256').update(b).digest('hex')};}
const cert=manifest.cert; const certList=Object.keys(cert).sort();
const check=certList.map(f=>({file:f,cert_size:cert[f].size,cert_md5:cert[f].md5,actual_size:computed[f]?computed[f].size:null,actual_md5:computed[f]?computed[f].md5:null,ok:!!computed[f]&&computed[f].size===cert[f].size&&computed[f].md5===cert[f].md5}));
const extras=files.filter(f=>f!=='manifest.json'&&!certList.includes(f));
const certMissing=certList.filter(f=>!computed[f]);
const amrBuf=fs.readFileSync(amr);
const instalTxt=fs.readFileSync(path.join(base,'device_installed.txt'),'utf8');
const installedMd5={}; for(const line of instalTxt.split(/\r?\n/)){ const m=line.match(/^([0-9a-f]{32})\s+(.+)$/); if(m) installedMd5[m[2].trim()]=m[1]; }
const installedSizes={}; for(const line of instalTxt.split(/\r?\n/)){ const m=line.match(/^-\S+\s+\d+\s+\S+\s+\S+\s+(\d+)\s+\S+\s+\d+\s+\S+\s+(.+)$/); if(m) installedSizes[m[2].trim()]=parseInt(m[1],10); }
const instCompare={};
for(const f of files){ if(f==='manifest.json') continue; }
const out={
 amr:{file:'oem/secondary/etc/miniapp/resources/presetpkgs/8001671616562847.amr',bytes:amrBuf.length,sha256:crypto.createHash('sha256').update(amrBuf).digest('hex')},
 manifest:{top_keys:Object.keys(manifest),appName:manifest.appName,version:manifest.version,appid:manifest.appid,quickjs:manifest.quickjs,meta:manifest.meta,props:manifest.props,cert_count:certList.length,cert_size_sum:certList.reduce((a,f)=>a+cert[f].size,0)},
 extracted:{files:files.length,list:files.map(f=>({file:f,size:computed[f].size,md5:computed[f].md5,sha256:computed[f].sha256}))},
 cert_check:{entries:check.length,ok:check.filter(x=>x.ok).length,missing_in_extract:certMissing,entries_detail:check},
 zip_extra_files:extras,
 installed:{device_dir:'/userdisk/secondary/miniapp/data/mini_app/pkg/8001671616562847/b',md5:installedMd5,size:installedSizes,planning_note:'device md5 from read-only probe device_installed.txt; .so flattened to libs/lib*_parentcontrol_1708211392.so and differ in size/md5 from amr cert' },
 js_bin_md5_same_as_amr:['app.js.bin','index.js.bin','page.js.bin','services/parentcontrol-service.js.bin'].every(f=>installedMd5[f]===computed[f].md5),
 manifest_md5: installedMd5['manifest.json']===computed['manifest.json'].md5
};
out.installed.so_md5={}; for(const k of Object.keys(installedMd5)){ if(k.startsWith('libs/')) out.installed.so_md5[k]=installedMd5[k]; } out.installed.so_sizes={}; for(const k of Object.keys(installedSizes)){ if(k.startsWith('libs/')) out.installed.so_sizes[k]=installedSizes[k]; }
fs.writeFileSync(path.join(base,'app_audit.json'),JSON.stringify(out,null,1));
console.log('amr bytes',out.amr.bytes,'sha256',out.amr.sha256);
console.log('manifest keys',out.manifest.top_keys.join(','));
console.log('cert',out.cert_check.ok+'/'+out.cert_check.entries,'extras',JSON.stringify(extras),'missing',JSON.stringify(certMissing));
console.log('js_bin_md5_same_as_amr',out.js_bin_md5_same_as_amr,'manifest_md5',out.manifest_md5);
console.log('installed md5',JSON.stringify(installedMd5,null,1));
console.log('installed sizes',JSON.stringify(out.installed.so_sizes));