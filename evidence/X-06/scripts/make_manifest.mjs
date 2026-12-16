#!/usr/bin/env node
// Rebuild evidence/X-06/manifest.json: E-<sha256[:12]>, alias X-06#n, preserve descriptions from existing manifest.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url));
const evd = path.resolve(here, '..');
const mf = path.join(evd, 'manifest.json');
const old = fs.existsSync(mf) ? JSON.parse(fs.readFileSync(mf, 'utf8')) : { artifacts: [] };
const byPath = new Map((old.artifacts || []).map(a => [a.path, a]));
function walk(d) {
  let out = [];
  for (const e of fs.readdirSync(d, { withFileTypes: true })) {
    const p = path.join(d, e.name);
    if (e.isDirectory()) out = out.concat(walk(p));
    else out.push(p);
  }
  return out;
}
const files = walk(evd).filter(p => path.basename(p) !== 'manifest.json' && !path.basename(p).startsWith('raw_')).sort();
const artifacts = files.map((p, i) => {
  const buf = fs.readFileSync(p);
  const sha = crypto.createHash('sha256').update(buf).digest('hex');
  const rel = 'evidence/X-06/' + path.relative(evd, p).split(path.sep).join('/');
  const prev = byPath.get(rel) || {};
  return { alias: 'X-06#' + (i + 1), id: 'E-' + sha.slice(0, 12), path: rel, sha256: sha, bytes: buf.length,
    replay: prev.replay || 'replay', tags: prev.tags || ['Tier1', 'replay'],
    description: prev.description || 'X-06 evidence artifact', command: prev.command || '' };
});
const manifest = { bucket: 'X-06', snapshot: 'SNAP-2026-12-15', schema: 'X-06 manifest v1',
  note: old.note || '', updated_at: '2026-12-16', artifacts };
fs.writeFileSync(mf, JSON.stringify(manifest, null, 2) + '\n', 'utf8');
console.log('artifacts=' + artifacts.length);
