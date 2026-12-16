#!/usr/bin/env node
// L5-37 喜马拉雅少儿 native library scan (rubric A: .so API table, native bridge).
// Usage: node elf_scan.mjs <installed_slot_dir> [out_dir]
// Parses ELF64 .dynsym/.dynamic of app-bundled libs/*.so; emits derived JSON/TXT only.
// Raw .so stays in scratch (Tier 0). No build paths, keys or credentials are written.
import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import { fileURLToPath } from 'url';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const APPDIR = process.argv[2];
const OUT = process.argv[3] || __dirname;
if (!APPDIR || !fs.existsSync(APPDIR)) { console.error('usage: node elf_scan.mjs <installed_slot_dir> [out_dir]'); process.exit(2); }

function demangleSimple(sym) {
  if (!sym.startsWith('_ZN')) return null;
  let i = 3; const parts = [];
  while (i < sym.length) {
    if (!/[0-9]/.test(sym[i])) break;
    let j = i; while (j < sym.length && /[0-9]/.test(sym[j])) j++;
    const n = parseInt(sym.slice(i, j), 10);
    parts.push(sym.slice(j, j + n)); i = j + n;
  }
  return parts;
}
function cstr(b, base, off) { let e = off; while (b[base + e] !== 0) e++; return b.toString('utf8', base + off, base + e); }
function scanElf(file) {
  const b = fs.readFileSync(file);
  if (b.toString('latin1', 0, 4) !== '\x7fELF') throw new Error('not elf: ' + path.basename(file));
  const cls = b[4], etype = b.readUInt16LE(16), mach = b.readUInt16LE(18);
  const shoff = Number(b.readBigUInt64LE(40)), shentsize = b.readUInt16LE(58), shnum = b.readUInt16LE(60), shstrndx = b.readUInt16LE(62);
  const secs = [];
  for (let i = 0; i < shnum; i++) {
    const o = shoff + i * shentsize;
    secs.push({ nameOff: b.readUInt32LE(o), type: b.readUInt32LE(o + 4), flags: Number(b.readBigUInt64LE(o + 8)), addr: Number(b.readBigUInt64LE(o + 16)), off: Number(b.readBigUInt64LE(o + 24)), size: Number(b.readBigUInt64LE(o + 32)), link: b.readUInt32LE(o + 40), info: b.readUInt32LE(o + 44), entsize: Number(b.readBigUInt64LE(o + 56)) });
  }
  const shstr = secs[shstrndx];
  for (const s of secs) s.name = cstr(b, shstr.off, s.nameOff);
  const byName = Object.fromEntries(secs.map(s => [s.name, s]));
  const dynsym = byName['.dynsym'], dynstr = secs[dynsym.link];
  const syms = [];
  for (let i = 0; i < dynsym.size / dynsym.entsize; i++) {
    const o = dynsym.off + i * dynsym.entsize;
    const stName = b.readUInt32LE(o), stInfo = b[o + 4], stShndx = b.readUInt16LE(o + 6), stValue = Number(b.readBigUInt64LE(o + 8)), stSize = Number(b.readBigUInt64LE(o + 16));
    if (!stName) continue;
    syms.push({ name: cstr(b, dynstr.off, stName), bind: stInfo >> 4, type: stInfo & 0xf, shndx: stShndx, value: stValue, size: stSize });
  }
  const dyn = byName['.dynamic']; const needed = []; let soname = ''; const rpaths = [];
  if (dyn) for (let o = dyn.off; o < dyn.off + dyn.size; o += 16) {
    const tag = Number(b.readBigInt64LE(o)), val = Number(b.readBigUInt64LE(o + 8));
    if (tag === 0) break;
    if (tag === 1) needed.push(cstr(b, dynstr.off, val));
    else if (tag === 14) soname = cstr(b, dynstr.off, val);
    else if (tag === 15 || tag === 29) rpaths.push(cstr(b, dynstr.off, val));
  }
  const defined = syms.filter(s => s.shndx !== 0), undef = syms.filter(s => s.shndx === 0);
  const types = {}; for (const s of defined) types[s.type] = (types[s.type] || 0) + 1;
  const proxies = {};
  for (const s of defined) {
    if (s.type !== 2) continue;
    const p = demangleSimple(s.name);
    if (!p || p.length < 2 || !p[1]) continue;
    if (/Proxy$/.test(p[0])) (proxies[p[0]] ||= []).push(p[1]);
  }
  for (const k of Object.keys(proxies)) proxies[k] = [...new Set(proxies[k])].sort();
  const buildIdSec = byName['.note.gnu.build-id'];
  const buildIdEnd = buildIdSec ? b.toString('hex', buildIdSec.off + buildIdSec.size - 20, buildIdSec.off + buildIdSec.size) : null;
  // printable strings (>=4)
  const strings = []; let cur = '';
  for (let i = 0; i <= b.length; i++) { const c = i < b.length ? b[i] : 0; if (c >= 32 && c < 127) cur += String.fromCharCode(c); else { if (cur.length >= 4) strings.push(cur); cur = ''; } }
  const moduleNames = ['xmlyNativeSDK', 'xmlyDownload', 'xmlyPlayer'].filter(n => strings.includes(n));
  const sdkIdx = strings.indexOf('xmlyNativeSDK');
  const sdkMethods = [];
  if (sdkIdx >= 0) for (let i = sdkIdx + 1; i < strings.length; i++) { const s = strings[i]; if (/^[A-Za-z_][A-Za-z0-9_]*$/.test(s) && s.length <= 40) sdkMethods.push(s); else break; }
  const endpointStrings = [...new Set(strings.filter(s => /^ximalayaos-[a-z0-9-]+\/[A-Za-z0-9_\-\/]+$/.test(s)))].sort();
  const selfName = [...new Set(strings.filter(s => /^libjsapi_xmly[^\/]*\.so$/.test(s)))];
  return {
    file: path.basename(file), size: b.length, sha256: crypto.createHash('sha256').update(b).digest('hex'), md5: crypto.createHash('md5').update(b).digest('hex'),
    elf: { cls, etype, mach }, soname, runpath: rpaths.join(':') || null, needed_count: needed.length, needed,
    sections_of_interest: secs.filter(s => ['.dynsym', '.rela.dyn', '.rela.plt', '.text', '.rodata', '.data', '.bss', '.init_array', '.dynamic'].includes(s.name)).map(s => ({ name: s.name, type: s.type, addr: s.addr, off: s.off, size: s.size, entsize: s.entsize })),
    dynsym_total: syms.length, defined: defined.length, undefined: undef.length, defined_types: types,
    defined_syms: defined.map(s => ({ name: s.name, type: s.type, bind: s.bind, value: s.value, size: s.size })),
    undef_syms: [...new Set(undef.map(s => s.name))].sort(),
    js_proxy_classes: proxies, build_id_end: buildIdEnd,
    strings_filtered: { module_names: moduleNames, native_sdk_methods: sdkMethods, endpoint_paths: endpointStrings, self_library_names: selfName }
  };
}
const libDirs = [path.join(APPDIR, 'libs')].filter(d => fs.existsSync(d));
const soFiles = [];
for (const d of libDirs) for (const f of fs.readdirSync(d).sort()) if (f.endsWith('.so')) soFiles.push(path.join(d, f));
const out = {}; for (const f of soFiles) out[path.basename(f)] = scanElf(f);
fs.writeFileSync(path.join(OUT, 'so_elf.json'), JSON.stringify(out, null, 1));

