---
id: L6-07
layer: L6
title: localdict · 本地离线词典数据
rubric: D
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: "模型/数据 · localdict（/userdisk/uresource/localdict）：117 项离线词典数据文件清单/哈希、.dat 头格式（u64 4100 等）、XOR+zlib 块结构、索引与 JSON 记录 schema；快照外设备只读探针 + libyddal_base_dict.so 静态反汇编"
owner: w7
reviewer: ""
evidence: evidence/L6-07/manifest.json
unknowns:
  - "深度为 II：未在设备上加载或调用 libyddal_base_dict.so / libfuzzy_search.so 的任何函数，仅离线按反汇编算法解码并校验了 4 个 .dat 样本；查词结果与排序未实测"
  - "局部解码只覆盖 4 个样本（charV2-patch 1,772 B、ancientword-patch 241 B、phoneme-guide 2,741 B、spell 149,995 B）；其余 96 个 .dat 仅核对头部 256 B 与全文件 sha256，未全量解码"
  - "头部字段语义未证实：u64 4100、u64 0x4000000000000060、u32 51200、u64 D、u64 文件 id（6000–6413）均只确认取值规律/与块计数的等式，业务语义（版本/块大小/字典 ID 等）为待证命名"
  - "libyddal_base_dict.so 的配置驱动 XOR（decodeXOR，四字符串 atoi 得 step/start/mask）参数来源与启用条件未定位；4 个样本均用固定流 XOR 即成功，配置驱动分支未被样本触发"
  - "index2 的 (u32 BE 偏移, 词) 配对语义只按 4 个样本对齐验证（偏移=数据块记录头偏移；词对应下一条记录），为何首条偏移为 0 且词数=cnt−1 未在源码层确认"
  - "6 个数字命名文件与 6 个 .verify（10 位 ASCII 数字、Unix 秒）用途未知；推测为词典包缓存/时间戳校验，未验证"
  - "其他 5 个伴生件中 patch.bin（3,854,013 B）、patchV2.bin（2,001,653 B）、tts.bin（127 B 非可读串）格式未解码；IrregularWords/word-frequency.txt 为文本表但消费方未证实"
  - "数据文件由 libyddal_base_dict.so 加载（YOfflineDictParser/YFirstDictParser）是静态调用链 + 路径软链推断；YFirstDictParser::open 中 16 位十六进制常量比较与这些 .dat 的关系未知"
  - "2026-12-16 只读探针是快照（SNAP-2026-12-15）外的一次实时观测；文件集合日后随词典更新变化，快照内无法复核该目录"
updated_at: 2026-12-16
---

# L6-07 · localdict（本地离线词典数据｜rubric D）

> **对象**：`/userdisk/uresource/localdict`（同 `/oem/YoudaoDictPen/output/localdict` 软链指向）。快照 SNAP-2026-12-15 的 system_a(rootfs_x) 不含 /userdisk；本卡数据面来自 2026-12-16 的**设备只读探针**（ls / sha256sum / od）+ libyddal_base_dict.so 的静态反汇编，解码在分析机离线完成（无目标库执行）。
> **深度**：II（静态解剖 + 只读字节校验）。未运行查词引擎，未写设备，按时取 II；关键主张逐条附【确证】【推断】【未知】。
> **证据**：短别名 `E-<sha256[:12]>` 解析见 `evidence/L6-07/manifest.json`。全量清单 `evidence/L6-07/out/inventory.tsv`，汇总 `out/summary.json`，样本解码校验 `out/samples.json`，探针脚本 `scripts/probe_ls_sha.sh` / `probe_heads.sh`。

## 0. 一页结论

