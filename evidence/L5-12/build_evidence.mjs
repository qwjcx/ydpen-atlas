import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import { fileURLToPath } from 'url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const A = path.join(HERE, 'raw', 'a');
const OUT = (name, obj) => { fs.writeFileSync(path.join(HERE, name), typeof obj === 'string' ? obj : JSON.stringify(obj, null, 1)); };

function leb(d,i){let v=0,sh=0;for(;;){const b=d[i++];v|=(b&0x7f)<<sh;if(!(b&0x80))break;sh+=7;if(sh>35)throw new Error('leb');}return [v,i];}
function getAll(d){let i=0;let r=leb(d,i);const ver=r[0];r=leb(d,r[1]);const cnt=r[0];i=r[1];const atoms=[];let wide=0;for(let k=0;k<cnt;k++){r=leb(d,i);const h=r[0];i=r[1];const ln=h>>1,w=h&1;if(w){atoms.push(d.slice(i,i+2*ln).toString('utf16le'));i+=2*ln;wide++;}else{atoms.push(d.toString('utf8',i,i+ln));i+=ln;}}return {ver,cnt,atoms,wide,tableEnd:i};}

const walk=(d,base=d)=>fs.readdirSync(d,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(path.join(d,e.name),base):[path.relative(base,path.join(d,e.name)).split(path.sep).join('/')]);
const files = walk(A).sort();
const fileMeta = {};
let totalBytes = 0;
for(const f of files){ const b=fs.readFileSync(path.join(A,f)); totalBytes+=b.length; fileMeta[f]={size:b.length, sha256:crypto.createHash('sha256').update(b).digest('hex'), md5:crypto.createHash('md5').update(b).digest('hex')}; }

const bins = files.filter(f=>f.endsWith('.js.bin'));
const atomMap = {}; let atomsTotal=0, wideTotal=0, binBytes=0;
for(const b of bins){ const d=fs.readFileSync(path.join(A,b)); binBytes+=d.length; const r=getAll(d); r.atoms_sha=null; atomMap[b]={ver:r.ver,cnt:r.cnt,wide:r.wide,tableEnd:r.tableEnd,atoms:r.atoms}; atomsTotal+=r.cnt; wideTotal+=r.wide; }

// depgraph
const nodeSet=new Set(bins);
const edges={}; const dangling=[]; let edgeCount=0;
for(const b of bins){ const t=new Set(); for(const a of atomMap[b].atoms){ if(!a.endsWith('.js'))continue; if(!(a.startsWith('./')||a.startsWith('../')))continue; const cand=path.posix.normalize(path.posix.join(path.posix.dirname(b), a+'.bin')); if(cand===b)continue; if(!nodeSet.has(cand)){dangling.push([b,a]);continue;} t.add(cand);} edges[b]=[...t].sort(); edgeCount+=t.size; }
const indeg={}; for(const b of bins) indeg[b]=0; for(const [b,ts] of Object.entries(edges)) for(const t of ts) indeg[t]=(indeg[t]||0)+1;
const roots=bins.filter(b=>indeg[b]===0);

// pages
const appAtoms=atomMap['app.js.bin'].atoms;
const routes=appAtoms.filter(a=>/^pages\/.+\.(js|vue)$/i.test(a));
const vueFiles={}; for(const b of bins){ vueFiles[b]=atomMap[b].atoms.filter(a=>a.includes('.vue')); }
const pages=routes.map(r=>{
  const suffix=r.replace(/\.(js|vue)$/i,'');
  const impl=bins.filter(b=>b!=='app.js.bin' && vueFiles[b].some(v=>v.endsWith(suffix+'.vue')));
  if(impl.length) return {route:r, kind:'vue-impl', impl};
  const shell=r.split('/').pop()+'.bin';
  if(atomMap[shell]){
    const a=atomMap[shell].atoms;
    const reqs=a.filter(x=>x.startsWith('./')&&x.endsWith('.js'));
    const prevReq={}; for(let i=0;i<a.length;i++){ if(a[i].startsWith('./')&&a[i].endsWith('.js')) prevReq[a[i]]=a.slice(Math.max(0,i-2),i); }
    return {route:r, kind:'theme-shell', impl:[], shell, shell_atoms:a.length, loadRootPage:a.includes('loadRootPage'), requires:reqs, before_each_req:prevReq};
  }
  return {route:r, kind:'unmapped', impl:[]};
});
const themeBranches={};
for(const p of pages){ if(p.kind==='vue-impl'){ for(const m of p.impl){ if(atomMap[m].atoms.includes('loadRootPage')) themeBranches[p.route]={shell:m}; } } }

