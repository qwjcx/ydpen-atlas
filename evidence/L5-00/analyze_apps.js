
// Cross-app framework analysis for L5-00 (rubric A).
// Usage: node analyze_apps.js <extracted_app_bins_dir> [pen_stats.txt]
// Input dir layout: <root>/<appid>/<a|b>/{manifest.json,*.js.bin,services/*.js.bin,providers/*.js.bin}
// Outputs derived JSON/TSV into this script's directory. No firmware binaries are copied into evidence.
const fs=require('fs'), path=require('path'), posix=path.posix;
const HERE=__dirname; const EV=path.resolve(HERE,'..');
const TMP=process.argv[2];
const STATS=process.argv[3]||path.join(HERE,'pen_stats.txt');
if(!TMP||!fs.existsSync(TMP)){console.error('usage: node analyze_apps.js <extracted_app_bins_dir> [pen_stats.txt]');process.exit(2);}

function leb(d,i){let v=0,sh=0;for(;;){const b=d[i++];v|=(b&0x7f)<<sh;if(!(b&0x80))break;sh+=7;if(sh>35)throw new Error('leb too long');}return [v,i];}
function getAll(d){let i=0;let r=leb(d,i);const ver=r[0];r=leb(d,r[1]);const cnt=r[0];i=r[1];const atoms=[];let wide=0;for(let k=0;k<cnt;k++){r=leb(d,i);const h=r[0];i=r[1];const ln=h>>1,w=h&1;if(w){atoms.push(d.slice(i,i+2*ln).toString('utf16le'));i+=2*ln;wide++;}else{atoms.push(d.toString('utf8',i,i+ln));i+=ln;}}return {ver,cnt,atoms,wide,tableEnd:i,size:d.length};}
function walkBins(dir){const acc=[];(function w(d,rel){for(const f of fs.readdirSync(d)){const p=path.join(d,f);const r=rel?rel+'/'+f:f;const st=fs.statSync(p);if(st.isDirectory()){if(['libs','images','assets'].includes(f))continue;w(p,r);}else if(f.endsWith('.js.bin'))acc.push(r);}})(dir,'');return acc.sort();}

const coreMap={};
for(const l of fs.readFileSync(EV+'/L4-01/module_map.tsv','utf8').split(/\r?\n/).slice(1)){if(!l)continue;const c=l.split('\t');coreMap[c[0]]={module:c[1],counted:c[4]==='True'};}
const coreClasses={};
for(const l of fs.readFileSync(EV+'/L4-01/core_members.tsv','utf8').split(/\r?\n/).slice(1)){if(!l)continue;const c=l.split('\t');const cls=c[0],kind=c[1],mem=c[2];if(kind==='lifecycle')continue;if(!coreClasses[cls])coreClasses[cls]={module:(coreMap[cls]||{}).module,members:new Set()};coreClasses[cls].members.add(mem);}
const secClassified=JSON.parse(fs.readFileSync(EV+'/L4-02/raw/libjsapi_export_methods_classified.json','utf8'));
const secMap={'JSCameraProxy':'camera','JScreenCastProxy':'screenCast','JSOtaProxy':'ota','JSPinnessProxy':'pin','JSResourceProxy':'resource','JSUploadAppLogProxy':'uploadapplog','JSCVPlayerProxy':'cvplayer','JSVideoPlayerProxy':'videoPlayer','JSStreamTTSProxy':'streamTTS','JSProxyVHuman':'vhuman'};
const secClasses={}; for(const [cls,mod] of Object.entries(secMap)){const v=secClassified[cls]||{};secClasses[cls]={module:mod,members:new Set(v.jq_methods||[])};}
const globalLit=['$falcon','$_Falcon','$getTopApp','__NAVIGATOR','__TIMER','__JSCANVAS','__JSIMAGETAG','$am','$input','$service','$service_provider','$service_proxy','nvue','http','storage','globals','pm','updater','$jump','$toast','$log','$getIsOnline'];
const coreModuleLit=Object.values(coreMap).map(x=>x.module);
const secModuleLit=['camera','screenCast','ota','pin','resource','uploadapplog','cvplayer','videoPlayer','streamTTS','vhuman','vhumanonline','batteryInfo'];
const hooksApp=['onLaunch','onShow','onHide','onDestroy','onError','beforeVueInstantiate','onNewOptions'];
const hooksPage=['onLoad','onShow','onHide','onUnload','onNewOptions'];
const hooksVue=['created','mounted','beforeDestroy','updated','render','staticRenderFns','computed','watch','methods','_scopeId'];
const fwCmds=['launchApp','loadPage','unloadPage','showApp','hideApp','showPage','hidePage','destroyApp','newPageOptions','pageShowing','pageHidden','backpressed','notCloseApp'];

