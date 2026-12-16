# L8-03 凭据硬编码态 · 证据包（Tier 1 公开脱敏）

> 桶：L8-03 ｜ rubric F ｜ 快照 SNAP-2026-12-15 ｜ 生成 2026-12-16 ｜ 主管 Lead（owner w9）
> 证据 ID 规则：`E-<sha256[:12]>`，别名 `L8-03#n` 与 E 编号的完整映射见 `manifest.json`。

## 1. 范围与结论口径

本包是全库「凭据样字面量」的总账证据：只登记类型、位置、长度/形态、共享关系与风险，
**不收录任何原值、前缀、后缀、或明文指纹**。凭据样字面量指：appKey/appSecret、keyId/secretKey、
固定签名盐值/密钥、`key=` 值、高熵随机串、以及设备侧口令哈希（adbd_auth.sh MD5、/etc/shadow）。

结论以 `cred_ledger.json` / `cred_clusters.json` 为准，本 README 只描述方法与边界。

## 2. 原料

- 公开卡 88 张（`docs/L*.md`）中的凭据/脱敏/安全章节与 `conflicts.md` C-055…C-098 等条目；
- 各桶 `evidence/<id>/` 已脱敏的派生文件（manifest 的 alias/E 编号见 `cred_evidence_map.tsv`）；
- rootfs_x 只读复核（服务器）：17 个预设 `.amr`（ZIP，内存读取成员）与 `oem/YoudaoDictPen/output/configs/{speechasr,poemrecite}/` 配置；
- 私有原始 vault 的只读补测（相对名 `vault_evidence_raw/<id>/`，Tier 0 不公开）：L5-18 / L5-23 / L5-25 / L5-29 / L5-35 / L5-38 原始成员与 .so 字符串。

未联网、未抓包、未打开小程序、未运行目标代码、未尝试任何凭据有效性、未写设备、未改任何其它桶文件。

## 3. 文件

| 文件 | 说明 |
|---|---|
| `cred_ledger.json` | 凭据硬编码总账：28 个条目；类型/位置/长度形态/共享簇/是否每设备唯一/轮换/风险/证据引用 |
| `cred_clusters.json` | 同值共享簇 K01–K06 与 20 条单例关注项（长度/形态/位置；无值无哈希） |
| `rescan_rootfs_metadata.json` | 本轮 rootfs_x 只读复核的逐桶元数据（偏移/length/字符类/同值标记） |
| `rescan_vault_metadata.json` | 本轮私有 vault 只读补测元数据（同上；无原值） |
| `cred_evidence_map.tsv` | 桶 / 发现 / 本桶条目 / 簇 / 源证据 EID 的对照 |
| `scripts/raw_cred_metadata.py` | 私有 vault 只读测量脚本（CLI：`--vault-root` 或环境变量 `L8_03_VAULT_ROOT`） |
| `scripts/server_cred_metadata.py` | rootfs_x 只读测量脚本（环境变量 `ROOTFS_X`；内存读 .amr，不落盘） |
| `scripts/build_clusters.py` / `build_ledger.py` / `build_rescan.py` | 由元数据生成三个 JSON 的构建脚本（不含值） |
| `scripts/redact_check.py` / `redact_check.txt` | 本桶文档+证据的脱敏自检脚本与输出 |

## 4. 复现（只读；均为相对/环境变量路径）

```sh
# (a) rootfs_x 只读复核（在服务器/装有 python3 的环境，ROOTFS_X 指向解包树）
export ROOTFS_X=<rootfs_x 解包目录>
python3 scripts/server_cred_metadata.py > server_metadata.json

# (b) 私有 vault 只读补测（本地，VAULT_ROOT 指向私有 vault 根）
export L8_03_VAULT_ROOT=<vault_evidence_raw 的父目录>
python3 scripts/raw_cred_metadata.py --out vault_metadata.json

# (c) 重建本包 JSON（不使用任何凭据值）
python3 scripts/build_clusters.py && python3 scripts/build_ledger.py && python3 scripts/build_rescan.py
```

口径：QuickJS atom 表按 版本字节=1 → leb128 atom 数 → (len<<1|wide) 逐条读取 UTF-8/UTF-16LE；
.so 字符串取可打印 ASCII（>=4）；credential-like 规则见各源桶证据与本包脚本。
同值关系用内存内 SHA-256（随机 nonce）聚簇后只输出簇成员/相等布尔，哈希与值均不写入公开文件。

## 5. 关键结论（详见卡片）

- 跨桶同值簇 6 个：K01（13 字符 @#，6 桶）、K02（13 字符 @，5 app + libjsapi_export_core.so）、
  K03（13 字符 @#，L5-11 key= / L5-35 / L5-38）、K04（16 hex = poemrecite appKey）、
  K05（32 alnum = poemrecite appSecret）、K06（`key=`+31 字符，L5-18/L5-29）。
- L6-08 `poemrecite.json` 的 appKey/appSecret 与 L5-14/L5-18/L5-19/L5-24 包内硬编码完全同值。
- 4 条互不相同的 13 字符符号混合固定串：K01、K02、K03 与 L5-24 native 的 K10。
- L5-37：102 条模式掩码（numbers.json 既有口径）中，xmlyNativeSdk 占 24 条、20 条邻接 appKey/appSecret/appSN/appSecretOpenPlatform；其余多为样式/路径长串的启发式命中。
- 未发现任何每设备唯一的硬编码凭据；同固件/同 app 版本的所有设备共享同一字面量。
- 新增发现（源桶卡未登记）：L5-18 .so 的 `key=` 串与 L5-29 同值（K06）；L5-21 libbusiness_mathbook.so@0xb805 属 K02；L5-24 libbusiness_photograph_reading.so@0x2e655 另有一条 13 字符串；libjsapi_export_core.so@0xeb57c 属 K02。

## 6. 脱敏与局限

- 公开文件绝不含原值/前缀/后缀；长度与字符类（大小写/数字/符号/是否 hex/@/#）是唯一形态信息。
- 未验证任何字面量是否仍有效、归属哪个服务、是否可被服务端接受；未尝试利用。
- L7-04 的 `<REDACTED-CRED len=N>` 为宽规则（长度>=10 且 >=3 字符类），含路径/surrogate 文本/shm 名等误报，不能当凭据清单。
- L5-15 的 `scrub_evidence.py` 原第 20 行两段字符串拼接保留 11 字符疑似口令全部片段的语句已于 2026-12-16 删除（G5 缺陷已修复；新条目 `L5-15#37 → E-05867794df14`，1,386 B；旧条目已废）；本包不复写该值或片段。
- L5-11 README 的 `key=<40+字符>` 与实测（值 13/14/14 字符）不一致；本包以实测为准并登记 Proposal。
- L5-21 导出时剔除的 60 条高熵/凭据候选未保留长度/形态，无法逐条审计。
- Tier 0 原料（.amr、.so、原始字符串）不在本包；仅保留派生元数据/脚本。
