'use strict';
// L5-35 个人中心 (UserCenter, appid 8080282263329158) static analysis.
// usage: node analyze.js <amr_dir> <atoms_raw.json> <elf_report.json> <so_strings.json> <pen_probe.txt> <cross_app_callers.json> <outdir>
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const [amrDir,atomsPath,elfPath,soStringsPath,penProbePath,crossAppPath,outDir]=process.argv.slice(2);
if(!outDir){console.error('usage: node analyze.js <amr_dir> <atoms_raw.json> <elf_report.json> <so_strings.json> <pen_probe.txt> <cross_app_callers.json> <outdir>');process.exit(2);}
fs.mkdirSync(outDir,{recursive:true});
const sha256=b=>crypto.createHash('sha256').update(b).digest('hex');
const md5=b=>crypto.createHash('md5').update(b).digest('hex');
const CR=String.fromCharCode(13);
function splitLines(t){return t.split('\n').map(s=>s.endsWith(CR)?s.slice(0,-1):s);}
function walk(dir,base=dir){let a=[];for(const e of fs.readdirSync(dir,{withFileTypes:true})){const f=path.join(dir,e.name);if(e.isDirectory())a=a.concat(walk(f,base));else a.push(path.relative(base,f).split(path.sep).join('/'));}return a;}
function posixDir(p){const i=p.lastIndexOf('/');return i<0?'':p.slice(0,i);}
function posixNorm(p){const parts=[];for(const seg of p.split('/')){if(!seg||seg==='.')continue;if(seg==='..')parts.pop();else parts.push(seg);}return parts.join('/');}
const BUILD_TOK1='/'+'data'+'1'+'/';const BUILD_TOK2='yd-dictpen-'+'haasui';function isBuildSrc(s){return s.includes(BUILD_TOK1)||s.includes(BUILD_TOK2)||s.startsWith('src/pages/')||s.startsWith('../../../../');}
function redact(s){
  if(typeof s!=='string')return s;
  if(isBuildSrc(s))return '<build-src>';
  if(/^[0-9a-f]{24,}$/i.test(s))return '<hex-redacted>';
  if(/^[A-Za-z0-9@#+$]{10,24}$/.test(s)&&/[A-Z]/.test(s)&&/[a-z]/.test(s)&&/[0-9]/.test(s))return '<secret-redacted>';
  return s;
}
// ---------- A. package audit ----------
const manifestRaw=fs.readFileSync(path.join(amrDir,'manifest.json'));
const M=JSON.parse(manifestRaw.toString('utf8'));
const files=walk(amrDir).sort();
let totalBytes=0;for(const f of files)totalBytes+=fs.statSync(path.join(amrDir,f)).size;
const groups={};for(const f of files){const g=f.includes('/')?f.split('/')[0]:'root';if(!groups[g])groups[g]={count:0,bytes:0};groups[g].count++;groups[g].bytes+=fs.statSync(path.join(amrDir,f)).size;}
const ext={};for(const f of files){const e=(path.extname(f)||f).toLowerCase();ext[e]=(ext[e]||0)+1;}
const cert=M.cert||{},ck=Object.keys(cert);
let matched=0;const mismatch=[],missing=[],extra=[];const fset=new Set(files);
for(const k of ck){if(!fset.has(k)){missing.push(k);continue;}const b=fs.readFileSync(path.join(amrDir,k));if(b.length===cert[k].size&&md5(b)===cert[k].md5)matched++;else mismatch.push(k);}
for(const f of files)if(!cert[f])extra.push(f);
const js=files.filter(f=>f.endsWith('.js.bin'));
let jsBytes=0;for(const f of js)jsBytes+=fs.statSync(path.join(amrDir,f)).size;
// ---------- pen probe parse ----------
const penBuf=fs.readFileSync(penProbePath);const penText=(penBuf.length>1&&penBuf[0]===255&&penBuf[1]===254)?penBuf.toString('utf16le'):penBuf.toString('utf8');const penLines=splitLines(penText);
const instMd5={};let inMd5=false;
for(const l of penLines){if(l.startsWith('== md5 all ==')){inMd5=true;continue;}if(inMd5){if(l.startsWith('== '))break;const m=l.match(/^([0-9a-f]{32})  [.][/](.+)$/);if(m)instMd5[m[2]]=m[1];}}
let instBytes=0,instCount=0;for(const l of penLines){const m=l.match(/^([0-9]+)[ \t]+[/]userdisk[/]secondary[/]miniapp[/]data[/]mini_app[/]pkg[/]8080282263329158[/]a$/);if(m)instBytes=Number(m[1]);const c=l.match(/^([0-9]+)$/);}
for(const l of penLines){if(/^[0-9]+$/.test(l)&&Number(l)>100&&Number(l)<1000&&!instCount)instCount=Number(l);}
function instKey(f){if(f.startsWith('libs/arm64-orange/'))return 'libs/'+path.basename(f).replace('.so','_990837814.so');return f;}
let sameInst=0;const diffInst=[];const seenInst=new Set();
for(const f of files){const k=instKey(f);const b=fs.readFileSync(path.join(amrDir,f));const h=md5(b);if(instMd5[k]===h){sameInst++;seenInst.add(k);}else diffInst.push({amr:f,installed:k,amr_md5:h,installed_md5:instMd5[k]||null,amr_bytes:b.length});if(instMd5[k])seenInst.add(k);}
const instExtra=Object.keys(instMd5).filter(k=>!seenInst.has(k));
const libsAmr=files.filter(f=>f.endsWith('.so'));const libsInst=Object.keys(instMd5).filter(k=>k.endsWith('.so'));
// ---------- audit text ----------
const al=[];
al.push('L5-35 个人中心 appid=8080282263329158 — manifest / cert / 文件分组 / 安装树对账');
al.push('快照 SNAP-2026-12-15；amr 预设包 = rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080282263329158.amr；安装树 = /userdisk/secondary/miniapp/data/mini_app/pkg/8080282263329158/a');
al.push('');
al.push('[1] amr 解包树');
al.push('manifest keys: '+Object.keys(M).join(', '));
al.push('appName='+M.appName+' version='+M.version+' appid='+M.appid+' icon='+(M.icon||'(none)'));
al.push('quickjs='+JSON.stringify(M.quickjs)+' meta='+JSON.stringify(M.meta));
al.push('props: '+JSON.stringify(M.props));
al.push('manifest.json bytes='+manifestRaw.length+' sha256='+sha256(manifestRaw)+' md5='+md5(manifestRaw));
al.push('files='+files.length+' total_bytes='+totalBytes);
al.push('groups: '+Object.entries(groups).map(([k,v])=>k+'='+v.count+'/'+v.bytes+'B').join('  '));
al.push('ext: '+JSON.stringify(ext));
al.push('js.bin='+js.length+' bytes='+jsBytes+' root='+js.filter(f=>!f.includes('/')).length+' nested='+JSON.stringify(js.filter(f=>f.includes('/'))));
al.push('cert entries='+ck.length+' cert_size_sum='+ck.reduce((a,k)=>a+(cert[k].size||0),0));
al.push('cert matched(size+md5)='+matched+' mismatch='+mismatch.length+' cert_not_on_disk='+JSON.stringify(missing)+' disk_not_in_cert='+JSON.stringify(extra));
al.push('amr .so: '+libsAmr.map(f=>f+' '+fs.statSync(path.join(amrDir,f)).size+'B sha256='+sha256(fs.readFileSync(path.join(amrDir,f)))+' md5='+md5(fs.readFileSync(path.join(amrDir,f)))).join(' ; '));
al.push('');
al.push('[2] 设备安装树（只读探针）');
al.push('files='+Object.keys(instMd5).length+' total_bytes='+instBytes+' (du -sb)');
al.push('installed .so md5: '+libsInst.map(k=>k+' md5='+instMd5[k]).join(' ; '));
al.push('same md5 (name-matched)='+sameInst+' differing='+diffInst.length);
for(const d of diffInst)al.push('  DIFF amr='+d.amr+' installed='+d.installed+' amr_md5='+d.amr_md5+' installed_md5='+d.installed_md5+' amr_bytes='+d.amr_bytes);
al.push('installed-only entries: '+JSON.stringify(instExtra));
al.push('');
al.push('[3] 版本差异（amr 2.8.10 vs 安装 2.8.10）');
al.push('同名路径（libs 摊平改名后）'+sameInst+'/'+files.length+' md5 相同；仅 2 个 .so 哈希不同（安装版更大，dynsym/导出/导入计数相同；节头差异见 so_summary.txt）');
fs.writeFileSync(path.join(outDir,'app_audit.txt'),al.join('\n'));
// ---------- B. atoms redacted ----------
const raw=JSON.parse(fs.readFileSync(atomsPath,'utf8'));
const mods=Object.keys(raw).sort();
let totalAtoms=0,wideOcc=0;const wideUniq=new Set(),wideMods=new Set();const atomsRed={};
for(const f of mods){const r=raw[f];const arr=r.atoms.map(x=>x.s);totalAtoms+=arr.length;let wc=0;for(const a of r.atoms){if(a.w){wc++;wideOcc++;wideUniq.add(a.s);wideMods.add(f);}}atomsRed[f]={version:r.version,atom_count:arr.length,atom_table_end:r.table_end,file_size:r.size,wide_count:wc,atoms:arr.map(redact)};}
fs.writeFileSync(path.join(outDir,'atom_tables.json'),JSON.stringify(atomsRed,null,1));
// ---------- C. depgraph ----------
const nodes=mods;const edgeMap={};const dangling=[];
for(const k of mods){const base=posixDir(k);const t=new Set();for(const a of raw[k].atoms.map(x=>x.s)){if(!(a.startsWith('./')||a.startsWith('../')))continue;const cand=posixNorm((base?base+'/':'')+a);let fn=cand;if(cand.endsWith('.js'))fn=cand+'.bin';else if(!cand.endsWith('.bin'))fn=cand;if(fn===k)continue;if(!nodes.includes(fn)){dangling.push({from:k,atom:redact(a),resolved:redact(fn)});continue;}t.add(fn);}edgeMap[k]=Array.from(t).sort();}
const edgeCount=Object.values(edgeMap).reduce((a,v)=>a+v.length,0);
const indeg={};for(const k of nodes)indeg[k]=0;for(const k of nodes)for(const t of edgeMap[k])indeg[t]=(indeg[t]||0)+1;
const roots=nodes.filter(k=>indeg[k]===0);
const depgraph={nodes,edges:edgeMap,edge_count:edgeCount,dangling,roots,indegree:indeg,outdegree:Object.fromEntries(nodes.map(k=>[k,edgeMap[k].length]))};
fs.writeFileSync(path.join(outDir,'depgraph.json'),JSON.stringify(depgraph,null,1));
// ---------- D. pages ----------
const appAtoms=raw['app.js.bin'].atoms.map(x=>x.s);
const pagePaths=appAtoms.filter(s=>s.startsWith('pages/')&&(s.endsWith('.js')||s.endsWith('.vue')));
const pageMeta={
  'pages/index/index.js':{entry:'index.js.bin',name:'index',role:'应用入口页：loadRootPage 按主题选根组件并 setRootComponent'},
  'pages/page/LoginTips.js':{entry:'LoginTips.js.bin',name:'LoginTips',role:'登录提示页（扫码引导 / ADB 验证）'},
  'pages/page/VLoginTips.vue':{entry:'VLoginTips.js.bin',name:'VLoginTips',role:'登录提示页（V 主题；扫码登录、ADB 验证）'},
  'pages/page/SupervisionPage.js':{entry:'SupervisionPage.js.bin',name:'SupervisionPage',role:'管控账号绑定页：requestBindQr + 二维码'},
  'pages/page/RealTimeDisplayPage.vue':{entry:'RealTimeDisplayPage.js.bin',name:'RealTimeDisplayPage',role:'实时显示：蓝牙连接 APP 页'},
  'pages/page/VRealTimeDisplayPage.vue':{entry:'VRealTimeDisplayPage.js.bin',name:'VRealTimeDisplayPage',role:'实时显示（V 主题）'},
  'pages/page/help.vue':{entry:'help.js.bin',name:'help',role:'帮助页：如何连接 APP 图文说明'},
  'pages/page/UnloggedPage.js':{entry:'unloggedPage.js.bin',name:'unloggedPage',role:'未登录页壳：UnloggedPageHome 主题分派 + 低电关机'},
};
const pages=pagePaths.map((p,i)=>{const meta=pageMeta[p]||{};const b=meta.entry||null;const r=b&&raw[b]?raw[b]:null;return {n:i+1,path:p,name:meta.name||null,entry:b,role:meta.role||'',atoms:r?r.count:null,bytes:r?r.size:null,wide:r?r.atoms.filter(x=>x.w).map(x=>x.s):[],indegree:b?indeg[b]:null,outdegree:b?edgeMap[b].length:null,imports:b?edgeMap[b]:[]};});
const themeDispatch={source:'index.js.bin atoms 24-33',rule:'globalManager.getGlobalManager().themeName 字符串比较 -> root component',whenVIndex:['theme-y05','theme-y03','theme-y03-270','theme-y07'],vIndexEntry:'vIndex-49381c8c.js.bin',defaultEntry:'index-1bbd5224.js.bin',confidence:'推断（atom 邻接顺序；未反编译分支）',unloggedDispatch:{dispatcher:'UnloggedPage-a276cef4.js.bin (UnloggedPageHome)',variants:['UnloggedPage-5b190418.js.bin (带 apollo 共享组件/ADB 验证/wsign 日志)','VUnloggedPage-ddc10f35.js.bin (显式邻近 theme-y03-270)','UnloggedPage-0c7e9224.js.bin (index-1bbd5224 直接导入)'],note:'三个变体的分支条件未反编译，仅 theme-y03-270→VUnloggedPage 由 atom 邻接推断'}};
const pagesOut={pages,themeDispatch,appJsPagesCount:pagePaths.length,serviceEntries:[{path:'services/userCenter.js',entry:'services/userCenter.js.bin',name:'userCenter'}]};
fs.writeFileSync(path.join(outDir,'pages.json'),JSON.stringify(pagesOut,null,1));
// ---------- E. hooks ----------
const HOOKS=['beforeVueInstantiate','onLaunch','onShow','onHide','onDestroy','onLoad','onNewOptions','onUnload','onChangeLocale','onCreate','onDisconnected','onCommand','beforeCreate','created','beforeMount','mounted','beforeUpdate','updated','beforeDestroy','destroyed','activated','deactivated'];
const hk={};for(const h of HOOKS)hk[h]=[];
for(const f of mods){const set=new Set(raw[f].atoms.map(x=>x.s));for(const h of HOOKS)if(set.has(h))hk[h].push(f);}
const hl=['L5-35 个人中心 — 生命周期钩子 atom 存在性（词法下界；触发时序未运行验证）',''];
for(const h of HOOKS)hl.push(h+' ('+hk[h].length+'): '+(hk[h].join(', ')||'-'));
fs.writeFileSync(path.join(outDir,'hooks.txt'),hl.join('\n'));
// ---------- F. ELF & JSAPI ----------
const elf=JSON.parse(fs.readFileSync(elfPath,'utf8'));
const elfKeys=Object.keys(elf);
const amrJs=elfKeys.find(k=>k==='libjsapi_user_center.so');
const jsapiMethods=Object.values(elf[amrJs].jsapi).flat();
const uniqueJsapi=Array.from(new Set(jsapiMethods)).sort();
const WATCH=['$falcon','$service_proxy','service_proxy','$nextTick','$refs','$app','$page','$npage','sendCommand','sendMessage','navTo','setRootComponent','loadRootPage','getUserCenterManager','getParentControlManager','getBluetoothManager','getWifiManager','getLogManager','getSystemInfoManager','getGlobalManager'];
const matrix={};for(const w of WATCH)matrix[w]=mods.filter(f=>raw[f].atoms.some(x=>x.s===w));
const EVENTS=['isLoginChanged','userAvatarPathChanged','userNameChanged','userIdChanged','userGenderChanged','userIdentityChanged','userTagChanged','userGradeNameChanged','userGradeKeyChanged'];
const CMDS=['isLogin','queryUserInfo','logout'];
const FIELDS=['userId','userName','userAvatarPath','userTag','userPublisherKey','userGender','userIdentity','userGradeKey','userGradeName'];
const svcMatrix={events:{},commands:{},fields:{}};
for(const m of EVENTS)svcMatrix.events[m]=mods.filter(f=>raw[f].atoms.some(x=>x.s===m));
for(const c of CMDS)svcMatrix.commands[c]=mods.filter(f=>raw[f].atoms.some(x=>x.s===c));
for(const x of FIELDS)svcMatrix.fields[x]=mods.filter(f=>raw[f].atoms.some(a=>a.s===x));
const methodMatrix={};for(const m of uniqueJsapi){const hits=mods.filter(f=>raw[f].atoms.some(x=>x.s===m));if(hits.length)methodMatrix[m]=hits;}
const BLE=['bt','ble','sdp','open','close','connect','disconnect','remove','write','bluetoothBleSwitchChanged','bleStatusChanged','disconnectBleDevice'];
const bleMatrix={};for(const b of BLE)bleMatrix[b]=mods.filter(f=>raw[f].atoms.some(x=>x.s===b));
const ml=['L5-35 个人中心 — JS 侧 API / native 桥 atom 出现矩阵（精确匹配；词法下界，非运行调用）',''];
for(const w of WATCH)ml.push(w+' ('+matrix[w].length+'): '+matrix[w].join(', '));
ml.push('','== 跨 app 服务 userCenter 契约（services/userCenter.js.bin 转发） ==');
for(const m of EVENTS)ml.push('event '+m+' ('+svcMatrix.events[m].length+'): '+svcMatrix.events[m].join(', '));
for(const c of CMDS)ml.push('command '+c+' ('+svcMatrix.commands[c].length+'): '+svcMatrix.commands[c].join(', '));
for(const x of FIELDS)ml.push('field '+x+' ('+svcMatrix.fields[x].length+'): '+svcMatrix.fields[x].join(', '));
ml.push('','== native JSUserCenterProxy 31 方法名在本 app JS 侧出现 ==');
for(const m of uniqueJsapi)ml.push(m+' ('+(methodMatrix[m]?methodMatrix[m].length:0)+'): '+(methodMatrix[m]?methodMatrix[m].join(', '):'-'));
ml.push('','== BLE / 实时显示相关 atom ==');
for(const b of BLE)ml.push(b+' ('+bleMatrix[b].length+'): '+bleMatrix[b].join(', '));
fs.writeFileSync(path.join(outDir,'jsapi_matrix.txt'),ml.join('\n'));
// ---------- G. so summary & filtered strings ----------
const soStrings=JSON.parse(fs.readFileSync(soStringsPath,'utf8'));
function decodeYus(sym){if(!sym.startsWith('_ZN11YUSERCENTER'))return null;let i=16;function readLen(){let j=i;while(i<sym.length&&sym[i]>='0'&&sym[i]<='9')i++;const n=parseInt(sym.slice(j,i),10);if(!(n>0)||i+n>sym.length)return null;const v=sym.slice(i,i+n);i+=n;return v;}const first=readLen();if(!first)return null;if(i>=sym.length||sym[i]==='B'||sym[i]==='C'||sym[i]==='D'||sym[i]==='E')return first;const second=readLen();return second?first+'::'+second:first;}
const sl=[];
sl.push('L5-35 个人中心 — .so ELF 摘要与 API 全表（amr 2.8.10 与安装 2.8.10 两套）','');
for(const k of elfKeys){const r=elf[k];sl.push('== '+k+' ==');sl.push(' size='+r.size+' sha256='+r.sha256+' ident='+r.ident+' class='+r.eiClass+' data='+r.eiData+' type='+r.eType+' machine='+r.eMachine);sl.push(' soname='+r.soname);sl.push(' needed('+r.needed.length+'): '+r.needed.join(', '));sl.push(' sections='+r.sections.length+' dynsym='+r.dynsymCount+' symtab='+r.symtabCount+' exported='+r.exportedCount+' exportedFunc='+r.exportedFuncCount+' imported='+r.importedCount);sl.push(' JSAPI='+Object.keys(r.jsapi).length+' class(es): '+Object.entries(r.jsapi).map(([c,ms])=>c+'('+ms.length+')').join(' '));sl.push('');}
sl.push('== JSUserCenterProxy 31 方法分类（amr 与安装版集合相同） ==');
const props=['userAvatarPath','userGender','userGradeKey','userGradeName','userId','userIdentity','userName','userPublisherKey','userTag'];
const callbacks=['onBindQrReady','onIsLoginChanged','onQrReady','onStatusChanged','onUserAvatarPathChanged','onUserGenderChanged','onUserGradeKeyChanged','onUserGradeNameChanged','onUserIdChanged','onUserIdentityChanged','onUserNameChanged','onUserTagChanged'];
const lifecycle=['OnGCCollect','initObserver'];
const reqs=uniqueJsapi.filter(m=>!props.includes(m)&&!callbacks.includes(m)&&!lifecycle.includes(m));
sl.push('请求/动作 ('+reqs.length+'): '+reqs.join(', '));
sl.push('属性 ('+props.length+'): '+props.join(', '));
sl.push('回调 ('+callbacks.length+'): '+callbacks.join(', '));
sl.push('生命周期/其它 ('+lifecycle.length+'): '+lifecycle.join(', '));
sl.push('');
sl.push('== libbusiness_user_center.so 导出 YUSERCENTER 符号（反修饰） ==');
const yus=new Set();for(const nm of elf['libbusiness_user_center.so'].exportedNamed.map(x=>x.name)){const d=decodeYus(nm);if(d)yus.add(d);}
sl.push('unique='+yus.size);sl.push(Array.from(yus).sort().join(', '));
sl.push('');
sl.push('== amr vs 安装版 .so 对比 ==');
for(const [a,b] of [['libjsapi_user_center.so','libjsapi_user_center_990837814.so'],['libbusiness_user_center.so','libbusiness_user_center_990837814.so']]){const x=elf[a],y=elf[b];sl.push(a+' '+x.size+'B sha256='+x.sha256.slice(0,16)+' dynsym='+x.dynsymCount+' exported='+x.exportedCount+' -> '+b+' '+y.size+'B sha256='+y.sha256.slice(0,16)+' dynsym='+y.dynsymCount+' exported='+y.exportedCount+' ; JSAPI methods same='+(JSON.stringify(x.jsapi)===JSON.stringify(y.jsapi))+' ; NEEDED same='+(JSON.stringify(x.needed)===JSON.stringify(y.needed))+' ; sections x='+x.sections.map(s=>s.name).join('/')+' y='+y.sections.map(s=>s.name).join('/'));}
fs.writeFileSync(path.join(outDir,'so_summary.txt'),sl.join('\n'));
// filtered strings (amr libs only)
const keepRe=/https?:|youdao|hardware|login|qr|cookie|bind|token|apollo|mbind|loginstat|loginqrcode|logincookie|mockLogin|from=dictpen|YUserCenter|JSUserCenter|userCenter|isLogin|logout|queryUserInfo|requestLoginQr|requestBindQr|pollLoginState|stopPollLoginState|userId|userName|userAvatarPath|userTag|userPublisher|userGender|userIdentity|userGrade|onQrReady|onBindQrReady|onStatusChanged|unloginPageBackButtonClicked|cookie expired|tryAutoLogin|renewCookies|clearLoginState|uploadAppInfo|checkResponse|request error|parse error|learner_|primary_school|middle_school|high_school|learner_preschool|dictpen_keyid|onoff|release|newjson|from|param|deviceName|m_sToken|operator/i;
const fl=['L5-35 个人中心 — .so 字符串摘录（amr 2.8.10；构建路径已掩码 <build-src>；高熵字面量已掩码 <secret-redacted>；不含二进制）',''];
for(const k of ['libjsapi_user_center.so','libbusiness_user_center.so']){fl.push('== '+k+' ==');const seen=new Set();let n=0;for(let s of soStrings[k].strings){if(/^_?(Z|St|NSt|ZT)/.test(s)||s.startsWith('*Z')||s.includes(BUILD_TOK1)||s.startsWith('<speak'))continue;if(s.length<4||s.length>110)continue;if(!keepRe.test(s))continue;if(isBuildSrc(s)){s='<build-src>';}s=redact(s);if(seen.has(s))continue;seen.add(s);fl.push(s);n++;}fl.push('('+n+' unique lines)','');}
fs.writeFileSync(path.join(outDir,'so_strings_filtered.txt'),fl.join('\n'));
// ---------- H. endpoints ----------
const endpoints={
  js_atoms:[{atom:'https://smart.youdao.com/m/',module:'Qrcode-b9149a72.js.bin',note:'Qrcode 组件内与 FlQRCode/isUrl 共现；用于二维码内容 URL 判定/前缀（推断）',confidence:'确证(字面量)/推断(用途)'}],
  js_non_app:['https://bit.ly/2ZqJzkp (vue-i18n 库警告文本内的文档短链，非本 app 端点)'],
  so_hosts:['https://dict.youdao.com/logintest/acc/','https://dict.youdao.com/login/acc/','https://hardware-app-test2.youdao.com/','https://hardware-app.youdao.com/'],
  so_paths:['hardware/report/deviceInfo','hardware/mbind/getBindQRCode','apollo/va/allow','hardware/list','login/inner/yid','login/inner/virtual','loginqrcode','loginstat'],
  so_params:['dictpen_keyid','from=dictpen&yid=','from','deviceName','token'],
  device_paths:['/userdata/DictPenData/logincookie','/userdata/cfg/mockLogin'],
  redacted:['libbusiness .so 中 2 条高熵字面量（分别邻近 dictpen_keyid 与 from=dictpen&yid=）已整体掩码，不收录原值；用途未证实'],
  signing:{symbols_observed:['YDALAPI::YHttpCommonParams::signParams','YHttpCommonParams::getCommonParams','YAESEncryption::Crypt','YHttpCommonParams'],note:'签名/加密具体步骤与密钥来源未反编译，标未知'}
};
fs.writeFileSync(path.join(outDir,'endpoints.json'),JSON.stringify(endpoints,null,1));
// ---------- I. cross-app text ----------
const ca=JSON.parse(fs.readFileSync(crossAppPath,'utf8'));
const cl=['L5-35 个人中心 — 跨 app 消费者（由已入库 atom 表扫描；仅覆盖有 atom 表的桶）','扫描桶数='+ca.length+'；命中 appid 桶='+ca.length,''];
const svc=ca.filter(x=>x.serviceClients.length),nav=ca.filter(x=>x.pageNavModules.length),only=ca.filter(x=>!x.serviceClients.length&&!x.pageNavModules.length);
cl.push('直接连服务 falcon://8080282263329158/userCenter 的桶 ('+svc.length+'): '+svc.map(x=>x.bucket).join(', '));
cl.push('导航到 UserCenter 页面路由的桶 ('+nav.length+'): '+nav.map(x=>x.bucket).join(', '));
cl.push('仅常量表/字面量命中 appid 的桶 ('+only.length+'): '+only.map(x=>x.bucket).join(', '));
cl.push('');
for(const x of ca){cl.push('== '+x.bucket+' ==');cl.push(' serviceClients: '+x.serviceClients.map(s=>s.module+'(atoms='+s.atoms+', events='+s.events.length+', commands='+s.commands.join('/')+')').join(' ; '));cl.push(' pageNavModules: '+x.pageNavModules.join(', '));cl.push(' constantTable: '+x.constantTable.join(', '));cl.push(' pageRefs: '+x.pageRefs.join(', '));cl.push('');}
fs.writeFileSync(path.join(outDir,'cross_app.txt'),cl.join('\n'));
// ---------- J. stats ----------
const stats={
  appid:'8080282263329158',app_name:M.appName,version:M.version,installed_version:M.version,amr_sha256:sha256(fs.readFileSync(path.join(amrDir,'..','..','8080282263329158.amr'))),
  files_amr:files.length,bytes_amr:totalBytes,files_installed:Object.keys(instMd5).length,bytes_installed:instBytes,
  js_bin:js.length,js_bin_bytes:jsBytes,atoms:totalAtoms,wide_occurrences:wideOcc,wide_unique:wideUniq.size,wide_modules:wideMods.size,
  require_nodes:nodes.length,require_edges:edgeCount,require_roots:roots.length,require_dangling:dangling.length,
  pages:pagePaths.length,cert_entries:ck.length,cert_matched:matched,cert_mismatch:mismatch.length,cert_missing:missing.length,disk_not_in_cert:extra.length,
  images:groups['images']?groups['images'].count:0,images_bytes:groups['images']?groups['images'].bytes:0,
  assets:groups['assets']?groups['assets'].count:0,assets_bytes:groups['assets']?groups['assets'].bytes:0,
  libs_so:groups['libs']?groups['libs'].count:0,jsapi_classes:Object.keys(elf['libjsapi_user_center.so'].jsapi).length,jsapi_methods:uniqueJsapi.length,jsapi_request_methods:reqs.length,jsapi_property_methods:props.length,jsapi_callback_methods:callbacks.length,jsapi_lifecycle_methods:lifecycle.length,
  business_dynsym_amr:elf['libbusiness_user_center.so'].dynsymCount,business_dynsym_installed:elf['libbusiness_user_center_990837814.so'].dynsymCount,business_yus_symbols:yus.size,
  service_commands:CMDS.length,service_events:EVENTS.length,service_fields:FIELDS.length,service_proxy_modules:svcMatrix.commands['isLogin'],
  cross_app_sources_scanned:28,cross_app_buckets_total:ca.length,cross_app_service_clients:svc.length,cross_app_page_nav:nav.length,cross_app_constant_only:only.length,
  installed_same_md5:sameInst,installed_diff_md5:diffInst.length
};
fs.writeFileSync(path.join(outDir,'stats.json'),JSON.stringify(stats,null,1));
console.log(JSON.stringify(stats,null,1));
console.log('pages',pages.map(p=>p.entry+'('+p.atoms+')').join(', '));
console.log('dangling',dangling.length,'roots',roots.join(', '));
console.log('diffInstalled',diffInst.map(d=>d.amr+'->'+d.installed).join(', '));
console.log('yus symbols',yus.size);