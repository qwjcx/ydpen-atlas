# L7-01 证据包：域名与端点（Tier 1 公开脱敏）

范围：W1–W7 已有 76 张卡片（L0–L6 + L7-02）对应的 `evidence/<bucket>/` 文本证据 + `docs/*.md` + `numbers.json`。
不包含：Tier 0 原始物（.so / .amr / 二进制），同批在写桶（L7-03、L7-04 及 W8 新桶）的产物，任何完整 SN / 凭据值 / 本机绝对路径 / 设备 IP。

## 方法（可复算）

| 脚本 | 输入 | 输出 | 说明 |
|---|---|---|---|
| `extract_endpoints.mjs` | `docs/`（76 张既有卡）、`evidence/<scope>/**` 文本（≤6 MB，扩展名白名单）、`numbers.json`、各桶 `manifest.json` | `endpoints.tsv`、`hosts.tsv`、`summary.json` | 正则提取 URL（http/https/ws/wss）与 youdao/ximalaya/netease/127.net 主机名；按主机启发式分类 prod/test/inner/corp/third-party-cdn/non-endpoint/other；E-ID 由各桶 manifest 按证据文件路径反查。 |
| `build_curated.mjs` | `curated_meta.json`、`hosts.tsv` | `curated_endpoints.tsv` | 人工整理的 50 个业务主机（用途、协议、路径样例、置信）与自动扫描的 E-ID/桶合并并强校验 env 一致。 |
| `verify_curated.mjs` | `curated_endpoints.tsv`、`endpoints.tsv`、`hosts.tsv`、各桶 `manifest.json` | `verify_report.json` | 逐行校验：主机在 raw 扫描中存在；每个 E-ID 可在 in-scope manifest 解析；输出 env 计数与明文 http 主机清单。 |
| `eid_index.tsv` | 各桶 `manifest.json` | `eid_index.tsv` | 本卡引用的 80 个 E-ID → bucket / 文件 / 描述。 |
| `spotcheck.txt` | 原始证据文本 | `spotcheck.txt` | 14 条锚点字符串命中抽查（14/14 HIT）。 |

复算（仓库根目录，仅需 Node）：

```
node evidence/L7-01/extract_endpoints.mjs
node evidence/L7-01/build_curated.mjs
node evidence/L7-01/verify_curated.mjs
```

## 关键口径

- E 编号 = `E-<sha256[:12]>`，由本包 `manifest.json` 条目 sha256 前 12 位给出；`eid_index.tsv` 只是索引，权威仍在各来源桶 manifest。
- host 分类：`prod` = 生产域名；`test` = 带 -test/-test2 / .site / chat-dictpen / test-stream 等测试命名；`inner` = *.inner.youdao.com；`corp` = *.corp.youdao.com；`third-party/cdn` = ximalaya / netease / 127.net CDN；`non-endpoint` = 日志串或邮箱（wwww.youdao.com、rd.netease.com）；`other` = 文档中的开源/标准引用（w3.org、github 等，不入业务表）。
- 分类是启发式（见脚本 envOf），业务口径以 `curated_endpoints.tsv` 与卡片表为准。

## 限制

- 只读文本证据：不重新解析 .so/.amr 本体（Tier 0 不入公开仓库），不联网、不抓包 — 无法提供运行期证据，卡级深度 II。
- 扫描上限：单文件 ≤6 MB、文本扩展名白名单；二进制内字符串（Tier 0）未直接扫描。
- 路径计数以 numbers.json 与来源桶证据 JSON 为准；本包不重新推导 .so 内的路径全集。
- `fanyi.youdao.com` 三条模板串只出现在 `evidence/L7-02/notes.md`（E-6ff709587147）与 L5-16 卡片正文；`chat(-dictpen).youdao.com/ws/scanner` 仅在 L5-16 卡片正文，公开证据文本 0 命中（卡片内标【未知】）。
