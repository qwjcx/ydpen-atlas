#!/usr/bin/env node
// L5-32 rubric A analyzer: manifest/atoms/depgraph/pages/hooks/vue/images/ui strings/jsapi/cross-app.
// Usage: node analyze_app.js  (env L532_TREE overrides the default Tier-0 vault tree path, relative to this script)
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const OUT=__dirname;
const APP=process.env.L532_TREE||path.resolve(OUT,'..','..','..','vault_evidence_raw','L5-32','b');
const sha256=b=>crypto.createHash('sha256').update(b).digest('hex');
const md5=b=>crypto.createHash('md5').update(b).digest('hex');

function leb(b,i){let v=0,sh=0;for(;;){const x=b[i++];v|=(x&0x7f)<<sh;if(!(x&0x80))break;sh+=7;if(sh>35)throw new Error('leb');}return [v,i];}
function getAll(d){let i=0;let r=leb(d,i);const ver=r[0];r=leb(d,r[1]);const cnt=r[0];i=r[1];const atoms=[],wide=[];let wideCount=0;
  for(let k=0;k<cnt;k++){r=leb(d,i);const h=r[0];i=r[1];const ln=h>>1,w=h&1;if(w){const s=d.slice(i,i+2*ln).toString('utf16le');i+=2*ln;atoms.push(s);wide.push(s);wideCount++;}else{atoms.push(d.toString('utf8',i,i+ln));i+=ln;}}
  return {ver,cnt,atoms,wide,wideCount,tableEnd:i,size:d.length};}

