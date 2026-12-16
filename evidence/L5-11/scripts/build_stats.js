const fs=require('fs'),path=require('path');
const base=path.resolve(__dirname,'..');
const ev=path.resolve(base,'..');
const audit=JSON.parse(fs.readFileSync(path.join(base,'app_audit.json'),'utf8'));
const atom=JSON.parse(fs.readFileSync(path.join(base,'atom_tables.json'),'utf8'));
const dep=JSON.parse(fs.readFileSync(path.join(base,'depgraph.json'),'utf8'));
const elf=JSON.parse(fs.readFileSync(path.join(base,'elf_report.json'),'utf8'));
const strs=JSON.parse(fs.readFileSync(path.join(base,'so_strings.json'),'utf8'));
const syms=JSON.parse(fs.readFileSync(path.join(base,'so_symbols.json'),'utf8'));
const totalAtoms=Object.values(atom).reduce((a,v)=>a+v.atom_count,0);
const totalWide=Object.values(atom).reduce((a,v)=>a+v.wide_count,0);
const bizKey=Object.keys(strs).find(k=>k.includes('libbusiness'));
const bizStrings=strs[bizKey].strings.map(x=>x.s);
const appids=[...new Set(bizStrings.filter(s=>/^\d{16}$/.test(s)))];
const urls=[...new Set(bizStrings.filter(s=>/^(https?|wss?):\/\//.test(s)))];
const apiPaths=[...new Set(bizStrings.filter(s=>/^hardware\//.test(s)||/^device\//.test(s)))];
const jsKey=Object.keys(strs).find(k=>k.includes('libjsapi'));
const jsStrs=strs[jsKey].strings.map(x=>x.s);
const protoNames=jsStrs.filter(s=>/^(parentControlFinished|getControlMap|readyInstallApp|notifyParentControl|connectServer|pullSceneList|uploadFeatureInfo|getUserCenterControl|reportStudyTimeByInternetConnect|getModleControl|sendLoginMsg|sendLogoutMsg)$/.test(s));
const signalNames=jsStrs.filter(s=>/^(operationChanged|operationChangedByAppid|controlNotify|hasNewApps|appStateChanged|onHasPersonTutorNews|onAppApplyMsg|appDownloadAuthorityChanged)$/.test(s));
const stats={
 app:{appid:'8001671616562847',appName:'家长管控',version:'2.8.10',category:'PARENTCONTROL'},
 amr:{bytes:audit.amr.bytes,sha256:audit.amr.sha256,zip_members:7,zip_exts:{bin:4,so:2,json:1}},
 extracted:{files:audit.extracted.files,js_bin:4,so:2,manifest:1,atom_total:totalAtoms,atom_wide:totalWide,atoms_by_file:Object.fromEntries(Object.entries(atom).map(([k,v])=>[k,v.atom_count]))},
 depgraph:{nodes:dep.node_count,edges:dep.edge_count,resolved:dep.resolved_edges,dangling:dep.dangling,roots:dep.roots.length,pages:dep.pages,services:dep.services,service_names:dep.service_names},
 manifest:{keys:audit.manifest.top_keys.length,cert_entries:audit.manifest.cert_count,cert_size_sum:audit.manifest.cert_size_sum,cert_ok:audit.cert_check.ok,quickjs:audit.manifest.quickjs,otaVersion:audit.manifest.meta.otaVersion,props:audit.manifest.props},
 installed:{dir:'b',files:8,js_bin_md5_same:audit.js_bin_md5_same_as_amr,manifest_md5_same:audit.manifest_md5,so_md5:audit.installed.so_md5,so_sizes:audit.installed.so_sizes},
 elf:{libjsapi:{bytes:elf['libs/arm64-orange/libjsapi_parentcontrol.so'].size,sha256:elf['libs/arm64-orange/libjsapi_parentcontrol.so'].sha256,summary:elf['libs/arm64-orange/libjsapi_parentcontrol.so'].summary,needed:elf['libs/arm64-orange/libjsapi_parentcontrol.so'].needed.length},libbusiness:{bytes:elf['libs/arm64-orange/libbusiness_parentcontrol.so'].size,sha256:elf['libs/arm64-orange/libbusiness_parentcontrol.so'].sha256,summary:elf['libs/arm64-orange/libbusiness_parentcontrol.so'].summary,needed:elf['libs/arm64-orange/libbusiness_parentcontrol.so'].needed.length}},
 jsapi:{classes:1,members:21,proto_methods_registered:protoNames.length,proto_names:protoNames,signals_registered:signalNames.length,signal_names:signalNames,members_list:Object.values(elf['libs/arm64-orange/libjsapi_parentcontrol.so'].jsapi).flat()},
 native:{private_members:syms['libs/arm64-orange/libbusiness_parentcontrol.so'].classes['YDALAPI::YParentControlPrivate'].length,module_members:syms['libs/arm64-orange/libbusiness_parentcontrol.so'].classes['YDALAPI::YParentControlModule'].length,common:syms['libs/arm64-orange/libbusiness_parentcontrol.so'].classes['YDALAPI::YPARENTCONTROLCOMMON'].length,ws_engine:syms['libs/arm64-orange/libbusiness_parentcontrol.so'].classes['YDALAPI::YAWebSocketEngine'].length},
 endpoints:{base_urls:urls,api_paths:apiPaths,base_url_count:urls.length,api_path_count:apiPaths.length},
 embedded_appids:{count:appids.length,list:appids},
 storage:{db_paths:['/userdisk/database/parentcontrol.db','/userdisk/database/studytimespan.db','/userdisk/database/crashdmp.db'],corefile:'/userdisk/corefile/',tables:['table_parent_control','table_study_timespan'],live_dbs:[{path:'/userdisk/database/parentcontrol.db',bytes:12288,rows:24},{path:'/userdisk/database/studytimespan.db',bytes:12288,rows:1}]},
 device:{maps_parentcontrol_lines:12,so_loaded:['libbusiness_parentcontrol_1708211392.so','libjsapi_parentcontrol_1708211392.so'],applog_parentcontrol_hits:22,connected_consoles:['8001650599023931','8080222437664451']}
};
fs.writeFileSync(path.join(base,'app_stats.json'),JSON.stringify(stats,null,1));
console.log(JSON.stringify({atoms:totalAtoms,wide:totalWide,proto:protoNames.length,signals:signalNames.length,urls:urls.length,api:apiPaths.length,appids:appids.length,dbs:stats.storage.live_dbs},null,1));
console.log('APPIDS',appids.join(','));
console.log('URLS',urls.join(' , '));
console.log('APIS',apiPaths.join(' , '));