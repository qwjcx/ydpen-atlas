// L8-04 build_matrix.mjs - build attack-surface matrix TSV / summary / listener table
// Usage (repo root): node evidence/L8-04/build_matrix.mjs
// Read-only over sibling evidence and numbers.json; writes only inside evidence/L8-04/.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');
const rel = (p) => path.join(ROOT, p);
const read = (p) => fs.readFileSync(rel(p), 'utf8');

const rowsDoc = JSON.parse(read('evidence/L8-04/matrix_rows.json'));
const numbers = JSON.parse(read('numbers.json')).numbers;

// ---- 1) rows validation ----
const REQUIRED = ['id','layer','entry','prereq','auth','impact_cia','impact','evidence','mitigation','confidence'];
const ids = new Set();
for (const r of rowsDoc.rows) {
  for (const k of REQUIRED) if (!r[k] || !String(r[k]).trim()) throw new Error('missing ' + k + ' in ' + r.id);
  if (ids.has(r.id)) throw new Error('duplicate id ' + r.id);
  ids.add(r.id);
}

// ---- 2) numbers.json crosscheck for keys cited by rows ----
const cited = [...new Set(rowsDoc.rows.flatMap(r => r.numbers || []))].sort();
const crosscheck = {};
const missingKeys = [];
for (const k of cited) {
  if (!(k in numbers)) { missingKeys.push(k); continue; }
  crosscheck[k] = { value: numbers[k].value, source: numbers[k].source };
}
if (missingKeys.length) throw new Error('numbers keys not found: ' + missingKeys.join(','));

// ---- 3) parse listening sockets from L2-04 capture (/proc/net/tcp, /proc/net/udp) ----
const sockTxt = read('evidence/L2-04/02_sockets.txt').split(/\r?\n/);
function section(name) {
  const out = []; let on = false;
  for (const l of sockTxt) {
    if (l.startsWith('### ')) { on = (l.trim() === '### ' + name); continue; }
    if (on && /^\s*\d+:/.test(l)) out.push(l.trim());
  }
  return out;
}
const OWNERS = {
  3008:  { proto:'TCP', owner:'sshd（项目期注入，/userdisk/ssh）', origin:'project-injected', basis:'L2-04 §0.6 结论（推断）' },
  10244: { proto:'TCP', owner:'node mitm_server.js（项目期注入）', origin:'project-injected', basis:'L2-04 §0.6 结论（推断）' },
  10245: { proto:'TCP', owner:'node mitm_server.js（项目期注入，仅回环）', origin:'project-injected', basis:'L2-04 §0.6 结论（推断）' },
  3704:  { proto:'UDP/TCP', owner:'dnsmasq', origin:'factory', basis:'L2-04/01_ps.txt fd7（确证）' },
  3703:  { proto:'UDP', owner:'dnsmasq', origin:'factory', basis:'L2-04/01_ps.txt fd6（确证）' },
  3700:  { proto:'UDP', owner:'dnsmasq', origin:'factory', basis:'L2-04/01_ps.txt fd4（确证）' },
  3577:  { proto:'UDP', owner:'dhcpcd', origin:'factory', basis:'L2-04/01_ps.txt fd3（确证）' },
  9254:  { proto:'TCP', owner:'miniapp', origin:'factory', basis:'L2-04/01_ps.txt fd61（确证）' },
};
function decodeIPv4(h) {
  const b = h.match(/../g).map(x => parseInt(x, 16)).reverse();
  if (b.every(x => x === 0)) return '0.0.0.0';
  if (b[0] === 127 && b[1] === 0 && b[2] === 0 && b[3] === 1) return '127.0.0.1';
  return '<iface-ip>';
}
function parseListen(name, proto) {
  const out = [];
  for (const l of section(name)) {
    const f = l.split(/\s+/);
    const local = f[1], st = f[3], uid = f[7], inode = f[9];
    if (proto === 'tcp' ? st !== '0A' : st !== '07') continue;
    const [ipHex, portHex] = local.split(':');
    const port = parseInt(portHex, 16);
    const ip = decodeIPv4(ipHex);
    const o = OWNERS[Number(inode)] || { owner:'<unmapped>', origin:'unknown', basis:'未在 01_ps.txt 匹配' };
    out.push({ proto, listen: ip + ':' + port, port, wildcard: ip === '0.0.0.0', uid: Number(uid), inode: Number(inode), owner: o.owner, origin: o.origin, basis: o.basis });
  }
  return out;
}
const listeners = {
  generated_at_note: 'derived from evidence/L2-04/02_sockets.txt (captured SNAP-2026-12-15 window)',
  tcp: parseListen('PROC_NET_TCP', 'tcp'),
  udp: parseListen('PROC_NET_UDP', 'udp'),
  tcp6_rows: section('PROC_NET_TCP6').length,
  udp6_rows: section('PROC_NET_UDP6').length,
};
const allL = [...listeners.tcp, ...listeners.udp];
const listenerStats = {
  tcp_listen_total: listeners.tcp.length,
  tcp_wildcard: listeners.tcp.filter(x => x.wildcard).length,
  tcp_loopback_only: listeners.tcp.filter(x => !x.wildcard).length,
  udp_listen_total: listeners.udp.length,
  factory_tcp_listen: listeners.tcp.filter(x => x.origin === 'factory').length,
  project_injected_tcp_listen: listeners.tcp.filter(x => x.origin === 'project-injected').length,
  factory_udp_listen: listeners.udp.filter(x => x.origin === 'factory').length,
};
let ltxt = '# L8-04 derived listener table (from evidence/L2-04/02_sockets.txt + 01_ps.txt; SNAP-2026-12-15)\n';
ltxt += '# external peer addresses are never printed; only listening rows are decoded\n';
ltxt += 'proto\tlisten_addr\tport\tuid\tinode\torigin\towner\tbasis\n';
for (const x of allL) ltxt += [x.proto, x.listen, x.port, x.uid, x.inode, x.origin, x.owner, x.basis].join('\t') + '\n';
ltxt += '# summary ' + JSON.stringify(listenerStats) + '\n';
fs.writeFileSync(rel('evidence/L8-04/listeners_proc_net.txt'), ltxt, 'utf8');

