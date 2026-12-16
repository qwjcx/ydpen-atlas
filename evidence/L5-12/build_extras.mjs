import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const A = path.join(HERE,'raw','a');
function leb(d,i){let v=0,sh=0;for(;;){const b=d[i++];v|=(b&0x7f)<<sh;if(!(b&0x80))break;sh+=7;}return [v,i];}
function getAll(d){let i=0;let r=leb(d,i);r=leb(d,r[1]);const cnt=r[0];i=r[1];const atoms=[];for(let k=0;k<cnt;k++){r=leb(d,i);const h=r[0];i=r[1];const ln=h>>1,w=h&1;if(w){atoms.push(d.slice(i,i+2*ln).toString('utf16le'));i+=2*ln;}else{atoms.push(d.toString('utf8',i,i+ln));i+=ln;}}return atoms;}
const c=getAll(fs.readFileSync(path.join(A,'Constant-80a0ddaa.js.bin')));
const pairs=[]; for(let i=0;i<c.length-1;i++){ if(/^\d{16}$/.test(c[i]) && /^[A-Za-z][\w-]*$/.test(c[i+1])) pairs.push({appid:c[i], name:c[i+1]}); }
const self=pairs.find(p=>p.appid==='8001673244388308');
fs.writeFileSync(path.join(HERE,'appid_constants.json'), JSON.stringify({source:'Constant-80a0ddaa.js.bin', count:pairs.length, self, pairs}, null, 1));

// sign-related defined symbols (names only; no key material)
const elf=JSON.parse(fs.readFileSync(path.join(HERE,'elf_report.json'),'utf8'));
const bkey=Object.keys(elf).find(k=>k.startsWith('libbusiness_'));
const signSyms=elf[bkey].defined_syms.filter(s=>s.type===2 && /sign|Sign|Secret|secret|checkResponse|toHex|escape/.test(s.name)).map(s=>s.name);
const undefSign=elf[bkey].undef_syms.filter(s=>/signParams/.test(s));
const so=JSON.parse(fs.readFileSync(path.join(HERE,'so_endpoints.json'),'utf8'));
so['libs/'+bkey].sign_symbols=signSyms;
so['libs/'+bkey].undef_sign_symbols=undefSign;
fs.writeFileSync(path.join(HERE,'so_endpoints.json'), JSON.stringify(so,null,1));

// device probe condensed
const raw=fs.readFileSync(path.join(HERE,'raw','device_probe.raw'),'utf8');
const dbout=fs.readFileSync(path.join(HERE,'raw','probe_db.out'),'utf8');
const liveTables=dbout.split(/\r?\n/).filter(x=>x.startsWith('table_study_group')).sort();
const st=JSON.parse(fs.readFileSync(path.join(HERE,'stats.json'),'utf8'));
const stringsTables=so['libs/'+bkey].tables;
const probe=[
'# device_probe.txt  (recorded, 2026-12-16, read-only ssh; pen addr redacted as <pen-ip>)',
'# commands: see probe_tree.sh / raw probe scripts',
'',
'## install tree (ls -ld)',
'<pkg>/8001673244388308/a  (dir, 6 entries)',
'<pkg>/8001673244388308/data (dir)',
'du -sk a=13640  data=412   (KB, block rounded)',
'a/ top-level entries: 105',
'a/libs: libbusiness_studygroup_115424459.so 1284568 ; libjsapi_studygroup_115424459.so 1262216',
'',
'## app data dir',
'data/database/studygroup.db  413696 bytes  (Dec 5 10:03)',
'data/ file count (find -type f): 1',
'',
'## /userdisk/database (global dir)',
'history.db, parentcontrol.db, studytimespan.db, translator.db, wordbook.db  (no studygroup.db here)',
'',
'## processes',
'ps w | grep miniapp -> pid not recorded here (one /usr/bin/miniapp process running)',
'grep -i studygroup /proc/<miniapp pid>/maps -> no match (app .so not currently mapped)',
'',
'## sqlite schema (names only, no row contents)',
'sqlite3 studygroup.db "select count(*) from sqlite_master where type=\'table\' and name like \'table_study_group%\'" -> '+liveTables.length,
'live tables == strings-extracted tables in libbusiness_studygroup: '+JSON.stringify(liveTables.length===stringsTables.length && liveTables.every(t=>stringsTables.includes(t))),
'',
'## live tables (47)',
...liveTables
].join('\n')+'\n';
fs.writeFileSync(path.join(HERE,'device_probe.txt'), probe);
console.log('constants', pairs.length, 'self', JSON.stringify(self));
console.log('sign syms', signSyms.length, 'live tables', liveTables.length, 'strings tables', stringsTables.length);