// own JSAPI member usage
const elf = JSON.parse(fs.readFileSync(path.join(HERE,'elf_report.json'),'utf8'));
const jso = elf['libjsapi_studygroup_115424459.so'].js_proxy_classes;
const memberUse={};
for(const [cls,ms] of Object.entries(jso)){
  for(const m of ms){ const n=m.name; const hits=bins.filter(b=>atomMap[b].atoms.includes(n)); if(hits.length) memberUse[cls+'::'+n]=hits; }
}
// module literals (framework + own)
// 模块字面量词表来源：core = L4-01 module_map.tsv（17 个）；secondary = L4-02 记录的 12 个模块名
const coreMods = ['global','headCamera','httpbridge','logmanager','soundPlayer','bluetooth','brightness','buttonEvent','gsensor','lte','systemInfo','tel','volume','wifi','userCenterCommon','yStrUtils','headSetInfo'];
const secMods = ['camera','screenCast','ota','pin','resource','uploadapplog','cvplayer','videoPlayer','streamTTS','vhuman','vhumanonline','batteryInfo'];
const ownMods = ['studyGroup','studyGroupTextbook','studyGroupTrial','studyGroupTreeHole','studyGroupKetExercise','studyGroupToeflJunior'];
const moduleUse={};
for(const lit of [...coreMods, ...secMods, ...ownMods]){
  const hits=bins.filter(b=>atomMap[b].atoms.includes(lit));
  if(hits.length) moduleUse[lit]=hits.length;
}
// other infra atoms
const infraAtoms=['$falcon','$service_proxy','$appid','$store','$app','$page','getGlobalManager','getUserCenterManager','getLogManager','getWifiManager','getButtonEventManager','MediaPlayerService','navTo','falcon://','$jump','$checkNetworkAndJump','$points','showToast','$toast','$log'];
const infraUse={}; for(const a of infraAtoms){ const hits=bins.filter(b=>atomMap[b].atoms.includes(a)); infraUse[a]=hits.length ? hits.length : 0; }

// ui strings (wide atoms)
const ui={}; for(const b of bins){ const w=atomMap[b].atoms.filter(a=>/[\u4e00-\u9fff]/.test(a)); if(w.length) ui[b]=w; }
let uiTotal=0; for(const v of Object.values(ui)) uiTotal+=v.length;

// images
const imgFiles=files.filter(f=>/\.(png|jpg|jpeg|gif)$/i.test(f));
const atomSet=new Set(); for(const b of bins) for(const a of atomMap[b].atoms) atomSet.add(a);
const imgRefs=[...atomSet].filter(a=>/\.(png|jpg|jpeg|gif)$/i.test(a));
const refMatched=imgRefs.filter(a=>fileMeta[a]);
const unreferenced=imgFiles.filter(f=>!atomSet.has(f));
const imgAudit={disk:{total:imgFiles.length, by_ext:imgFiles.reduce((o,f)=>{const e=f.split('.').pop().toLowerCase(); o[e]=(o[e]||0)+1; return o;},{})}, atom_literals:imgRefs.length, atom_literals_matching_disk:refMatched.length, unreferenced_count:unreferenced.length, unreferenced_sample:unreferenced.slice(0,40), referenced_nested:imgRefs.filter(a=>a.includes('/'))};

// app audit
const man=JSON.parse(fs.readFileSync(path.join(A,'manifest.json'),'utf8'));
const certKeys=Object.keys(man.cert||{});
let certMatch=0; const certMiss=[], certMismatch=[];
for(const k of certKeys){ const p=path.join(A,k); if(!fs.existsSync(p)){certMiss.push(k);continue;} const fm=fileMeta[k]; const e=man.cert[k]; if(fm && fm.size===e.size && fm.md5===e.md5) certMatch++; else certMismatch.push({key:k, disk_size:fm?fm.size:null, cert_size:e.size}); }
const extCounts={}; for(const f of files){ const e=f.includes('.')?f.split('.').pop():''; extCounts[e]=(extCounts[e]||0)+1; }
const auditLines=[
 'app: '+man.appName+'  appid: '+man.appid+'  version: '+man.version,
 'installed dir: <pkg>/8001673244388308/a (fetched read-only via tar over ssh)',
 'files: '+files.length+'  bytes: '+totalBytes,
 'manifest top keys: '+Object.keys(man).join(', '),
 'manifest quickjs: '+JSON.stringify(man.quickjs),
 'manifest meta: '+JSON.stringify(man.meta),
 'manifest props: '+JSON.stringify(man.props),
 'cert entries: '+certKeys.length+'  matched(size+md5): '+certMatch+'  missing-on-disk: '+certMiss.length+'  mismatch: '+certMismatch.length,
 'cert missing keys: '+certMiss.join(' ; '),
 'cert mismatches: '+JSON.stringify(certMismatch),
 'disk .so: '+files.filter(f=>f.endsWith('.so')).join(' ; '),
 'ext counts: '+JSON.stringify(extCounts),
 'js.bin: '+bins.length+'  bytes: '+binBytes+'  atoms: '+atomsTotal+'  wide atoms: '+wideTotal,
 'require edges: '+edgeCount+'  roots: '+roots.length+'  dangling: '+dangling.length,
 'pages: '+routes.length
].join('\n')+'\n';
OUT('app_audit.txt', auditLines);