// ---- 4) JSAPI sensitive-method usage (lexical) from L5-00 jsapi_usage.json ----
const usage = JSON.parse(read('evidence/L5-00/jsapi_usage.json'));
const cm = usage.summary.core_member_apps, sm = usage.summary.sec_member_apps;
const SENSITIVE = ['execShell','setAdbEnable','getAdbEnable','getEnvValue','resetFactory','reboot','powerOff','feedWatchdog','md5sum','fileExists','captureAndSaveToPath','httpBridge'];
const sensitive = {};
for (const m of SENSITIVE) if (m in cm) sensitive[m] = { core_apps: cm[m] };
for (const m of ['startService','stopService','playMedia']) if (m in sm) sensitive[m] = { secondary_apps: sm[m] };
const apps = JSON.parse(read('evidence/L5-00/apps.json'));
const appNames = {};
for (const k of Object.keys(apps)) appNames[k] = apps[k].appName || apps[k].name || '';
const per = usage.summary.per_app || {};
const sensitiveApps = {};
for (const [appid, v] of Object.entries(per)) {
  const s = JSON.stringify(v);
  const hits = SENSITIVE.filter(m => s.includes('"' + m + '"'));
  if (hits.length) sensitiveApps[appid] = { appName: appNames[appid] || '', methods: hits };
}

// ---- 5) switch / URL counters cross-check (L7-03, L7-01, L4-06) ----
const sw = JSON.parse(read('evidence/L7-03/switch_hits.json')).meta;
const l406 = JSON.parse(read('evidence/L4-06/summary.json'));
const derived = {
  switch_meta: { elf_scanned: sw.elf_scanned, amr_scanned: sw.amr_scanned, test_urls: sw.test_urls, plain_http_urls: sw.plain_http_urls, corp_strings: sw.corp_strings },
  l4_06: { amr_count: l406.amr_count, zip_members_total: l406.zip_members_total, zip_abs_or_dotdot_any: l406.zip_abs_or_dotdot_any, zip_zip64_any: l406.zip_zip64_any },
};

// ---- 6) matrix stats ----
const byLayer = {}; const byConf = { '确证': 0, '确证+推断': 0, '含未知': 0 };
for (const r of rowsDoc.rows) {
  byLayer[r.layer] = (byLayer[r.layer] || 0) + 1;
  if (r.confidence.includes('未知')) byConf['含未知']++;
  else if (r.confidence.includes('推断')) byConf['确证+推断']++;
  else byConf['确证']++;
}
const counts = {
  rows_total: rowsDoc.rows.length,
  by_layer: byLayer,
  by_confidence: byConf,
  cia_rows: {
    c: rowsDoc.rows.filter(r => /C/.test(r.impact_cia.split('（')[0])).length,
    i: rowsDoc.rows.filter(r => /I/.test(r.impact_cia.split('（')[0])).length,
    a: rowsDoc.rows.filter(r => /A/.test(r.impact_cia.split('（')[0])).length,
  },
  distinct_cited_numbers_keys: cited.length,
};

// ---- 7) TSV ----
const esc = (s) => String(s).replace(/\t/g, ' ').replace(/\r?\n/g, ' ');
const header = ['id','layer','entry','prereq','auth','impact_cia','impact','evidence','mitigation','confidence'];
let tsv = header.join('\t') + '\n';
for (const r of rowsDoc.rows) tsv += header.map(h => esc(r[h])).join('\t') + '\n';
fs.writeFileSync(rel('evidence/L8-04/attack_surface_matrix.tsv'), tsv, 'utf8');

const summary = {
  schema: 'L8-04 attack surface summary v1',
  snapshot: 'SNAP-2026-12-15',
  sources: {
    rows: 'evidence/L8-04/matrix_rows.json',
    listeners: 'evidence/L2-04/02_sockets.txt (SNAP window)',
    jsapi_usage: 'evidence/L5-00/jsapi_usage.json + apps.json',
    switches: 'evidence/L7-03/switch_hits.json (meta)',
    amr: 'evidence/L4-06/summary.json'
  },
  counts,
  listeners: listenerStats,
  numbers_crosscheck: crosscheck,
  numbers_keys_missing: missingKeys,
  jsapi_sensitive_usage: sensitive,
  jsapi_sensitive_apps: sensitiveApps,
  derived
};
fs.writeFileSync(rel('evidence/L8-04/matrix_summary.json'), JSON.stringify(summary, null, 1) + '\n', 'utf8');
console.log(JSON.stringify({ counts, listenerStats, sensitive, sensitiveApps, derived }, null, 1));