1. `/userdisk/uresource/localdict` 共 **117 项普通文件、1,928,240,634 B**（`du -sb` 报 1,928,252,922，差 12,288 B 为目录项自身），**全部拿到 sha256**；`/oem/YoudaoDictPen/output/localdict -> /userdisk/uresource/localdict` 软链实测存在。该目录在 system_a 快照之外，属**快照外实测**。【确证】（E-f7a5232fd054、E-c18a5ad0c637、E-870ab9615217）
2. **分类**：100 个 `.dat`（**65 完整词典 + 35 patch**，总 1,906,955,549 B）、6 个纯数字命名文件（14,839,414 B）及其 6 个 `.verify`（各 10 B，共 60 B）、5 个其他文件（6,445,611 B：IrregularWords 8,908；patch.bin 3,854,013；patchV2.bin 2,001,653；tts.bin 127；word-frequency.txt 580,910）。【确证】（E-870ab9615217）
3. **100 个 `.dat` 头部同构**：offset 0 的 u64 恒为 **4100（0x1004）**；名字后的 u64 恒为 **0x4000000000000060**；u32 恒为 **51200（0xc800）**；字典 id 100 个互异（6000–6413）；配置串恒为 `index1Size=<n>&configInfo=$configInfo$_<epoch_ms>`（n 51–419881，ms 范围 2022-06-14 → 2026-08-31 UTC）。D 值总和 10,635,946。【确证】（E-3bf7324f7477、E-870ab9615217、E-c18a5ad0c637）
4. **格式在 4 个全量样本上解通并校验**（charV2-patch 1,772 B、ancientword-patch 241 B、phoneme-guide 2,741 B、spell 149,995 B）：header → index1 →（index2 块 + data 块）序列；**29 个逻辑块（= 58 段 zlib 流，每逻辑块 2 段）全部 XOR 固定流 + zlib 解压成功（eof 且压缩长度逐字节吻合）、全部 JSON 记录解析成功、每文件块计数之和 == D**，零校验错误。【确证】（E-c9f411493cf4、E-7aa5fdeffcd1）
5. **解码算法**：块前 XOR 固定流 `buf[i] ^= ((i*7) % 0x8897) & 0xff`（0x8897=34967），随后 zlib `uncompress`；与 libyddal_base_dict.so 的 `YOfflineDictParser::decodeXORDefault` / `YFirstDictParser::decode` 反汇编指令一致（另存在配置驱动 XOR 分支，样本未触发）。【确证】字节/解压（E-c9f411493cf4）；反汇编（E-7973b07b759d）【推断】两者为同一函数的运行对应
6. **index1 结构**：`u32 n1` + `$configInfo$_<ms>\t` + n1 条记录；每条 `5×u32 LE`（index2 偏移、count、index2 压缩长、data 偏移、data 压缩长）+ 词头 + `\t`；**最后一条不含词头**（单块词典 n1=1 无词头）。块间首尾相接，末块 data 末尾==文件长；`index1Size` 恰为 index1 区字节长（4 样本逐字节吻合）。【确证】（E-c9f411493cf4）
7. **index2 块**（解压后）：`$configInfo$_<ms>\t` + (cnt−1) 组（`u32 BE 偏移` + 词 + `\t`）+ 末 `u32 BE 偏移`；偏移 == data 块内 JSON 记录头起址（4 样本 100% 对齐），词数 = cnt−1 = 该块词典条目数，词对应偏移数组的下一条记录（首偏移 0 指向 `datVersion` 头记录）。【确证】字节对齐（E-c9f411493cf4）；语义命名【推断】
8. **data 块**（解压后）：cnt 条**长度前缀 + UTF-8 JSON**。长度框架：<0x40 用 1 字节；≥0x40 用 2 字节 `0x40|((len>>8)&0x3f)`、低字节 `len&0xff`（样本最大记录 953 B 已验证）。首条恒为 `{"datVersion":"N"}`（4 样本见 "11"/"2"/"2"/"3"）。【确证】
9. **JSON schema 三型**（样本内）：① 汉字 details 型：`{details:[{antonyms,end,idioms,meanings:[{example,value}],pinyin,pinyinWithNum,start,synonyms}],radical,stroke,strokeCount,structure}`；② 拼读 phonics 型：`{phonics:[{position:[int],sound:IPA}]}`；③ 发音指导型：`{guideVoice,phoneme,text,type}`；另加每块 1 条 `datVersion`。样本计数：details 8、phonics 8448、guide 106、datVersion 4。【确证】键与计数（E-c9f411493cf4）；字段语义【推断】
10. **伴生件**：`.verify` 为 10 位 ASCII 数字 = Unix 秒（5 个 1722335410=2024-07-30T10:30:10Z，1 个 1771914247=2026-02-24T06:24:07Z），与数字文件同名配对；`tts.bin` 的 sha256 `7596083ad56320e07acb302c97a6ff3a82c6e5aa48bb1d105130300610b0f811` 与 numbers.json `l6_04_tts_bin_live_sha256` 一致；`IrregularWords` 为 458 行词形/词性表，`word-frequency.txt` 为「词<TAB>频次」文本（580,910 B）。【确证】存在/哈希/数值；用途【未知】
11. **调用链（静态，来自 L3-08）**：`libyddal_business_core.so` 的 `YDictQueryConnectionPrivate::{loadDictFile,loadPatchDictFile,lookUp,lookUpWithFuzzyKey}` → `libyddal_base_dict.so` 的 `YQueryDictEngine` → `YOfflineDictParser::{open,readHeader,loadIndex2,loadData,queryDefinition}` / `YFirstDictParser` → `libfuzzy_search.so`（模糊候选）；`readHeader` 的读取序列（8,8,1+name,8,8,4,4）与本卡实测头部逐字段对应。【确证】反汇编序列（E-7973b07b759d、L3-08 E-e5eaf74168e9）；数据→解析器对应【推断】

## 1. 采集条件与判定口径

