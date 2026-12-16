// L8-04 make_manifest.mjs - compute sha256 / E-id for evidence/L8-04 artifacts and write manifest.json
// Usage (repo root): node evidence/L8-04/make_manifest.mjs
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
const D = 'L8-04';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const items = [
  ['matrix_rows.json','recorded','Tier1','recorded','curated 32-row attack-surface matrix (entry/prereq/auth/CIA/evidence/mitigation/confidence); no exploitation steps.'],
  ['build_matrix.mjs','replay','Tier1','replay','builder: validates rows, crosschecks 41 numbers.json keys, parses L2-04 listening sockets, aggregates L5-00 JSAPI usage; writes TSV/summary/listeners.'],
  ['attack_surface_matrix.tsv','replay','Tier1','replay','32-row matrix TSV (id, layer, entry, prereq, auth, impact_cia, impact, evidence, mitigation, confidence).'],
  ['matrix_summary.json','replay','Tier1','replay','derived summary: row counts by layer/confidence, listener stats, numbers.json crosscheck, sensitive JSAPI usage, switch and amr metadata.'],
  ['listeners_proc_net.txt','replay','Tier1','replay','decoded listening sockets from L2-04 sockets capture (5 TCP + 3 UDP) with inode, uid, origin and owner; no peer addresses.'],
  ['notes.md','recorded','Tier1','recorded','method, sources, replay commands, redaction, limitations, boundary with L8-01/02/03/05, summary numbers.'],
  ['make_manifest.mjs','replay','Tier1','replay','manifest generator: sha256/E-id for evidence/L8-04 artifacts (manifest.json itself not listed).'],
];
const arts = items.map(([file, replay, tag, replayTag, desc], i) => {
  const buf = fs.readFileSync(path.join(HERE, file));
  const sha = crypto.createHash('sha256').update(buf).digest('hex');
  return { alias: D + '#' + (i + 1), id: 'E-' + sha.slice(0, 12), path: 'evidence/L8-04/' + file, sha256: sha, bytes: buf.length, replay, tags: [tag, replayTag], description: desc };
});
const man = {
  bucket: D,
  title: '攻击面矩阵',
  rubric: 'F',
  snapshot: 'SNAP-2026-12-15',
  schema: 'L8-04 manifest v1',
  note: 'E-<sha256[:12]> 指向 evidence/L8-04/ 下的公开脱敏加工产物；矩阵为既有 Tier 1 证据的综合派生，不含 Tier 0 原始物，不含可用凭据与利用步骤。',
  updated_at: '2026-12-16',
  artifacts: arts,
};
fs.writeFileSync(path.join(HERE, 'manifest.json'), JSON.stringify(man, null, 2) + '\n', 'utf8');
for (const a of arts) console.log(a.alias, a.id, a.bytes, a.path.split('/').pop());