const SECRET_HEX=/^[0-9a-fA-F]{24,}$/;
const SECRET_MIX=/^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])[A-Za-z0-9_\-]{20,}$/;
function clean(a){
  if(SECRET_HEX.test(a)||SECRET_MIX.test(a))return a.slice(0,2)+'****';
  let s=a;
  s=s.replace(/^(\.\.\/)+/,'<src>/');
  s=s.replace(/(^|[^A-Za-z0-9_])[A-Za-z]:[\\/][^\s"']+/g,'$1<abs-path>');
  s=s.replace(/\/data1\/hardware\/[^\s"']*/g,'<build-path>');
  s=s.replace(/\/(?:home|root|Users|workspace|jenkins)\/[^\s"']+/g,'<abs-path>');
  return s;
}

// ---------- walk files ----------
const all=[];
(function w(dir,rel){for(const f of fs.readdirSync(dir).sort()){const p=path.join(dir,f),r=rel?rel+'/'+f:f;const st=fs.statSync(p);if(st.isDirectory())w(p,r);else all.push({rel:r,full:p,size:st.size});}})(APP,'');
const byExt={}; for(const f of all){const e=path.extname(f.rel).slice(1).toLowerCase()||'(none)';const x=byExt[e]=byExt[e]||{count:0,bytes:0};x.count++;x.bytes+=f.size;}
const totalBytes=all.reduce((s,f)=>s+f.size,0);

// ---------- manifest & cert ----------
const manBuf=fs.readFileSync(path.join(APP,'manifest.json'));
const man=JSON.parse(manBuf.toString('utf8'));
const cert=man.cert||{}; const certKeys=Object.keys(cert).map(k=>k.replace(/\\/g,'/'));
const fileMap=new Map(all.map(f=>[f.rel,f]));
const certExt={}; let certOk=0, certBad=0; const certBadList=[], certMissing=[];
for(const k of certKeys){
  const e=cert[k]; const ext=path.extname(k).slice(1).toLowerCase()||'(none)'; certExt[ext]=(certExt[ext]||0)+1;
  const f=fileMap.get(k); if(!f){certMissing.push(k);continue;}
  const buf=fs.readFileSync(f.full);
  if(buf.length===e.size && md5(buf)===e.md5)certOk++; else {certBad++;certBadList.push(k);}
}
const notInCert=all.map(f=>f.rel).filter(r=>!certKeys.includes(r));
const certLibs=Object.keys(cert).filter(k=>/\.so$/.test(k)).map(k=>({cert_key:k,cert_size:cert[k].size,cert_md5:cert[k].md5}));
for(const cl of certLibs){const inst=all.filter(f=>f.rel.startsWith('libs/')&&f.rel.replace(/_[0-9]+\.so$/,'.so').endsWith(path.basename(cl.cert_key)));cl.installed=inst.map(f=>({rel:f.rel,size:f.size,md5:md5(fs.readFileSync(f.full))}));cl.size_match=inst.some(f=>f.size===cl.cert_size);cl.md5_match=inst.some(f=>md5(fs.readFileSync(f.full))===cl.cert_md5);}
const manSha=sha256(manBuf), manMd5=md5(manBuf);

// ---------- atoms ----------
const bins=all.filter(f=>f.rel.endsWith('.js.bin')).map(f=>f.rel).sort();
const atomTables={}; const rawAtoms={}; let atomsTotal=0, wideTotal=0;
for(const rel of bins){const buf=fs.readFileSync(path.join(APP,rel));const g=getAll(buf);rawAtoms[rel]=g.atoms;const atoms=g.atoms.map(clean);const wide=g.wide.map(clean);
  atomTables[rel]={version:g.ver, atom_count:g.cnt, wide_count:g.wideCount, table_end:g.tableEnd, file_size:g.size, atoms, wide};
  atomsTotal+=g.cnt; wideTotal+=g.wideCount;}
fs.writeFileSync(path.join(OUT,'atom_tables.json'),JSON.stringify(atomTables));
const atomSet={}; for(const r of bins)atomSet[r]=new Set(atomTables[r].atoms);

// ---------- dependency graph ---------- (same口径 as L5-00: atom endsWith .js, starts ./ or ../, posix.normalize(dirname(src)+atom+.bin), self skipped)
const posix=path.posix; const nameSet=new Set(bins);
const edgesRaw=[], unresolved=[]; 
for(const f of bins){ const t=new Set(); for(const a of rawAtoms[f]){ if(!a.endsWith('.js'))continue; if(!(a.startsWith('./')||a.startsWith('../')))continue;
  const cand=posix.normalize(posix.join(posix.dirname(f),a+'.bin'));
  if(cand===f)continue;
  if(!nameSet.has(cand)){unresolved.push([f,a]);continue;}
  t.add(cand);
} for(const cand of [...t].sort())edgesRaw.push([f,cand]); }
const edges=edgesRaw.slice();
const indeg={}, outdeg={}; for(const n of bins){indeg[n]=0;outdeg[n]=0;} for(const [s,t] of edges){outdeg[s]++;indeg[t]++;}
const roots=bins.filter(n=>indeg[n]===0);
const dep={nodes:bins, node_count:bins.length, edge_count:edgesRaw.length, edge_unique:edges.length, edges:edges.slice().sort((a,b)=>a[0].localeCompare(b[0])||a[1].localeCompare(b[1])), unresolved,
  indegree:Object.fromEntries(Object.entries(indeg).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]))),
  outdegree:Object.fromEntries(Object.entries(outdeg).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]))),
  roots, roots_without_app:roots.filter(r=>r!=='app.js.bin')};
fs.writeFileSync(path.join(OUT,'depgraph.json'),JSON.stringify(dep,null,1));

// ---------- pages ----------
const appAtoms=atomTables['app.js.bin']?atomTables['app.js.bin'].atoms:[];
const routeRe=/^pages\/.+\.(js|vue|js\.bin)$/i;
const pageEntries=[]; appAtoms.forEach((a,i)=>{if(routeRe.test(a)){const next=appAtoms[i+1];pageEntries.push({idx:i, route:a, next_atom:next&&!routeRe.test(next)?next:'', next_is_route:!!next&&routeRe.test(next)});}});
const routeSet=new Set(pageEntries.map(p=>p.route));
const routeHolders={}; for(const p of pageEntries){routeHolders[p.route]=bins.filter(b=>b!=='app.js.bin'&&atomSet[b].has(p.route));}
const pages={source:'app.js.bin atom table, atoms matching /^pages\\/.+\\.(js|vue)$/i',count:pageEntries.length,entries:pageEntries,route_holders:routeHolders,
  unique_routes:[...routeSet], note:'路由→入口模块映射未反编译确认；入口模块按 hashed bundle 打包（view.*/logic.*），routes 只出现在 app.js.bin 的 pages 配置中（route_holders 见下）'};
