const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root='_work/app';
const A=JSON.parse(fs.readFileSync('atom_tables.json','utf8'));
const D=JSON.parse(fs.readFileSync('depgraph.json','utf8'));
const E=JSON.parse(fs.readFileSync('elf_report.json','utf8'));
function walk(d){ let r=[]; for(const e of fs.readdirSync(d,{withFileTypes:true})){ const p=path.join(d,e.name); if(e.isDirectory()) r=r.concat(walk(p)); else r.push(p); } return r; }
const files=walk(root); const rel=f=>path.relative(root,f).replace(/\\/g,'/');
const sz=fs.fstatSync; let total=0; const byExt={}; const top={}; const list=[];
for(const f of files){ const st=fs.statSync(f); total+=st.size; const e=path.extname(f)||'(json)'; byExt[e]=(byExt[e]||0)+1; list.push([rel(f),st.size]); }
const js=files.filter(f=>f.endsWith('.js.bin'));
const jsBytes=js.reduce((a,f)=>a+fs.statSync(f).size,0);
const imgs=files.filter(f=>rel(f).startsWith('images/'));
const so=files.filter(f=>f.endsWith('.so'));
let atoms=0,wide=0; for(const k of Object.keys(A)){ atoms+=A[k].atom_count; wide+=A[k].wide.length; }
const slit=fs.readFileSync(root+'/SoundButton-c6d22f70.js.bin');
const appids=new Set(); for(const k of Object.keys(A)) for(const a of A[k].atoms) if(/^8\d{15}$/.test(a)) appids.add(a);
const stats={zip_members:files.length,unpacked_bytes:total,js_bin_count:js.length,js_bin_bytes:jsBytes,images_png:imgs.length,images_bytes:imgs.reduce((a,f)=>a+fs.statSync(f).size,0),libs_so:so.length,so_bytes:so.reduce((a,f)=>a+fs.statSync(f).size,0),atoms_total:atoms,wide_total:wide,vue_files:JSON.parse(fs.readFileSync('vue_scope.json','utf8')).vue.length,scope_ids:JSON.parse(fs.readFileSync('vue_scope.json','utf8')).scope.length,dep_nodes:D.nodes.length,dep_edges:D.edge_count,appids_seen_in_atoms:appids.size,modules:Object.keys(A).map(m=>({module:m,atoms:A[m].atom_count,wide:A[m].wide.length,bytes:A[m].file_size})).sort((a,b)=>b.atoms-a.atoms)};
fs.writeFileSync('stats.json',JSON.stringify(stats,null,1));
console.log(JSON.stringify(stats,null,1).slice(0,2500));
const manifest=JSON.parse(fs.readFileSync(root+'/manifest.json','utf8')); const cert=manifest.cert; let csum=0; for(const k in cert) csum+=cert[k].size; console.log('cert entries',Object.keys(cert).length,'cert size sum',csum);
console.log('app_icon',fs.statSync(root+'/app_icon.png').size,'theme icons',walk(root+'/assets').map(f=>rel(f)+':'+fs.statSync(f).size).join(' '));
console.log('sha256 amr', crypto.createHash('sha256').update(fs.readFileSync('_work/app.amr')).digest('hex'));