| 项 | 值/说明 | 依据 |
|---|---|---|
| 快照 | SNAP-2026-12-15；system_a(rootfs_x) 静态树**不含** /userdisk | E-f7a5232fd054、E-c18a5ad0c637 |
| 设备探针 | 2026-12-16T08:42:48+0800（设备时钟）；**只读**：ls -lan / sha256sum / od / stat / which；未写设备、未启动进程、未执行目标库 | E-57fddb2dd7f0、E-f116a892d514、E-3ed8d7a969c3 |
| 设备环境 | Linux 5.10.160 #6 SMP aarch64（主机名脱敏）；/usr/bin/sha256sum、od、gzip、zcat 可用；无 base64/无 python | E-57fddb2dd7f0 |
| 哈希吞吐 | 117 文件 1.93 GB：实时 7.15 s（real 7.15 / user 3.38 / sys 2.23） | E-f7a5232fd054 |
| 目录软链 | /oem/YoudaoDictPen/output/localdict -> /userdisk/uresource/localdict | 探针 ls -la（E-57fddb2dd7f0） |
| 解析环境 | 分析机 Python 3.12.14，仅标准库（struct/zlib/json/hashlib） | E-7aa5fdeffcd1、E-b27651edbebb |
| 原始料分层 | 全量 .dat 样本只留私有 vault（Tier 0）；公开 evidence 仅 256 B 前缀、清单哈希与派生结构摘要 | README（E-6bed72beb3f4） |
| 脱敏 | 设备主机名、服务器地址、密钥路径、IP 均不落卡/不落证据 | E-57fddb2dd7f0、scripts |

## 2. 清单与哈希

### 2.1 分类汇总（全量 117 项）【确证】（E-870ab9615217、E-c18a5ad0c637）

| 类别 | 数量 | 总字节 | 说明 |
|---|---:|---:|---|
| `.dat` 完整词典 | 65 | 1,906,079,668 | 文件名不含 patch；D 1–3,271,361（和 10,630,860） |
| `.dat` patch | 35 | 875,881 | 文件名/标题含 patch；D 2–2,983（和 5,086） |
| `.dat` 合计 | 100 | 1,906,955,549 | 100 个互异 sha256、100 个互异 dict id |
| 数字命名文件（18–19 位数字） | 6 | 14,839,414 | 无扩展名；与同名 .verify 成对 |
| `.verify` | 6 | 60 | 各 10 B；sha256 仅 2 种（数字即时间戳） |
| 其他 | 5 | 6,445,611 | IrregularWords / patch.bin / patchV2.bin / tts.bin / word-frequency.txt |
| **合计** | **117** | **1,928,240,634** | du -sb 1,928,252,922（含 dir 12,288） |

### 2.2 代表文件（全部 117 行见 `out/inventory.tsv`）【确证】

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| dictpen-charV2-patchV2.dat（样本） | 1,772 | `7e3edf16e6899ac7cceaf70c0d6235214bb0a4c15e2cf5dd068b4158377de007` |
| dictpen-ancientwordV2-patchV2.dat（样本） | 241 | `e2f8b176b410e8e39952cb764b12cb2176bacb7e8ae9c8c883cabe8f448d012b` |
| dictpen-phoneme-guideV2.dat（样本） | 2,741 | `003587e265a42ac4121b054472692e8b68e508509888435c12c869a3e612c170` |
| dictpen-spellV2.dat（样本） | 149,995 | `88f6974cb6a1abebc5e7e3de490fcbeb574fe5dafdb4169e2105b0ce07ccbf19` |
| dictpen-charV2.dat | 2,657,196 | `e04db0a516cdf0545322637777ff526273274d35d2a8b5416e630ce70023ef81` |
| dictpen-wordV2.dat | 19,981,074 | `c3ba65c37377ac71884bd5a222a5716a9da3d8e8241e6ac04ede737febcc7383` |
| dictpen-not-common-strokes2V2.dat（最大） | 256,945,254 | `d3b8c905a7d9a9e8e556d986a2ed6af597d47731e1c4567a70fd5789c37c2225` |
| 10906181943410258697（数字命名） | 12,967,115 | `19b36a8139809ac184997b392dfac7d6a96caa97c38402a7e644f2157e3915e3` |
| 10906181943410258697.verify | 10 | `ab8fa3416094550846e32ca3c19ca21ac4035dd6e156aab29b2b8ed0b036f8d9` |
| tts.bin（与 numbers.json L6-04 一致） | 127 | `7596083ad56320e07acb302c97a6ff3a82c6e5aa48bb1d105130300610b0f811` |

- 其他 5 件：IrregularWords（8,908 B，458 行，形如 `VBG singe singeing`、`NON NNS is was` 的词形/词性表【推断】）；patch.bin（3,854,013 B，sha256 `5a49c997f6af2b6b…`）；patchV2.bin（2,001,653 B，`798c8012b098a804…`）；tts.bin（上表）；word-frequency.txt（580,910 B，`f285a07b559a8cd9…`，制表符分隔词频文本）。【确证】存在/字节/哈希
- 全部 100 个 `.dat` 对应 100 个不同 dict id 与 100 个不同 sha256；6 个 `.verify` 只含 2 种内容（1722335410 ×5、1771914247 ×1）。【确证】（E-870ab9615217）