fs.writeFileSync(path.join(OUT,'pages.json'),JSON.stringify(pages,null,1));

// ---------- hooks / framework ----------
const HOOKS=['onLaunch','onShow','onHide','onDestroy','onError','beforeVueInstantiate','onNewOptions','onLoad','onUnload','onChangeLocale','pageShowing','pageHidden','created','mounted','beforeDestroy','updated','destroyed','watch','computed','methods','render','staticRenderFns','_scopeId','__file','_compiled','_withStripped','beforeCreate','beforeMount'];
const hookMap={}; for(const h of HOOKS)hookMap[h]=bins.filter(b=>atomSet[b].has(h));
const FW=['$falcon','Page','App','__AppClazz','__loadModuleDefault','isSingleJsBundle','setRootComponent','loadRootPage','navTo','$service_proxy','pm','jsapi','storage','$jump','$log','$toast','$am','$getIsOnline','updater'];
const fwMap={}; for(const k of FW)fwMap[k]=bins.filter(b=>atomSet[b].has(k)).length;
const hooks={hook_counts:Object.fromEntries(Object.entries(hookMap).map(([k,v])=>[k,v.length])), hook_files:hookMap, framework_token_file_counts:fwMap,
  app_js_key_atoms:appAtoms.filter(a=>/App|Page|onLaunch|onShow|onHide|onDestroy|beforeVueInstantiate|onLoad|onUnload|beforeCreate|created|mounted|__AppClazz|__loadModuleDefault|isSingleJsBundle|\$falcon|navTo|setRootComponent|pageShowing|pageHidden/.test(a)).slice(0,80)};
fs.writeFileSync(path.join(OUT,'hooks.json'),JSON.stringify(hooks,null,1));

