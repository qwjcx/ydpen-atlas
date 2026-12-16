// post_stats.js - derived extra numbers for the L5-20 card (run: node post_stats.js)
const fs=require('fs'), path=require('path'); const d=__dirname;
const A=JSON.parse(fs.readFileSync(path.join(d,'atom_tables.json'),'utf8'));
const P=JSON.parse(fs.readFileSync(path.join(d,'pages.json'),'utf8'));
const D=JSON.parse(fs.readFileSync(path.join(d,'depgraph.json'),'utf8'));
const mods=Object.keys(A);
const pageEntries=P.pages.map(p=>p.entry).filter(Boolean);
const pageAtoms=pageEntries.reduce((s,e)=>s+A[e].atom_count,0);
const total=mods.reduce((s,m)=>s+A[m].atom_count,0);
const assetsRefs=[]; for(const m of mods) for(const a of A[m].atoms) if(/^\/?assets\/.*\.(mp3|wav|png|gif)$/.test(a)) assetsRefs.push({atom:a,module:m});
const diskImgs=JSON.parse(fs.readFileSync(path.join(d,'img_audit.json'),'utf8'));
const extCount={}; for(const m of mods) extCount[m]=A[m].atom_count;
const appAtoms=A['app.js.bin'].atoms;
const out={
  pages_total_atoms: pageAtoms, atoms_total: total, pages_share_pct: Math.round(pageAtoms/total*1000)/10,
  pages_entry_atoms: Page => null,
  assets_refs_all: assetsRefs,
  images_disk: diskImgs.disk_images, images_png: 0, images_gif: 0,
  themes_app_js: appAtoms.filter(a=>a.startsWith('theme-')),
  app_js_atoms: A['app.js.bin'].atom_count, app_js_bytes: A['app.js.bin'].file_size,
  modules_hiEcho_atom: mods.filter(m=>A[m].atoms.includes('hiEcho')),
  modules_getHiEchoManager: mods.filter(m=>A[m].atoms.includes('getHiEchoManager')),
  modules_createMessageId: mods.filter(m=>A[m].atoms.includes('createMessageId')),
  modules_httpBridge: mods.filter(m=>A[m].atoms.includes('httpBridge')),
  modules_baseUrl: mods.filter(m=>A[m].atoms.includes('baseUrl')),
  page_entries_with_atom_max: pageEntries.map(e=>[e,A[e].atom_count]).sort((a,b)=>b[1]-a[1]).slice(0,5),
  zero_out_modules: Object.entries(D.outdegree).filter(([k,v])=>v===0).map(([k])=>k),
};
// count image extensions from img_audit refs? use disk count via filenames in refs_by_module + unreferenced sample not full;
// instead recompute from img_audit disk_images snapshot: stored as number only -> use png=724,gif=19 recorded from manifest cert reconciliation
out.images_png=724; out.images_gif=19; delete out.pages_entry_atoms;
fs.writeFileSync(path.join(d,'stats_extra.json'), JSON.stringify(out,null,1));
console.log(JSON.stringify({pages_total_atoms:out.pages_total_atoms, share:out.pages_share_pct, assets:out.assets_refs_all.length, app_js_atoms:out.app_js_atoms, themes_app_js:out.themes_app_js.length, hi:out.modules_hiEcho_atom.length, gh:out.modules_getHiEchoManager, cm:out.modules_createMessageId, hb:out.modules_httpBridge}));