const pkgMeta={};
for(const n of ['primary','secondary','thirdparty']){const f=EV+'/L4-06/local_packages_'+n+'.json'; if(!fs.existsSync(f))continue; const d=JSON.parse(fs.readFileSync(f,'utf8'));for(const it of (d.PackageList||[])){if(!pkgMeta[it.id])pkgMeta[it.id]={list:n,Name:it.Name,Category:it.Category,SystemApp:!!it.SystemApp,Important:!!it.Important};}}

const sl=fs.existsSync(STATS)?fs.readFileSync(STATS,'utf8').split(/\r?\n/):[];
let sec=''; const totals={},entries={},libs={},exts={}; let cur=null;
for(const l of sl){
 if(l.startsWith('===')){sec=l.replace(/=/g,'').trim();continue;}
 if(!l)continue;
 if(sec==='app totals (KB)'){const p=l.split('|');totals[p[0]]=+p[1];}
 else if(sec==='active dir entries (KB)'){if(l.startsWith('## ')){cur=l.slice(3);entries[cur]=0;}else if(cur)entries[cur]++;}
 else if(sec==='libs'){const p=l.split('|');if(p.length>=4)(libs[p[0]]=libs[p[0]]||[]).push({v:p[1],size:+p[2],name:p[3]});}
 else if(sec==='ext counts per app'){const p=l.split('|');if(p.length===3)(exts[p[0]]=exts[p[0]]||{})[p[1]]=+p[2];}
}

const appDirs=fs.readdirSync(TMP).filter(x=>fs.statSync(path.join(TMP,x)).isDirectory()).sort();
const apps={},edgesAll={},pagesAll={},lifecycleAll={},jsapiPerApp={},navAll={};
let totalAtoms=0,totalWide=0,totalBins=0,totalEdges=0,totalPages=0,totalBytes=0,totalKB=0,totalPagesAllMods=0;

