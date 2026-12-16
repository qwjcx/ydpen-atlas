const fs=require('fs');
for(const f of ['libbusiness_translator.so','libjsapi_translator.so']){
  const buf=fs.readFileSync('_work/app/libs/arm64-orange/'+f);
  const s=buf.toString('utf8');
  const cjk=[...new Set(s.match(/[\u4e00-\u9fff][\u4e00-\u9fff\uff0c\u3002\uff1a\uff01\uff1f0-9A-Za-z%\s]{1,60}/g)||[])].filter(x=>x.trim().length>1);
  console.log('==',f,'CJK runs',cjk.length); console.log(cjk.slice(0,120).join(' | ').slice(0,3000));
  const sql=[...new Set(s.match(/CREATE TABLE[\s\S]{0,400}?\)/g)||[])];
  console.log('SQL:',sql.slice(0,10).join('\n---\n').slice(0,2000));
  const hist=(s.match(/[A-Za-z0-9_\/]*translator_history[A-Za-z0-9_\.\/]*/g)||[]).slice(0,10);
  console.log('historypaths:',JSON.stringify(hist));
}