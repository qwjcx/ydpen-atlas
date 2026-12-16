#!/usr/bin/env node
// Build evidence/X-04/manifest.json (E-<sha256[:12]>) from the bucket files (stdlib only).
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const BUCKET = path.dirname(HERE);
const ROOT = path.dirname(path.dirname(BUCKET));
const REL = path.relative(ROOT, BUCKET).split(path.sep).join('/');
const ORDER = [
  ['01_elf_census.tsv', 'replay', '1,068 ELF rows from rootfs_x: path, bytes, class, etype, machine, .comment, build-id, .symtab, .debug*, DT_RPATH/DT_RUNPATH kind + build-marker flag, dynsym count'],
  ['02_elf_summary.json', 'replay', 'aggregates of 01: compiler-family histogram, build-id present/distinct/duplicates, symtab/debug, RPATH/RUNPATH, 32-bit and ET_EXEC lists, per-top-dir table'],
  ['03_embedded_paths.json', 'replay', 'embedded path-pattern census in ELF bytes (masked: <build-root>, <ci-root>, /home/<user>/; upstream project tokens kept) + rootfs mtime statistics'],
  ['04_fit_images.json', 'replay', 'FIT parse of boot_a/b, uboot_a/b, recovery: timestamp, image nodes, configurations, signature subnode (has_value), kernel/U-Boot banners; system_a.img tail AVB probe'],
  ['05_repo_manifest.json', 'replay', 'rootfs manifest.xml (repo manifest): 196 projects by category, upstream histogram, revision stats/duplicates, samples (remote host redacted)'],
  ['06_upstream_banners.json', 'replay', 'upstream version banners in ELF bytes (glibc, OpenSSL, libcurl, FFmpeg, GStreamer, BusyBox, GnuTLS, json-c, expat, libsoup ...) with example files'],
  ['07_signing_surface.json', 'replay', 'CA bundles (bytes/sha256/cert count), public key etc/pubkey.pem (PEM/DER/alg/bits), ELF string refs, SSH host-key presence (contents not exported), preset .amr manifest signature surface'],
  ['08_version_surface.json', 'replay', '/Version, /etc/os-release (BUILD_INFO path masked), /etc/issue, local_packages.json versions, preset .amr version/otaVersion/quickjs and ZIP mtime dates'],
  ['README.md', 'recorded', 'evidence package notes: inputs, tools, replay commands, sanitization rules, limits'],
  ['scripts/elf_census.py', 'replay', 'ELF build-metadata census (pyelftools): .comment, .note.gnu.build-id, .symtab/.debug*, DT_RPATH/DT_RUNPATH kind + marker flag, dynsym count'],
  ['scripts/summarize_census.mjs', 'replay', 'Node summarizer: 01_elf_census.tsv -> 02_elf_summary.json'],
  ['scripts/build_meta_scan.py', 'replay', 'ELF path-pattern + mtime scanner with masking (only masked tokens emitted)'],
  ['scripts/fit_probe.js', 'replay', 'Node FDT/FIT parser + banner scanner + system_a tail AVB probe'],
  ['scripts/repo_manifest_scan.py', 'replay', 'repo manifest.xml summarizer (project categories, upstream, revisions; remote host redacted)'],
  ['scripts/upstream_banners.py', 'replay', 'upstream version-banner regex scanner over ELF bytes'],
  ['scripts/signing_surface.py', 'replay', 'CA bundle / public key / host-key presence / .amr manifest signature-surface scanner'],
  ['scripts/version_surface.py', 'replay', 'Version / os-release (path masked) / local_packages / preset .amr version scanner'],
  ['scripts/make_manifest.mjs', 'replay', 'manifest builder (sha256 -> E-id), Node stdlib']
];
const sha = p => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const arts = ORDER.map(([name, mode, desc], i) => {
  const p = path.join(BUCKET, name.split('/').join(path.sep));
  if (!fs.existsSync(p)) throw new Error('missing ' + name);
  const h = sha(p);
  return { alias: 'X-04#' + (i + 1), id: 'E-' + h.slice(0, 12), path: REL + '/' + name, sha256: h, bytes: fs.statSync(p).size, replay: mode, tags: ['Tier1', mode], description: desc };
});
const mf = {
  bucket: 'X-04', title: '构建与溯源', rubric: 'B', snapshot: 'SNAP-2026-12-15', generated: '2026-12-16', updated_at: '2026-12-16', schema: 'X-04 manifest v1',
  note: 'E-<sha256[:12]> 指向 evidence/X-04/ 下公开脱敏产物；Tier 0 原始探针输出（含未掩码构建路径）未留存/不在公开仓库。',
  source: { scope: 'rootfs_x 全树 1,068 个 ELF 的构建元数据 + fw_dump 分区镜像 FIT/内核/U-Boot banner + rootfs manifest.xml + 版本/签名字段面', inputs: ['inventory.json / rootfs_x (system_a.img erofs 解包树)', 'fw_dump 分区镜像 (boot_a/b, uboot_a/b, recovery, system_a)'], tools: ['server Python 3.12.3 + pyelftools 0.33 + openssl', 'local Node.js v26.15.0'] },
  redaction: ['产品构建根 → <build-root>；CI 根 → <ci-root>；buildroot output → <buildroot-out>', '/home/<user>/ 中的人名/账户名 → <user>；保留上游项目目录 token', '内网仓库 remote 地址不导出（fetch_kind=relative-dot）', 'SSH host key 只记文件名/字节数，不读内容；公钥只记 PEM 标签/DER 长/算法/位数', '无本机绝对路径；脚本以参数接收目录'],
  artifacts: arts
};
fs.writeFileSync(path.join(BUCKET, 'manifest.json'), JSON.stringify(mf, null, 2) + '\n');
for (const a of arts) console.log(a.alias, a.id, a.path, a.bytes);