### 2.3 目录内不是 .dat 的 11 项

- 6 个数字命名文件（18–19 位十进制）：10906181943410258697（12,967,115 B）、12232230062601395832（3,780 B）、15421957452362630538（749 B）、16641998806446103422（1,698,031 B）、2206713416768428879（168,978 B）、3470207515229934628（761 B）；各自有同名 `.verify` 10 B 文本（ASCII 时间戳）。【确证】（E-c18a5ad0c637、E-870ab9615217）
- 前缀样本（256 B，`out/../raw/heads_256B`）：数字文件非文本亦非明文 zlib 头（如 749 B 样本前缀 `97 85 85 85…`），格式【未知】；`.verify` 直接解为 ASCII 数字串（如 `1722335410`）。【确证】字节；用途【未知】

## 3. `.dat` 头部格式（u64 4100…）

### 3.1 字段表（100 个 .dat 全量 + 4 样本逐字节）【确证】偏移/取值；语义列标推断

| 偏移（相对） | 类型 | 取值/规律（100 文件） | 语义（推断/未知） | 置信 |
|---|---|---|---|---|
| 0x00 | u64 LE | 恒 **4100**（0x1004），100/100 | 魔数/格式版本簇 | 【确证】取值；语义【未知】 |
| 0x08 | u64 LE | 6000–6413，100 个互异 | 词典 id / 构建号 | 【确证】取值；语义【推断】 |
| 0x10 | u8 | 名字字节长（19 种取值） | 中文显示名长度 | 【确证】 |
| 0x11 | bytes | UTF-8 中文词典名（如「汉字词典」「少儿英语拼读词典」，100 个互异） | 显示名 | 【确证】 |
| 0x11+nl | u64 LE | 恒 **0x4000000000000060**，100/100 | 固定标志/保留 | 【确证】取值；语义【未知】 |
| +0x08 | u64 LE | D：1–3,271,361；总和 10,635,946；4 样本 == Σ块 count == JSON 记录总数 | 记录总数（含每块 1 条 datVersion） | 【确证】等式；语义【推断】 |
| +0x10 | u32 LE | 恒 **51200**（0xc800），100/100 | 缓冲/块大小标记 | 【确证】取值；语义【未知】 |
| +0x14 | u32 LE | 配置串长 f：51(34)/52(18)/53(22)/54(20)/55(6) | 配置串字节长 | 【确证】 |
| +0x18 | ASCII f B | `index1Size=<n>&configInfo=$configInfo$_<epoch_ms>` | n=index1 区字节长（4 样本逐字节吻合）；ms=13 位毫秒时间戳 | 【确证】格式/等式；语义【推断】 |

- `index1Size`：67 种取值，最小 51、最大 419881；35 个 patch 中 30 个为 51，其余 157/103/612/369/78（即部分 patch 也是多块）。【确证】（E-870ab9615217）
- `cfg_ms`：范围 1655189070790（2022-06-14T06:44:30Z）– 1788175274796（2026-08-31T11:21:14Z）；同名内容时间戳与文件 mtime 不总一致（例：cfg_ms 有 2026-08 晚于文件 mtime 2024-07/2026-02）。【确证】数值；不一致原因【未知】
- `index1Size` 区起点 = 0x18 + f（即配置串后）；4 样本验证 first block offset == 起点 + index1Size（charV2-patch 109+51=160 ✓；ancientword 115+51=166 ✓；phoneme-guide 104+51=155 ✓；spell 117+736=853 ✓）。【确证】（E-c9f411493cf4）

### 3.2 头部 + 首块四样本对照【确证】（E-c9f411493cf4）

| 样本 | 字节 | id / 名 | D | nl / cfg_len / index1Size | cfg_ms | n1 | 首块 5×u32（i2off,count,i2len,doff,dlen） |
|---|---:|---|---:|---|---:|---:|---|
| dictpen-charV2-patchV2.dat | 1,772 | 6214 / 汉字词典patch | 9 | 17 / 51 / 51 | 1741058302056 | 1 | 160, 9, 92, 252, 1520 |
| dictpen-ancientwordV2-patchV2.dat | 241 | 6216 / 古代汉语词典patch | 2 | 23 / 51 / 51 | 1660819125746 | 1 | 166, 2, 45, 211, 30 |
| dictpen-phoneme-guideV2.dat | 2,741 | 6060 / 发音指导 | 107 | 12 / 51 / 51 | 1655258628709 | 1 | 155, 107, 601, 756, 1985 |
| dictpen-spellV2.dat | 149,995 | 6068 / 少儿英语拼读词典 | 8,449 | 24 / 52 / 736 | 1657869805797 | 26 | 853, 305, 1997, 53078, 3997 |

