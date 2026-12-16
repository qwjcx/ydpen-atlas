#!/usr/bin/env node
// X-04 FIT/boot image probe (read-only). Usage: node fit_probe.js <fw_dump_dir> -> JSON on stdout
import fs from 'node:fs';
import path from 'node:path';
const dir = process.argv[2];
if (!dir) { console.error('usage: node fit_probe.js <fw_dump_dir>'); process.exit(2); }

function parseFDT(buf, off) {
  if (buf.readUInt32BE(off) !== 0xd00dfeed) throw new Error('not fdt');
  const h = { totalsize: buf.readUInt32BE(off + 4), off_dt_struct: buf.readUInt32BE(off + 8), off_dt_strings: buf.readUInt32BE(off + 12), version: buf.readUInt32BE(off + 20), last_comp_version: buf.readUInt32BE(off + 24), size_dt_strings: buf.readUInt32BE(off + 32), size_dt_struct: buf.readUInt32BE(off + 36) };
  let p = off + h.off_dt_struct; const end = p + h.size_dt_struct - 4; const strs = off + h.off_dt_strings;
  const cstr = pos => { let e = pos; while (buf[e] !== 0) e++; return buf.toString('latin1', pos, e); };
  const root = { name: '', props: {}, kids: [] }; const stack = [root];
  while (p < end) {
    const tok = buf.readUInt32BE(p); p += 4;
    if (tok === 1) { const e = buf.indexOf(0, p); const name = buf.toString('latin1', p, e); p = (e + 1 + 3) & ~3; const node = { name, props: {}, kids: [] }; stack[stack.length - 1].kids.push(node); stack.push(node); }
    else if (tok === 2) stack.pop();
    else if (tok === 3) { const len = buf.readUInt32BE(p); const noff = buf.readUInt32BE(p + 4); p += 8; const name = cstr(strs + noff); const val = buf.subarray(p, p + len); stack[stack.length - 1].props[name] = val; p = (p + len + 3) & ~3; }
    else if (tok === 4) continue;
    else if (tok === 9) break;
  }
  return { header: h, root: root.kids[0] };
}
const find = (node, name) => (node.kids || []).find(k => k.name === name) || null;
const str = v => v ? v.toString('latin1').replace(/\0+$/, '').replace(/\0/g, ',') : null;
const u32 = v => v && v.length === 4 ? v.readUInt32BE(0) : null;
const CST = 'UTC+8';
function cst(ts) { const d = new Date((ts + 8 * 3600) * 1000); return d.toISOString().replace('T', ' ').slice(0, 19) + ' ' + CST; }

function fmtProps(node) {
  const o = {};
  for (const [k, v] of Object.entries(node.props)) {
    if (['timestamp', 'data-size', 'data-position', 'load', 'entry', 'rollback-index', 'totalsize'].includes(k)) o[k] = u32(v);
    else if (['hash', 'value'].includes(k)) o[k + '_len'] = v.length;
    else o[k] = str(v);
  }
  for (const kid of node.kids) {
    if (kid.name === 'hash') { o.hash = { algo: str(kid.props.algo), value_bytes: kid.props.value ? kid.props.value.length : 0 }; }
    else if (kid.name === 'signature') {
      const s = {};
      for (const [k, v] of Object.entries(kid.props)) s[k] = (k === 'value') ? { value_bytes: v.length } : str(v);
      s.has_value = Object.prototype.hasOwnProperty.call(kid.props, 'value');
      o.signature = s;
    } else { o[kid.name] = fmtProps(kid); }
  }
  return o;
}

const out = { scope: 'fw_dump partition images: FIT header/timestamp/signature nodes + kernel/U-Boot banner (read-only)', images: {}, banners: {}, avb_footer: null };
for (const f of ['boot_a.img', 'boot_b.img', 'uboot_a.img', 'uboot_b.img', 'recovery.img']) {
  const buf = fs.readFileSync(path.join(dir, f));
  const t = parseFDT(buf, 0); const r = t.root;
  const ts = u32(r.props.timestamp);
  out.images[f] = {
    bytes: buf.length, fdt_header_totalsize: t.header.totalsize, fit_totalsize: u32(r.props.totalsize),
    fdt_version: t.header.version,
    timestamp: ts, timestamp_utc: ts ? new Date(ts * 1000).toISOString().replace('.000Z', 'Z') : null, timestamp_cst: ts ? cst(ts) : null,
    description: str(r.props.description),
    images: Object.fromEntries(find(r, 'images').kids.map(k => [k.name, fmtProps(k)])),
    configurations: Object.fromEntries(find(r, 'configurations').kids.map(k => [k.name, fmtProps(k)]))
  };
  const s = buf.toString('latin1');
  if (f.startsWith('boot') || f === 'recovery.img') {
    const i = s.indexOf('Linux version 5.10'); let e = s.indexOf('\x00', i); if (e < 0 || e - i > 330) e = i + 330;
    out.banners[f] = s.slice(i, e).replace(/[^\x20-\x7e]/g, ' ').trim();
  } else {
    const i = s.indexOf('U-Boot 2017.09'); let e = s.indexOf('\x00', i);
    out.banners[f] = s.slice(i, e > i ? e : i + 80);
  }
}
// AVB footer probe on system_a.img tail (no full read)
const st = fs.statSync(path.join(dir, 'system_a.img')); const fd = fs.openSync(path.join(dir, 'system_a.img'), 'r');
const tail = Buffer.alloc(65536); fs.readSync(fd, tail, 0, 65536, st.size - 65536); fs.closeSync(fd);
out.avb_footer = { system_a_bytes: st.size, tail_scan_bytes: 65536, AVBf_magic_in_tail: tail.indexOf(Buffer.from('AVBf')) >= 0, android_verified_boot_string_in_tail: tail.indexOf(Buffer.from('Android Verified Boot')) >= 0 };
process.stdout.write(JSON.stringify(out, null, 1) + '\n');
