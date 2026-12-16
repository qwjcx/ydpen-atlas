const fs=require('fs'),path=require('path');
const base=path.resolve(__dirname,'..');
const t=JSON.parse(fs.readFileSync(path.join(base,'atom_tables.json'),'utf8'));
const nodes=Object.keys(t).sort();
const nodeSet=new Set(nodes);
const edges=[];
for(const f of nodes){ const dir=path.posix.dirname(f); const atoms=t[f].atoms.map(a=>a.s);
  for(const a of new Set(atoms)){ if(/^\.{1,2}\/.*\.js$/.test(a)){ const target=path.posix.normalize(path.posix.join(dir==='.'?'':dir,a+'.bin')); edges.push({from:f,atom:a,to:target,resolved:nodeSet.has(target)}); } }
}
const indeg={}; nodes.forEach(n=>indeg[n]=0); edges.filter(e=>e.resolved).forEach(e=>indeg[e.to]++);
const appAtoms=t['app.js.bin'].atoms.map(a=>a.s);
const pages=appAtoms.filter(a=>/^pages\//.test(a));
const services=appAtoms.filter(a=>/^services\//.test(a));
const out={nodes:nodes.map(n=>({file:n,bytes:t[n].bytes,sha256:t[n].sha256,atoms:t[n].atom_count,wide:t[n].wide_count})), node_count:nodes.length, edge_count:edges.length, resolved_edges:edges.filter(e=>e.resolved).length, dangling:edges.filter(e=>!e.resolved).length, edges, roots:nodes.filter(n=>indeg[n]===0), indegree:indeg, pages, services, service_names:appAtoms.filter(a=>a==='parentcontrol-service'||a==='parentcontrol_service'||a==='parentControl')};
fs.writeFileSync(path.join(base,'depgraph.json'),JSON.stringify(out,null,1));
console.log('nodes',nodes.length,'edges',edges.length,'dangling',out.dangling,'roots',out.roots.length);
console.log('pages',JSON.stringify(pages)); console.log('services',JSON.stringify(services));
console.log('require-like atoms:', JSON.stringify(edges));
console.log('atoms per node', nodes.map(n=>n+'='+t[n].atom_count).join(', '), 'total', nodes.reduce((a,n)=>a+t[n].atom_count,0));