- spell 末块（第 26 块，index1 中无锚词头）：51706, 227, 1372, 147562, 2433；147562+2433 = 149,995 = 文件长。【确证】

## 4. 索引结构与 XOR+zlib 解码

### 4.1 解码流水线（4 样本 29 块全部通过）【确证】（E-c9f411493cf4、E-7aa5fdeffcd1）

```text
.dat 文件
 ├─ header（§3.1）
 ├─ index1 区（明文，长度=index1Size）
 │    u32 n1 ; "$configInfo$_<ms>" TAB
 │    n1 × { u32 i2off, count, i2clen, doff, dclen ; [headword TAB] }   # 末条省略 headword
 └─ 各块（i2 区连续 + data 区连续）
      index2 块：[i2off, i2off+i2clen)  --XOR固定流--> zlib 解压 --> "$configInfo$_<ms>" TAB + (count−1)×(u32 BE off ; word TAB) + u32 BE off_last
      data 块  ：[doff, doff+dclen)     --XOR固定流--> zlib 解压 --> count 条 [长度前缀 + UTF-8 JSON]
```

- **XOR 固定流**：`for i in 0..n-1: buf[i] ^= ((i*7) % 0x8897) & 0xff`（0x8897=34967）。反汇编 `YOfflineDictParser::decodeXORDefault`（va 0x83d8，56 B）与 `YFirstDictParser::decode`（va 0x6860）指令序列一致（`mov w6,#7; mov w4,#0x8897; mul; udiv; msub; ldrb; eor; strb`）。【确证】（E-7973b07b759d）
- **XOR 另有配置驱动分支**：`decodeXOR(this,buf,len)`（va 0x8410，148 B）从 `[this+0x380]` 的 4 个字符串 `atoi` 得 step/start/mask：`state=start&0xff; buf[i]^=(state&mask); state=(state+step)&0xff`。本卡 4 个样本用固定流即解通，未触发该分支；参数来源【未知】。【确证】指令；启用条件【未知】
- **zlib**：`uncompress` 在 `loadData`/`loadIndex2` 的 BL 目标中（L3-08 E-e5eaf74168e9）。本卡离线用 `zlib.decompress` 对每块验证：eof=True 且消费字节数 == i2clen/dclen（29/29 块）。【确证】反汇编 + 解压结果
- **压缩前数据位置**：样本中每个 i2/data 块原始首字节为 `78 9b/78 da…`（被固定流 XOR 后为合法 zlib 头：`0x78 ^ 0 = 0x78, 0x9b ^ 7 = 0x9c`）。【确证】

### 4.2 index1 记录【确证】（E-c9f411493cf4）

| 字段 | 类型 | 说明 |
|---|---|---|
| n1 | u32 LE | 块数（spell 26；单块词典 1） |
| cfgInfo | ASCII + 0x09 | `$configInfo$_<ms>`（与 header cfg 内串同值） |
| i2off, count, i2clen | 3×u32 LE | index2 块偏移/该块 JSON 记录数/压缩字节长 |
| doff, dclen | 2×u32 LE | data 块偏移/压缩字节长 |
| headword | UTF-8 + 0x09 | 锚词；最后一条无此字段（单块词典无任何锚词） |

- 对齐与守恒：相邻块 `i2off+i2clen == 下一块 i2off`，`doff+dclen == 下一块 doff`；末块 `doff+dclen == 文件长`；`Σcount == D`。4 样本全部成立（0 例外）。【确证】
- 词头测试（spell）：26 条 index1 记录中前 25 条带词头（appointment, better, cabinet, chook, content, definition, dump, face, frequent, grub, huff, join, loo, mint, O.K., pendulum, poverty, received, sale, shuttlecock, sponge, surrender, timothy, unlucky, whiskers），第 26 条无词头；第 26 块 index2 自带 226 个词。总词数 = 8423 = 8449 − 26。【确证】

### 4.3 index2 块【确证】字节；配对语义【推断】

- 解压后：`$configInfo$_<ms>\t`，随后 **count−1** 组 `u32 BE 偏移 + UTF-8 词 + \t`，再跟 1 个 `u32 BE 偏移`（共 count 个偏移、count−1 个词）。
- 偏移数组 == data 块中 count 条 JSON 记录头（长度前缀起址）的字节偏移，首偏移恒 0（`datVersion` 记录），末偏移 == 最后一条记录起址。4 样本、29 块全部逐条对齐（0 例外）。
- 词与记录对应：词 i 的语义对应 data 记录 i+1（例：spell 首词 `-th` ↔ 记录 1 的 phonics `{"position":[1,2],"sound":"θ"}`；charV2-patch 首词「䂮」↔ 记录 1 的 pinyin `lüè`、radical 石）。【推断】来自词义/音标匹配
- 词数 = count−1：charV2-patch 8 词、ancientword-patch 1 词、phoneme-guide 106 词、spell 8423 词（Σ = D − n1）。【确证】

