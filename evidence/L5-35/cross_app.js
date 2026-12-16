'use strict';
// Classify cross-app consumers of falcon://8080282263329158/userCenter from atom tables.
// usage: node cross_app.js <atlas_root> <vault_raw_root> <out.json>
const fs=require('fs'), path=require('path');
const [atlas,vault,outPath]=process.argv.slice(2);
const APPID='8080282263329158';
const EV=['isLoginChanged','userAvatarPathChanged','userNameChanged','userIdChanged','userGenderChanged','userIdentityChanged','userTagChanged','userGradeNameChanged','userGradeKeyChanged'];
const CMD=['isLogin','queryUserInfo','logout'];
const FIELDS=['userId','userName','userAvatarPath','userTag','userPublisherKey','userGender','userIdentity','userGradeKey','userGradeName'];
const src=[];
const evRoot=path.join(atlas,'evidence');
for(const d of fs.readdirSync(evRoot)){const p=path.join(evRoot,d,'atom_tables.json');if(fs.existsSync(p)&&d!=='L5-35')src.push({b:d,p});}
if(vault&&fs.existsSync(vault)){for(const d of fs.readdirSync(vault)){if(!d.startsWith('L5-')||d==='L5-35')continue;const p=path.join(vault,d,'work','atoms_raw.json');if(fs.existsSync(p)&&!src.some(x=>x.b===d))src.push({b:d,p});}}
const out=[];
for(const s of src){let j;try{j=JSON.parse(fs.readFileSync(s.p,'utf8'));}catch(e){continue;}
  const tabs={};
  for(const k of Object.keys(j)){const v=j[k];tabs[k]=(Array.isArray(v)?v:(v.atoms||[])).map(x=>typeof x==='string'?x:(x&&(x.s!==undefined?x.s:(x.name!==undefined?x.name:''))||''));}
  const all=Object.values(tabs).flat();
  if(!all.some(a=>a.includes(APPID)))continue;
  const svcMods=Object.keys(tabs).filter(k=>tabs[k].some(a=>a.includes('falcon://'+APPID+'/userCenter')));
  const proxyMods=Object.keys(tabs).filter(k=>tabs[k].includes('sendCommand')&&tabs[k].includes('isLogin')&&tabs[k].some(a=>a.includes('userCenter')));
  const pageNavMods=Object.keys(tabs).filter(k=>tabs[k].includes('/unloggedPage'));
  const constMods=Object.keys(tabs).filter(k=>/^Constant-/.test(k)&&tabs[k].includes(APPID));
  const pageRefs=[...new Set(all.filter(a=>['/unloggedPage','SupervisionPage','RealTimeDisplayPage','LoginTips','userCenter','UserCenter'].includes(a)))];
  out.push({bucket:s.b,serviceClients:svcMods.map(m=>({module:m,atoms:tabs[m].length,events:EV.filter(e=>tabs[m].includes(e)),commands:CMD.filter(c=>tabs[m].includes(c)),fields:FIELDS.filter(f=>tabs[m].includes(f))})),proxyModules:proxyMods.map(m=>({module:m,atoms:tabs[m].length})),pageNavModules:pageNavMods,constantTable:constMods,eventsPresent:EV.filter(e=>all.includes(e)),commandsPresent:CMD.filter(c=>all.includes(c)),pageRefs});
}
fs.writeFileSync(outPath,JSON.stringify(out,null,1));
console.log('buckets with appid:',out.length);
for(const o of out)console.log(o.bucket,'svcClient='+o.serviceClients.length,'proxy='+o.proxyModules.length,'pageNav='+o.pageNavModules.length,'constant='+o.constantTable.length,'events='+o.eventsPresent.length,'cmds='+o.commandsPresent.length);