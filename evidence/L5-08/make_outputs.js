#!/usr/bin/env node
// make_outputs.js — 生成 audit.txt 与 depgraph.txt（均由 amr_analysis.json/summary.json 复算）
const fs=require('fs'), path=require('path');
const d=JSON.parse(fs.readFileSync(path.join(__dirname,'amr_analysis.json'),'utf8'));
const s=JSON.parse(fs.readFileSync(path.join(__dirname,'summary.json'),'utf8'));
const L=[];
L.push('=== L5-08 audit (derived; replay from analyze_amr.py) ===');
L.push('amr: '+d.amr.file);
L.push('bytes='+d.amr.bytes+' sha256='+d.amr.sha256);
L.push('zip: members='+d.amr.members+' member_bytes='+d.amr.member_bytes+' compressed_bytes='+d.amr.compressed_bytes+' compress_types='+JSON.stringify(d.amr.compress_types)+' create_systems='+JSON.stringify(d.amr.create_systems));
L.push('zip_safety: duplicates='+d.amr.duplicates.length+' unsafe='+d.amr.unsafe_names.length+' testzip_bad='+String(d.amr.testzip_bad)+' zip64='+d.amr.has_zip64);
L.push('manifest: appName='+d.manifest.appName+' version='+d.manifest.version+' appid='+d.manifest.appid+' quickjs='+JSON.stringify(d.manifest.quickjs)+' meta='+JSON.stringify(d.manifest.meta));
L.push('props: '+JSON.stringify(d.manifest.props));
L.push('cert: entries='+d.manifest.cert_summary.entries+' size_sum='+d.manifest.cert_summary.size_sum+' matched='+d.manifest.cert_summary.matched+' bad='+JSON.stringify(d.manifest.cert_summary.bad)+' keys_ok='+d.manifest.cert_summary.keys_ok+' md5_format_ok='+d.manifest.cert_summary.md5_format_ok);
L.push('cert_ext: '+JSON.stringify(d.manifest.cert_summary.ext_breakdown)+' not_in_cert='+JSON.stringify(d.manifest.cert_summary.not_in_cert));
L.push('manifest.json: bytes='+d.manifest.manifest_json_bytes+' sha256='+d.manifest.manifest_json_sha256);
L.push('js: '+JSON.stringify(d.js_summary));
L.push('depgraph: nodes='+d.depgraph.nodes.length+' edges='+d.depgraph.edge_count+' roots='+JSON.stringify(d.depgraph.roots)+' dangling='+JSON.stringify(d.depgraph.dangling));
L.push('images: present='+d.images.present+' bytes='+d.images.present_bytes+' referenced_unique='+d.images.referenced_unique+' ref_tokens='+d.images.ref_tokens+' missing='+d.images.missing.length+' unreferenced='+d.images.unreferenced.length);
L.push('ui_wide: modules='+s.ui_wide_modules+' count='+s.ui_wide_count+' masked_atoms='+d.js_summary.masked_atoms);
L.push('vue_sources_unique='+s.vue_files_unique+' scope_ids='+s.scope_ids+' themes='+s.themes.length);
L.push('platform_jsapi classes: '+JSON.stringify(s.platform_jsapi.classes));
L.push('installed_verify: '+JSON.stringify(d.manifest.cert_summary && s.installed_verify));
L.push('getters: '+JSON.stringify(s.getters));
fs.writeFileSync(path.join(__dirname,'audit.txt'), L.join('\n')+'\n');
const G=[];
G.push('NODES '+d.depgraph.nodes.length+' EDGES '+d.depgraph.edge_count);
G.push('ROOTS '+JSON.stringify(d.depgraph.roots));
G.push('DANGLING '+JSON.stringify(d.depgraph.dangling));
G.push('INDEGREE_TOP '+JSON.stringify(s.depgraph.indegree_top));
for(const [k,t] of Object.entries(d.depgraph.edges)){ G.push(k.replace(/\.js\.bin$/,'')+' ('+t.length+') -> '+(t.length? t.map(x=>x.replace(/\.js\.bin$/,'')).join(', '):'-')); }
fs.writeFileSync(path.join(__dirname,'depgraph.txt'), G.join('\n')+'\n');
console.log(L.join('\n'));
console.log('---'); console.log(G.slice(0,8).join('\n'));