### 4.4 data 块与长度框架【确证】（E-c9f411493cf4）

- 解压后为 count 条记录：`len前缀 + UTF-8 JSON`。
  - `len < 0x40`：1 字节，值即 len；
  - `len ≥ 0x40`：2 字节，首字节 `0x40 | ((len>>8)&0x3f)`，次字节 `len & 0xff`（例：spell 107 → `40 6b`、196 → `40 c4`；charV2-patch 275 → `41 13`、953 → `43 b9`）。样本最大记录 953 B；更大长度编码未观测【未知】。
- 记录 0：`{"datVersion":"<N>"}`，观测 N=11（charV2-patch）、2（ancientword-patch）、2（phoneme-guide）、3（spell）；其余为词条 JSON。
- 4 样本记录数逐一等于 count 字段，且 Σcount == D（9=9、2=2、107=107、8449=8449）。【确证】

### 4.5 样本校验结果汇总【确证】（E-c9f411493cf4、out/samples.json）

| 样本 | 块数 n1 | index2 词数 | JSON 记录数 | Σcount vs D | zlib 块（eof/消费一致） | 错误 |
|---|---:|---:|---:|---|---|---:|
| charV2-patch | 1 | 8 | 9 | 9 = 9 | 2/2 | 0 |
| ancientword-patch | 1 | 1 | 2 | 2 = 2 | 2/2 | 0 |
| phoneme-guide | 1 | 106 | 107 | 107 = 107 | 2/2 | 0 |
| spell | 26 | 8,423 | 8,449 | 8,449 = 8,449 | 52/52 | 0 |

### 4.6 行级样例（charV2-patch 首条词条，截断）【确证】字节解码；字义解释【推断】

```json
{"details":[{"antonyms":[],"end":[],"idioms":[],"meanings":[{"example":[],"value":"锋利。"}],
"pinyin":"lüè","pinyinWithNum":"lve4","start":[],"synonyms":[]}],
"radical":"石","stroke":["H","H","H","S"],"strokeCount":16,"structure":"半包围"}
```
（对应 index2 首词「䂮」，data 记录偏移 20，记录长 275 B。）

## 5. JSON 记录 schema（rubric D：字段规格）

四样本全部 JSON 记录的键计数（E-c9f411493cf4）：

| 记录型 | 顶层键 | 子结构键 | 样本出现 |
|---|---|---|---:|
| 版本头 | `datVersion` | — | 4（每块 1 条） |
| 汉字 details | `details[], radical, stroke[], strokeCount, structure` | details 项：`antonyms[], end[], idioms[], meanings[], pinyin, pinyinWithNum, start[], synonyms[]`；meanings 项：`example[], value` | details 记录 8（details 项 10，meanings 项 10） |
| 拼读 phonics | `phonics:[{position:[int], sound}] | — | phonics 记录 8,448（position/sound 各 37,793） |
| 发音指导 guide | `guideVoice, phoneme, text, type` | — | 106 |

- 字段语义（【推断】）：`pinyin` 带声调拼音、`pinyinWithNum` 数字声调；`stroke` 笔顺类型码数组（H/S/P/N 等）、`strokeCount` 笔画数、`structure` 结构（半包围等）、`radical` 部首；`phonics[].position` 字母位置索引、`sound` 音标；`guideVoice` 形如 `θ&type=2`、`phoneme`、`text` 发音说明、`type` 类型号。均只从值形态归纳，未经引擎调用验证【未知】。
- 值样例（guide）：`{"guideVoice":"θ&type=2","phoneme":"θ","text":"上齿轻触舌尖，声带不振动。","type":"2"}`；phonics：`{"phonics":[{"position":[1,2],"sound":"θ"}]}`。【确证】解码原文

## 6. 调用链（静态，与 L3-08 衔接）

```text
libyddal_business_core.so  YDictQueryConnectionPrivate
  loadDictFile / loadPatchDictFile / lookUp / lookUpWithFuzzyKey
        │ NEEDED / 8 个未定义导入
        ▼
libyddal_base_dict.so  YQueryDictEngine::{open,reopen,lookUp,lookUpReturnFuzzyKey,hasWord}
        ├── YOfflineDictParser::{open,readHeader,loadIndex2,loadData,queryDefinition,querySuggest*,decodeXOR,decodeXORDefault}
        │        ├── readHeader(istream): 8,8,1+name,8,8,4,4  ← 与实测头 4100/id/name/0x40…60/D/51200/cfg_len 对齐
        │        └── loadIndex2/loadData: decodeXOR* → zlib uncompress  ← 本卡按此解通 29/29 块
        ├── YFirstDictParser::{open,lookUp,hasWord,decode,loadIndex2,loadData}（另一格式 + 同固定流）
        └── YOfflineDictParser::loadAllIndex → libfuzzy_search.so fuzzy_search_{has_cache,init,init_use_cache,exec}