for(const appid of appDirs){
 const ad=path.join(TMP,appid);
 const ver=fs.readdirSync(ad).find(v=>fs.existsSync(path.join(ad,v,'manifest.json')));
 if(!ver)continue;
 const dir=path.join(ad,ver);
 const m=JSON.parse(fs.readFileSync(path.join(dir,'manifest.json'),'utf8'));
 const bins=walkBins(dir);
 const nodeSet=new Set(bins);
 const atomMap={};
 let atomsTotal=0,wideTotal=0,binBytes=0;
 for(const b of bins){const d=fs.readFileSync(path.join(dir,b));binBytes+=d.length;const r=getAll(d);atomMap[b]=r;atomsTotal+=r.cnt;wideTotal+=r.wide;}
 const edges={};let edgeCount=0;const dangling=[];
 for(const b of bins){const t=new Set();for(const a of atomMap[b].atoms){ if(!a.endsWith('.js'))continue; if(!(a.startsWith('./')||a.startsWith('../')))continue; const cand=posix.normalize(posix.join(posix.dirname(b),a+'.bin')); if(cand===b)continue; if(!nodeSet.has(cand)){dangling.push([b,a]);continue;} t.add(cand);} edges[b]=[...t].sort();edgeCount+=t.size;}
 const indeg={};for(const b of bins)indeg[b]=0;for(const b of bins)for(const t of edges[b])indeg[t]=(indeg[t]||0)+1;
 const roots=bins.filter(b=>indeg[b]===0);
 edgesAll[appid]={nodes:bins,edges,edge_count:edgeCount,roots,dangling:dangling.slice(0,10),dangling_count:dangling.length};
 const appBin=atomMap['app.js.bin']; let pages=[];
 if(appBin)pages=appBin.atoms.filter(a=>/^pages\/.+\.(js|vue)$/i.test(a));
 let pagesAllMods=0; for(const b of bins){pagesAllMods+=atomMap[b].atoms.filter(a=>/^pages\/.+\.(js|vue)$/i.test(a)).length;}
 const appReqs=appBin?[...new Set(appBin.atoms.filter(a=>a.endsWith('.js')&&(a.startsWith('./')||a.startsWith('../'))))]:[];
 pagesAll[appid]={pages, pages_in_all_modules:pagesAllMods, app_js_requires:appReqs, has_app_js_bin:!!appBin};
 const atomHits=set=>{const o={};for(const h of set){let n=0;for(const b of bins)if(atomMap[b].atoms.includes(h))n++;o[h]=n;}return o;};
 const inApp=set=>appBin?set.filter(h=>appBin.atoms.includes(h)):[];
 const scopeIds=new Set();for(const b of bins)for(const a of atomMap[b].atoms)if(/^data-v-[0-9a-f]{6,}$/.test(a))scopeIds.add(a);
 const hookAppCounts=atomHits(hooksApp),hookPageCounts=atomHits(hooksPage),vueCounts=atomHits(hooksVue),fwCounts=atomHits(fwCmds);
 lifecycleAll[appid]={app_js_hooks:inApp(hooksApp),app_js_page_hooks:inApp(hooksPage),app_js_commands:inApp(fwCmds),hooks_app_module_counts:hookAppCounts,hooks_page_module_counts:hookPageCounts,vue_hooks:vueCounts,fw_cmds:fwCounts,scope_ids:scopeIds.size,render_static_modules:Object.entries(atomMap).filter(([b,r])=>r.atoms.includes('render')&&r.atoms.includes('staticRenderFns')).length,modules_with_dollar_falcon:Object.entries(atomMap).filter(([b,r])=>r.atoms.includes('$falcon')).length,modules_with_Page:Object.entries(atomMap).filter(([b,r])=>r.atoms.includes('Page')).length,modules_with_App:Object.entries(atomMap).filter(([b,r])=>r.atoms.includes('App')).length};
 const atomSet=new Set();for(const b of bins)for(const a of atomMap[b].atoms)atomSet.add(a);
 const hitList=v=>[...v].filter(x=>atomSet.has(x)).sort();
 const camel=s=>/[a-z][A-Z]/.test(s);
 const pack=members=>{const h=hitList(members);return {count:h.length,camel_count:h.filter(camel).length,members:h};};
 const coreHits={},secHits={};
 for(const [cls,v] of Object.entries(coreClasses)){const p=pack(v.members);if(p.count)coreHits[cls]=p;}
 for(const [cls,v] of Object.entries(secClasses)){const p=pack(v.members);if(p.count)secHits[cls]=p;}
 const globalHits=hitList(globalLit);
 const moduleLitHits=hitList([...new Set([...coreModuleLit,...secModuleLit])]);
 const navTargets=[];let falconUrlAtoms=0;let navToAtoms=0;const navModules=new Set();
 for(const b of bins){const arr=atomMap[b].atoms;for(let i=0;i<arr.length;i++){const a=arr[i];if(a==='navTo')navToAtoms++;if(a.includes('falcon://')){falconUrlAtoms++;navModules.add(b);if(a==='falcon://'){const n1=arr[i+1]||'',n2=arr[i+2]||'';if(/^[A-Za-z0-9_$.]{2,40}$/.test(n1))navTargets.push(n2&&/^\/?[A-Za-z0-9_$.-]+$/.test(n2)?n1+'/'+n2.replace(/^\//,''):n1);}else navTargets.push(a.slice(a.indexOf('falcon://')+8).slice(0,60));}}}
 const targetCounts={};for(const t of navTargets){const key=t.split('?')[0].split('/').slice(0,2).join('/');if(/^[A-Za-z0-9_$. -]{1,50}(\/[A-Za-z0-9_$. -]{1,50})?$/.test(key))targetCounts[key]=(targetCounts[key]||0)+1;}
 navAll[appid]={falcon_url_atoms:falconUrlAtoms,navTo_atoms:navToAtoms,has_NAVIGATOR:atomSet.has('__NAVIGATOR'),has_service_proxy:atomSet.has('$service_proxy'),nav_method_atoms:hitList(['navToApp','navToPage','closePageById','closePageByName','closeApp']),modules_with_falcon_url:navModules.size,targets:targetCounts};
 const certExt={};for(const k of Object.keys(m.cert||{})){const e=path.extname(k).slice(1)||'(none)';certExt[e]=(certExt[e]||0)+1;}
 const libsApp=(libs[appid]||[]).filter(x=>x.v===ver);
 const soLibs=libsApp.filter(x=>/\.so$/i.test(x.name));
 apps[appid]={appid,appName:m.appName,version:m.version,active_dir:ver,size_kb:totals[appid]||null,category:(pkgMeta[appid]||{}).Category||'',pkg_list:(pkgMeta[appid]||{}).list||'',system_app:(pkgMeta[appid]||{}).SystemApp||false,manifest_keys:Object.keys(m),quickjs:m.quickjs,meta:m.meta,props_keys:Object.keys(m.props||{}),cert_entries:Object.keys(m.cert||{}).length,cert_ext:certExt,jsbins:bins.length,jsbins_nested:bins.filter(b=>b.includes('/')).length,jsbin_bytes:binBytes,atoms:atomsTotal,wide_atoms:wideTotal,edges:edgeCount,roots:roots.length,dangling:dangling.length,pages:pages.length,pages_in_all_modules:pagesAllMods,libs:soLibs.map(x=>({name:x.name,size:x.size})),libs_other_count:libsApp.length-soLibs.length,libjsapi:soLibs.filter(x=>x.name.startsWith('libjsapi_')).map(x=>x.name),libbusiness:soLibs.filter(x=>x.name.startsWith('libbusiness_')).map(x=>x.name),ext_counts:exts[appid]||{},top_entries:entries[appid+'/'+ver]||0};
 jsapiPerApp[appid]={core_classes:Object.keys(coreHits).length,core_members:coreHits,secondary_classes:Object.keys(secHits).length,sec_members:secHits,globals:globalHits,module_literals:moduleLitHits};
 totalAtoms+=atomsTotal;totalWide+=wideTotal;totalBins+=bins.length;totalEdges+=edgeCount;totalPages+=pages.length;totalBytes+=binBytes;totalKB+=totals[appid]||0;totalPagesAllMods+=pagesAllMods;
}

const coreClassApps={},coreMemberApps={},secClassApps={},secMemberApps={},moduleLitApps={},globalApps={};
for(const appid of Object.keys(jsapiPerApp)){const j=jsapiPerApp[appid];
 for(const [cls,v] of Object.entries(j.core_members)){coreClassApps[cls]=(coreClassApps[cls]||0)+1;for(const m of v.members)coreMemberApps[m]=(coreMemberApps[m]||0)+1;}
 for(const [cls,v] of Object.entries(j.sec_members)){secClassApps[cls]=(secClassApps[cls]||0)+1;for(const m of v.members)secMemberApps[m]=(secMemberApps[m]||0)+1;}
 for(const m of j.module_literals)moduleLitApps[m]=(moduleLitApps[m]||0)+1;
 for(const g of j.globals)globalApps[g]=(globalApps[g]||0)+1;}
const summary={apps_total:Object.keys(apps).length,jsbins_total:totalBins,jsbins_nested_total:Object.values(apps).reduce((s,a)=>s+a.jsbins_nested,0),jsbin_bytes_total:totalBytes,atoms_total:totalAtoms,wide_atoms_total:totalWide,require_edges_total:totalEdges,pages_total:totalPages,pages_atoms_all_modules_total:totalPagesAllMods,apps_with_edges:Object.values(apps).filter(a=>a.edges>0).length,apps_with_pages:Object.values(apps).filter(a=>a.pages>0).length,apps_without_pages:Object.values(apps).filter(a=>a.pages===0).map(a=>a.appid),apps_with_libjsapi:Object.values(apps).filter(a=>a.libjsapi.length>0).length,apps_with_libbusiness:Object.values(apps).filter(a=>a.libbusiness.length>0).length,apps_with_so:Object.values(apps).filter(a=>a.libs.length>0).length,libs_so_total:Object.values(apps).reduce((s,a)=>s+a.libs.length,0),libs_other_total:Object.values(apps).reduce((s,a)=>s+a.libs_other_count,0),size_kb_total:totalKB,categories_from_packagelist:Object.values(apps).filter(a=>a.category).length,apps_without_category:Object.values(apps).filter(a=>!a.category).map(a=>a.appid),apps_with_manifest:Object.keys(apps).length,dangling_require_atoms_total:Object.values(edgesAll).reduce((s,v)=>s+v.dangling_count,0)};
const jsapiSummary={core_classes_vocab:Object.keys(coreClasses).length,core_members_vocab:Object.keys(coreMemberApps).length,secondary_classes_vocab:Object.keys(secClasses).length,secondary_members_vocab:Object.keys(secMemberApps).length,core_class_apps:coreClassApps,sec_class_apps:secClassApps,core_member_apps:Object.fromEntries(Object.entries(coreMemberApps).sort((a,b)=>b[1]-a[1])),sec_member_apps:Object.fromEntries(Object.entries(secMemberApps).sort((a,b)=>b[1]-a[1])),module_literal_apps:Object.fromEntries(Object.entries(moduleLitApps).sort((a,b)=>b[1]-a[1])),global_atom_apps:Object.fromEntries(Object.entries(globalApps).sort((a,b)=>b[1]-a[1])),per_app:jsapiPerApp};

fs.writeFileSync(path.join(HERE,'apps.json'),JSON.stringify(apps,null,1));
fs.writeFileSync(path.join(HERE,'framework_summary.json'),JSON.stringify(summary,null,1));
fs.writeFileSync(path.join(HERE,'jsapi_usage.json'),JSON.stringify({summary:jsapiSummary,vocab:{core_module_map:coreMap,sec_module_map:secMap}},null,1));
fs.writeFileSync(path.join(HERE,'depgraph_all.json'),JSON.stringify(edgesAll));
fs.writeFileSync(path.join(HERE,'pages.json'),JSON.stringify(pagesAll,null,1));
fs.writeFileSync(path.join(HERE,'lifecycle.json'),JSON.stringify(lifecycleAll,null,1));
fs.writeFileSync(path.join(HERE,'nav.json'),JSON.stringify(navAll,null,1));
let tsv='appid\tappName\tversion\tcategory\tactive_dir\tsize_kb\tjsbins\tjsbins_nested\tjsbin_bytes\tatoms\trequire_edges\tpages\tso_libs\tlibjsapi\tlibbusiness\tcore_classes_hit\tcore_members_hit\tcore_camel_hit\tsec_classes_hit\tsec_members_hit\tmodule_literals\n';
for(const a of Object.values(apps)){const j=jsapiPerApp[a.appid];
 const mem=Object.values(j.core_members).reduce((s,v)=>s+v.count,0);const cam=Object.values(j.core_members).reduce((s,v)=>s+v.camel_count,0);const sm=Object.values(j.sec_members).reduce((s,v)=>s+v.count,0);
 tsv+=[a.appid,a.appName,a.version,a.category,a.active_dir,a.size_kb,a.jsbins,a.jsbins_nested,a.jsbin_bytes,a.atoms,a.edges,a.pages,a.libs.length,a.libjsapi.length,a.libbusiness.length,j.core_classes,mem,cam,j.secondary_classes,sm,j.module_literals.length].join('\t')+'\n';}
fs.writeFileSync(path.join(HERE,'apps_table.tsv'),tsv);
console.log('SUMMARY',JSON.stringify(summary));
console.log('subject libs sanitized: non-so names dropped, count only');