// ---- API table summary ----
const api = { libraries: [] };
for (const [f, v] of Object.entries(out)) {
  const def = v.defined_syms;
  const clsMethods = {};
  for (const s of def) { if (s.type !== 2) continue; const p = demangleSimple(s.name); if (!p || p.length < 2) continue; (clsMethods[p[0]] ||= []).push(p[1]); }
  for (const k of Object.keys(clsMethods)) clsMethods[k] = [...new Set(clsMethods[k])];
  const moduleInit = def.filter(s => /module_init_jsapis$/.test(s.name) || s.name === 'custom_init_jsapis').map(s => s.name).sort();
  const cExports = def.filter(s => s.type === 2 && s.bind === 1 && !s.name.startsWith('_Z')).map(s => s.name).sort();
  const jsRuntimeImports = v.undef_syms.filter(s => /^JS_|^__JS_|^registerCModuleLoader$|^jquick_/.test(s));
  const keyClasses = ['XmJSMediaPlayerProxy', 'XmJSDownloadProxy', 'XmPlayerManager', 'XmDownloadManager', 'XmAccountManager', 'XmSubscribeManager', 'XmParentManager', 'XmLogManager', 'XmDailyTaskManager', 'XmHttpRequest', 'XmNativeAPI'];
  api.libraries.push({ file: f, size: v.size, sha256: v.sha256, needed: v.needed, module_init_symbols: moduleInit, exported_c_functions: cExports, js_proxy_classes: v.js_proxy_classes, js_runtime_imports: jsRuntimeImports, key_class_methods: Object.fromEntries(keyClasses.filter(c => clsMethods[c]).map(c => [c, clsMethods[c]])), strings_filtered: v.strings_filtered });
}
fs.writeFileSync(path.join(OUT, 'so_api.json'), JSON.stringify(api, null, 1));

// ---- filtered strings text (API-relevant only) ----
const lines = [];
for (const [f, v] of Object.entries(out)) {
  lines.push('== ' + f + ' ==');
  lines.push('module_names: ' + v.strings_filtered.module_names.join(', '));
  lines.push('native_sdk_methods: ' + v.strings_filtered.native_sdk_methods.join(', '));
  for (const [cls, members] of Object.entries(v.js_proxy_classes)) lines.push('proxy ' + cls + ': ' + members.join(', '));
  lines.push('module_init_symbols: ' + (v.defined_syms.filter(s => /module_init_jsapis$/.test(s.name)).map(s => s.name).join(', ')));
  lines.push('exported_c_functions_64: ' + v.defined_syms.filter(s => s.type === 2 && s.bind === 1 && !s.name.startsWith('_Z')).length);
  lines.push('endpoint_paths_in_so: ' + v.strings_filtered.endpoint_paths.length);
  for (const e of v.strings_filtered.endpoint_paths) lines.push('  ' + e);
}
fs.writeFileSync(path.join(OUT, 'so_strings_filtered.txt'), lines.join('\n') + '\n');
for (const [f, v] of Object.entries(out)) console.log(f, v.size, v.sha256.slice(0, 12), 'dynsym', v.dynsym_total, 'defined', v.defined, 'undef', v.undefined, 'needed', v.needed_count, 'proxies', Object.entries(v.js_proxy_classes).map(([c, m]) => c + ':' + m.length).join(', '), 'methods', v.strings_filtered.native_sdk_methods.length);
