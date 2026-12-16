'use strict';
// L5-27 单词本静态解剖：由解包目录 + atoms_raw.json + elf_report.json 汇总派生证据。
// usage: node analyze.js <amr_dir> <installed_dir> <atoms_raw.json> <elf_report.json> <strings_dir> <outdir>
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const [amrDir, devDir, atomsPath, elfPath, strDir, outDir]=process.argv.slice(2);
if(!outDir){console.error('usage');process.exit(2);}
fs.mkdirSync(outDir,{recursive:true});
const sha256=b=>crypto.createHash('sha256').update(b).digest('hex');
const md5=b=>crypto.createHash('md5').update(b).digest('hex');
function walk(dir,base=dir){let a=[];for(const e of fs.readdirSync(dir,{withFileTypes:true})){const f=path.join(dir,e.name);if(e.isDirectory())a=a.concat(walk(f,base));else a.push(path.relative(base,f).split(path.sep).join('/'));}return a;}
function posixDir(p){const i=p.lastIndexOf('/');return i<0?'':p.slice(0,i);}
function posixNorm(p){const parts=[];for(const seg of p.split('/')){if(!seg||seg==='.')continue;if(seg==='..')parts.pop();else parts.push(seg);}return parts.join('/');}
const BUILD_TOK='/'+'data1'+'/'; const HOST_RE=new RegExp('YoudaoDictionary'+'Pen-[0-9A-Za-z]+','g'); const RED=[/[A-Za-z0-9_-]*yd-dictpen-haasui[A-Za-z0-9_./-]*/g, HOST_RE];
function redact(s){
  if(typeof s!=='string') return s;
  let t=s;
  if(t.includes(BUILD_TOK)||t.includes('yd-dictpen-haasui')||/^src\/pages\//.test(t)||/^\.\.\/\.\.\/\.\.\/\.\.\//.test(t)) return '<build-src>';
  t=t.replace(HOST_RE,'<pen-host>');
  t=t.replace(/urs[a-z0-9]{16,}/gi,'urs<redacted>');
  if(/^[0-9a-f]{24,}$/i.test(t)) return '<hex-redacted>';
  if(/^[A-Za-z0-9+/=]{32,}$/.test(t) && /[0-9]/.test(t) && /[A-Za-z]/.test(t)) return '<token-redacted>';
  return t;
}
// ---------- A. app audit ----------
function audit(dir){
  const manifestRaw=fs.readFileSync(path.join(dir,'manifest.json'));
  const m=JSON.parse(manifestRaw.toString('utf8'));
  const files=walk(dir).sort();
  const cert=m.cert||{};
  const ck=Object.keys(cert);
  const relSet=new Set(files), ckSet=new Set(ck);
  const missing=ck.filter(k=>!relSet.has(k));
  const extra=files.filter(f=>!ckSet.has(f));
  let matched=0; const mismatch=[];
  for(const rel of ck){ if(!relSet.has(rel)) continue; const b=fs.readFileSync(path.join(dir,rel)); const v=cert[rel]; if(b.length===v.size && md5(b)===v.md5) matched++; else mismatch.push({rel,disk_size:b.length,cert_size:v.size,disk_md5:md5(b),cert_md5:v.md5}); }
  const groups={};
  for(const f of files){const g=f.includes('/')?f.split('/')[0]:'root'; if(!groups[g]) groups[g]={count:0,bytes:0}; groups[g].count++; groups[g].bytes+=fs.statSync(path.join(dir,f)).size;}
  const js=files.filter(f=>f.endsWith('.js.bin'));
  const ext={}; for(const f of files){const e=(path.extname(f)||f).toLowerCase(); ext[e]=(ext[e]||0)+1;}
  const totalBytes=files.reduce((a,f)=>a+fs.statSync(path.join(dir,f)).size,0);
  return {dir, manifest:m, manifestRaw, manifestSha256:sha256(manifestRaw), manifestMd5:md5(manifestRaw), files, totalBytes, groups, ext, js, certCount:ck.length, certKeys:ck, certSizeSum:ck.reduce((a,k)=>a+(cert[k].size||0),0), matched, mismatch, missing, extra};
}
const A=audit(amrDir), B=audit(devDir);
const lines=[];
lines.push('L5-27 单词本 appid=8080212246010681 — manifest / cert / 文件清单对账');
lines.push('快照 SNAP-2026-12-15；amr 预设包 = rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080212246010681.amr；设备安装树 = /userdisk/secondary/miniapp/data/mini_app/pkg/8080212246010681/b');
lines.push('');
lines.push('[1] amr 解包树（2.8.10）');
lines.push('manifest keys: '+Object.keys(A.manifest).join(', '));
lines.push('appName='+A.manifest.appName+' version='+A.manifest.version+' appid='+A.manifest.appid+' icon='+A.manifest.icon);
lines.push('quickjs='+JSON.stringify(A.manifest.quickjs)+' meta='+JSON.stringify(A.manifest.meta));
lines.push('props keys: '+Object.keys(A.manifest.props||{}).join(', ')+' supportUnInstall='+A.manifest.props.supportUnInstall);
lines.push('addDesktop true: '+Object.entries(A.manifest.props.addDesktop||{}).filter(([k,v])=>v===true).map(([k])=>k).join(', '));
lines.push('addDesktop false: '+Object.entries(A.manifest.props.addDesktop||{}).filter(([k,v])=>v===false).map(([k])=>k).join(', '));
lines.push('Icons themes: '+Object.keys(A.manifest.props.Icons||{}).join(', '));
lines.push('manifest.json size='+A.manifestRaw.length+' bytes sha256='+A.manifestSha256+' md5='+A.manifestMd5);
lines.push('files='+A.files.length+' total_bytes='+A.totalBytes);
lines.push('groups: '+Object.entries(A.groups).map(([k,v])=>k+'='+v.count+'/'+v.bytes+'B').join('  '));
lines.push('ext: '+JSON.stringify(A.ext));
lines.push('js.bin='+A.js.length+' bytes='+A.js.reduce((a,f)=>a+fs.statSync(path.join(amrDir,f)).size,0)+' root='+A.js.filter(f=>!f.includes('/')).length+' nested='+A.js.filter(f=>f.includes('/')).join(','));
lines.push('cert entries='+A.certCount+' cert_size_sum='+A.certSizeSum+' cert_ext='+JSON.stringify(A.certKeys.reduce((o,k)=>{const e=path.extname(k)||'(none)';o[e]=(o[e]||0)+1;return o;},{})));
lines.push('cert matched(size+md5)='+A.matched+' mismatch='+A.mismatch.length+' cert_not_on_disk='+JSON.stringify(A.missing)+' disk_not_in_cert='+JSON.stringify(A.extra));
lines.push('so libs in amr: '+A.files.filter(f=>f.endsWith('.so')).map(f=>f+' '+fs.statSync(path.join(amrDir,f)).size+'B sha256='+sha256(fs.readFileSync(path.join(amrDir,f)))).join(' ; '));
lines.push('');
lines.push('[2] 设备安装树（2.8.11）');
lines.push('appName='+B.manifest.appName+' version='+B.manifest.version+' appid='+B.manifest.appid+' manifestSha256='+B.manifestSha256+' md5='+B.manifestMd5);
lines.push('files='+B.files.length+' total_bytes='+B.totalBytes+' groups='+Object.entries(B.groups).map(([k,v])=>k+'='+v.count+'/'+v.bytes+'B').join(' '));
lines.push('cert matched='+B.matched+' mismatch='+B.mismatch.length+' cert_not_on_disk='+JSON.stringify(B.missing)+' disk_not_in_cert='+JSON.stringify(B.extra));
lines.push('installed .so: '+B.files.filter(f=>f.endsWith('.so')).map(f=>f+' '+fs.statSync(path.join(devDir,f)).size+'B sha256='+sha256(fs.readFileSync(path.join(devDir,f)))).join(' ; '));
lines.push('');
lines.push('[3] amr 2.8.10 vs 安装 2.8.11');
const sa=new Set(A.files), sb=new Set(B.files);
lines.push('only in amr: '+JSON.stringify(A.files.filter(f=>!sb.has(f))));
lines.push('only in installed: '+JSON.stringify(B.files.filter(f=>!sa.has(f))));
let same=0; const diff=[];
for(const f of A.files){ if(!sb.has(f)) continue; const ha=sha256(fs.readFileSync(path.join(amrDir,f))); const hb=sha256(fs.readFileSync(path.join(devDir,f))); if(ha===hb) same++; else diff.push(f+' amr_sha256='+ha.slice(0,16)+' dev_sha256='+hb.slice(0,16)); }
lines.push('same-name files identical sha256='+same+' differing='+diff.length); diff.forEach(d=>lines.push('  DIFF '+d));
fs.writeFileSync(path.join(outDir,'app_audit.txt'), lines.join('\n'));
// ---------- B. atoms ----------
const raw=JSON.parse(fs.readFileSync(atomsPath,'utf8'));
const mods=Object.keys(raw).sort();
let totalAtoms=0, wideOcc=0; const wideUniq=new Set(); const wideMods=new Set();
const atomsRed={};
for(const f of mods){ const r=raw[f]; const arr=r.atoms.map(x=>x.s); totalAtoms+=arr.length; let wc=0; for(const a of r.atoms){ if(a.w){wc++;wideOcc++;wideUniq.add(a.s);wideMods.add(f);} } atomsRed[f]={version:r.version,atom_count:arr.length,atom_table_end:r.table_end,file_size:r.size,wide_count:wc,atoms:arr.map(redact)}; }
fs.writeFileSync(path.join(outDir,'atom_tables.json'), JSON.stringify(atomsRed,null,1));
// ---------- C. depgraph ----------
const nodes=mods; const edgeMap={}; const dangling=[];
for(const k of mods){ const base=posixDir(k); const t=new Set(); for(const a of raw[k].atoms.map(x=>x.s)){ if(!(a.startsWith('./')||a.startsWith('../'))) continue; let name=a.startsWith('./')?a.slice(2):a; let cand=posixNorm((base?base+'/':'')+name); let fn=cand.endsWith('.bin')?cand:(cand.endsWith('.js')?cand+'.bin':cand); if(fn===k) continue; if(!nodes.includes(fn)){dangling.push({from:k,atom:redact(a),resolved:redact(fn)});continue;} t.add(fn); } edgeMap[k]=Array.from(t).sort(); }
const edgeCount=Object.values(edgeMap).reduce((a,v)=>a+v.length,0);
const indeg={}; for(const k of nodes) indeg[k]=0; for(const k of nodes) for(const t of edgeMap[k]) indeg[t]=(indeg[t]||0)+1;
const roots=nodes.filter(k=>indeg[k]===0);
fs.writeFileSync(path.join(outDir,'depgraph.json'), JSON.stringify({nodes,edges:edgeMap,edge_count:edgeCount,dangling,roots,indegree:indeg},null,1));
// ---------- D. pages ----------
const appAtoms=raw['app.js.bin'].atoms.map(x=>x.s);
const pagePaths=appAtoms.filter(s=>s.startsWith('pages/')&&/\.(js|vue)$/.test(s));
const pageBinMap={'pages/simulator/simulator.js':'simulator.js.bin','pages/index/index.js':'index.js.bin','pages/page/page.vue':'page.js.bin','pages/apolloSetting/apolloSetting.vue':'aplloSetting.js.bin','pages/pdfPreview/index.vue':'pdfPreview.js.bin','pages/pdfPreview/share.vue':'share.js.bin'};
const pages=pagePaths.map((p,i)=>{ const b=pageBinMap[p]||null; const r=b?raw[b]:null; return {n:i+1,path:p,entry:b,atoms:r?r.count:null,wide:r?r.atoms.filter(x=>x.w).map(x=>x.s):[],bytes:r?r.size:null,indeg: b?(indeg[b]||0):null,outdeg: b?edgeMap[b].length:null}; });
const themeDispatch={source:'index.js.bin atoms（索引 24-37）',rule:'globalManager.getGlobalManager().themeName -> root component',mapping:{'theme-y03 / theme-y03-270 / theme-y07 / theme-y07-270 / theme-y05':'./y03Index-bdaa06c4.js','theme-apollo / theme-hermes-plus / theme-hermes':'./apolloIndex-351c02cd.js','theme-y06':'./y06Index-5314e868.js','other (default)':'./index-478ec414.js'},note:'themeName 比较顺序由 atom 共现推得【推断】'};
fs.writeFileSync(path.join(outDir,'pages.json'), JSON.stringify({pages,themeDispatch,appJsPagesCount:pagePaths.length},null,1));
// ---------- E. hooks ----------
const HOOKS=['beforeVueInstantiate','onLaunch','onShow','onHide','onDestroy','onLoad','onUnload','onNewOptions','onChangeLocale','beforeCreate','created','beforeMount','mounted','beforeUpdate','updated','beforeDestroy','destroyed','activated','deactivated'];
const hk={}; for(const h of HOOKS) hk[h]=[];
for(const f of mods){ const set=new Set(raw[f].atoms.map(x=>x.s)); for(const h of HOOKS) if(set.has(h)) hk[h].push(f); }
const hkLines=['L5-27 单词本 — 生命周期钩子（atom 存在性；顺序/触发条件未运行验证）',''];
for(const h of HOOKS) hkLines.push(h+' ('+hk[h].length+'): '+(hk[h].join(', ')||'-'));
fs.writeFileSync(path.join(outDir,'hooks.txt'), hkLines.join('\n'));
// ---------- F. JSAPI / native names matrix ----------
const NATIVE_JSAPI=Object.values(JSON.parse(fs.readFileSync(elfPath,'utf8'))).flatMap(r=>Object.values(r.jsapi||{}).flat());
const nativeUniq=Array.from(new Set(NATIVE_JSAPI)).sort();
const WATCH=['$falcon','$service_proxy','$nextTick','$refs','sendCommand','sendMessage','Service','Wordbook','getWordbookManager','themes','navTo','setRootComponent','loadRootPage'];
const matrix={};
for(const k of WATCH){ matrix[k]=mods.filter(f=>raw[f].atoms.some(x=>x.s===k)); }
const methodMatrix={};
for(const m of nativeUniq){ const hits=mods.filter(f=>raw[f].atoms.some(x=>x.s===m)); if(hits.length) methodMatrix[m]=hits; }
const mlines=['L5-27 单词本 — JS 侧 JSAPI / native 方法名出现矩阵（atom 精确匹配，词法下界，非运行调用）',''];
for(const k of WATCH) mlines.push(k+' ('+matrix[k].length+'): '+matrix[k].join(', '));
mlines.push(''); mlines.push('== native JSWordBookProxy 方法名在本 app JS atom 中出现的（'+Object.keys(methodMatrix).length+'/'+nativeUniq.length+'） ==');
for(const m of Object.keys(methodMatrix).sort()) mlines.push(m+' ('+methodMatrix[m].length+'): '+methodMatrix[m].join(', '));
mlines.push(''); mlines.push('== .so 全部 46 个方法 ==');
for(const m of nativeUniq) mlines.push(m);
fs.writeFileSync(path.join(outDir,'jsapi_matrix.txt'), mlines.join('\n'));
// ---------- G. cross-app ----------
const falconMods=[];
for(const f of mods){ const at=raw[f].atoms.map(x=>x.s); const idxs=[]; at.forEach((s,i)=>{ if(s.includes('falcon://')||s==='falcon://') idxs.push(i); }); if(idxs.length) falconMods.push({module:f,contexts:idxs.map(i=>at.slice(Math.max(0,i-2),Math.min(at.length,i+7)))}); }
const cu=['L5-27 单词本 — 跨应用通道与服务面（atom 共现）','','== 本 app 向外的导航/服务（falcon://） =='];
for(const x of falconMods){ cu.push(x.module); for(const c of x.contexts) cu.push('  atoms: '+c.join(' | ')); }
cu.push(''); cu.push('== 本 app 的 $service_proxy 消费者 ==');
for(const f of mods){ if(raw[f].atoms.some(x=>x.s==='$service_proxy')) cu.push('  '+f); }
cu.push(''); cu.push('== 传入本 app wordbook 服务的外部调用方（扫描 ../../<桶>/atom_tables.json 等派生证据；只读） ==');
const callerFile=path.join(outDir,'cross_app_callers.json');
if(fs.existsSync(callerFile)){ cu.push(fs.readFileSync(callerFile,'utf8')); }
fs.writeFileSync(path.join(outDir,'cross_app.txt'), cu.join('\n'));
// ---------- H. endpoints ----------
const urlAtoms=[]; for(const f of mods) for(const x of raw[f].atoms) if(/https?:\/\//i.test(x.s)) urlAtoms.push({module:f,url:x.s});
const elf=JSON.parse(fs.readFileSync(elfPath,'utf8'));
function urlsFromLib(name){ const p=path.join(strDir,name+'.strings.txt'); if(!fs.existsSync(p)) return []; return fs.readFileSync(p,'utf8').split('\n').filter(s=>/^https?:\/\//i.test(s)); }
const soUrls={}; for(const name of Object.keys(elf)){ soUrls[name]=Array.from(new Set(urlsFromLib(name))); }
const endpoints={js:{url_atoms:urlAtoms,note:'唯一 URL 为 Vue 报错文案里的 bit.ly 链接，不是业务端点'},so:soUrls,protocol_atoms:['dictpen/sync','dictpen/report','dictpen/report/batch','dictpen/client/pdf','/wordbooks.pdf'],summary:{prod_base:'https://dict.youdao.com/wordbook/',test_base:'http://wordbook-test.inner.youdao.com/',pdf_prod:'https://dict.youdao.com/wordbook/dictpen/client/pdf',pdf_test:'http://wordbook-test.youdao.com/dictpen/client/pdf'}};
fs.writeFileSync(path.join(outDir,'endpoints.json'), JSON.stringify(endpoints,null,1));
// ---------- I. ELF summary ----------
const elines=['L5-27 单词本 — 原生库 ELF 摘要与 JS API 全表（均为 aarch64 ELF64 little-endian）',''];
for(const name of Object.keys(elf)){ const r=elf[name]; elines.push('== '+name+' =='); elines.push(' size='+r.size+' sha256='+r.sha256); elines.push(' e_type='+r.eType+' e_machine='+r.eMachine+' sections='+r.sections.length+' NEEDED='+r.needed.length+' SONAME='+r.soname); elines.push(' dynsym='+r.dynsymCount+' exported='+r.exportedCount+' exported_FUNC='+r.exportedFuncCount+' imported='+r.importedCount+' symtab='+r.symtabCount); elines.push(' JSAPI classes='+Object.keys(r.jsapi).length+' methods='+r.jsapiMethods); for(const c of Object.keys(r.jsapi)) elines.push('   '+c+' ('+r.jsapi[c].length+'): '+r.jsapi[c].join(', ')); elines.push(''); }
elines.push('== JSWordBookProxy 46 方法分类（按命名） ==');
const allM=Array.from(new Set(Object.values(elf).flatMap(r=>Object.values(r.jsapi||{}).flat()))).sort();
elines.push('callback on* ('+allM.filter(m=>m.startsWith('on')).length+'): '+allM.filter(m=>m.startsWith('on')).join(', '));
elines.push('other/lifecycle ('+allM.filter(m=>!m.startsWith('on')&&(m==='OnGCCollect'||m==='initObserver')).length+'): '+allM.filter(m=>m==='OnGCCollect'||m==='initObserver').join(', '));
elines.push('request-style ('+allM.filter(m=>!m.startsWith('on')&&m!=='OnGCCollect'&&m!=='initObserver').length+'): '+allM.filter(m=>!m.startsWith('on')&&m!=='OnGCCollect'&&m!=='initObserver').join(', '));
fs.writeFileSync(path.join(outDir,'so_summary.txt'), elines.join('\n'));
// ---------- J. stats ----------
const images=A.files.filter(f=>f.startsWith('images/'));
const assets=A.files.filter(f=>f.startsWith('assets/'));
const refImgs=new Set(); for(const f of mods) for(const x of raw[f].atoms){ const s=x.s; const m=s.match(/images\/[0-9a-f]{32}\.(png|jpg|jpeg)/); if(m) refImgs.add(m[0]); }
const stats={
 appid:'8080212246010681', app_name:A.manifest.appName, amr_version:A.manifest.version, installed_version:B.manifest.version,
 amr_sha256:'e3387b1589c450ff86a3aaf89fc30c2c35b7f60378ee5cb427dd1b9d88dd0d42', amr_bytes:3320438,
 files_amr:A.files.length, files_installed:B.files.length, bytes_amr:A.totalBytes, bytes_installed:B.totalBytes,
 js_bin:55, js_bin_root:54, js_bin_services:1, js_bin_bytes:A.js.reduce((a,f)=>a+fs.statSync(path.join(amrDir,f)).size,0),
 js_atoms:totalAtoms, wide_atoms_occurrences:wideOcc, wide_atoms_unique:wideUniq.size, wide_atoms_modules:wideMods.size,
 require_nodes:nodes.length, require_edges:edgeCount, require_roots:roots.length, require_dangling:dangling.length,
 pages:pagePaths.length,
 cert_entries:A.certCount, cert_matched:A.matched, cert_mismatch:A.mismatch.length, cert_not_on_disk:A.missing.length, disk_not_in_cert:A.extra.length,
 images:images.length, images_png:images.filter(f=>f.endsWith('.png')).length, images_jpg:images.filter(f=>!f.endsWith('.png')).length, images_referenced:refImgs.size,
 assets:assets.length, libs_so:A.files.filter(f=>f.endsWith('.so')).length,
 so_jsapi_amr_bytes:fs.statSync(path.join(amrDir,'libs/arm64-orange/libjsapi_wordbook.so')).size, so_business_amr_bytes:fs.statSync(path.join(amrDir,'libs/arm64-orange/libbusiness_wordbook.so')).size,
 so_jsapi_installed_bytes:fs.statSync(path.join(devDir,'libs/libjsapi_wordbook_2113184942.so')).size, so_business_installed_bytes:fs.statSync(path.join(devDir,'libs/libbusiness_wordbook_2113184942.so')).size,
 jsapi_class:'JSWordBookProxy', jsapi_class_count:1, jsapi_methods:allM.length, jsapi_callbacks:allM.filter(m=>m.startsWith('on')).length, jsapi_lifecycle:2, jsapi_request:allM.filter(m=>!m.startsWith('on')&&m!=='OnGCCollect'&&m!=='initObserver').length,
 so_dynsym_counts:Object.fromEntries(Object.keys(elf).map(n=>[n,elf[n].dynsymCount])),
 so_exported_counts:Object.fromEntries(Object.keys(elf).map(n=>[n,elf[n].exportedCount])),
 same_hash_files:same, differing_same_name:diff.length,
 service_channel:'falcon://8080212246010681/wordbook', service_actions:['containsItem','addToWordBook','deleteFromWordBook','loadItems'], service_events:['addWordFinish','deleteWordFinish','checkWordFinish','loadItemsFinished','loadIncItemsFinished'],
 service_action_count:4, service_event_count:5,
 caller_apps_found:5, protocol_atoms:['dictpen/sync','dictpen/report','dictpen/report/batch'], endpoints_native:['https://dict.youdao.com/wordbook/dictpen/sync','https://dict.youdao.com/wordbook/dictpen/report','https://dict.youdao.com/wordbook/dictpen/report/batch','https://dict.youdao.com/wordbook/dictpen/client/pdf']
};
fs.writeFileSync(path.join(outDir,'stats.json'), JSON.stringify(stats,null,1));
console.log(JSON.stringify({stats:Object.assign({},stats,{so_dynsym_counts:undefined,so_exported_counts:undefined}),roots,dangling:dangling.length,diff},null,1).slice(0,4000));
