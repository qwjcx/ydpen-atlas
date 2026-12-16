
// Aggregate all derived per-bucket artifacts into aggregates.json. Usage: node derive_aggregates.js
const fs=require('fs'),path=require('path'); const H=__dirname;
const rd=n=>JSON.parse(fs.readFileSync(path.join(H,n),'utf8'));
const apps=rd('apps.json'), fw=rd('framework_summary.json'), ju=rd('jsapi_usage.json'), dg=rd('depgraph_all.json'), pages=rd('pages.json'), life=rd('lifecycle.json'), nav=rd('nav.json'), st=rd('structure_summary.json');
const out={};
out.framework=fw;
// edges
const earr=Object.entries(dg).map(([id,v])=>({appid:id,appName:apps[id].appName,nodes:v.nodes.length,edges:v.edge_count,roots:v.roots.length,dangling:v.dangling_count})).sort((a,b)=>b.edges-a.edges);
out.edges={top10:earr.slice(0,10),bottom6:earr.slice(-6),apps_zero:earr.filter(x=>x.edges===0).map(x=>x.appid),max:earr[0],apps_gt0:earr.filter(x=>x.edges>0).length};
// pages
const parr=Object.values(apps).map(a=>({appid:a.appid,appName:a.appName,pages:a.pages})).sort((a,b)=>b.pages-a.pages);
out.pages={top10:parr.slice(0,10),sum:parr.reduce((s,x)=>s+x.pages,0),apps_zero:parr.filter(x=>x.pages===0),apps_with:parr.filter(x=>x.pages>0).length,extra_module_atom_apps:Object.keys(pages).filter(k=>pages[k].pages_in_all_modules!==pages[k].pages)};
// lifecycle
const agg={}; const L=Object.values(life);
for(const h of ['onLaunch','onShow','onHide','onDestroy','onError','beforeVueInstantiate','onNewOptions']){let a=0,m=0;for(const l of L){if(l.app_js_hooks.includes(h))a++;m+=l.hooks_app_module_counts[h]||0;}agg[h]={app_js_bin_apps:a,modules_all:m};}
out.lifecycle={app_hooks:agg};
const pH={}; for(const h of ['onLoad','onShow','onHide','onUnload','onNewOptions']){let a=0,m=0;for(const l of L){if(l.app_js_page_hooks.includes(h))a++;m+=l.hooks_page_module_counts[h]||0;}pH[h]={app_js_bin_apps:a,modules:m};}
out.lifecycle.page_hooks=pH;
const vH={}; for(const h of ['render','staticRenderFns','computed','watch','methods','created','mounted','beforeDestroy']){let m=0;for(const l of L)m+=l.vue_hooks[h]||0;vH[h]=m;} out.lifecycle.vue_hooks=vH;
const fH={}; for(const h of ['launchApp','loadPage','unloadPage','showApp','hideApp','showPage','hidePage','destroyApp','newPageOptions','pageShowing','pageHidden','backpressed','notCloseApp']){let m=0,a=0;for(const l of L){m+=l.fw_cmds[h]||0;if((l.fw_cmds[h]||0)>0)a++;}fH[h]={modules:m,apps:a};} out.lifecycle.fw_cmds=fH;
out.lifecycle.render_static_modules=L.reduce((s,l)=>s+l.render_static_modules,0);
out.lifecycle.scope_ids_distinct=L.reduce((s,l)=>s+l.scope_ids,0);
out.lifecycle.modules_with_dollar_falcon=L.reduce((s,l)=>s+l.modules_with_dollar_falcon,0);
out.lifecycle.modules_with_Page=L.reduce((s,l)=>s+l.modules_with_Page,0);
out.lifecycle.modules_with_App=L.reduce((s,l)=>s+l.modules_with_App,0);
// nav
const targets={}; let appsUrl=0,modUrl=0,appsNavTo=0,appsSP=0; const noUrl=[];
for(const [id,n] of Object.entries(nav)){if(n.falcon_url_atoms>0){appsUrl++;modUrl+=n.modules_with_falcon_url;}else noUrl.push(id+':'+apps[id].appName); if(n.navTo_atoms>0)appsNavTo++; if(n.has_service_proxy)appsSP++; for(const [t,c] of Object.entries(n.targets))targets[t]=(targets[t]||0)+c;}
out.nav={apps_with_falcon_url:appsUrl,modules_with_falcon_url:modUrl,apps_with_navTo_atom:appsNavTo,apps_with_service_proxy:appsSP,apps_without:noUrl,top_targets:Object.entries(targets).sort((a,b)=>b[1]-a[1]).slice(0,30)};
// resources / metadata
const ext={},certExt={},cats={},vers={},quickjs=new Set(),meta=new Set(),props={}; let aDir=0,bDir=0;
for(const a of Object.values(apps)){ if(a.active_dir==='a')aDir++;else bDir++; for(const [e,c] of Object.entries(a.ext_counts))ext[e]=(ext[e]||0)+c; for(const [e,c] of Object.entries(a.cert_ext))certExt[e]=(certExt[e]||0)+c; cats[a.category||'(unlisted)']=(cats[a.category||'(unlisted)']||0)+1; vers[a.version]=(vers[a.version]||0)+1; quickjs.add(JSON.stringify(a.quickjs)); meta.add(JSON.stringify(a.meta)); for(const k of a.props_keys)props[k]=(props[k]||0)+1; }
out.resources={ext_total:Object.fromEntries(Object.entries(ext).sort((x,y)=>y[1]-x[1])),cert_ext_total:certExt,active_dir:{a:aDir,b:bDir},versions:vers,quickjs_variants:[...quickjs],meta_ota_variants:[...meta],props_keys:props,categories:cats,size_kb_total:fw.size_kb_total,apps_with_so:fw.apps_with_so,libs_so_total:fw.libs_so_total,libs_other_total:fw.libs_other_total,apps_with_libjsapi:fw.apps_with_libjsapi,apps_with_libbusiness:fw.apps_with_libbusiness,apps_with_libjsapi_only:Object.values(apps).filter(a=>a.libjsapi.length&&!a.libbusiness.length).map(a=>a.appid+':'+a.appName),apps_without_so:Object.values(apps).filter(a=>a.libs.length===0).map(a=>a.appid+':'+a.appName)};
out.structure=st;
out.jsapi_module_literals=ju.summary.module_literal_apps;
out.jsapi_global_atoms=ju.summary.global_atom_apps;
fs.writeFileSync(path.join(H,'aggregates.json'),JSON.stringify(out,null,1));
console.log(JSON.stringify(out.nav).slice(0,900));
console.log('resources ext',JSON.stringify(out.resources.ext_total));
console.log('sizes',out.resources.size_kb_total,out.resources.active_dir,out.resources.versions);
console.log('lifecycle',JSON.stringify(out.lifecycle).slice(0,1400));
