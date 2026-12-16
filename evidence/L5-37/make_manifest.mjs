#!/usr/bin/env node
// Build evidence/L5-37/manifest.json (E id = sha256[:12], alias bucket#n).
// Usage: node make_manifest.mjs
import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import { fileURLToPath } from 'url';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const BUCKET = 'L5-37';
const DESCS = {
  'README.md': ['证据包说明与复现（replay）', 'replay'],
  'analyze_app.mjs': ['静态解剖脚本：manifest/cert 对账、QuickJS atom 表、require 图、pages、hooks、UI 串、图片、JSAPI 词法命中、端点、导航、内嵌 appid', 'replay'],
  'elf_scan.mjs': ['原生库 ELF64 扫描：dynsym/dynamic/代理类/模块 init/导出 C 函数/过滤串', 'replay'],
  'device_probe.sh': ['设备只读探针脚本（stdin 交给 sh -s；占位符 <pen-ip> <key>）', 'replay'],
  'device_probe.txt': ['设备只读探针输出（pkg 目录数、槽位 a、文件计数、du、libs、md5、data 计数、miniapp pid/maps 命中 0）', 'recorded'],
  'app_audit.txt': ['manifest/cert/磁盘对账与逐文件 sha256/md5（非图片）', 'replay'],
  'atom_tables.json': ['234 个 js.bin 的 QuickJS atom 表（48,108 atom；凭据样 atom 已掩码 102 条）', 'replay'],
  'depgraph.json': ['require 依赖图：234 节点 / 1,681 边 / 0 悬空 / 111 个入度 0 根', 'replay'],
  'pages.json': ['app.js.bin pages 段：109 个路由 + 13 个 app 主题 + 105 个 name atom + 路由→入口模块映射（109/109）', 'replay'],
  'preset_lookup.txt': ['服务器 rootfs_x 只读查找：本 appid 0 命中（无预设 .amr）；oem presetpkgs 37 个条目', 'recorded'],
  'hooks.json': ['生命周期钩子/渲染标记：app 钩子、各钩子模块数、205 个 data-v scope id、315 个 .vue 标记', 'replay'],
  'ui_strings.json': ['非 ASCII（中文）UI 串：按模块与去重表（1,257 宽 atom / 983 去重宽串）', 'replay'],
  'img_audit.json': ['423 张图片与 JS 引用审计（382 张被引用；未引用 41）', 'replay'],
  'jsapi_usage.json': ['JSAPI 词法下界：core 17 模块/16 类、secondary 10 类；模块字面量命中与唯一成员名命中', 'replay'],
  'endpoints.json': ['端点表：24 个模块中 219 条路径 atom、205 个唯一路径；httpRequest 55 条；按前缀计数', 'replay'],
  'nav.json': ['导航词法：navTo 74 模块 / switchTab 5 / unloadPage 3；候选目标；falcon:// 目标 1；内嵌 16 位 ID 23 个', 'replay'],
  'api_candidates.json': ['URL 15 / host 字面量 9 / 域 1 / $ 与 proxy|provider 字面量（词法候选）', 'replay'],
  'embedded_appids.json': ['23 个 16 位 appid 常量（22 个在 baseInfo 与名称成对）；13 个与 coverage.json 对应', 'replay'],
  'stats.json': ['本桶统计汇总（文件/字节/atom/图/页面/钩子/端点/JSAPI）', 'replay'],
  'so_elf.json': ['原生库 ELF 全量：1,831,448 B、sha256、dynsym 2,183（已定义 1,944 / 未定义 239）、needed 14、代理类成员', 'replay'],
  'so_api.json': ['原生 API 表：3 个模块 init + custom_init_jsapis、64 个 C 导出函数、2 个 Xm*Proxy 类（7+22 成员）、关键类方法数、模块名与 12 个 nativeSDK 方法', 'replay'],
  'so_strings_filtered.txt': ['原生库过滤串（仅 API/模块名/端点路径，不含密钥与构建路径）', 'replay'],
  'make_manifest.mjs': ['manifest 生成脚本', 'replay']
};
const files = fs.readdirSync(__dirname).filter(f => f !== 'manifest.json' && fs.statSync(path.join(__dirname, f)).isFile()).sort();
const entries = [];
let n = 0;
for (const f of files) {
  const p = path.join(__dirname, f);
  const b = fs.readFileSync(p);
  const sha = crypto.createHash('sha256').update(b).digest('hex');
  const d = DESCS[f] || ['（未登记描述）', 'replay'];
  n++;
  entries.push({ alias: BUCKET + '#' + n, eid: 'E-' + sha.slice(0, 12), file: 'evidence/' + BUCKET + '/' + f, bytes: b.length, sha256: sha, tier: 'Tier 1', mode: d[1], desc: d[0] });
}
const manifest = {
  bucket: BUCKET, title: '喜马拉雅少儿', rubric: 'A', snapshot: 'SNAP-2026-12-15', generated: '2026-12-15',
  appid: '8080292001695606', version: '5.1.10',
  source: {
    installed_slot: '/userdisk/secondary/miniapp/data/mini_app/pkg/8080292001695606/a/',
    preset_amr_in_rootfs_x: null, note: 'rootfs_x 中未找到该 appid 的 .amr（find 0 命中）；原料为设备已安装槽 a/ 的只读 tar 导出，解包到仓库外 scratch，原始树未入库',
    manifest_md5: 'f84ee7376f6ca2b591d6c1910bc1fd75', app_js_bin_md5: '005e0ec5aeb920b9c3be6eeabd3177c5'
  },
  redaction: [
    'credential-like atom 按模式掩码（>=24 hex、>=20 大小写+数字混合、>=32 alnum token、appSN 形态、>=24 小写+数字）；共 102 条，只记数量',
    'atom 内 IPv4 掩码为 <ip>，盘符/家目录绝对路径掩码为 <abs-path>（本快照均未命中）',
    '原生库只收录过滤后的 API/模块名/端点路径串；不含密钥、构建路径与网络凭据',
    '无完整设备 SN、无密钥/凭据值、无原始 .so/.amr/js.bin/解包树入库；设备路径均为运行态路径'
  ],
  entries
};
fs.writeFileSync(path.join(__dirname, 'manifest.json'), JSON.stringify(manifest, null, 1));
console.log('entries', entries.length);