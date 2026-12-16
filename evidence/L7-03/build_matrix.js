// L7-03: build per-library switch matrix from switch_hits.json (Tier 1 scan output)
// App names come from docs/L5-00-应用通用框架.md §6.3 (38 apps) + lib-name inference for 6 extra amr.
const fs=require('fs'), path=require('path');
const NAMES={'8001649731775833':'网易云音乐','8001650599023931':'播放器','8001654057944134':'背单词','8001657101235091':'小语种翻译','8001657592345846':'应用商店','8001660789649766':'语文同步学','8001661999525016':'视频播放器','8001666679481944':'有道输入法','8001667273038889':'有道云盘','8001670668055425':'录音服务','8001671616562847':'家长管控','8001673244388308':'学习营','8001677746544702':'全科知识点','8001678699362882':'背诵','8001679380845889':'听写','8001684209830578':'查词问答','8001689142645268':'53中高考','8001699004677776':'AI拍照','8001707294117702':'小P老师','8001712908385557':'Hi Echo','8001730445555047':'数学同步学','8001732611320145':'新课标学习','8001733817189797':'语文写作','8001735023580768':'拍照朗读','8001736586947101':'Youdao OpenEar','8001788800000012':'小P控制台','8080212246010681':'单词本','8080212335092787':'英语同步学','8080212680903142':'英语写作','8080212693101341':'跟读','8080222501178405':'下拉菜单','8080232418330628':'听力精选','8080262605498742':'拼读','8080272425914438':'设置','8080282263329158':'个人中心','8080282888534774':'验证引导','8080292001695606':'喜马拉雅少儿','8080292157485624':'历史记录','8080252464522508':'lookup（库名推断）','8080222437664451':'dictpen_home（库名推断）','8001680085293935':'home_mode（库名推断）','8080272808953200':'未命名（无.so，库名推断）','8001680774523517':'aitutor（库名推断）','8080212483527402':'ai_reading（库名推断）'};
const raw=fs.readFileSync(path.join(__dirname,'switch_hits.json'),'utf8').replace(/^\uFEFF/,'');
const j=JSON.parse(raw);
const libs={};
function addLib(src,cat,val){
  let key, appid=null;
  if(src.startsWith('amr:')){ const rest=src.slice(4); const i=rest.indexOf('!'); appid=rest.slice(0,i); key=rest.slice(i+1); }
  else key=src.replace(/^rootfs:/,'');
  const l=libs[key]=libs[key]||{appid, env:new Set(), tokens:new Set(), urls:new Set(), corp:new Set()};
  l[cat].add(val);
}
for(const [k,v] of Object.entries(j.env_switches)) for(const s of v.sources) addLib(s,'env',k);
for(const [k,v] of Object.entries(j.tokens)) for(const s of v.sources) addLib(s,'tokens',k);
for(const [k,v] of Object.entries(j.test_urls)) for(const s of v.sources) addLib(s,'urls',k);
for(const [k,v] of Object.entries(j.corp_strings)) for(const s of v.sources) addLib(s,'corp',k);
const REL=/^USE_(TEST_URL|TEST_UVC|DEV_URL|MATH_BOOK_TEST_URL|ENTRANCE_EXAM|AI_BOOKCENTER|HARDWARE_|LISTENING_TEST|OFFLINE_BOOK|LOCAL_DATA|NO_CACHE|NOT_ONLINE_DATA|TEST_TRANS_URL)/;
const KEYTOK=new Set(['usingTestUrl','usingDevUrl','TestUrl','isUsingTestMode','TestMode','useTestHttp','testHttp','isCheckSign','shouldUseTestServer','interfaceTestServerMap','getMathBookTestUrl','TestServer','testUrl']);
const rows=[];
for(const [lib,l] of Object.entries(libs)){
  const env=[...l.env].filter(x=>REL.test(x)).sort();
  const tok=[...l.tokens].filter(x=>KEYTOK.has(x)).sort();
  const urls=[...l.urls].sort();
  const corp=[...l.corp].sort();
  if(!env.length && !tok.length && !urls.length && !corp.length) continue;
  rows.push({appid:l.appid, name:l.appid?(NAMES[l.appid]||('?'+l.appid)):'system', lib, env, tok, urls, corp});
}
rows.sort((a,b)=>(a.name+a.lib).localeCompare(b.name+b.lib));
const tsv=['appid\tapp\tlib_or_file\tenv_switches\ttokens\ttest_urls\tcorp'];
for(const r of rows) tsv.push([r.appid||'', r.name, r.lib, r.env.join(','), r.tok.join(','), r.urls.join(','), r.corp.join(',')].join('\t'));
fs.writeFileSync(path.join(__dirname,'switch_matrix.tsv'), tsv.join('\n')+'\n','utf8');
const allRelEnv=new Set(), appIds=new Set(), sysLibs=new Set();
for(const r of rows){ r.env.forEach(x=>allRelEnv.add(x)); if(r.appid) appIds.add(r.appid); else sysLibs.add(r.lib); }
const tokStats={}; for(const t of KEYTOK){ if(j.tokens[t]) tokStats[t]={files:j.tokens[t].count, sample:j.tokens[t].sources.slice(0,12)}; }
const summary={meta:j.meta, rows:rows.length, apps_with_hits:appIds.size, sys_libs_with_hits:sysLibs.size, relevant_env_names:allRelEnv.size, relevant_env_list:[...allRelEnv].sort(),
  token_stats:tokStats,
  test_url_count:Object.keys(j.test_urls).length, plain_http_count:Object.keys(j.plain_http_urls).length, corp_count:Object.keys(j.corp_strings).length,
  apps:Object.fromEntries([...appIds].sort().map(id=>[id,{name:NAMES[id]||'?', libs:rows.filter(r=>r.appid===id).map(r=>({lib:r.lib,env:r.env,tok:r.tok,urls:r.urls,corp:r.corp}))}])),
  sys_libs:[...sysLibs].sort().map(l=>{const r=rows.find(x=>x.lib===l); return {lib:l, env:r.env, tok:r.tok, urls:r.urls, corp:r.corp};})};
fs.writeFileSync(path.join(__dirname,'switch_matrix_summary.json'), JSON.stringify(summary,null,1),'utf8');
console.log('rows='+rows.length,'apps='+appIds.size,'syslibs='+sysLibs.size,'relEnv='+allRelEnv.size,'testUrls='+summary.test_url_count,'plainHttp='+summary.plain_http_count,'corp='+summary.corp_count);
console.log('TOKENS '+Object.entries(tokStats).map(([k,v])=>k+'='+v.files).join(' '));
for(const r of rows){ console.log([r.appid||'system', r.name, r.lib.split('/').pop(), r.env.length, r.tok.join('+'), r.urls.length, r.corp.join('+')].join(' | ')); }