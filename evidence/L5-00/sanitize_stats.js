
const fs=require('fs');
const here=__dirname;
const src=fs.readFileSync(here+'/_tmp_pen_stats.txt','utf8').split(/\r?\n/);
let sec=''; const out=[];
for(const l of src){ if(l.startsWith('==='))sec=l; let line=l;
 if(sec.includes('libs')&&l.includes('|')){const p=l.split('|'); if(p.length>=4&&!/\.so$/i.test(p[3])) line=[p[0],p[1],p[2],'[redacted-non-so]'].join('|');}
 out.push(line);}
fs.writeFileSync(here+'/pen_stats.txt',out.join('\n'));
console.log('sanitized pen_stats.txt lines',out.length);
