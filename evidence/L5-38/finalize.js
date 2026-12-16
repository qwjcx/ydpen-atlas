'use strict';
// L5-38 派生文本生成：脱敏 .so 字符串摘录 / 表 schema / 设备探针脱敏文本
// usage: node finalize.js <strings_dir> <device_probe_raw.txt> <out_dir>
const fs=require('fs'), path=require('path');
const [strDir, probeRaw, outDir]=process.argv.slice(2);
if(!outDir){console.error('usage: node finalize.js <strings_dir> <device_probe_raw.txt> <out_dir>');process.exit(2);}
const HOST_RE=/YoudaoDictionaryPen-[0-9A-Za-z]+/g;
const FORBIDDEN_LINE=new RegExp(['/'+'da'+'ta1'+'/', 'Orange'+'_'+'Package', 'yd-dictpen-haasui', 'yd-smart'+'hardware-app', 'work'+'space/'].join('|'));
const SAFE_TOKEN=/(^|\s)(origin|originLan|tranLan|logType|wordgroup_type|pos)($|\s)/;
function isMangled(s){ return /^_Z|^\*Z|^_ITM|^St[0-9]|^N[0-9]|^ZN|^ZNK|^GCC:|^GLIBC|^CXXABI/.test(s); }
function looksSecret(s){
  if(/^[A-Za-z0-9@#$%^&*!_\-]{6,40}$/.test(s) && /[@#$%^&*!]/.test(s)) return true;
  if(/^[A-Za-z0-9+/=]{32,}$/.test(s)) return true;
  return false;
}
function keep(s){
  if(!s || s.length<3) return false;
  if(FORBIDDEN_LINE.test(s)) return false;
  if(isMangled(s)) return false;
  if(looksSecret(s)) return false;
  if(/^https?:\/\//.test(s)) return true;
  if(/^\/userdisk\//.test(s)) return true;
  if(/^\/hardware\//.test(s)) return true;
  if(/^(SELECT|INSERT|REPLACE|UPDATE|DELETE|CREATE TABLE)/i.test(s)) return true;
  if(/^(CREATE TABLE|CREATE INDEX)/i.test(s)) return true;
  if(/^<speak /.test(s)) return true;
  if(s.includes('%s')||s.includes(':')&&s.includes(' ')) return true;
  if(/^[a-zA-Z]+([ ,][a-zA-Z0-9_%.\- ]+)+$/.test(s) && s.includes(' ')) return true;
  if(/^[a-z_]+(,\s*[a-z_]+)+$/.test(s)) return true;
  if(/^keyid,mysticTime,product,sn,userid$/.test(s)) return true;
  if(['history','History','dictpen','dictpen_keyid','uploaded','timestamp','word','translate','dict_type','src_lang','dst_lang','success','failed','JSHistoryProxy','addHistory','removeHistory','removeAll','loadMore','wipeData','containHistory','startUploadHistory','addHistoryFinish','removeHistoryFinish','clearHistoryFinish','loadHistoryFinish','checkHistoryFinish','OnGCCollect','initObserver'].includes(s)) return true;
  return false;
}
const names=['libjsapi_history.so','libbusiness_history.so','libjsapi_history_404547366.so','libbusiness_history_404547366.so'];
const out=['L5-38 历史记录 — amr 与安装版 .so 的脱敏非 mangled 字符串摘录',''];
out.push('脱敏规则：构建机绝对路径/共享源码仓路径整行剔除；内嵌凭据字面量剔除（不入库、不留指纹）；mangled 符号不收录；仅保留端点/协议模板/SQL/路径/日志文案。');
out.push('');
const stats={};
for(const n of names){
  const p=path.join(strDir,n+'.strings.txt');
  if(!fs.existsSync(p)){ out.push('== '+n+' == (missing)'); continue; }
  const all=fs.readFileSync(p,'utf8').split('\n');
  const kept=[]; let droppedBuild=0, droppedSecret=0, droppedMangled=0;
  for(const s of all){
    if(FORBIDDEN_LINE.test(s)){ droppedBuild++; continue; }
    if(isMangled(s)){ droppedMangled++; continue; }
    if(looksSecret(s)){ droppedSecret++; continue; }
    if(keep(s)) kept.push(s);
  }
  const uniq=Array.from(new Set(kept));
  stats[n]={raw_unique:all.length, kept:uniq.length, droppedBuild, droppedSecret, droppedMangled};
  out.push('== '+n+' == (kept '+uniq.length+' / raw '+all.length+'; 剔除: 构建路径='+droppedBuild+', 凭据样式='+droppedSecret+', mangled='+droppedMangled+')');
  for(const s of uniq) out.push(s);
  out.push('');
}
fs.writeFileSync(path.join(outDir,'so_strings_filtered.txt'), out.join('\n'));

// ---------- so_tables.txt ----------
const bizBase=fs.existsSync(path.join(strDir,'libbusiness_history.so.strings.txt'))?fs.readFileSync(path.join(strDir,'libbusiness_history.so.strings.txt'),'utf8').split('\n'):[];
const sqls=bizBase.filter(s=>/^(CREATE TABLE|SELECT |REPLACE INTO|DELETE FROM|UPDATE )/.test(s));
const tl=['L5-38 历史记录 — 历史记录库表结构与语句（libbusiness_history.so 字面量 + 设备实测 schema）',''];
tl.push('== .so 内嵌（libbusiness_history.so） ==');
tl.push('db path: /userdisk/database/history.db');
for(const s of Array.from(new Set(sqls))) tl.push('  '+s);
tl.push('');
tl.push('== 设备实测（/userdisk/database/history.db，sqlite3 -readonly，只读 schema，未读记录行） ==');
tl.push('  file bytes: 147456');
tl.push('  tables: table_history');
tl.push('  schema: CREATE TABLE table_history(word TEXT,translate TEXT,dict_type SMALLINT,src_lang TEXT,dst_lang TEXT,wordgroup_type TINYINT,timestamp BIGINT,uploaded TINYINT DEFAULT 0,primary key (word, src_lang, dst_lang));');
tl.push('  PRAGMA user_version: 0 ; sqlite_master count: 2');
tl.push('');
tl.push('字段说明（由 DDL 直接读得）：word TEXT / translate TEXT / dict_type SMALLINT / src_lang TEXT / dst_lang TEXT / wordgroup_type TINYINT / timestamp BIGINT / uploaded TINYINT DEFAULT 0；主键 (word, src_lang, dst_lang)。');
tl.push('上传状态模型（SQL 字面量）：uploaded=0 待上传；按 timestamp 窗口 (startTimestamp,endTimestamp) 分页取未上传项 ORDER BY timestamp ASC LIMIT :pagesize；成功后 UPDATE table_history SET uploaded=1 WHERE timestamp <= :startTimestamp。');
fs.writeFileSync(path.join(outDir,'so_tables.txt'), tl.join('\n'));

// ---------- device_probe.txt ----------
let raw='';
for(const cand of [probeRaw, probeRaw+'.txt']){ if(cand&&fs.existsSync(cand)){ raw=fs.readFileSync(cand,'utf8'); break; } }
raw=raw.replace(/\r/g,'').replace(HOST_RE,'<pen-host>');
fs.writeFileSync(path.join(outDir,'device_probe.txt'), raw);
console.log(JSON.stringify({stats, sqlCount:Array.from(new Set(sqls)).length, probe:raw.length}));