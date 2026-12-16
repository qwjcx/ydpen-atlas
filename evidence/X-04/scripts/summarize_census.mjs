#!/usr/bin/env node
// X-04 summarizer: 01_elf_census.tsv -> 02_elf_summary.json (stdlib only).
// Usage: node summarize_census.mjs <01_elf_census.tsv> [out.json]
import fs from 'node:fs';
const inp = process.argv[2];
const outPath = process.argv[3];
if (!inp) { console.error('usage: node summarize_census.mjs <tsv> [out.json]'); process.exit(2); }
const txt = fs.readFileSync(inp, 'utf8').replace(/^\uFEFF/, '');
const lines = txt.split(/\r?\n/).filter(Boolean);
const hdr = lines.shift().split('\t');
const rows = lines.map(l => { const c = l.split('\t'); const o = {}; hdr.forEach((h, i) => o[h] = c[i]); return o; });
const cnt = f => { const m = {}; for (const r of rows) { const k = f(r); m[k] = (m[k] || 0) + 1; } return m; };
const top = (m, n = 30) => Object.entries(m).sort((a, b) => b[1] - a[1]).slice(0, n);
const pct = (v, t) => +(100 * v / t).toFixed(2);
const normComment = s => { if (!s || s === '-') return '(none)'; return [...new Set(s.split(' | ').map(x => x.trim()).filter(Boolean))].join(' ; '); };
const area2 = p => p.split('/').slice(0, 2).join('/');
const total = rows.length;

const commentFam = {};
for (const r of rows) { const k = normComment(r.comment); (commentFam[k] = commentFam[k] || []).push(r.path); }
const commentFamilies = Object.entries(commentFam).sort((a, b) => b[1].length - a[1].length).map(([k, v]) => ({ comment: k, files: v.length, examples: v.slice(0, 3) }));

const noComment = rows.filter(r => r.comment === '-');
const noCommentAreas = top(cnt2(noComment, r => r.path.split('/').slice(0, 3).join('/')), 12);

const withBid = rows.filter(r => r.build_id !== '-');
const bidGroups = {};
for (const r of withBid) (bidGroups[r.build_id] = bidGroups[r.build_id] || []).push(r.path);
const dupBids = Object.entries(bidGroups).filter(([, v]) => v.length > 1).map(([k, v]) => ({ build_id: k, paths: v }));
const bidAreas = top(cnt2(withBid, r => r.path.split('/').slice(0, 3).join('/')), 12);

const rp = rows.filter(r => r.rpath_kind !== 'none');
const byTopMap = {};
for (const r of rows) {
  const t = r.path.split('/')[0];
  const b = byTopMap[t] || (byTopMap[t] = { top: t, n: 0, with_comment: 0, with_build_id: 0, symtab: 0, debug: 0, RPATH: 0, RUNPATH: 0, rpath_marker: 0 });
  b.n++; if (r.comment !== '-') b.with_comment++; if (r.build_id !== '-') b.with_build_id++;
  if (r.symtab === '1') b.symtab++; if (r.debug === '1') b.debug++;
  if (r.rpath_kind === 'RPATH') b.RPATH++; if (r.rpath_kind === 'RUNPATH') b.RUNPATH++;
  if (r.rpath_marker === '1') b.rpath_marker++;
}
const byTop = Object.values(byTopMap).sort((a, b) => b.n - a.n);

const out = {
  scope: 'rootfs_x ELF build-metadata census (all regular files with \\x7fELF magic; symlinks skipped)',
  source: '01_elf_census.tsv',
  rows: total,
  class: cnt(r => r.class),
  etype: cnt(r => r.etype),
  machine: cnt(r => r.machine),
  comment_present: total - noComment.length, comment_absent: noComment.length,
  comment_families: commentFamilies,
  no_comment_top_areas: noCommentAreas,
  build_id: {
    present: withBid.length, absent: total - withBid.length, distinct: Object.keys(bidGroups).length,
    desc_bytes: { '20': withBid.filter(r => r.build_id.length === 40).length },
    by_area3: bidAreas,
    non_module_files: withBid.filter(r => !r.path.includes('/modules/')).map(r => r.path + ' ' + r.build_id.slice(0, 12)),
    duplicates: dupBids
  },
  symtab: { present: rows.filter(r => r.symtab === '1').length, files: rows.filter(r => r.symtab === '1').map(r => r.path) },
  debug: { present: rows.filter(r => r.debug === '1').length, files: rows.filter(r => r.debug === '1').map(r => r.path) },
  rpath: {
    marker_condition: 'DT_RPATH/DT_RUNPATH value contains build-related tokens (data root, /home/, workspace, /build, hardware, out/target, jenkins)',
    none: total - rp.length,
    by_kind: cnt(r => r.rpath_kind),
    marker_files: rows.filter(r => r.rpath_marker === '1').map(r => ({ path: r.path, kind: r.rpath_kind })),
    rpath_files: rows.filter(r => r.rpath_kind === 'RPATH').map(r => r.path),
    runpath_top_areas: top(cnt2(rp.filter(r => r.rpath_kind === 'RUNPATH'), r => r.path.split('/').slice(0, 3).join('/')), 12)
  },
  special: {
    elf32: rows.filter(r => r.class === '32').map(r => r.path),
    ET_EXEC: rows.filter(r => r.etype === 'ET_EXEC').map(r => r.path),
    ET_REL: rows.filter(r => r.etype === 'ET_REL').length
  },
  by_top: byTop,
  shares_pct: { with_comment: pct(total - noComment.length, total), build_id: pct(withBid.length, total), symtab: pct(rows.filter(r => r.symtab === '1').length, total), rpath: pct(rp.length, total) }
};
function cnt2(arr, f) { const m = {}; for (const r of arr) { const k = f(r); m[k] = (m[k] || 0) + 1; } return m; }
if (outPath) fs.writeFileSync(outPath, JSON.stringify(out, null, 1) + '\n'); else process.stdout.write(JSON.stringify(out, null, 1) + '\n');