// so endpoints / strings
const soInfo={};
for(const so of files.filter(f=>f.endsWith('.so'))){
  const b=fs.readFileSync(path.join(A,so));
  const strs=[...new Set((b.toString('latin1').match(/[\x20-\x7e]{4,}/g)||[]))];
  const redacted=strs.filter(s=>!/hardware\/workspace|workspace\/Orange_Package|yd-smarthardware-app/.test(s));
  const urls=redacted.filter(s=>/https?:\/\//.test(s) && !/w3\.org/.test(s));
  const apiPaths=[...new Set(redacted.filter(s=>/^\/[a-z][a-zA-Z0-9_\-\/]{2,}$/.test(s) && !s.endsWith('.js') && !s.includes('workspace') && (s.startsWith('/studygroup')||s.startsWith('/v1/')||s.startsWith('/v2/'))))].sort();
  const tables=[...new Set(redacted.flatMap(s=>s.match(/table_study_group_[a-z0-9_]+/g)||[]))].sort();
  const mainline=redacted.filter(s=>s.includes('mainline')||s.includes('主线')); 
  const registerStrs=redacted.filter(s=>/register .* module/.test(s));
  const soKey=path.basename(so);
  const initSyms=elf[soKey].defined_syms.filter(s=>s.type===2 && /_init_jsapis$/.test(s.name)).map(s=>s.name);
  soInfo[so]={size:fileMeta[so].size, sha256:fileMeta[so].sha256, string_count:redacted.length, urls, api_paths_count:apiPaths.length, api_paths:apiPaths, tables_count:tables.length, tables, register_strings:registerStrs.slice(0,20), init_export_syms:initSyms, build_path_strings_removed: strs.length-redacted.length};
}
OUT('so_endpoints.json', soInfo);

const stats={
  appid: man.appid, appName: man.appName, version: man.version, active_dir:'a',
  files: files.length, bytes: totalBytes, ext_counts: extCounts,
  js_bin: bins.length, js_bin_nested: bins.filter(b=>b.includes('/')).length, js_bin_bytes: binBytes,
  js_atoms: atomsTotal, atoms_wide: wideTotal,
  modules: bins.length, require_edges: edgeCount, require_roots: roots.length, dangling: dangling.length,
  pages: routes.length,
  png: imgFiles.filter(f=>f.endsWith('.png')).length, images_total: imgFiles.length,
  cert_entries: certKeys.length, cert_matched: certMatch, cert_missing: certMiss.length, cert_mismatch: certMismatch.length,
  so: files.filter(f=>f.endsWith('.so')).length,
  ui_wide_strings: uiTotal, ui_modules: Object.keys(ui).length
};
OUT('stats.json', stats);
OUT('atom_tables.json', atomMap);
OUT('depgraph.json', {nodes: bins, edges, edge_count: edgeCount, roots, dangling, indegree: indeg});
OUT('pages.json', {pages, theme_branches: themeBranches});
OUT('jsapi_usage.json', {own_members_used: memberUse, own_members_used_count: Object.keys(memberUse).length, module_literals: moduleUse, infra_atoms: infraUse});
OUT('ui_strings.json', ui);
OUT('img_audit.json', imgAudit);
console.log(JSON.stringify(stats,null,1));
console.log('memberUse', Object.keys(memberUse).length, 'moduleUse', JSON.stringify(moduleUse));
console.log('infra', JSON.stringify(infraUse));
console.log('api paths per so', Object.fromEntries(Object.entries(soInfo).map(([k,v])=>[k, v.api_paths_count])));
console.log('tables per so', Object.fromEntries(Object.entries(soInfo).map(([k,v])=>[k, v.tables_count])));
console.log('urls', JSON.stringify(Object.fromEntries(Object.entries(soInfo).map(([k,v])=>[k, v.urls]))));
