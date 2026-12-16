// build_curated.mjs - L7-01: merge curated host metadata with auto-extracted hosts.tsv
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
function readTsv(p) {
  const lines = fs.readFileSync(p, 'utf8').replace(/\r/g, '').trimEnd().split('\n');
  const hdr = lines[0].split('\t');
  return lines.slice(1).map(l => { const c = l.split('\t'); const o = {}; hdr.forEach((h, i) => o[h] = c[i] ?? ''); return o; });
}
const hosts = readTsv(path.join(HERE, 'hosts.tsv'));
const byHost = new Map(hosts.map(h => [h.host, h]));
const meta = JSON.parse(fs.readFileSync(path.join(HERE, 'curated_meta.json'), 'utf8'));
const rows = [];
for (const [env, host, proto, purpose, paths, conf] of meta) {
  const h = byHost.get(host);
  if (!h) { console.error('MISSING_HOST ' + host); process.exit(2); }
  if (h.env !== env) { console.error('ENV_MISMATCH ' + host + ' meta=' + env + ' auto=' + h.env); process.exit(2); }
  rows.push({ env, host, proto, paths, purpose, conf, buckets: h.buckets, eid_count: h.eids ? h.eids.split(',').filter(Boolean).length : 0, eids: h.eids, urls: h.url_count });
}
const hdr = ['env','host','proto','paths','purpose','conf','buckets','eids','eid_count','urls'];
const esc = s => String(s).replace(/\t/g, ' ').replace(/\r?\n/g, ' ');
fs.writeFileSync(path.join(HERE, 'curated_endpoints.tsv'), [hdr.join('\t'), ...rows.map(r => hdr.map(k => esc(r[k])).join('\t'))].join('\n') + '\n', 'utf8');
const byEnv = {};
for (const r of rows) byEnv[r.env] = (byEnv[r.env] || 0) + 1;
console.log(JSON.stringify({ curated_hosts: rows.length, by_env: byEnv }, null, 2));