// ---------- vue/render ----------
const vueMods=bins.filter(b=>atomSet[b].has('staticRenderFns'));
const fileMarkers=new Set(); for(const b of bins)for(const a of atomTables[b].atoms)if(/\.vue$/.test(a))fileMarkers.add(a);
const markers=[...fileMarkers].sort();
const prefixGroups={}; for(const m of markers){const g=/^src\//.test(m)?'src':/^<src>\//.test(m)?'<src>(shared)':'other';prefixGroups[g]=(prefixGroups[g]||0)+1;}
const scopeIds=new Set(); for(const b of bins)for(const a of atomTables[b].atoms)if(/^data-v-[0-9a-f]{6,10}$/.test(a))scopeIds.add(a);
const themeAtoms=[...new Set(appAtoms.filter(a=>/^theme-/.test(a)))].sort();
// themes across all modules
const themeAll=new Set(); for(const b of bins)for(const a of atomTables[b].atoms)if(/^theme-[a-z0-9-]+$/.test(a))themeAll.add(a);
const uiWide=new Map(); for(const b of bins)for(const a of atomTables[b].wide){if(/[\u4e00-\u9fff]/.test(a)){if(!uiWide.has(a))uiWide.set(a,[]);uiWide.get(a).push(b);}}
const uiArr=[...uiWide.entries()].map(([s,files])=>({s,n:files.length,files:files.slice(0,8)})).sort((a,b)=>b.n-a.n||a.s.localeCompare(b.s));
fs.writeFileSync(path.join(OUT,'ui_strings.json'),JSON.stringify({count:uiArr.length,strings:uiArr},null,1));

// ---------- images ----------
const imgFiles=all.filter(f=>/^images\//.test(f.rel));
const imgByExt={}; for(const f of imgFiles){const e=path.extname(f.rel).slice(1).toLowerCase();(imgByExt[e]=imgByExt[e]||{count:0,bytes:0}).count++;imgByExt[e].bytes+=f.size;}
const assets=all.filter(f=>/^assets\//.test(f.rel));
const refImgs=new Set(); for(const b of bins)for(const a of atomTables[b].atoms){const m=/^(?:\.\/)?(images\/[^\s"']+\.(?:png|jpg|jpeg|gif|webp))$/i.exec(a);if(m)refImgs.add(m[1]);}
const unreferenced=imgFiles.map(f=>f.rel).filter(r=>!refImgs.has(r));
const imgaudit={images:{count:imgFiles.length,bytes:imgFiles.reduce((s,f)=>s+f.size,0),by_ext:imgByExt,referenced_in_atoms:[...refImgs].length,unreferenced_count:unreferenced.length,unreferenced_sample:unreferenced.slice(0,60)},
  assets:{count:assets.length,bytes:assets.reduce((s,f)=>s+f.size,0),files:assets.map(f=>({rel:f.rel,size:f.size}))},
  root_png:all.filter(f=>f.rel.endsWith('.png')&&!f.rel.includes('/')).map(f=>({rel:f.rel,size:f.size}))};
fs.writeFileSync(path.join(OUT,'img_audit.json'),JSON.stringify(imgaudit,null,1));

// ---------- jsapi usage (JS side) ----------
const getterRe=/^get[A-Z][A-Za-z0-9]*Manager$/;
const getters={}; const proxyFiles=[];
for(const b of bins){ if(atomSet[b].has('$service_proxy'))proxyFiles.push(b);
  for(const a of atomTables[b].atoms){ if(getterRe.test(a)){ (getters[a]=getters[a]||{count:0,files:[]}); getters[a].count++; if(!getters[a].files.includes(b))getters[a].files.push(b); } } }
for(const g of Object.values(getters))g.files.sort();
const svcLiterals=['$service_proxy','mediaplayer_service_proxy','listeningProxy','getListeningManager','getYdListenManager','getYdFavoriteManager','getMyDownloadManager','getUsbListenManager','getListeningManager','getVideoManager','getAppStoreManager','getParentControlManager','getPointsManager','getLearningCenterManager','getUserCenterManager','getSystemInfoManager','getGlobalManager','getLogManager','getWifiManager','getLteManager','getButtonEventManager','getProxy','jsapi','storage','$falcon','pm','$jump','$log','$toast','$am','updater'];
const svcCounts={}; for(const k of [...new Set(svcLiterals)]){const fsx=bins.filter(b=>atomSet[b].has(k));svcCounts[k]={files:fsx.length,sample:fsx.slice(0,10)};}
// cross-check with native exported JS proxy method names
let elf=null; try{elf=JSON.parse(fs.readFileSync(path.join(OUT,'elf_report.json'),'utf8'));}catch(e){}
const nativeMethods={};
if(elf){ for(const [lib,x] of Object.entries(elf.libs)){ for(const [cls,methods] of Object.entries(x.js_classes_detail||{})){ for(const m of methods){ const mm=/^[A-Za-z0-9_]+::([A-Za-z0-9_]+)\(/.exec(m); if(!mm)continue; const name=mm[1]; const holders=bins.filter(b=>atomSet[b].has(name)); if(holders.length)nativeMethods[name]={cls,holders:holders.slice(0,12),holder_count:holders.length}; } } } }
const jsapi={files_with_service_proxy:proxyFiles.length,proxy_files:proxyFiles,get_manager_getters:Object.fromEntries(Object.entries(getters).sort((a,b)=>b[1].count-a[1].count)),service_literals:svcCounts,native_method_atom_hits:nativeMethods};
fs.writeFileSync(path.join(OUT,'jsapi_usage.json'),JSON.stringify(jsapi,null,1));

// ---------- cross app / nav ----------
let coverage=null; for(const cp of [path.resolve(OUT,'..','..','coverage.json'),path.resolve(OUT,'..','ydpen-atlas','coverage.json'),path.resolve(OUT,'coverage.json')]){try{coverage=JSON.parse(fs.readFileSync(cp,'utf8'));break;}catch(e){}}
const idTitle={}; if(coverage){const list=coverage.buckets||coverage; if(Array.isArray(list))for(const b of list)if(b.appid)idTitle[b.appid]=b.title;}
const foundIds={}; const falconUrls={};
for(const b of bins)for(const a of atomTables[b].atoms){
  if(a.includes('falcon://')){ (falconUrls[a]=falconUrls[a]||[]); if(!falconUrls[a].includes(b))falconUrls[a].push(b); }
  const mm=a.match(/\d{16}/g); if(mm)for(const id of mm){ if(idTitle[id]){ (foundIds[id]=foundIds[id]||{title:idTitle[id],files:[]}); if(!foundIds[id].files.includes(b))foundIds[id].files.push(b);} }
}
fs.writeFileSync(path.join(OUT,'cross_app_ids.json'),JSON.stringify({appids:foundIds,falcon_urls:falconUrls},null,1));

// ---------- kw matrix ----------
const KW={lifecycle:HOOKS.slice(0,12),framework:['$falcon','App','Page','__AppClazz','__loadModuleDefault','isSingleJsBundle','setRootComponent','navTo'],
  bridge:['$service_proxy','getYdListenManager','getYdFavoriteManager','getMyDownloadManager','getUsbListenManager','getListeningManager','mediaplayer_service_proxy','jsapi'],
  network:['http','https','download','upload','request','fetch','url'], storage:['storage','getStorage','setStorage','$storage'],
  audio:['play','pause','stop','seek','playMedia','soundPlayer','MediaPlayer'], ui:['render','staticRenderFns','mounted','computed','watch','beforeDestroy'], db:['sqlite','database','listening.db']};
const kwLines=['L5-32 keyword matrix (atom exact match for single tokens; substring for multi-char where noted)'];
for(const [grp,words] of Object.entries(KW)){ kwLines.push('## '+grp);
  for(const w of words){ const hits=[]; for(const b of bins){ if(w.length<=3||/^[a-z]+$/.test(w)){ if(atomSet[b].has(w))hits.push(b); } else { if(atomTables[b].atoms.some(a=>a.includes(w))||atomSet[b].has(w))hits.push(b);} }
    kwLines.push(w+'\t'+hits.length+'\t'+hits.slice(0,8).join(', ')); } }
fs.writeFileSync(path.join(OUT,'kw_matrix.txt'),kwLines.join('\n')+'\n');

// ---------- stats & audit ----------
const libs=all.filter(f=>/^libs\//.test(f.rel)).map(f=>({rel:f.rel,size:f.size,sha256:sha256(fs.readFileSync(f.full)),md5:md5(fs.readFileSync(f.full))}));
const topAtoms=bins.slice().sort((a,b)=>atomTables[b].atom_count-atomTables[a].atom_count).slice(0,20).map(b=>({rel:b,atoms:atomTables[b].atom_count,wide:atomTables[b].wide_count,bytes:atomTables[b].file_size}));
const topBytes=bins.slice().sort((a,b)=>atomTables[b].file_size-atomTables[a].file_size).slice(0,20).map(b=>({rel:b,atoms:atomTables[b].atom_count,bytes:atomTables[b].file_size}));
const nested=bins.filter(b=>b.includes('/'));
const stats={bucket:'L5-32',appid:man.appid,appName:man.appName,version:man.version,
  source:{tree:'vault_evidence_raw/L5-32/b (Tier-0 vault, outside public repo)',device_path:'/userdisk/secondary/miniapp/data/mini_app/pkg/8080232418330628/b/',slot:'b',note:'device-installed tree streamed read-only via ssh stdin script + busybox tar; preset .amr not found for this appid'},
  totals:{files:all.length,bytes:totalBytes,by_ext:byExt},
  manifest:{bytes:manBuf.length,sha256:manSha,md5:manMd5,keys:Object.keys(man),appName:man.appName,version:man.version,appid:man.appid,icon:man.icon,quickjs:man.quickjs,meta:man.meta,props_keys:Object.keys(man.props||{}),props:man.props,
    cert_entries:certKeys.length,cert_ext:certExt,cert_ok:certOk,cert_bad:certBad,cert_bad_list:certBadList,cert_missing:certMissing,files_not_in_cert:notInCert,cert_libs_reconcile:certLibs},
  js:{bins:bins.length,nested_count:nested.length,nested,nested_files:bins.filter(b=>b.includes('/')).map(b=>({rel:b,bytes:atomTables[b].file_size,atoms:atomTables[b].atom_count})),bins_bytes:bins.reduce((s,b)=>s+atomTables[b].file_size,0),atoms_total:atomsTotal,wide_total:wideTotal,files_with_wide:bins.filter(b=>atomTables[b].wide_count>0).length,top_by_atoms:topAtoms,top_by_bytes:topBytes},
  graph:{nodes:bins.length,edges_unique:edges.length,edges_raw:edgesRaw.length,dangling:unresolved.length,roots:roots.length},
  pages:pageEntries.length, vue:{modules_with_staticRenderFns:vueMods.length,modules_with_render:bins.filter(b=>atomSet[b].has('render')).length,modules_with_file_marker:bins.filter(b=>atomSet[b].has('__file')).length,unique_file_markers:markers.length,marker_prefix_groups:prefixGroups,scope_ids:scopeIds.size,scope_id_sample:[...scopeIds].slice(0,10)},
  themes:{app_js:themeAtoms,all_modules_count:themeAll.size,all_modules:[...themeAll].sort()},
  ui_strings:{cjk_wide_unique:uiArr.length},
  libs, hooks:hooks.hook_counts};
fs.writeFileSync(path.join(OUT,'stats.json'),JSON.stringify(stats,null,1));

const L=[];
L.push('L5-32 听力精选 app audit (rubric A)');
L.push('source tree: '+path.basename(APP)+'/ (Tier-0 vault; device installed slot b)');
L.push('files='+all.length+' bytes='+totalBytes+' ext='+JSON.stringify(byExt));
L.push('manifest bytes='+manBuf.length+' sha256='+manSha+' md5='+manMd5);
L.push('manifest keys='+Object.keys(man).join(','));
L.push('identity appName='+man.appName+' version='+man.version+' appid='+man.appid+' icon='+man.icon+' quickjs='+JSON.stringify(man.quickjs)+' meta='+JSON.stringify(man.meta));
L.push('props keys='+Object.keys(man.props).join(','));
L.push('props.addDesktop='+JSON.stringify(man.props.addDesktop));
L.push('props.AppTitle='+JSON.stringify(man.props.AppTitle));
L.push('props.Icons='+JSON.stringify(man.props.Icons));
L.push('cert entries='+certKeys.length+' ext='+JSON.stringify(certExt)+' ok='+certOk+' bad='+certBad+' missing='+certMissing.length+' not_in_cert='+JSON.stringify(notInCert));
L.push('cert libs reconcile='+JSON.stringify(certLibs));
L.push('js.bin='+bins.length+' nested='+nested.length+' bytes='+stats.js.bins_bytes+' atoms='+atomsTotal+' wide='+wideTotal+' files_with_wide='+stats.js.files_with_wide);
L.push('nested js.bin: '+nested.map(b=>b+' ['+atomTables[b].atom_count+' atoms, '+atomTables[b].file_size+'B]').join('; '));
L.push('depgraph nodes='+bins.length+' edges_unique='+edges.length+' edges_raw='+edgesRaw.length+' dangling='+unresolved.length+' roots='+roots.length+' (app.js.bin root='+roots.includes('app.js.bin')+')');
L.push('pages='+pageEntries.length+' unique='+routeSet.size);
L.push('hooks='+JSON.stringify(hooks.hook_counts));
L.push('vue render='+stats.vue.modules_with_render+' staticRenderFns='+stats.vue.modules_with_staticRenderFns+' file_markers='+stats.vue.unique_file_markers+' prefix_groups='+JSON.stringify(prefixGroups)+' scope_ids='+stats.vue.scope_ids);
L.push('themes(app.js)='+themeAtoms.join(','));
L.push('themes(all)='+[...themeAll].sort().join(','));
L.push('images='+JSON.stringify(imgByExt)+' referenced='+refImgs.size+' unreferenced='+unreferenced.length);
L.push('assets count='+assets.length+' bytes='+imgaudit.assets.bytes);
L.push('libs: '+libs.map(x=>x.rel+' '+x.size+'B sha256='+x.sha256).join(' | '));
L.push('service_proxy files='+proxyFiles.length);
L.push('get*Manager getters='+Object.entries(getters).sort((a,b)=>b[1].count-a[1].count).map(([k,v])=>k+':'+v.count).join(', '));
L.push('ui cjk wide unique='+uiArr.length);
fs.writeFileSync(path.join(OUT,'app_audit.txt'),L.join('\n')+'\n');
console.log('OK files='+all.length+' atoms='+atomsTotal+' wide='+wideTotal+' edges='+edges.length+' roots='+roots.length+' pages='+pageEntries.length+' certOk='+certOk+' bad='+certBad+' notInCert='+JSON.stringify(notInCert)+' ui='+uiArr.length+' getters='+Object.keys(getters).length);
