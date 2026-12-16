// extract_endpoints.mjs - L7-01: collect URL/host evidence across docs, evidence, numbers.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');
const EV = path.join(ROOT, 'evidence');
const DOCS = path.join(ROOT, 'docs');
const OUT = HERE;
const IN_SCOPE = new Set(fs.readdirSync(DOCS).filter(f => /^(?!L7-01)[L]\d-\d\d-.*\.md$/.test(f)).map(f => f.slice(0, 5)));
IN_SCOPE.add('L7-02');

const TEXT_EXT = new Set(['.json','.txt','.tsv','.md','.js','.mjs','.py','.sh','.conf','.out','.ps1']);
const URL_RE = /(?:https?|wss?):\/\/[A-Za-z0-9_.:\-~%\/@#?=&+]+/g;
const HOST_RE = /\b(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:youdao\.com|youdao\.com\.cn|ximalaya\.com|netease\.com|127\.net)\b/gi;

function loadEidMap() {
  const map = new Map();
  for (const b of fs.readdirSync(EV, { withFileTypes: true }).filter(e => e.isDirectory()).map(e => e.name)) {
    const mp = path.join(EV, b, 'manifest.json');
    if (!fs.existsSync(mp)) continue;
    let j; try { j = JSON.parse(fs.readFileSync(mp, 'utf8')); } catch { continue; }
    for (const k of ['entries','artifacts','items','evidence']) {
      const arr = j[k]; if (!Array.isArray(arr)) continue;
      for (const e of arr) {
        const id = e.id || e.eid; let p = e.path || e.file; if (!id || !p) continue;
        p = String(p).replace(/\\/g, '/');
        let rel;
        if (p.startsWith('evidence/')) rel = p.slice(9);
        else if (p.startsWith(b + '/')) rel = p;
        else if (/^(docs|report|tools|numbers)/.test(p)) continue;
        else rel = b + '/' + p;
        if (fs.existsSync(path.join(EV, rel))) map.set(rel, id);
      }
    }
  }
  return map;
}

const eidMap = loadEidMap();
const urls = new Map(); // url -> { ev: Map(rel->eid), doc: Set(file:line) }
function normUrl(u) { return u.replace(/[),.;'\"]+$/, ''); }
function addUrl(u, kind, ref) {
  u = normUrl(u);
  if (!/^wss?:|^https?:/.test(u)) return;
  if (!urls.has(u)) urls.set(u, { ev: new Map(), doc: new Set() });
  const r = urls.get(u);
  if (kind === 'ev') r.ev.set(ref, eidMap.get(ref) || '');
  else r.doc.add(ref);
}

// docs
for (const f of fs.readdirSync(DOCS).filter(x => /^(?!L7-01)L\d-\d\d-.*\.md$/.test(x))) {
  const lines = fs.readFileSync(path.join(DOCS, f), 'utf8').split(/\r?\n/);
  lines.forEach((ln, i) => { for (const m of (ln.match(URL_RE) || [])) addUrl(m, 'doc', f + ':' + (i + 1)); });
}
// evidence text
const files = [];
(function walk(d) { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, e.name); if (e.isDirectory()) { if (d === EV && !IN_SCOPE.has(e.name)) continue; walk(p); } else files.push(p); } })(EV);
let scanned = 0;
for (const f of files) {
  const ext = path.extname(f).toLowerCase();
  if (!TEXT_EXT.has(ext) && path.basename(f) !== 'hosts') continue;
  if (fs.statSync(f).size > 6e6) continue;
  let t; try { t = fs.readFileSync(f, 'utf8'); } catch { continue; }
  scanned++;
  const rel = path.relative(EV, f).replace(/\\/g, '/');
  for (const m of (t.match(URL_RE) || [])) addUrl(m, 'ev', rel);
}

// host mentions (with or without scheme)
const hosts = new Map(); // host -> { ev: Map(rel->eid), doc: Set, num: Set, urls: Set }
function addHost(h, kind, ref) {
  h = h.toLowerCase();
  if (!hosts.has(h)) hosts.set(h, { ev: new Map(), doc: new Set(), num: new Set(), urls: new Set() });
  const r = hosts.get(h);
  if (kind === 'ev') r.ev.set(ref, eidMap.get(ref) || '');
  else if (kind === 'doc') r.doc.add(ref);
  else if (kind === 'num') r.num.add(ref);
}
for (const [u, r] of urls) {
  const m = u.match(/^(?:https?|wss?):\/\/([^\/:?#]+)/);
  if (m) for (const [rel] of r.ev) addHost(m[1], 'ev', rel);
  if (m) for (const d of r.doc) addHost(m[1], 'doc', d);
}
for (const f of fs.readdirSync(DOCS).filter(x => /^(?!L7-01)L\d-\d\d-.*\.md$/.test(x))) {
  const lines = fs.readFileSync(path.join(DOCS, f), 'utf8').split(/\r?\n/);
  lines.forEach((ln, i) => { for (const m of (ln.match(HOST_RE) || [])) addHost(m, 'doc', f + ':' + (i + 1)); });
}
for (const f of files) {
  const ext = path.extname(f).toLowerCase();
  if (!TEXT_EXT.has(ext) && path.basename(f) !== 'hosts') continue;
  if (fs.statSync(f).size > 6e6) continue;
  let t; try { t = fs.readFileSync(f, 'utf8'); } catch { continue; }
  const rel = path.relative(EV, f).replace(/\\/g, '/');
  for (const m of (t.match(HOST_RE) || [])) addHost(m, 'ev', rel);
}
const numTxt = fs.readFileSync(path.join(ROOT, 'numbers.json'), 'utf8');
for (const m of (numTxt.match(HOST_RE) || [])) addHost(m, 'num', 'numbers.json');

// ---- classification ----
const THIRD = new Set(['api.ximalaya.com','m.test.ximalaya.com','ydlunacommon-cdn.nosdn.127.net','ydhardwarecommon.nosdn.127.net','nos.netease.com']);
const NONENDPOINT = new Set(['wwww.youdao.com','rd.netease.com']);
function envOf(h) {
  if (NONENDPOINT.has(h)) return 'non-endpoint';
  if (THIRD.has(h)) return 'third-party/cdn';
  if (/\.corp\.youdao\.com$/.test(h)) return 'corp';
  if (/\.inner\.youdao\.com$/.test(h)) return 'inner';
  if (/\.site\.youdao\.com$/.test(h)) return 'test';
  if (/(^test-|test2\.|\.test\.|-test\.)/.test(h)) return 'test';
  if (h === 'chat-dictpen.youdao.com') return 'test';
  if (h === 'dictpen-appstore.inner.youdao.com') return 'inner';
  if (/\.youdao\.com$/.test(h)) return 'prod';
  return 'other';
}
const rows = [...urls.entries()].map(([u, r]) => {
  const m = u.match(/^(https?|wss?):\/\/([^\/:?#]+)(:\d+)?(\/[^?#]*)?(\?.*)?$/);
  const proto = m ? m[1] : '';
  const host = m ? m[2] : '';
  const port = m ? (m[3] || '') : '';
  const p = m ? (m[4] || '/') : '';
  const q = m ? (m[5] || '') : '';
  const buckets = [...new Set([...r.ev.keys()].map(k => k.split('/')[0]))].sort();
  const eids = [...new Set([...r.ev.values()].filter(Boolean))].sort();
  return { url: u, proto, host, port, path: p, query: q, env: envOf(host), buckets: buckets.join(','), eids: eids.join(','), ev_files: [...r.ev.keys()].sort().join(','), doc_refs: [...r.doc].sort().join(',') };
});
rows.sort((a, b) => (a.env + a.host + a.url).localeCompare(b.env + b.host + b.url));

const esc = s => String(s).replace(/\t/g, ' ').replace(/\r?\n/g, ' ');
const hdr = ['url','proto','host','port','path','query','env','buckets','eids','ev_files','doc_refs'];
fs.writeFileSync(path.join(OUT, 'endpoints.tsv'), [hdr.join('\t'), ...rows.map(r => hdr.map(k => esc(r[k])).join('\t'))].join('\n') + '\n', 'utf8');

const hrows = [...hosts.entries()].map(([h, r]) => {
  const buckets = [...new Set([...r.ev.keys()].map(k => k.split('/')[0]))].sort();
  const eids = [...new Set([...r.ev.values()].filter(Boolean))].sort();
  return { host: h, env: envOf(h), url_count: [...urls.keys()].filter(u => u.includes('//' + h)).length, buckets: buckets.join(','), eids: eids.join(','), ev_files: [...r.ev.keys()].sort().join(','), doc_refs: [...r.doc].sort().slice(0, 12).join(','), in_numbers: r.num.size ? 'yes' : 'no' };
});
hrows.sort((a, b) => (a.env + a.host).localeCompare(b.env + b.host));
const hhdr = ['host','env','url_count','buckets','eids','ev_files','doc_refs','in_numbers'];
fs.writeFileSync(path.join(OUT, 'hosts.tsv'), [hhdr.join('\t'), ...hrows.map(r => hhdr.map(k => esc(r[k])).join('\t'))].join('\n') + '\n', 'utf8');

const summary = {
  generated_by: 'extract_endpoints.mjs',
  scanned_evidence_text_files: scanned,
  unique_urls: rows.length,
  unique_hosts: hrows.length,
  by_env_urls: {}, by_env_hosts: {},
  note: 'host classification is heuristic; see docs/L7-01 card for curated table',
};
for (const r of rows) summary.by_env_urls[r.env] = (summary.by_env_urls[r.env] || 0) + 1;
for (const r of hrows) summary.by_env_hosts[r.env] = (summary.by_env_hosts[r.env] || 0) + 1;
fs.writeFileSync(path.join(OUT, 'summary.json'), JSON.stringify(summary, null, 2) + '\n', 'utf8');
console.log(JSON.stringify(summary, null, 2));
