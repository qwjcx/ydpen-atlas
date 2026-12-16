const fs=require('fs'),path=require('path');
const ev=path.resolve(__dirname,'..','..');
const cmds=['connectServer','pullSceneList','uploadFeatureInfo','getUserCenterControl','reportStudyTimeByInternetConnect','getModleControl','parentControlFinished','getControlMap','notifyParentControl','readyInstallApp','sendLoginMsg','sendLogoutMsg'];
const events=['onOperationChanged','onOperationChangedByAppId','onControlNotify','onHasNewAppsPush','onHasPersonTutorNews','onAppStateChanged','onAppApplyMsg','appDownloadAuthorityChanged'];
const docsDir=path.resolve(ev,'..','docs');
const hasCard=d=>fs.existsSync(docsDir)&&fs.readdirSync(docsDir).some(f=>f.startsWith(d+'-'));
const result={service_url:'falcon://8001671616562847/parentcontrol-service',manager_getter:'getParentControlManager',apps:[],scope_note:'derived from sibling bucket atom_tables.json that already have a docs card (read-only); atom lexical hits, not runtime calls'};
for(const d of fs.readdirSync(ev).filter(x=>/^L5-/.test(x)&&x!=='L5-11'&&hasCard(x)).sort()){
 const dir=path.join(ev,d); const at=path.join(dir,'atom_tables.json'); if(!fs.existsSync(at)) continue;
 let t; try{ t=JSON.parse(fs.readFileSync(at,'utf8').replace(/^\uFEFF/,'')); }catch(e){ continue; }
 let srcAppid='', title='';
 try{ const m=JSON.parse(fs.readFileSync(path.join(dir,'manifest.json'),'utf8').replace(/^\uFEFF/,'')); title=m.title||''; srcAppid=(m.source&&m.source.appid)||m.appid||''; }catch(e){}
 const mods=[]; let usesManager=false;
 for(const [f,v] of Object.entries(t)){ const arr=(v.atoms||[]).map(a=>typeof a==='string'?a:(a.s||a[1]||'')); const flat=arr.join('|');
   if(/parentcontrol-service|8001671616562847|getParentControlManager|parentControlList/.test(flat)){
     const hasService=flat.includes('parentcontrol-service');
     const c=cmds.filter(x=>arr.includes(x)); const e=events.filter(x=>arr.includes(x));
     if(arr.includes('getParentControlManager')) usesManager=true;
     mods.push({module:f, service_literal:hasService, commands:c, events:e});
   }
 }
 if(mods.length) result.apps.push({bucket:d,title,appid:srcAppid,uses_manager:usesManager,module_count:mods.length,service_literal_modules:mods.filter(m=>m.service_literal).map(m=>m.module),modules:mods});
}
fs.writeFileSync(path.join(__dirname,'..','cross_app_usage.json'),JSON.stringify(result,null,1));
console.log('apps',result.apps.length); for(const a of result.apps){ console.log(a.bucket, a.title, a.appid, 'modules', a.module_count, 'service_literal', JSON.stringify(a.service_literal_modules)); const allc=new Set(); a.modules.forEach(m=>m.commands.forEach(x=>allc.add(x))); console.log('   commands:', [...allc].join(', ')); const alle=new Set(); a.modules.forEach(m=>m.events.forEach(x=>alle.add(x))); console.log('   events:', [...alle].join(', ')); }