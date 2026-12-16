// verify_curated.mjs - L7-01: independent check of curated table vs raw scan + manifests
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');
const EV = path.join(ROOT, 'evidence');
function readTsv(p) {
  const lines = fs.readFileSync(p, 'utf8').replace(/\r/g, '').trimEnd().split('\n');
  const hdr = lines[0].split('\t');
  return lines.slice(1).map(l => { const c = l.split('\t'); const o = {}; hdr.forEach((h, i) => o[h] = c[i] ?? ''); return o; });
}
const curated = readTsv(path.join(HERE, 'curated_endpoints.tsv'));
const raw = readTsv(path.join(HERE, 'endpoints.tsv'));
const hosts = readTsv(path.join(HERE, 'hosts.tsv'));
const rawHosts = new Set(hosts.map(r => r.host));
// ids from in-scope manifests that exist in the extract scope
const docs = fs.readdirSync(path.join(ROOT, 'docs')).filter(f => /^(?!L7-01)L\d-\d\d-.*\.md$/.test(f)).map(f => f.slice(0, 5));
const scope = new Set(docs); scope.add('L7-02');
const ids = new Set();
for (const b of scope) {
  const mp = path.join(EV, b, 'manifest.json');
  if (!fs.existsSync(mp)) continue;
  const j = JSON.parse(fs.readFileSync(mp, 'utf8'));
  for (const k of ['entries', 'artifacts', 'items', 'evidence']) {
    if (!Array.isArray(j[k])) continue;
    for (const e of j[k]) { const id = e.id || e.eid; if (id) ids.add(id); }
  }
}
let badHost = 0, badEid = 0, rows = 0, eidRefs = 0;
const missingEids = new Set();
for (const r of curated) {
  rows++;
  if (!rawHosts.has(r.host)) { badHost++; console.error('HOST_NOT_IN_RAW ' + r.host); }
  for (const e of (r.eids || '').split(',').filter(Boolean)) {
    eidRefs++;
    if (!ids.has(e)) { badEid++; missingEids.add(e); }
  }
}
// plaintext http endpoints
const httpRows = raw.filter(r => r.proto === 'http' && ['prod','test','inner','corp','third-party/cdn'].includes(r.env));
const httpHosts = [...new Set(httpRows.map(r => r.host))].sort();
// env tallies
const envHosts = {}, envUrls = {};
for (const r of curated) envHosts[r.env] = (envHosts[r.env] || 0) + 1;
for (const r of raw) if (['prod','test','inner','corp','third-party/cdn'].includes(r.env)) envUrls[r.env] = (envUrls[r.env] || 0) + 1;
const report = {
  curated_rows: rows, raw_url_rows: raw.length, raw_host_rows: hosts.length,
  scope_buckets: scope.size, manifest_ids_in_scope: ids.size,
  host_missing_from_raw: badHost, eid_refs: eidRefs, eid_refs_unresolved: badEid, unresolved_sample: [...missingEids].slice(0, 10),
  env_hosts: envHosts, env_urls: envUrls,
  plain_http_hosts: httpHosts, plain_http_url_rows: httpRows.length,
  result: (badHost === 0 && badEid === 0) ? 'PASS' : 'FAIL',
};
fs.writeFileSync(path.join(HERE, 'verify_report.json'), JSON.stringify(report, null, 2) + '\n', 'utf8');
console.log(JSON.stringify(report, null, 2));
process.exit(report.result === 'PASS' ? 0 : 1);
