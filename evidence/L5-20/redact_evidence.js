// L5-20 evidence redaction. Run from evidence/L5-20: node redact_evidence.js
const fs=require('fs'), path=require('path');
const dir=__dirname;
const TXT_TARGETS=['so_path_context.json','so_strings_probe.json','so_strings_all_libbusiness_hiecho.txt','so_strings_all_libjsapi_hiecho.txt','so_strings_filtered.txt','kw_matrix.txt','ui_strings.json','app_audit.txt','srv_zip_inspect.out'];
const SECRET_MIX=/\b(?=[A-Za-z0-9]{20,}\b)(?=[A-Za-z0-9]*[a-z])(?=[A-Za-z0-9]*[A-Z])(?=[A-Za-z0-9]*[0-9])[A-Za-z0-9]{20,}\b/g;
const SECRET_PUNCT=/\b[A-Za-z0-9]{2,}[@#][A-Za-z0-9@#]{5,}/g;
const BUILD=/data1\/hardware|Orange_Package|\/home\/ydpen/;
for (const f of TXT_TARGETS) {
  const p=path.join(dir,f); if(!fs.existsSync(p)) continue;
  let t=fs.readFileSync(p,'utf8'); const before=t.length;
  if (f.endsWith('.txt')||f.endsWith('.out')||f==='kw_matrix.txt') {
    t=t.split(/\r?\n/).filter(line=>!BUILD.test(line)).join('\n');
  }
  t=t.replace(SECRET_MIX,'[REDACTED]').replace(SECRET_PUNCT,'[REDACTED]');
  fs.writeFileSync(p,t);
  console.log('redacted', f, before, '->', t.length);
}
for (const f of ['_probe.js','_str.b64','_ctx.b64','_all.b64']) { const p=path.join(dir,f); if(fs.existsSync(p)) { fs.unlinkSync(p); console.log('removed', f); } }