```
- 上述符号/地址/NEEDED 来自 L3-08 静态反汇编证据（L3-08 E-e5eaf74168e9、E-8c00d784017d、E-4598d0559413、E-d6c9088f1ae7）；本卡只读字节结果与 `readHeader` 的读取长度序列逐字段吻合（E-7973b07b759d）。【确证】序列对应；运行期是否逐块按需加载/缓存未实测【未知】
- 数据所在路径：盘上 `/oem/YoudaoDictPen/output/localdict` 软链 → `/userdisk/uresource/localdict`；但 `libyddal_business_core.so` 字符串另有旧路径 `/userdisk/resource/localdict/...`（L3-08 记录，已登记/建议冲突）。本卡不裁定路径优先级。【确证】软链；运行期选用【未知】
- L6-04 记录 `tts.bin` live sha256 与本目录 `tts.bin` 完全一致，说明该伴生件同属这组数据；但 `tts.bin` 127 B 的二进制格式未解。【确证】哈希一致；格式【未知】

## 7. 快照外部分的取证方法（设备只读探针）

- **为何在快照外**：/userdisk 是运行期数据分区，SNAP-2026-12-15 的静态基线只覆盖 system_a（erofs 解包树 rootfs_x）与 inventory.json；`/userdisk/uresource/localdict` 不在其中。L3-08 曾用 120 B 头部探针触及本目录，本卡扩展为全量清单 + 哈希 + 逐文件 256 B 前缀 + 4 样本完整离线解码。
- **只读约束**：设备端只执行 `ls -lan`、`sha256sum *`、`od -An -v -tx1 -N256`、`stat -c %s`、`which`；命令通过 stdin 送入 `ssh … 'sh -s'`（脚本经本地 `scripts/probe_ls_sha.sh`/`probe_heads.sh` 管道），未写文件、未改权限、未加载库、未启动小程序。【确证】E-f7a5232fd054、E-57fddb2dd7f0
- **取回内容与分层**：清单与哈希完整留公开证据；每个文件前 256 B 留公开证据（足以覆盖 header + 小文件 index1 起始）；8 个小样本的完整十六进制转储（448 KB）仅存私有 vault，公开侧只放派生样本校验（`out/samples.json`），不含完整词典正文。符合 SPEC §7「/userdata /userdisk 只采清单+大小+schema 样例」与 §10 发布红线。
- **可重现性**：设备只读探针为 `replay`（脚本一次重放即得）；全文件哈希可按日期对照（若词典更新会变）；离线解码为 `replay`（样本来自私有 vault）。
- **安全**：公开证据中不出现设备主机名、服务器地址、密钥路径、IP；探针脚本仅使用设备侧相对路径与 __dirname 风格路径。证据脚本索引：探针 E-f116a892d514 / E-3ed8d7a969c3 / E-50401ad08305（小样本转储），清单解析 E-b27651edbebb，样本解码 E-7aa5fdeffcd1，manifest 生成 E-169a1fd4ee93。

## 8. 数字口径（与 numbers.json 核对）与 Proposal

| 数字（本卡实测） | 值 | numbers.json 对应键 | 核对 |
|---|---:|---|---|
| localdict 条目总数 | 117 | 无 | Proposal 新增 |
| .dat 数（patch/full） | 100（35/65） | 无 | Proposal 新增 |
| 全部文件字节 | 1,928,240,634 | 无 | Proposal 新增 |
| .dat 字节（patch/full） | 1,906,955,549（875,881 / 1,906,079,668） | 无 | Proposal 新增 |
| verify / 数字文件 / 其他 | 6 / 6 / 5 | 无 | Proposal 新增 |
| tts.bin sha256 | 7596083a…0f811 | `l6_04_tts_bin_live_sha256` | 一致（数源 L6-04） |
| D 总和（100 .dat） | 10,635,946 | 无 | Proposal 新增 |
| index1Size 范围（100 .dat） | 51–419,881（67 种） | 无 | Proposal 新增 |
| cfg_ms 范围（100 .dat） | 1655189070790–1788175274796 | 无 | Proposal 新增 |
| 样本解码校验 | 4 样本 / 29 块 / 0 错误 | 无 | Proposal 新增 |

Proposal: numbers.json 新增 `l6_07_entries=117`、`l6_07_dat_files=100`、`l6_07_dat_patch=35`、`l6_07_dat_full=65`、`l6_07_verify_files=6`、`l6_07_numeric_files=6`、`l6_07_other_files=5`（source: evidence/L6-07/out/summary.json；method: 设备只读 ls -lan 全量计数，2026-12-16；snapshot: SNAP-2026-12-15 之外 live probe）。
Proposal: numbers.json 新增 `l6_07_total_bytes=1928240634`、`l6_07_dat_bytes=1906955549`、`l6_07_dat_patch_bytes=875881`、`l6_07_dat_full_bytes=1906079668`、`l6_07_numeric_bytes=14839414`、`l6_07_other_bytes=6445611`、`l6_07_sha256_dat_distinct=100`（source: evidence/L6-07/out/summary.json）。
Proposal: numbers.json 新增 `l6_07_dat_magic=4100`、`l6_07_dat_const50x4000000000000060`、`l6_07_dat_const_e=51200`、`l6_07_dat_D_sum=10635946`、`l6_07_decoded_samples={files:4, blocks:29, errors:0}`（source: evidence/L6-07/out/summary.json、out/samples.json）。
Proposal: conflicts.md 登记（open，数值/作用域）：L3-08 卡 §2.2/§6.2 称「.dat 名中 37 个含 patch」；L6-07 全量 ls 复核为 **35 个 .dat** 含 patch（875,881 B），另有 `patch.bin`/`patchV2.bin` 等非 .dat 件不计；以全量 117 项清单为准，建议修正 L3-08 文字描述而不改其证据（evidence/L6-07/out/summary.json、inventory.tsv）。
Proposal: conflicts.md 登记（open，作用域）：L3-08 记「117 项 = 100 个 .dat + 6 个 .verify（其余…）」未列全非 .dat 的 11 项；本卡分类为 100 .dat + 6 数字命名 + 6 .verify + 5 其他，数字命名文件与 .verify 成对（6 对），建议后续桶引用 L6-07 分类口径。

## 9. 未知与验证计划

| 编号 | 未知项 | 置信 | 验证方式（建议，只读优先） |
|---|---|---|---|
| U1 | 头部字段业务语义（4100、0x4000000000000060、51200、D、dict id） | 【未知】 | 在隔离机用 libyddal_base_dict.so 的 YOfflineDictParser::open/readHeader 走查（LD_DEBUG/断点），或读同版本开源/厂商格式文档 |
| U2 | 其余 96 个 .dat 是否同构、是否含新 JSON schema/更大长度前缀（>0x3fff） | 【未知】 | 从私有 vault 样本扩展到按块校验；先挑 3 个不同大小（含 256,945,254 B 最大件）在隔离机跑 decode_samples 同类脚本 |
| U3 | 配置驱动 XOR 分支（step/start/mask 四串）何时启用、参数来自何处 | 【未知】 | 反汇编 `YOfflineDictParser::open` 对 `[this+0x380]` 的写入点；对配置文件/字符串 xref 核对 |
| U4 | index2 偏移/词配对的正式语义（首偏移 0 指向 datVersion 记录、词对应下一条） | 【推断】 | 反汇编 `YOfflineDictParser::queryDefinition`/`querySuggest` 读取 index2 循环，确认索引下标与二元查找 |
| U5 | 6 个数字命名文件与 .verify 的用途/格式（时间戳是有效期还是构建时间） | 【未知】 | 查 libyddal_base_dict / business_core 对该命名规则（18–19 位数字）的字符串 xref；设备运行期观察哪些进程打开它们 |
| U6 | patch 的合并/覆盖算法（YOfflineDictParser 的 querySuggestWithPatch/loadPatchDictFile） | 【未知】 | 反汇编 `libyddal_base_dict.so` patch 分支 + 在隔离机以完整词典 + 对应 patch 调 query 比较 |
| U7 | patch.bin / patchV2.bin / tts.bin 格式与消费方 | 【未知】 | 查 `libyddal_business_core`/`libytts` 等二进制对文件名的 xref；只读抓运行期 open/read |
| U8 | 版本号 "11"/"2"/"3" 的差异与演进；cfg_ms 与 mtime 不一致原因 | 【未知】 | 比对各版 .dat 的 datVersion 与 cfg_ms、厂商更新日志；抓一次 OTA 更新前后的目录差异（只读） |
| U9 | 查词实际行为（排序、模糊命中、多音字、patch 后结果） | 【未知】 | 隔离设备（非本机）/QEMU + 测试词调用 YQueryDictEngine，记录输入输出样例 |

## 10. 交叉引用

- [L3-08 · 检索文本（rubric B）](L3-08-检索文本.md)：`libyddal_base_dict.so` 符号/反汇编、localdict 路径软链与 4 个 .dat 的 120 B 初探。
- [L6-04 · TTS（rubric D）](L6-04-TTS.md)：`tts.bin` 的 live sha256（与本卡一致）。
- [L0-02 · 存储（rubric C）](L0-02-存储.md)：/userdisk 分区与挂载背景（数据目录所在分区）。
