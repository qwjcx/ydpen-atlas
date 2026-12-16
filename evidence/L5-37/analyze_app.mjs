#!/usr/bin/env node
// L5-37 喜马拉雅少儿 (8080292001695606) static anatomy (rubric A).
// Usage: node analyze_app.mjs <installed_slot_dir> [out_dir]
// Reads manifest.json, *.js.bin and images; emits derived JSON/TXT only.
// Raw app tree stays in scratch (Tier 0) and is never copied into evidence/.
import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const APPDIR = process.argv[2];
const OUT = process.argv[3] || __dirname;
if (!APPDIR || !fs.existsSync(APPDIR)) { console.error('usage: node analyze_app.mjs <installed_slot_dir> [out_dir]'); process.exit(2); }

const sha256 = p => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const md5 = p => crypto.createHash('md5').update(fs.readFileSync(p)).digest('hex');
const posix = path.posix;

// ---- redaction ----
const HEX_LONG = /^[0-9a-fA-F]{24,}$/;
const MIX_LONG = /^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])[A-Za-z0-9]{20,}$/;
const ALNUM_LONG = /^[A-Za-z0-9+=_-]{32,}$/;
const APPSN = /^\d{3,}_\d{2}_\d{4,}$/;
const LOWLONG = /^(?=.*[0-9])(?=.*[a-z])[a-z0-9]{24,}$/;
let maskedCount = 0;
function scrub(s) {
  if (HEX_LONG.test(s) || MIX_LONG.test(s) || ALNUM_LONG.test(s) || APPSN.test(s) || LOWLONG.test(s)) { maskedCount++; return '[redacted-credential len=' + s.length + ']'; }
  return s;
}
function clean(s) {
  s = scrub(s);
  s = s.replace(/\b[A-Za-z]:[\\/][^\s"']+/g, '<abs-path>');
  s = s.replace(/(?:^|[\s"'(])\/(?:home|root|Users)\/[^\s"']+/g, ' <abs-path>');
  s = s.replace(/\b\d{1,3}(?:\.\d{1,3}){3}\b/g, '<ip>');
  return s;
}

// ---- walk ----
function walk(dir, rel = '') {
  const acc = [];
  for (const f of fs.readdirSync(dir).sort()) {
    const p = path.join(dir, f), r = rel ? rel + '/' + f : f;
    const st = fs.statSync(p);
    if (st.isDirectory()) acc.push(...walk(p, r)); else acc.push(r);
  }
  return acc;
}
const files = walk(APPDIR);

// ---- manifest / cert audit ----
const m = JSON.parse(fs.readFileSync(path.join(APPDIR, 'manifest.json'), 'utf8'));
const cert = m.cert || {};
const fileSet = new Set(files);
const certKeys = Object.keys(cert);
const mismatches = [], missingOnDisk = [], badPairs = [];
let certOk = 0;
for (const k of certKeys) {
  if (!fileSet.has(k)) { missingOnDisk.push(k); continue; }
  const p = path.join(APPDIR, k);
  if (fs.statSync(p).size !== cert[k].size || md5(p) !== cert[k].md5) { mismatches.push(k); continue; }
  certOk++;
}
for (const f of files) if (!cert[f]) badPairs.push(f);
const extOf = k => { const b = k.split('/').pop(); return b.includes('.') ? b.split('.').pop() : '(noext)'; };
const cnt = (arr, fn) => arr.reduce((a, x) => { const k = fn(x); a[k] = (a[k] || 0) + 1; return a; }, {});
const jsBins = files.filter(f => f.endsWith('.js.bin'));
const soFiles = files.filter(f => f.endsWith('.so'));
const imgFiles = files.filter(f => f.startsWith('images/'));
const nonImg = files.filter(f => !f.startsWith('images/'));
const L = [];
L.push('appName=' + m.appName + ' version=' + m.version + ' appid=' + m.appid + ' icon=' + m.icon);
L.push('top_keys=' + JSON.stringify(Object.keys(m)));
L.push('quickjs=' + JSON.stringify(m.quickjs) + ' meta=' + JSON.stringify(m.meta));
L.push('props=' + JSON.stringify(m.props === undefined ? null : m.props));
L.push('cert_entries=' + certKeys.length + ' cert_ext=' + JSON.stringify(cnt(certKeys, extOf)) + ' cert_size_sum=' + certKeys.reduce((a, k) => a + cert[k].size, 0));
L.push('files_on_disk=' + files.length + ' disk_bytes=' + files.reduce((a, f) => a + fs.statSync(path.join(APPDIR, f)).size, 0));
L.push('disk_ext=' + JSON.stringify(cnt(files, extOf)));
L.push('cert_matched=' + certOk + ' cert_mismatch=' + mismatches.length + ' ' + JSON.stringify(mismatches.slice(0, 20)));
L.push('cert_not_on_disk=' + missingOnDisk.length + ' ' + JSON.stringify(missingOnDisk));
L.push('disk_not_in_cert=' + JSON.stringify(badPairs));
L.push('cert_so=' + JSON.stringify(certKeys.filter(k => k.endsWith('.so'))));
L.push('so_on_disk=' + JSON.stringify(soFiles));
for (const f of nonImg) L.push('FILE ' + f + ' size=' + fs.statSync(path.join(APPDIR, f)).size + ' sha256=' + sha256(path.join(APPDIR, f)) + ' md5=' + md5(path.join(APPDIR, f)));
L.push('images_count=' + imgFiles.length + ' images_bytes=' + imgFiles.reduce((a, f) => a + fs.statSync(path.join(APPDIR, f)).size, 0) + ' images_ext=' + JSON.stringify(cnt(imgFiles, extOf)));
L.push('manifest_sha256=' + sha256(path.join(APPDIR, 'manifest.json')) + ' manifest_md5=' + md5(path.join(APPDIR, 'manifest.json')) + ' manifest_bytes=' + fs.statSync(path.join(APPDIR, 'manifest.json')).size);
L.push('credential_like_atoms_masked=' + maskedCount);
fs.writeFileSync(path.join(OUT, 'app_audit.txt'), L.join('\n') + '\n');

// ---- QuickJS atom tables ----
function leb(d, i) { let v = 0, sh = 0; for (;;) { const b = d[i++]; v |= (b & 0x7f) << sh; if (!(b & 0x80)) break; sh += 7; if (sh > 35) throw new Error('leb too long'); } return [v, i]; }
function parseAtoms(d) {
  let i = 0, r = leb(d, i); const ver = r[0]; r = leb(d, r[1]); const n = r[0]; i = r[1];
  const atoms = []; const wideList = []; let wide = 0;
  for (let k = 0; k < n; k++) {
    r = leb(d, i); const h = r[0]; i = r[1]; const ln = h >> 1, w = h & 1;
    if (w) { const wt = d.slice(i, i + 2 * ln).toString('utf16le'); atoms.push(wt); wideList.push(wt); i += 2 * ln; wide++; }
    else { atoms.push(d.slice(i, i + ln).toString('utf8')); i += ln; }
  }
  return { ver, n, atoms, wide, wideList, tableEnd: i };
}
const atoms = {}; let maskedAtoms = 0; let totalAtoms = 0, totalWide = 0, jsBytes = 0; const wideUniqueSet = new Set();
const verCount = {};
for (const f of jsBins) {
  const buf = fs.readFileSync(path.join(APPDIR, f));
  const r = parseAtoms(buf);
  if (r.ver !== 1) console.error('unexpected atom version', f, r.ver);
  verCount[r.ver] = (verCount[r.ver] || 0) + 1;
  const raw = r.atoms; const cleaned = raw.map(a => { const c = clean(a); if (c !== a) maskedAtoms++; return c; });
  for (const w of r.wideList) wideUniqueSet.add(clean(w));
  atoms[f] = { version: r.ver, atom_count: r.n, wide_count: r.wide, table_end: r.tableEnd, file_size: buf.length, sha256: crypto.createHash('sha256').update(buf).digest('hex'), atoms: cleaned };
  totalAtoms += r.n; totalWide += r.wide; jsBytes += buf.length;
}
{
  const out = {}; for (const [f, v] of Object.entries(atoms)) out[f] = { version: v.version, atom_count: v.atom_count, wide_count: v.wide_count, table_end: v.table_end, file_size: v.file_size, sha256: v.sha256, atoms: v.atoms.map(a => a.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '')) };
  // do not include binary control chars
  for (const v of Object.values(out)) v.atoms = v.atoms.map(a => a.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, ''));
  fs.writeFileSync(path.join(OUT, 'atom_tables.json'), JSON.stringify(out));
}

// ---- dependency graph ----
const nodeSet = new Set(jsBins);
const edges = {}; let edgeCount = 0; const dangling = [];
for (const b of jsBins) {
  const t = new Set();
  for (const a of atoms[b].atoms) {
    if (!a.endsWith('.js')) continue;
    if (!(a.startsWith('./') || a.startsWith('../'))) continue;
    const cand = posix.normalize(posix.join(posix.dirname(b), a + '.bin'));
    if (cand === b) continue;
    if (!nodeSet.has(cand)) { dangling.push([b, a]); continue; }
    t.add(cand);
  }
  edges[b] = [...t].sort(); edgeCount += t.size;
}
const indeg = {}, outdeg = {};
for (const b of jsBins) { indeg[b] = 0; outdeg[b] = edges[b].length; }
for (const b of jsBins) for (const t of edges[b]) indeg[t] = (indeg[t] || 0) + 1;
const roots = jsBins.filter(b => indeg[b] === 0);
const dep = { node_count: jsBins.length, edge_count: edgeCount, dangling_count: dangling.length, dangling: dangling.slice(0, 20), roots_indeg0: roots, indegree: Object.fromEntries(Object.entries(indeg).sort((a, b) => b[1] - a[1])), outdegree: Object.fromEntries(Object.entries(outdeg).sort((a, b) => b[1] - a[1])), edges };
fs.writeFileSync(path.join(OUT, 'depgraph.json'), JSON.stringify(dep, null, 1));

// ---- pages ----
const appAtoms = atoms['app.js.bin'].atoms;
const srcAtoms = new Map(); // "src/pages/x.vue" -> [modules]
for (const [f, v] of Object.entries(atoms)) {
  if (f === 'app.js.bin') continue;
  for (const a of v.atoms) if (/^src\/.+\.vue$/.test(a) || /^node_modules\/.+\.vue$/.test(a)) { if (!srcAtoms.has(a)) srcAtoms.set(a, []); srcAtoms.get(a).push(f); }
}
const pages = [];
for (let i = 0; i < appAtoms.length; i++) {
  const a = appAtoms[i];
  if (!/^pages\/.+\.(js|vue)$/i.test(a)) continue;
  const nx = appAtoms[i + 1] || '';
  const nameAtom = (!nx.startsWith('pages/') && nx.length < 40 && /^[A-Za-z0-9_\-]+$/.test(nx)) ? nx : null;
  const srcKey = 'src/' + a;
  const mods = srcAtoms.get(srcKey) || [];
  const base = a.split('/').pop().replace(/\.(js|vue)$/i, '');
  pages.push({ path: a, name_atom: nameAtom, atom_index: i, src_atom: srcKey, entry_modules: [...new Set(mods)], entry_exists: mods.length > 0, base });
}
const themeAtoms = [...new Set(appAtoms.filter(a => /^theme-[A-Za-z0-9_-]+$/.test(a)))];
const appEntryReqs = [...new Set(appAtoms.filter(a => a.startsWith('./') && a.endsWith('.js')))];
fs.writeFileSync(path.join(OUT, 'pages.json'), JSON.stringify({ page_count: pages.length, named_count: pages.filter(p => p.name_atom).length, entry_exists_count: pages.filter(p => p.entry_exists).length, themes: themeAtoms, app_js_requires: appEntryReqs, pages }, null, 1));

// ---- hooks / render ----
const HOOKS = ['onLaunch', 'onShow', 'onHide', 'onDestroy', 'onError', 'beforeVueInstantiate', 'onNewOptions', 'onLoad', 'onUnload', 'onReady', 'created', 'mounted', 'beforeDestroy', 'beforeCreate', 'beforeMount', 'updated', 'destroyed', 'render', 'staticRenderFns', '_scopeId', '__file', 'watch', 'computed', 'methods', 'mixins', 'components', 'themes', 'themeName', 'loadRootPage', 'setRootComponent', '$falcon', 'setup'];
const hookMods = {}; for (const h of HOOKS) hookMods[h] = Object.entries(atoms).filter(([, v]) => v.atoms.includes(h)).map(([f]) => f);
const scopeIds = [...new Set(Object.values(atoms).flatMap(v => v.atoms.filter(a => /^data-v-[0-9a-f]{6,}$/.test(a))))].sort();
const vueFiles = [...new Set(Object.values(atoms).flatMap(v => v.atoms.filter(a => a.endsWith('.vue'))))].sort();
const appLifecycle = { app_js_atoms: appAtoms.filter(a => HOOKS.includes(a)), present: Object.fromEntries(HOOKS.slice(0, 8).map(h => [h, appAtoms.includes(h)])) };
fs.writeFileSync(path.join(OUT, 'hooks.json'), JSON.stringify({ app_lifecycle: appLifecycle, hook_module_counts: Object.fromEntries(Object.entries(hookMods).map(([k, v]) => [k, v.length])), hook_modules: hookMods, scope_ids: scopeIds, vue_files: vueFiles }, null, 1));

// ---- ui strings (wide atoms) ----
const wideByModule = {}; const wideUnique = new Map();
for (const [f, v] of Object.entries(atoms)) {
  const w = [];
  // re-read wide-ness not stored per atom; approximate: non-ASCII strings
  for (const a of v.atoms) if (/[^\u0000-\u007f]/.test(a)) { w.push(a); wideUnique.set(a, (wideUnique.get(a) || 0) + 1); }
  if (w.length) wideByModule[f] = w;
}
const uiList = [...wideUnique.entries()].sort((a, b) => b[1] - a[1]).map(([s, n]) => ({ s, n }));
fs.writeFileSync(path.join(OUT, 'ui_strings.json'), JSON.stringify({ non_ascii_atoms_total: Object.values(wideByModule).flat().length, non_ascii_unique: uiList.length, by_module: wideByModule, unique: uiList }, null, 0));

// ---- images audit ----
const imgSet = new Set(imgFiles);
const refImgs = new Map();
for (const [f, v] of Object.entries(atoms)) {
  for (const a of v.atoms) {
    if (!/\.(png|jpg|jpeg|gif|webp)$/i.test(a)) continue;
    const k = a.replace(/^\.?\//, '');
    if (!k.startsWith('images/')) continue;
    if (!refImgs.has(k)) refImgs.set(k, new Set());
    refImgs.get(k).add(f);
  }
}
const referenced = [...refImgs.keys()];
fs.writeFileSync(path.join(OUT, 'img_audit.json'), JSON.stringify({
  disk_images: imgFiles.length, referenced_images: referenced.length,
  missing_refs: referenced.filter(k => !imgSet.has(k)),
  unreferenced_disk_images: imgFiles.filter(k => !refImgs.has(k)).length,
  top_referenced: [...refImgs.entries()].map(([k, s]) => [k, s.size]).sort((a, b) => b[1] - a[1]).slice(0, 20),
  refs_by_module: Object.fromEntries([...refImgs.entries()].map(([k, s]) => [k, [...s].slice(0, 6)]))
}, null, 1));

// ---- JSAPI usage (lexical lower bound) ----
// core vocab from L4-01; secondary vocab from L4-02 (if present in sibling evidence)
const EV = path.resolve(__dirname, '..');
let coreMap = [], coreMembers = {}, secClasses = {};
try {
  const mm = fs.readFileSync(path.join(EV, 'L4-01', 'module_map.tsv'), 'utf8').split(/\r?\n/).slice(1).filter(Boolean);
  for (const l of mm) { const c = l.split('\t'); if (c[4] === 'True' || c[2] === 'True') coreMap.push({ cls: c[0], module: c[1] }); }
  const cm = fs.readFileSync(path.join(EV, 'L4-01', 'core_members.tsv'), 'utf8').split(/\r?\n/).slice(1).filter(Boolean);
  for (const l of cm) { const c = l.split('\t'); if (c[1] === 'lifecycle') continue; (coreMembers[c[0]] ||= new Set()).add(c[2]); }
} catch (e) { console.error('core vocab unavailable:', e.message); }
try {
  const sj = JSON.parse(fs.readFileSync(path.join(EV, 'L4-02', 'raw', 'methods_elf_jsapi.json'), 'utf8'));
  const secMap = { JSCameraProxy: 'camera', JScreenCastProxy: 'screenCast', JSOtaProxy: 'ota', JSPinnessProxy: 'pin', JSResourceProxy: 'resource', JSUploadAppLogProxy: 'uploadapplog', JSCVPlayerProxy: 'cvplayer', JSVideoPlayerProxy: 'videoPlayer', JSStreamTTSProxy: 'streamTTS', JSProxyVHuman: 'vhuman' };
  for (const [k, v] of Object.entries(sj)) for (const [cls, members] of Object.entries(v.classes || {})) { if (secMap[cls]) secClasses[cls] = { module: secMap[cls], members: new Set(members.filter(x => /^[a-zA-Z]/.test(x) && !['OnGCCollect', 'initObserver'].includes(x))) }; }
} catch (e) { console.error('secondary vocab unavailable:', e.message); }
const modLits = [...coreMap.map(x => x.module), 'camera', 'screenCast', 'ota', 'pin', 'resource', 'uploadapplog', 'cvplayer', 'videoPlayer', 'streamTTS', 'vhuman', 'vhumanonline', 'batteryInfo'];
const moduleHits = {}; for (const lit of [...new Set(modLits)]) { const hit = Object.entries(atoms).filter(([, v]) => v.atoms.includes(lit)).map(([f]) => f); if (hit.length) moduleHits[lit] = hit; }
const memberHits = {}; const allMembers = new Map();
for (const [cls, set] of Object.entries(coreMembers)) for (const mm of set) allMembers.set(mm, allMembers.has(mm) ? allMembers.get(mm) + '|' + cls : cls);
for (const [cls, v] of Object.entries(secClasses)) for (const mm of v.members) if (!allMembers.has(mm)) allMembers.set(mm, cls);
const shared = new Set(); { const seen = new Map(); for (const [cls, set] of Object.entries(coreMembers)) for (const mm of set) seen.set(mm, (seen.get(mm) || 0) + 1); for (const [mm, n] of seen) if (n > 1) shared.add(mm); }
for (const [mm, cls] of allMembers) {
  if (shared.has(mm)) continue;
  const hit = Object.entries(atoms).filter(([, v]) => v.atoms.includes(mm)).map(([f]) => f);
  if (hit.length) memberHits[mm] = { classes: cls, modules: hit.length };
}
const topMembers = Object.entries(memberHits).sort((a, b) => b[1].modules - a[1].modules).slice(0, 40).map(([m, v]) => [m, v.classes, v.modules]);
// proxy / service literal scan
const proxyLits = [...new Set(Object.values(atoms).flatMap(v => v.atoms.filter(a => /^\$service_proxy$|[a-z0-9_]+_service_proxy$/.test(a) || /^get[A-Za-z0-9]*Manager$/.test(a))))].sort();
const serviceProxyCounts = {};
for (const p of proxyLits) serviceProxyCounts[p] = Object.entries(atoms).filter(([, v]) => v.atoms.includes(p)).length;
fs.writeFileSync(path.join(OUT, 'jsapi_usage.json'), JSON.stringify({ method: 'lexical lower bound: atom set equality, not runtime calls', vocab: { core_modules: coreMap.length, core_classes: Object.keys(coreMembers).length, secondary_classes: Object.keys(secClasses).length, shared_member_names_skipped: shared.size }, module_literal_hits: Object.fromEntries(Object.entries(moduleHits).map(([k, v]) => [k, v.length])), module_literal_modules: moduleHits, top_member_hits: topMembers, member_hit_module_counts: Object.fromEntries(Object.entries(memberHits).map(([k, v]) => [k, v.modules])), proxy_literals: serviceProxyCounts }, null, 1));

// ---- endpoints (all modules) ----
const SKIP_PATH = /^\/(userdisk|userdata|oem|system|data|proc|dev|tmp|sdcard|storage|etc|usr|bin|lib|var|mnt)\//;
function pathPrefix(p) {
  const segs = p.replace(/^\/+/, '').split('/');
  if (segs.length >= 3) return segs.slice(0, 2).join('/');
  return segs[0];
}
const allEndpointRows = [];
const endpointsHttp = [];
for (const [f, v] of Object.entries(atoms)) {
  const A = v.atoms;
  for (let i = 0; i < A.length; i++) {
    const a = A[i];
    if (!a.startsWith('/') || a.length < 4) continue;
    if (SKIP_PATH.test(a)) continue;
    if (/\.(png|jpg|jpeg|gif|webp|js|vue|mp3|mp4|json)$/i.test(a)) continue;
    if (a.startsWith('//')) { /* keep, e.g. //ximalayaos-... */ }
    const nx = A[i + 1] || '';
    const nm = /^[A-Za-z_][A-Za-z0-9_]*$/.test(nx) ? nx : null;
    const row = { module: f, path: a, name: nm };
    if (f.startsWith('httpRequest-')) { endpointsHttp.push(row); allEndpointRows.push(row); continue; }
    // feature modules: paths carrying an API-looking group segment
    if (/\/(api|openapi|smallClient|small_client|xxm|oauth2|ximalayaos-[a-z-]+|course|library|wish)\//.test(a) || /^\/(ximalayaos|openapi|api)[-\/]/.test(a)) allEndpointRows.push(row);
  }
}
const endpointPrefixes = {};
for (const r of allEndpointRows) { const pf = pathPrefix(r.path); endpointPrefixes[pf] = (endpointPrefixes[pf] || 0) + 1; }
const uniqEndpointPaths = [...new Set(allEndpointRows.map(r => r.path))];
fs.writeFileSync(path.join(OUT, 'endpoints.json'), JSON.stringify({
  source_modules: [...new Set(allEndpointRows.map(r => r.module))],
  endpoint_atom_count: allEndpointRows.length,
  unique_paths: uniqEndpointPaths.length,
  httpRequest_paths: endpointsHttp.length,
  prefix_counts: Object.fromEntries(Object.entries(endpointPrefixes).sort((a, b) => b[1] - a[1])),
  endpoints: allEndpointRows
}, null, 1));

// ---- navigation ----
const navAtoms = ['navTo', 'navigateTo', 'redirectTo', 'reLaunch', 'switchTab', 'navigateBack', 'loadPage', 'unloadPage'];
const pageNames = new Set(pages.map(p => p.name_atom).filter(Boolean));
for (const p of pages) pageNames.add(p.base);
const navMods = {}; for (const k of navAtoms) navMods[k] = Object.entries(atoms).filter(([, v]) => v.atoms.includes(k)).length;
const navTargets = {};
const falconCtx = [];
for (const [f, v] of Object.entries(atoms)) {
  const A = v.atoms;
  for (let i = 0; i < A.length; i++) {
    if (A[i] === 'navTo') {
      for (let j = i + 1; j <= i + 4 && j < A.length; j++) {
        const x = A[j];
        if (pageNames.has(x) || /^[a-z][a-z0-9_]*$/.test(x) && x.length > 3 && x !== 'stringify' && x !== 'extra' && x !== 'data') {
          if (pageNames.has(x) || ['h5_activity', 'stitched_image', 'login', 'album', 'avatar_frame_detail'].includes(x) || /^[a-z_]+$/.test(x)) { navTargets[x] = (navTargets[x] || 0) + 1; break; }
        }
      }
    }
    if (A[i].includes('falcon://') && A[i] !== 'falcon://') falconCtx.push({ module: f, idx: i, atom: A[i] });
    if (A[i] === 'falcon://') falconCtx.push({ module: f, idx: i, next: A.slice(i + 1, i + 4) });
  }
}
const falconTargets = [...new Set(Object.values(atoms).flatMap(v => v.atoms.filter(a => a.startsWith('falcon://') && a.length > 9)))].sort();
const embeddedIds = [...new Set(Object.values(atoms).flatMap(v => v.atoms.filter(a => /^\d{16}$/.test(a))))].sort();
fs.writeFileSync(path.join(OUT, 'nav.json'), JSON.stringify({
  nav_atom_module_counts: navMods,
  nav_target_candidates: Object.fromEntries(Object.entries(navTargets).sort((a, b) => b[1] - a[1])),
  falcon_targets: falconTargets,
  falcon_context: falconCtx.slice(0, 40),
  embedded_16digit_ids: embeddedIds
}, null, 1));

// ---- api candidates ----
const urlAtoms = [...new Set(Object.values(atoms).flatMap(v => v.atoms.filter(a => /^https?:\/\//.test(a))))].sort();
const domainAtoms = [...new Set(Object.values(atoms).flatMap(v => v.atoms.filter(a => /^[a-z0-9.\-]+\.(com|cn|net|org)(:\d+)?$/.test(a))))].sort();
const proxyCandidates = [...new Set(Object.values(atoms).flatMap(v => v.atoms.filter(a => /^\$[a-zA-Z]/.test(a) && a.length < 40 || /Proxy$/.test(a) || /Provider$/.test(a) || /^[a-z0-9_]+_service_proxy$/.test(a))))].sort();
fs.writeFileSync(path.join(OUT, 'api_candidates.json'), JSON.stringify({ urls: urlAtoms, domains: domainAtoms, host_literals: [...new Set(Object.values(atoms).flatMap(v => v.atoms.filter(a => /^\/\/[a-z0-9.\-]+$/.test(a))))].sort(), proxy_or_provider_literals: proxyCandidates }, null, 1));

// ---- embedded appids ----
let cov = {};
try { const cj = JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', '..', 'coverage.json'), 'utf8')); const arr = Array.isArray(cj) ? cj : (cj.buckets || cj.coverage || cj.items || []); for (const b of arr) if (b && b.appid) cov[b.appid] = b.id + ' ' + b.title; } catch (e) {}
const allAtomsSet = new Set(Object.values(atoms).flatMap(v => v.atoms));
const ids = [...allAtomsSet].filter(a => /^\d{16}$/.test(a)).sort();
const idRows = ids.map(id => ({ appid: id, coverage: cov[id] || null, modules: Object.entries(atoms).filter(([, v]) => v.atoms.includes(id)).map(([f]) => f).slice(0, 12), module_count: Object.entries(atoms).filter(([, v]) => v.atoms.includes(id)).length }));
fs.writeFileSync(path.join(OUT, 'embedded_appids.json'), JSON.stringify({ count: ids.length, matched_coverage: idRows.filter(r => r.coverage).length, ids: idRows }, null, 1));

// ---- stats ----
const stats = {
  appid: m.appid, appName: m.appName, version: m.version, quickjs: m.quickjs, meta: m.meta,
  manifest_bytes: fs.statSync(path.join(APPDIR, 'manifest.json')).size, manifest_sha256: sha256(path.join(APPDIR, 'manifest.json')), manifest_md5: md5(path.join(APPDIR, 'manifest.json')),
  files_total: files.length, bytes_total: files.reduce((a, f) => a + fs.statSync(path.join(APPDIR, f)).size, 0),
  js_bin_total: jsBins.length, js_bin_bytes: jsBytes, js_bin_providers: jsBins.filter(f => f.startsWith('providers/')).length,
  atoms_total: totalAtoms, atoms_wide_total: totalWide, atoms_wide_unique: wideUniqueSet.size, non_ascii_atoms_unique: wideUnique.size, atom_versions: verCount,
  credential_like_atoms_masked: maskedAtoms,
  dep_nodes: dep.node_count, dep_edges: dep.edge_count, dep_dangling: dep.dangling_count, dep_roots_indeg0: roots.length,
  pages_count: pages.length, pages_named: pages.filter(p => p.name_atom).length, pages_entry_exists: pages.filter(p => p.entry_exists).length, themes: themeAtoms.length,
  scope_ids: scopeIds.length, vue_files: vueFiles.length,
  cert_entries: certKeys.length, cert_matched: certOk, cert_mismatch: mismatches.length, cert_not_on_disk: missingOnDisk.length, disk_not_in_cert: badPairs.length,
  so_on_disk: soFiles.length, so_bytes: soFiles.reduce((a, f) => a + fs.statSync(path.join(APPDIR, f)).size, 0),
  images_disk: imgFiles.length, images_bytes: imgFiles.reduce((a, f) => a + fs.statSync(path.join(APPDIR, f)).size, 0), images_referenced: referenced.length,
  urls: urlAtoms.length, domains: domainAtoms.length, host_literals: [...new Set(Object.values(atoms).flatMap(v => v.atoms.filter(a => /^\/\/[a-z0-9.\-]+$/.test(a))))].length, falcon_targets: falconTargets.length, endpoints: uniqEndpointPaths.length, endpoint_rows: allEndpointRows.length, embedded_appids: ids.length,
  hook_counts: Object.fromEntries(Object.entries(hookMods).map(([k, v]) => [k, v.length]))
};
fs.writeFileSync(path.join(OUT, 'stats.json'), JSON.stringify(stats, null, 1));
console.log(JSON.stringify(stats, null, 1));