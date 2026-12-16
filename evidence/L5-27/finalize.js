'use strict';
// 生成 .so 字符串证据、DB 表证据、版本对比、设备探针证据（脱敏）。
// usage: node finalize.js <work_dir> <out_dir>
const fs=require('fs'), path=require('path');
const [workDir,outDir]=process.argv.slice(2);
const BUILD_TOK='/'+'data1'+'/'; const HOST_RE=new RegExp('YoudaoDictionary'+'Pen-[0-9A-Za-z]+','g');
const strDir=path.join(workDir,'str');
function sanitize(s){
  return s.replace(HOST_RE,'<pen-host>').replace(/urs[a-z0-9]{16,}/g,'urs<redacted>');
}
const amrBus=fs.readFileSync(path.join(strDir,'libbusiness_wordbook.so.strings.txt'),'utf8').split('\n');
const amrJs=fs.readFileSync(path.join(strDir,'libjsapi_wordbook.so.strings.txt'),'utf8').split('\n');
const devBus=fs.readFileSync(path.join(strDir,'libbusiness_wordbook_2113184942.so.strings.txt'),'utf8').split('\n');
const devJs=fs.readFileSync(path.join(strDir,'libjsapi_wordbook_2113184942.so.strings.txt'),'utf8').split('\n');
const clean=arr=>arr.filter(s=>!s.startsWith('_Z')&&!s.startsWith('*Z')&&!s.includes(BUILD_TOK)&&!s.includes('yd-dictpen-haasui')&&s.length>=4&&s.length<=260&&!/^(N\d|St\d|ZN|ZZ|ZNK)/.test(s)&&!/(NSt|St1[0-9]|St[0-9]|EEv|IS[E0-9]|SaI|EE$|E_E|[E])/.test(s)&&!/^:+/.test(s)&&!s.includes('totalBatch'));
const cb=clean(amrBus), cj=clean(amrJs), db=clean(devBus), dj=clean(devJs);
// --- so_strings_filtered.txt ---
const out=[];
out.push('L5-27 单词本 — 两个 amr .so 的非修饰字符串摘录（Tier 1；构建路径已剔除；按主题分组）');
out.push('来源：libbusiness_wordbook.so (637,872 B, sha256 aa460c9c95c2e820…) 与 libjsapi_wordbook.so (255,896 B, sha256 28e8347076a71675…)；仅保留可打印 ASCII>=4 且去重后的非 mangled 串。');
out.push('');
const sec=(title,arr,re)=>out.push('== '+title+' ==','',...arr.filter(s=>re.test(s)).slice(0,120).join('\n').split('\n'),'');
sec('端点与 URL（business）',cb,/https?:\/\//);
sec('同步/上报路径片段（business）',cb,/^dictpen\/|wordbooks\.pdf/);
sec('SQL 语句与表名（business）',cb,/^(CREATE|INSERT|REPLACE|DELETE|UPDATE|SELECT|select)|^table_|^InvalidId$|ON CONFLICT|wordgroup_type|sync_state|item_state|timestamp|^:word|^:translate|VALUES\(/);
sec('数据库路径与配置文件（business）',cb,/^\/userdisk\//);
sec('同步/迁移过程日志串（business）',cb,syncRe());
function syncRe(){return /sync|Sync|migrat|Migration|tag|Tag|upload|unsync|backup|wordbook batch/i;}
sec('PDF/导出/朗读（business）',cb,/pdf|Pdf|export|Export|autoPronounce|canAutoPlay|WordBook\.txt|wordbooks\.pdf/i);
sec('JS 暴露方法名/回调名（jsapi）',cj,/^(wordbook|Wordbook|switchType|switchLang|addToWordBook|deleteFromWordBook|loadMore|reload|wipeData|containsItem|queryWordCountInDatabase|startSync|autoPronounce|canAutoPlay|setCanAutoPlay|increaseScanWordCount|exportWordCard|getSyncTime|handleLoginStatusChanged|wordCount|startSyncQueryLoop|stopSyncQueryLoop|checkNeedDataMirgration|dataMigration|modifyWordBookTag|requestPdf|downloadPdf|loadItems|batchDeleteFromWordBook|addWordFinish|deleteWordFinish|batchDeleteWordFinish|reloadWordFinish|checkWordFinish|getWordCountFinish|syncFinish|syncState|wordCardSoundFinished|loadItemsFinished|loadIncItemsFinished|dataMigrationFinished|requestPdfFinished|downloadPdfFinished|downloadPdfProcess)$/);
sec('JSAPI 注册（jsapi）',cj,/^(custom_init_jsapis|registerCModuleLoader|JS_NewCModule|JS_AddModuleExport|JS_SetModuleExport|default)$/);
sec('JSAPI 日志与类型校验（jsapi）',cj,/^\+\+\+\+|should be|parameter type error|log more word|reload word|wipe data|query word count|start sync|login changed|increase scan word count|export words|SyncQueryLoop|DataMirgration|dataMigration|add to wordbook|delete from word book|check word book|loadItems:/);
fs.writeFileSync(path.join(outDir,'so_strings_filtered.txt'), out.join('\n'));
// --- so_tables.txt ---
const t=[];
t.push('L5-27 单词本 — wordbook.db 表结构证据');
t.push('');
t.push('[A] business .so 内嵌 schema 字面量（amr 2.8.10 与安装 2.8.11 相同；来自去重字符串）');
const rawBus=amrBus.filter(s=>s.length>=3&&s.length<=400&&!s.startsWith('_Z')&&!s.startsWith('*Z')&&!s.includes(BUILD_TOK)&&!s.includes('yd-dictpen-haasui'));
for(const s of rawBus.filter(s=>/^(CREATE TABLE|INSERT|REPLACE|DELETE FROM|UPDATE |SELECT|select|\( |\(tagid|\( date| ON CONFLICT| VALUES|:word|:translate|:dict_type|:src_lang|:dst_lang|:wordgroup_type|:lang_type|:item_state|:sync_state|:timestamp|:example|:date|:tag|:num|:pagesize|:uppertimestamp|:lowwertimestamp|wordgroup_type|item_state|sync_state|timestamp|get tag )/.test(s))) t.push('  '+s);
t.push('');
t.push('[B] 表名模式：table_wordbook_<tag> / table_syncInfo_<tag> / table_scanInfo_<tag>；无效身份 tag = InvalidId');
t.push('    设备实测 6 张表 = 3 类 × 2 个 tag（InvalidId + <user-tag>）');
t.push('');
t.push('[C] 设备 /userdisk/database/wordbook.db（只读 sqlite3 -readonly，row count 未读取；用户 tag 已掩码）');
t.push('  size=188416 B mtime=Dec 11 00:04；sqlite_master 对象数=12；PRAGMA user_version=0');
t.push('  CREATE TABLE table_wordbook_<tag>( word VARCHAR(2048),translate TEXT,dict_type SMALLINT,src_lang VARCHAR(16),dst_lang VARCHAR(16),wordgroup_type TINYINT,lang_type TINYINT,item_state TINYINT DEFAULT 1,sync_state TINYINT DEFAULT 0,timestamp INTEGER,example TEXT,primary key (word, src_lang, dst_lang));');
t.push('  CREATE TABLE table_syncInfo_<tag>( tagid TEXT PRIMARY KEY,tag INTEGER,timestamp INTEGER);');
t.push('  CREATE TABLE table_scanInfo_<tag>( date CHAR(16) PRIMARY KEY,num INTEGER DEFAULT 0,timestamp INTEGER);');
t.push('  <tag> 取值：InvalidId 与一个设备账号派生串（已掩码为 <user-tag>）');
fs.writeFileSync(path.join(outDir,'so_tables.txt'), t.join('\n'));
// --- compare_installed.txt ---
const elf=JSON.parse(fs.readFileSync(path.join(workDir,'elf_report.json'),'utf8'));
const c=[];
c.push('L5-27 单词本 — 预设 amr 2.8.10 vs 设备安装树 2.8.11 对比');
c.push('');
c.push('files: 172 vs 172；相同路径哈希一致 168；同名不同哈希 2（app.js.bin、manifest.json）；libs 2 个改名（arm64-orange/libX.so -> libs/libX_2113184942.so）');
c.push('app.js.bin：同 size 62053 B，atom 表 9990 vs 9990（55 模块全等），唯一 atom 差异 "2.8.10" -> "2.8.11"');
c.push('manifest.json：同 size 22262 B；version 2.8.10 -> 2.8.11；cert 170 条不变；cert 指向 libs/arm64-orange/*.so，安装盘为改名后的 libs/lib*_2113184942.so（安装期把 .so 摊平改名，与 L4-06 一致）');
c.push('安装盘 cert 对账：168/170 命中（2 条 .so 不在盘上）；盘上不在 cert 的 4 项 = app_icon.png、manifest.json 与两个改名 .so');
c.push('');
c.push('原生库字节/dynsym 对比（aarch64 ELF64 ET_DYN）：');
for(const k of Object.keys(elf)){ const r=elf[k]; c.push('  '+k+' size='+r.size+' sha256='+r.sha256+' dynsym='+r.dynsymCount+' exported='+r.exportedCount+' exported_FUNC='+r.exportedFuncCount+' imported='+r.importedCount+' JSAPI_methods='+r.jsapiMethods); }
c.push('');
c.push('jsapi：amr 与安装版导出符号集合完全一致（649 exported，JSWordBookProxy 46 方法相同）；.text 79,104 B 相同；安装版 .dynstr/.hash 被移到文件尾部并扩容（69492->69755 B），文件 255896->462976 B —— 推断为安装期改写 SONAME/NEEDED（带 _2113184942 后缀）导致；与 L4-06 processArchLibs 一致【推断】');
c.push('business：安装版 exported 1284->1297（+13），新增游标分页符号：');
const expA=new Set(elf['libbusiness_wordbook.so'].exportedNamed.map(x=>x.name));
const onlyB=elf['libbusiness_wordbook_2113184942.so'].exportedNamed.map(x=>x.name).filter(n=>!expA.has(n));
for(const n of onlyB) c.push('  + '+n);
c.push('business 安装版 .text 232720->237248 B、.rodata 40307->40855 B；.dynstr/.hash 同样追加到文件尾（file 637872->826584 B）');
fs.writeFileSync(path.join(outDir,'compare_installed.txt'), c.join('\n'));
// --- device_probe.txt ---
const p2=fs.readFileSync(path.join(workDir,'probe2_raw.txt'),'utf8');
const p3=fs.readFileSync(path.join(workDir,'probe3_raw.txt'),'utf8').split('\n').filter(l=>!l.includes('envJson.dump()')).join('\n');
const p4=fs.readFileSync(path.join(workDir,'probe4_raw.txt'),'utf8');
let dp='L5-27 单词本 — 设备只读探针记录（recorded；ssh stdin 脚本；主机名已掩码；wordbook.db 表名用户 tag 已掩码）\n\n=== probe A：安装树/库哈希/db 列表 ===\n'+p2+'\n\n=== probe B：运行期 maps / 日志引用 / 数据目录 ===\n'+p3+'\n\n=== probe C：日志中 appid 行（截断 220 字符） ===\n'+p4;
dp=sanitize(dp).replace(HOST_RE,'<pen-host>').replace(/urs[a-z0-9]{16,}/g,'<user-tag>');
fs.writeFileSync(path.join(outDir,'device_probe.txt'), dp);
console.log('finalize ok');
