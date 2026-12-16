const fs=require('fs'),path=require('path');const d=__dirname;
const dec=(f)=>JSON.parse(Buffer.from(fs.readFileSync(path.join(d,f),'utf8').replace(/\s+/g,''),'base64').toString('utf8'));
const sp=dec('_str.b64'), cp=dec('_ctx.b64');
fs.writeFileSync(path.join(d,'so_strings_probe.json'), JSON.stringify(sp,null,1));
fs.writeFileSync(path.join(d,'so_path_context.json'), JSON.stringify(cp,null,1));
fs.unlinkSync(path.join(d,'_str.b64')); fs.unlinkSync(path.join(d,'_ctx.b64'));
for (const [k,v] of Object.entries(sp)) { console.log('=====',k,'urls',v.urls.length,'paths',v.paths.length,'key',v.key_total);
  console.log('URLS:',v.urls.join(' | ')); console.log('PATHS:',v.paths.join(' | '));
  console.log('KEY:', JSON.stringify(v.key).slice(0,5000));
}