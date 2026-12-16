'use strict';
// L5-38 历史记录 appid=8080292157485624 静态解剖主脚本
// usage: node analyze.js <amr_dir> <installed_dir> <atoms_raw.json> <elf_report.json> <strings_dir> <outdir>
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const [amrDir, devDir, atomsPath, elfPath, strDir, outDir]=process.argv.slice(2);
if(!outDir){console.error('usage: node analyze.js <amr_dir> <installed_dir> <atoms_raw.json> <elf_report.json> <strings_dir> <outdir>');process.exit(2);}
fs.mkdirSync(outDir,{recursive:true});
const sha256=b=>crypto.createHash('sha256').update(b).digest('hex');
const md5=b=>crypto.createHash('md5').update(b).digest('hex');
function walk(dir,base=dir){let a=[];for(const e of fs.readdirSync(dir,{withFileTypes:true})){const f=path.join(dir,e.name);if(e.isDirectory())a=a.concat(walk(f,base));else a.push(path.relative(base,f).split(path.sep).join('/'));}return a;}
function posixDir(p){const i=p.lastIndexOf('/');return i<0?'':p.slice(0,i);}
function posixNorm(p){const parts=[];for(const seg of p.split('/')){if(!seg||seg==='.')continue;if(seg==='..')parts.pop();else parts.push(seg);}return parts.join('/');}
function redact(s){
  if(typeof s!=='string') return s;
  if(s.includes('/'+'data1'+'/')||s.includes('yd-dictpen-haasui')||/^src\//.test(s)||/^\.\.\/\.\.\/\.\.\/\.\.\//.test(s)) return '<build-src>';
  if(/^[0-9a-f]{24,}$/i.test(s)) return '<hex-redacted>';
  if(/^[A-Za-z0-9+/=]{32,}$/.test(s) && /[0-9]/.test(s) && /[A-Za-z]/.test(s)) return '<token-redacted>';
  return s;
}
// ---------- A. audit ----------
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
  for(const rel of ck){ if(!relSet.has(rel)) continue; const b=fs.readFileSync(path.join(dir,rel)); const v=cert[rel]; if(b.length===v.size && md5(b)===v.md5) matched++; else mismatch.push({rel,disk_size:b.length,cert_size:v.size}); }
  const groups={};
  for(const f of files){const g=f.includes('/')?f.split('/')[0]:'root'; if(!groups[g]) groups[g]={count:0,bytes:0}; groups[g].count++; groups[g].bytes+=fs.statSync(path.join(dir,f)).size;}
  const js=files.filter(f=>f.endsWith('.js.bin'));
  const ext={}; for(const f of files){const e=(path.extname(f)||f).toLowerCase(); ext[e]=(ext[e]||0)+1;}
  const totalBytes=files.reduce((a,f)=>a+fs.statSync(path.join(dir,f)).size,0);
  return {dir, manifest:m, manifestRaw, manifestSha256:sha256(manifestRaw), manifestMd5:md5(manifestRaw), files, totalBytes, groups, ext, js, certCount:ck.length, certKeys:ck, certSizeSum:ck.reduce((a,k)=>a+(cert[k].size||0),0), matched, mismatch, missing, extra};
}
const A=audit(amrDir), B=audit(devDir);
const lines=[];
lines.push('L5-38 历史记录 appid=8080292157485624 — manifest / cert / 文件清单对账');
lines.push('快照 SNAP-2026-12-15；amr 预设包 = rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080292157485624.amr；设备安装树 = /userdisk/secondary/miniapp/data/mini_app/pkg/8080292157485624/a');
lines.push('');
lines.push('[1] amr 解包树');
lines.push('manifest keys: '+Object.keys(A.manifest).join(', '));
lines.push('appName='+A.manifest.appName+' version='+A.manifest.version+' appid='+A.manifest.appid+' icon='+A.manifest.icon);
lines.push('quickjs='+JSON.stringify(A.manifest.quickjs)+' meta='+JSON.stringify(A.manifest.meta));
lines.push('props keys: '+Object.keys(A.manifest.props||{}).join(', ')+' supportUnInstall='+A.manifest.props.supportUnInstall);
lines.push('addDesktop true: '+Object.entries(A.manifest.props.addDesktop||{}).filter(([k,v])=>v===true).map(([k])=>k).join(', '));
lines.push('addDesktop false: '+Object.entries(A.manifest.props.addDesktop||{}).filter(([k,v])=>v===false).map(([k])=>k).join(', '));
lines.push('Icons themes: '+JSON.stringify(A.manifest.props.Icons||{}));
lines.push('AppTitle: '+JSON.stringify(A.manifest.props.AppTitle||{}));
lines.push('manifest.json size='+A.manifestRaw.length+' bytes sha256='+A.manifestSha256+' md5='+A.manifestMd5);
lines.push('files='+A.files.length+' total_bytes='+A.totalBytes);
lines.push('groups: '+Object.entries(A.groups).map(([k,v])=>k+'='+v.count+'/'+v.bytes+'B').join('  '));
lines.push('ext: '+JSON.stringify(A.ext));
lines.push('js.bin='+A.js.length+' bytes='+A.js.reduce((a,f)=>a+fs.statSync(path.join(amrDir,f)).size,0)+' nested='+JSON.stringify(A.js.filter(f=>f.includes('/'))));
lines.push('cert entries='+A.certCount+' cert_size_sum='+A.certSizeSum+' cert_ext='+JSON.stringify(A.certKeys.reduce((o,k)=>{const e=path.extname(k)||'(none)';o[e]=(o[e]||0)+1;return o;},{})));
lines.push('cert matched(size+md5)='+A.matched+' mismatch='+A.mismatch.length+' cert_not_on_disk='+JSON.stringify(A.missing)+' disk_not_in_cert='+JSON.stringify(A.extra));
lines.push('so libs in amr: '+A.files.filter(f=>f.endsWith('.so')).map(f=>f+' '+fs.statSync(path.join(amrDir,f)).size+'B sha256='+sha256(fs.readFileSync(path.join(amrDir,f)))).join(' ; '));
lines.push('');
lines.push('[2] 设备安装树 a/');
lines.push('appName='+B.manifest.appName+' version='+B.manifest.version+' appid='+B.manifest.appid+' manifestSha256='+B.manifestSha256+' md5='+B.manifestMd5);
lines.push('files='+B.files.length+' total_bytes='+B.totalBytes+' groups='+Object.entries(B.groups).map(([k,v])=>k+'='+v.count+'/'+v.bytes+'B').join(' '));
lines.push('cert matched='+B.matched+' mismatch='+B.mismatch.length+' cert_not_on_disk='+JSON.stringify(B.missing)+' disk_not_in_cert='+JSON.stringify(B.extra));
lines.push('installed .so: '+B.files.filter(f=>f.endsWith('.so')).map(f=>f+' '+fs.statSync(path.join(devDir,f)).size+'B sha256='+sha256(fs.readFileSync(path.join(devDir,f)))).join(' ; '));
lines.push('');
lines.push('[3] amr vs 安装树');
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
const pagePaths=appAtoms.filter(s=>/^pages\//.test(s)&&/\.(js|vue)$/.test(s));
const firstAtoms={}; for(const f of mods) firstAtoms[raw[f].atoms[0].s]=f;
const pageBinMap={}; for(const p of pagePaths){ const baseName=p.split('/').pop(); const cand=baseName.replace(/\.(vue|js)$/,'.js'); if(firstAtoms[cand]) pageBinMap[p]=firstAtoms[cand]; }
const pages=pagePaths.map((p,i)=>{ const b=pageBinMap[p]||null; const r=b?raw[b]:null; return {n:i+1,path:p,entry:b,atoms:r?r.count:null,wide:r?r.atoms.filter(x=>x.w).map(x=>x.s):[],bytes:r?r.size:null,indeg:b?(indeg[b]||0):null,outdeg:b?edgeMap[b].length:null,requires:(b?edgeMap[b]:[])}; });
const themeDispatch={source:'index.js.bin atoms（索引 23-40）',rule:'index.js loadRootPage -> themeName -> root component',mapping:{'theme-coco / theme-x3s / theme-almond / theme-melon / theme-plum / theme-olive / theme-popcorn / theme-y02-1':'./DictPenIndex-190fe936.js','theme-apollo / theme-y06 / theme-hermes-plus / theme-hermes':'./ApolloIndex-6c18035c.js'},note:'theme 分组与判据由 atom 顺序推得【推断】'};
fs.writeFileSync(path.join(outDir,'pages.json'), JSON.stringify({pages,themeDispatch,appJsPagesCount:pagePaths.length,pageNameAliases:appAtoms.filter(s=>['list','page','DictPenIndex'].includes(s)),note:'pages/index/DictPenIndex.js 经 DictPenIndex.js.bin 壳直接 setRootComponent(DictPenIndex-190fe936)；Apollo 主题经 ApolloIndex -> navTo(list) -> list.js.bin'},null,1));
// ---------- E. hooks ----------
const HOOKS=['beforeVueInstantiate','onLaunch','onShow','onHide','onDestroy','onLoad','onUnload','onNewOptions','onChangeLocale','beforeCreate','created','beforeMount','mounted','beforeUpdate','updated','beforeDestroy','destroyed','activated','deactivated','onCreate','onCommand','onDisconnected'];
const hk={}; for(const h of HOOKS) hk[h]=[];
for(const f of mods){ const set=new Set(raw[f].atoms.map(x=>x.s)); for(const h of HOOKS) if(set.has(h)) hk[h].push(f); }
const hkLines=['L5-38 历史记录 — 生命周期钩子（atom 存在性；顺序/触发条件未运行验证）',''];
for(const h of HOOKS) hkLines.push(h+' ('+hk[h].length+'): '+(hk[h].join(', ')||'-'));
fs.writeFileSync(path.join(outDir,'hooks.txt'), hkLines.join('\n'));
// ---------- F. JSAPI / native names ----------
const ELFP=JSON.parse(fs.readFileSync(elfPath,'utf8'));
const amrLibs=['libjsapi_history.so','libbusiness_history.so'];
const NATIVE_JSAPI=Array.from(new Set(amrLibs.flatMap(n=>Object.values((ELFP[n]||{}).jsapi||{}).flat()))).sort();
const WATCH=['$falcon','$service_proxy','$nextTick','$refs','sendCommand','sendMessage','navTo','setRootComponent','loadRootPage','history','History','startUploadHistory','addHistory','containHistory','removeHistory','removeAll','loadMore','wipeData','loadHistoryFinish','clearHistoryFinish','removeHistoryFinish','addHistoryFinish','checkHistoryFinish'];
const matrix={}; for(const k of WATCH){ matrix[k]=mods.filter(f=>raw[f].atoms.some(x=>x.s===k)); }
const methodMatrix={}; for(const m of NATIVE_JSAPI){ const hits=mods.filter(f=>raw[f].atoms.some(x=>x.s===m)); if(hits.length) methodMatrix[m]=hits; }
const mlines=['L5-38 历史记录 — JS 侧 JSAPI / native 方法名出现矩阵（atom 精确匹配，词法下界，非运行调用）',''];
for(const k of WATCH) mlines.push(k+' ('+matrix[k].length+'): '+matrix[k].join(', '));
mlines.push(''); mlines.push('== native JSHistoryProxy 方法名在本 app JS atom 中出现的（'+Object.keys(methodMatrix).length+'/'+NATIVE_JSAPI.length+'） ==');
for(const m of Object.keys(methodMatrix).sort()) mlines.push(m+' ('+methodMatrix[m].length+'): '+methodMatrix[m].join(', '));
mlines.push(''); mlines.push('== .so 全部 '+NATIVE_JSAPI.length+' 个 JSHistoryProxy 方法（amr） ==');
for(const m of NATIVE_JSAPI) mlines.push(m);
mlines.push(''); mlines.push('== 后端信号/回调名（jsapi .so 字面量与 C++ 信号成员） ==');
mlines.push('jsapi .so 字面量: addHistoryFinish, removeHistoryFinish, clearHistoryFinish, loadHistoryFinish, checkHistoryFinish');
mlines.push('C++ 成员(elf demangle): onAddHistoryFinish, onCheckHistoryFinish, onClearHistoryFinish, onLoadHistoryFinish, onRemoveHistoryFinish');
mlines.push('JS atom 实际出现（无 on 前缀）: loadHistoryFinish, clearHistoryFinish');
fs.writeFileSync(path.join(outDir,'jsapi_matrix.txt'), mlines.join('\n'));
// ---------- G. cross-app ----------
const falconMods=[];
for(const f of mods){ const at=raw[f].atoms.map(x=>x.s); const idxs=[]; at.forEach((s,i)=>{ if(s==='falcon://'||s.includes('falcon://')) idxs.push(i); }); if(idxs.length) falconMods.push({module:f,contexts:idxs.map(i=>at.slice(Math.max(0,i-3),Math.min(at.length,i+8)))}); }
const cu=['L5-38 历史记录 — 跨应用通道与服务面（atom 共现）','','== 本 app 向外的导航/服务（falcon:// 上下文） =='];
for(const x of falconMods){ cu.push(x.module); for(const c of x.contexts) cu.push('  atoms: '+c.join(' | ')); }
cu.push(''); cu.push('== 本 app 的 $service_proxy 消费者 ==');
for(const f of mods){ if(raw[f].atoms.some(x=>x.s==='$service_proxy')) cu.push('  '+f); }
cu.push(''); cu.push('== 本 app 的 services/history.js 对外服务（atom 共现） ==');
cu.push('  服务名 history；通道 falcon://8080292157485624/history；onCommand 可见 action: addHistory；onCreate 定时 startUploadHistory');
cu.push(''); cu.push('== 传入本 app history 服务的外部调用方（扫描 ../../<桶>/atom_tables.json；只读） ==');
const callerFile=path.join(outDir,'cross_app_callers.json');
if(fs.existsSync(callerFile)){ cu.push(fs.readFileSync(callerFile,'utf8')); } else { cu.push('(cross_app_callers.json 尚未生成)'); }
fs.writeFileSync(path.join(outDir,'cross_app.txt'), cu.join('\n'));
// ---------- H. endpoints ----------
const urlAtoms=[]; for(const f of mods) for(const x of raw[f].atoms) if(/https?:\/\//i.test(x.s)) urlAtoms.push({module:f,url:redact(x.s)});
function litOf(name){ const p=path.join(strDir,name+'.strings.txt'); if(!fs.existsSync(p)) return []; return fs.readFileSync(p,'utf8').split('\n'); }
const biz=litOf('libbusiness_history.so');
const soUrls={}; for(const name of Object.keys(ELFP)){ soUrls[name]=Array.from(new Set(litOf(name).filter(s=>/^https?:\/\//i.test(s)))); }
const endpoints={
 js:{url_atoms:urlAtoms,note:'JS atom 无业务 URL；业务端点仅在 libbusiness_history.so'},
 so:soUrls,
 native_literals:{
  prod_base:'https://hardware-app.youdao.com',
  test_base:'http://hardware-app-test2.youdao.com',
  path_fragment:'/hardware/report/searchWordlogs',
  product:'dictpen',
  keyid:'dictpen_keyid',
  pointParam:'keyid,mysticTime,product,sn,userid',
  sign_template:'keyid=%s&mysticTime=%s&product=%s&sn=%s&userid=%s&key=%s',
  multipart:{form_field:'data',filename_header:'contentDispositionHeader',content_type_header:'contentTypeHeader'},
  embedded_secret:'<redacted-secret-literal-present>'
 },
 protocol_atoms:['history','addHistory'],
 summary:{prod_upload_url:'https://hardware-app.youdao.com/hardware/report/searchWordlogs (base + path 拼接【推断】)',test_upload_url:'http://hardware-app-test2.youdao.com/hardware/report/searchWordlogs (base + path 拼接【推断】)'}
};
fs.writeFileSync(path.join(outDir,'endpoints.json'), JSON.stringify(endpoints,null,1));
// ---------- I. ELF summary ----------
const elines=['L5-38 历史记录 — 原生库 ELF 摘要与 JS API 全表（aarch64 ELF64 little-endian ET_DYN）',''];
for(const name of Object.keys(ELFP)){ const r=ELFP[name]; elines.push('== '+name+' =='); elines.push(' size='+r.size+' sha256='+r.sha256); elines.push(' e_type='+r.eType+' e_machine='+r.eMachine+' sections='+r.sections.length+' NEEDED='+r.needed.length+' SONAME='+r.soname); elines.push(' dynsym='+r.dynsymCount+' exported='+r.exportedCount+' exported_FUNC='+r.exportedFuncCount+' imported='+r.importedCount+' symtab='+r.symtabCount); elines.push(' JSAPI classes='+Object.keys(r.jsapi).length+' methods='+r.jsapiMethods); for(const c of Object.keys(r.jsapi)) elines.push('   '+c+' ('+r.jsapi[c].length+'): '+r.jsapi[c].join(', ')); elines.push(''); }
elines.push('== JSHistoryProxy '+NATIVE_JSAPI.length+' 方法分类（按命名） ==');
elines.push('callback on* 前缀 ('+NATIVE_JSAPI.filter(m=>m.startsWith('on')).length+'): '+NATIVE_JSAPI.filter(m=>m.startsWith('on')).join(', '));
elines.push('lifecycle/observer ('+NATIVE_JSAPI.filter(m=>m==='OnGCCollect'||m==='initObserver').length+'): '+NATIVE_JSAPI.filter(m=>m==='OnGCCollect'||m==='initObserver').join(', '));
elines.push('request/action ('+NATIVE_JSAPI.filter(m=>!m.startsWith('on')&&m!=='OnGCCollect'&&m!=='initObserver').length+'): '+NATIVE_JSAPI.filter(m=>!m.startsWith('on')&&m!=='OnGCCollect'&&m!=='initObserver').join(', '));
elines.push('');
elines.push('== libbusiness_history.so 导出符号中 YHistory* 类方法（Itanium demangle） ==');
const bizSym=(ELFP['libbusiness_history.so'].exportedNamed||[]).map(x=>x.name);
const grouped={};
for(const n of bizSym){
  if(!/YHistory(Database|Module)/.test(n)) continue;
  let cls=null;
  if(n.includes('YHistoryDatabasePrivate')) cls='YHistoryDatabasePrivate';
  else if(n.includes('YHistoryDatabase')) cls='YHistoryDatabase';
  else if(n.includes('YHistoryModulePrivate')) cls='YHistoryModulePrivate';
  else cls='YHistoryModule';
  const rest=n.slice(n.indexOf(cls)+cls.length);
  const mm=rest.match(/^[0-9]+([A-Za-z_][A-Za-z0-9_]*)/);
  if(!mm) continue;
  const m=mm[1];
  if(/^(C1|C2|D1|D2|C4|C5|D4|D5|C0|D0)(Ev)?$/.test(m)) continue;
  (grouped[cls]=grouped[cls]||new Set()).add(m);
}
for(const cls of Object.keys(grouped).sort()) elines.push(' '+cls+' ('+grouped[cls].size+'): '+Array.from(grouped[cls]).sort().join(', '));
elines.push('');
elines.push('== libjsapi_history.so 关键导入符号 ==');
elines.push((ELFP['libjsapi_history.so'].imported||[]).filter(n=>/^JS_|^jquick|custom_init|registerCModule/.test(n)).join(', '));
elines.push('');
elines.push('== libbusiness_history.so 关键导入符号 ==');
elines.push((ELFP['libbusiness_history.so'].imported||[]).filter(n=>/cpr|YHttp|YQueryResult|sqlite/.test(n)).slice(0,60).join(', '));
fs.writeFileSync(path.join(outDir,'so_summary.txt'), elines.join('\n'));
// ---------- J. stats ----------
const images=A.files.filter(f=>f.startsWith('images/'));
const assets=A.files.filter(f=>f.startsWith('assets/'));
const refImgs=new Set(); for(const f of mods) for(const x of raw[f].atoms){ const s=x.s; const m=s.match(/images\/[0-9a-f]{32}\.(png|jpg|jpeg)/); if(m) refImgs.add(m[0]); }
const amrJs=ELFP['libjsapi_history.so'], amrBiz=ELFP['libbusiness_history.so'];
const instJsK=Object.keys(ELFP).find(k=>k.includes('jsapi_history_404547366')), instBizK=Object.keys(ELFP).find(k=>k.includes('business_history_404547366'));
const stats={
 appid:'8080292157485624', app_name:A.manifest.appName, amr_version:A.manifest.version, installed_version:B.manifest.version,
 amr_sha256:'f1e1d6e3f4dee1261997c28dab4fba5490b9336a384de6b26a0995402d1b45fe', amr_bytes:1545029,
 files_amr:A.files.length, files_installed:B.files.length, bytes_amr:A.totalBytes, bytes_installed:B.totalBytes,
 js_bin:A.js.length, js_bin_root:A.js.filter(f=>!f.includes('/')).length, js_bin_services:A.js.filter(f=>f.includes('/')).length,
 js_bin_bytes:A.js.reduce((a,f)=>a+fs.statSync(path.join(amrDir,f)).size,0),
 js_atoms:totalAtoms, wide_atoms_occurrences:wideOcc, wide_atoms_unique:wideUniq.size, wide_atoms_modules:wideMods.size,
 require_nodes:nodes.length, require_edges:edgeCount, require_roots:roots.length, require_dangling:dangling.length,
 pages:pagePaths.length,
 cert_entries:A.certCount, cert_matched:A.matched, cert_mismatch:A.mismatch.length, cert_not_on_disk:A.missing.length, disk_not_in_cert:A.extra.length,
 images:images.length, images_png:images.filter(f=>f.endsWith('.png')).length, images_jpg:images.filter(f=>!f.endsWith('.png')).length, images_referenced:refImgs.size,
 assets:assets.length, libs_so:A.files.filter(f=>f.endsWith('.so')).length,
 so_jsapi_amr_bytes:fs.statSync(path.join(amrDir,'libs/arm64-orange/libjsapi_history.so')).size, so_business_amr_bytes:fs.statSync(path.join(amrDir,'libs/arm64-orange/libbusiness_history.so')).size,
 so_jsapi_installed_bytes:fs.statSync(path.join(devDir,'libs/libjsapi_history_404547366.so')).size, so_business_installed_bytes:fs.statSync(path.join(devDir,'libs/libbusiness_history_404547366.so')).size,
 jsapi_class:'JSHistoryProxy', jsapi_class_count:1, jsapi_methods:NATIVE_JSAPI.length,
 jsapi_callbacks:ELFP['libjsapi_history.so'].jsapi.JSHistoryProxy.filter(m=>m.startsWith('on')).length,
 jsapi_lifecycle:ELFP['libjsapi_history.so'].jsapi.JSHistoryProxy.filter(m=>m==='OnGCCollect'||m==='initObserver').length,
 jsapi_request:ELFP['libjsapi_history.so'].jsapi.JSHistoryProxy.filter(m=>!m.startsWith('on')&&m!=='OnGCCollect'&&m!=='initObserver').length,
 so_dynsym_counts:Object.fromEntries(Object.keys(ELFP).map(n=>[n,ELFP[n].dynsymCount])),
 so_exported_counts:Object.fromEntries(Object.keys(ELFP).map(n=>[n,ELFP[n].exportedCount])),
 same_hash_files:same, differing_same_name:diff.length,
 service_channel:'falcon://8080292157485624/history', service_name:'history', service_actions:['addHistory'], service_events_local:['loadHistoryFinish','clearHistoryFinish'],
 endpoints_native:['https://hardware-app.youdao.com','http://hardware-app-test2.youdao.com','/hardware/report/searchWordlogs'],
 db_path:'/userdisk/database/history.db'
};
fs.writeFileSync(path.join(outDir,'stats.json'), JSON.stringify(stats,null,1));
console.log(JSON.stringify({stats:{js_bin:stats.js_bin,js_atoms:stats.js_atoms,wide:stats.wide_atoms_occurrences,req_edges:stats.require_edges,req_roots:stats.require_roots,req_dangling:stats.require_dangling,pages:stats.pages,cert:stats.cert_entries,cert_matched:stats.cert_matched,images:stats.images,images_referenced:stats.images_referenced,assets:stats.assets,same:same,diff:diff.length,jsapi_methods:stats.jsapi_methods,jsapi_callbacks:stats.jsapi_callbacks,jsapi_lifecycle:stats.jsapi_lifecycle,jsapi_request:stats.jsapi_request,bytes_amr:stats.bytes_amr,bytes_installed:stats.bytes_installed,js_bin_bytes:stats.js_bin_bytes},roots,edges:edgeMap,dangling},null,1));