// Local read-only summarizer for switch_hits.json (Tier 1 evidence).
const fs=require('fs'), path=require('path');
const raw=fs.readFileSync(path.join(__dirname,'switch_hits.json'),'utf8').replace(/^\uFEFF/,'');
const j=JSON.parse(raw);
const out=[]; const p=(s)=>out.push(s);
p(JSON.stringify(j.meta));
p('=== ENV ===');
for(const [k,v] of Object.entries(j.env_switches)) p(k+' ('+v.count+') :: '+v.sources.slice(0,8).join(' | '));
p('=== TOKENS ===');
for(const [k,v] of Object.entries(j.tokens)) p(k+' ('+v.count+') :: '+v.sources.slice(0,5).join(' | '));
p('=== TEST URLS ===');
for(const [k,v] of Object.entries(j.test_urls)) p(k+' ('+v.count+') :: '+v.sources.slice(0,3).join(' | '));
p('=== PLAIN HTTP ===');
for(const [k,v] of Object.entries(j.plain_http_urls)) p(k+' ('+v.count+') :: '+v.sources.slice(0,5).join(' | '));
p('=== CORP ===');
for(const [k,v] of Object.entries(j.corp_strings)) p(k+' ('+v.count+') :: '+v.sources.slice(0,5).join(' | '));
fs.writeFileSync(path.join(__dirname,'switch_summary.txt'), out.join('\n'),'utf8');
console.log('lines='+out.length);
