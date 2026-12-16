---
id: L6-02
layer: L6
title: Transformer NMT
rubric: D
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 模型与数据
owner: w5
reviewer: ""
evidence: evidence/L6-02/manifest.json
unknowns:
  - 未执行 Transformer NMT 推理，无输入/输出样例（深度止于 II）
  - YBB 权重容器 payload 未解码为张量，层数/shape/dtype/量化位宽未知
  - c2e model-140000-qsh64.bin 头部 u32=18811、0xff 与 atnaofsh 字段语义未知
  - transformer_e2c 无 model.cfg，其加载器、方向与推理参数未知
  - e2c model.bin 与 model.dat 共享 156 B 前缀后分叉的角色关系未知
  - libmini-nmt.so 期望 model.npz/trans.codec，与 c2e 的 model-*.bin/cnen.codec.bin 的实际装载对应关系未验证
  - libmini-llm.so / libqwen2translate.so / libmini-nmt.so 与 c2e/e2c/llmModel 三目录的精确路由未实测
  - cnen.codec.bin 偏移表覆盖范围大于首个 ASCII 串区，第二段结构未解码
  - 无第二版本样本，版本差异未知
updated_at: 2026-12-15
---

# L6-02 Transformer NMT

> 结论：`/oem/YoudaoDictPen/output/nmt/` 共 **27 个文件 / 394,350,285 B**；其中 Transformer NMT 本卡范围是 `transformer_c2e/`（21 文件 / 59,980,780 B）与 `transformer_e2c/`（3 文件 / 59,291,908 B），`llmModel/`（3 文件 / 275,077,597 B）属 L6-01 边界但仍计入 27。相关库为 `libmini-nmt.so`（2,981,024 B，L3-04 八引擎库之一）与包装层 `libyddal_base_nmt.so`（153,512 B，L3-04 未计入八引擎库）。配置/清单/词表/编解码器可按偏移表解析；权重 payload 未解码，未做推理，**深度 II**。

**标注约定**：【确证】= 本轮只读命令、哈希、hexdump 或解析输出直接可见；【推断】= 由确证事实按格式/命名惯例推导、未实测；【未知】= 本检查范围内无直接证据。证据 ID 为 Tier 1 脱敏摘录，解析到 [manifest.json](../evidence/L6-02/manifest.json)，数据文件为 `recorded`，脚本为 `replay`。

## 1. 关键发现

1. **文件与完整性**：`inventory.json` 复算得 nmt 27 文件（c2e 21、e2c 3、llmModel 3）；`transformer_c2e/checklist` 20 行逐文件 md5 在服务器解包树与笔上 `/oem` 均 20/20 OK；`transformer_e2c/checklist` 2 行 2/2 OK。【确证】（E-d3cf8d5fa0ee、E-f09652dab2c7）
2. **YBB 容器头**：c2e 词表/编解码器为明文可读的 YBB 序列化结构（首 4 B `88 59 42 42`，随后版本 `1a 00 00 00`，含 `map<str, pair<int,int>>`、`vec<str>` 等类型标签）；c2e 权重文件头为 `u32 18811 + ff + \x88YBBENC`，e2c 两文件为 `\x88YBBENCI` 型。权重 payload 高熵、无层名串，未解码为张量。【确证】+【推断】+【未知】（E-1676625aed9c、E-2c597b82218f）
3. **词表规模（偏移表槽数）**：`en.vocab.bin` 76,296 槽（首项 0，末值 471,827；blob 471,827 B）；`truecase.vocab.bin` 144 槽（末值 2,285；blob 2,285 B）；`cnen.codec.bin` 64,000 槽（首项 0，末值 683,460）。三张表均严格非降（0 处回退）。【确证】（E-2c597b82218f）
4. **配置**：`transformer_c2e/model.cfg` 341 B、14 键：`model-path=model-140000-qsh64`、`src-vocab=tgt-vocab=en.vocab`、`beam-width=1`、`bpe_codec_file=cnen.codec`、`use-placeholder=true`、`placeholder-count=5`、`use-target-case-label=true`、`tgt-case-vocab=truecase.vocab`、`version=20220322`。`bpe_exclude.voc` 6 行（youdaoplaceholder0..5）。`transformer_e2c/` **无 model.cfg**。【确证】（E-c918ebbb2a9d）
5. **库/调用链（静态）**：`libmini-nmt.so`（SONAME 同名，5 条 NEEDED：libz/libm/libgcc_s/libc/ld-linux）导出 14 个有名符号（`Init`、`CheckData`、`Destroy`、`TranslatorParas`×5、`updatePatch`×2、`interrupt`、`getPatchVersion`、`saveChannelStats`、`TryCombineResult`），字符串含 YNMT 2017-10-17、YBBENCI、model.npz、trans.codec、quanto、`_quantscale_`、`/Dic/jieba.dict.utf8`。`libyddal_base_nmt.so` 为 28 条 NEEDED 的包装层，直接依赖 libmini-nmt/libmini-llm/libqwen2translate，字符串含 `/oem/YoudaoDictPen/output/nmt/`、`/llmModel/`、`e2c`、`c2e`。采集时 `miniapp` 同时映射 libmini-nmt、libqwen2translate、libyddal_base_nmt。【确证，仅映射事实】（E-ce16adce3924、E-120d44044e4e）
6. **与 L3-04 的关系**：L3-04 已把 `libmini-nmt.so` 计入八引擎库（2,981,024 B，190 dynsym / 14 defined / 176 undef，反依赖只列 `libyddal_base_nmt.so` 6 个导入符号）；本卡补其**模型数据面**（配置/词表/YBB 权重容器/校验清单）与包装层 `libyddal_base_nmt.so`（153,512 B，L3-04 八引擎之外）。【确证】（E-ce16adce3924；L3-04 engine_summary.json / revdeps_imports_mini-nmt.txt）

## 2. 范围、边界与数据源

- 数据源：SNAP-2026-12-15 的 `inventory.json`（rootfs_x erofs 解包树，4035 文件/1114 链接）+ 服务器解包树只读复核 + 笔上 `/oem`、`/userdata`、`/userdisk`、`/mnt` 只读探针（2026-12-16 会话）。【确证】
- 目录口径：`oem/YoudaoDictPen/output/nmt/` 27 文件 = `llmModel` 3 + `transformer_c2e` 21（其中 `lang_resource` 14）+ `transformer_e2c` 3；与 numbers.json 的 `l3_04_engine_data_dir_files.nmt=27` 一致。【确证】（E-d3cf8d5fa0ee）
- **L6-01 边界**：`llmModel/` 的 `model.cfg`（model-path=model.npz、tokenizer-path=tokenizer.txt、num-threads=8）、`model.npz`（273,048,446 B）、`tokenizer.txt`（2,029,087 B）属 L6-01 NMT-LLM，本卡只做目录计数与边界说明，不展开格式/张量。【确证】
- **笔上已安装树**：`/userdata`（`/dev/mmcblk0p11` ext4）顶层无 NMT 模型；`/userdata` maxdepth 5 只命中 4 个既有探针脚本（`/userdata/local/tmp/{find_nmt,probe_nmt_dir,read_nmt_cfg,deep_nmt}.sh`），`/userdisk`（p12）、`/mnt` 均无 nmt/transformer/model.npz 类文件；实际模型仍在 `/oem/YoudaoDictPen/output/nmt/`，且 md5 清单与快照一致。【确证】（E-120d44044e4e、E-f09652dab2c7）
- 进程映射（recorded）：笔上 `/proc/222/maps`（comm=miniapp）映 `libmini-nmt.so`、`libqwen2translate.so`、`libyddal_base_nmt.so`；L3-04 快照 `/proc/214`（miniapp）亦映 libmini-nmt/libqwen2translate/libmini-llm。只证明库被映射，不证明翻译被调用。【确证，仅加载事实】

## 3. 文件清单与哈希

全部取自 `inventory.json`（sha256 为 SNAP 口径）；字节合计按 t=file 求和。完整 29 条目（含 2 库）亦见 E-d3cf8d5fa0ee。【确证】

### 3.1 transformer_c2e/（21 文件，59,980,780 B）

| 文件（相对 nmt/） | 字节 | mode | sha256 |
|---|---:|---|---|
| transformer_c2e/model.cfg | 341 | 0o644 | 555e58a823191c5226d00cdeba3797f0e236abd8ac27c8b41f60dbe896f8d86c |
| transformer_c2e/model-140000-qsh64.bin | 53,283,520 | 0o644 | 22c5c9028fc4198abdb9729709e2bdbe95a9926b60ffe802a9b10f024916bea3 |
| transformer_c2e/truecase.vocab.bin | 6,714 | 0o644 | 8f08820984a128dccea16387b710a557486417eade895bc24db37a9ba6e97c7d |
| transformer_c2e/checklist | 1,307 | 0o644 | 36ad937f276e8b878c7c4b349074e85e3f737789a6e1eaed839c985c2292f16a |
| transformer_c2e/cnen.codec.bin | 1,195,957 | 0o644 | e340e583ea9aea0959eb056aaa4ad5ee4d4cd94a825c18367755b53904edccb8 |
| transformer_c2e/bpe_exclude.voc | 114 | 0o644 | 2a89871cc4cb60f0af1cf56e8ecacbcdb1c37a6319e733b59812e539541b6e53 |
| transformer_c2e/en.vocab.bin | 1,859,622 | 0o644 | e4dc58cd466e2fd1955e30274b4c92d5c4a506e0495deb69064e54104a325a6d |
| transformer_c2e/lang_resource/default_url_domainName_suffix | 19 | 0o644 | d2789eb222aab09fffb6ea436ef0ac8bce768cdc144666a53ef6b3a33025e83a |
| transformer_c2e/lang_resource/default_winpath_suffix | 79 | 0o644 | cee7de5774e717fa51f0b1edc4a3a747c71ad414ec233179aac64550e25f4e7c |
| transformer_c2e/lang_resource/default_placeholder_url_domainName_suffix | 44 | 0o644 | ef6546bd07abec46085092776a9993a9e5299b3df4c4a17cd38058a4cb6c665b |
| transformer_c2e/lang_resource/default_url_prefix | 32 | 0o644 | ebbc2ac13ea9a9ff6525fd6e5c0010147724e9e1e86d10350884d0098ccf664b |
| transformer_c2e/lang_resource/default_emoji | 181,974 | 0o644 | 2ebb8f3d649dd3324c2e60255cd2a066740bef7fd3a3faf1f0e43d33c727937a |
| transformer_c2e/lang_resource/engBiWord.dic | 5,876 | 0o644 | f142eea16c288fe8b8b87053acd2122ac7a7e1c808f123b79e845d1ebda02177 |
| transformer_c2e/lang_resource/default_linuxpath_suffix | 44 | 0o644 | eee9022f5998914456e53ca5cb029bfcdea731d7970978b89e6dd32daecfadf0 |
| transformer_c2e/lang_resource/default_prefix.en | 263 | 0o644 | 589a163c3e64188eb0a26ad1b72f1466fa40bf02d8f92fc8976e0ae0d889a112 |
| transformer_c2e/lang_resource/HONORIFICS | 366 | 0o644 | b8d272faf1f807e881b6258ce3d6bee690b9cd42c0005c0dad727b099e3df787 |
| transformer_c2e/lang_resource/chnWordSegVocab | 1,798,807 | 0o644 | 9904bd026067201b821de344ba1da385a1e93223daaf2bce721ab3f267d9e04f |
| transformer_c2e/lang_resource/default_postfix | 17 | 0o644 | a3b86a8a80e0a82f091bd9c498aa937ab0804487a3f49a1e0588017a15c6ae24 |
| transformer_c2e/lang_resource/engWord.dic | 28,045 | 0o644 | 79bab0f6e7a7bd68b6c6f416e1250b67b2eed4bdb70bb65d721d51c1c257ace8 |
| transformer_c2e/lang_resource/default_placeholder_url_prefix | 32 | 0o644 | ebbc2ac13ea9a9ff6525fd6e5c0010147724e9e1e86d10350884d0098ccf664b |
| transformer_c2e/lang_resource/Dic/jieba.dict.utf8.bin | 1,617,607 | 0o644 | e0ce9d1ff3b3790f1044469465bc480923b5473561499ed3e7f2f7b4c7a0ff38 |

### 3.2 transformer_e2c/（3 文件，59,291,908 B）

| 文件（相对 nmt/） | 字节 | mode | sha256 |
|---|---:|---|---|
| transformer_e2c/model.bin | 57,735,936 | 0o644 | e4ae8c5955bbe0fe366430b768e15059d3888d0108f497ae408ee907ac462dc5 |
| transformer_e2c/checklist | 92 | 0o644 | 4c9bd50914b0f43bd555870b2426e0baff24c7f34361d7f951ad08294da70386 |
| transformer_e2c/model.dat | 1,555,880 | 0o644 | e7b8ab7dc479a609e28af6bf00e7460942628d5858b9090056ac81f3da707b63 |

### 3.3 llmModel/（3 文件，275,077,597 B；L6-01 边界，计数计入 27）

| 文件（相对 nmt/） | 字节 | mode | sha256 |
|---|---:|---|---|
| llmModel/model.cfg | 64 | 0o644 | 72d64a4075952c0b49c5e2f6cee0bc27dfd86f4dd04215ba2c52aa8d88eed6a1 |
| llmModel/model.npz | 273,048,446 | 0o644 | 4aebd2fbbb7808afea6acfdd495f842a9d42d4b93fd11afebfeb56c2e901bafb |
| llmModel/tokenizer.txt | 2,029,087 | 0o644 | b709b23575b3ade39f7cd9e5b02c9d45ccd79882495ac1a3b555e2adec9598f1 |

### 3.4 相关库（output/libs/，不计入 nmt/ 27）

| 文件 | 字节 | mode | sha256 |
|---|---:|---|---|
| libyddal_base_nmt.so | 153,512 | 0o755 | 9bbc147ccc7f11d99e2d0d28871d4794c4d16b6c439649f839c057f57993c9b3 |
| libmini-nmt.so | 2,981,024 | 0o644 | 33c1b9e0afed40a0800b9ce907ada69fc264dd1528b07183e8678c55af165984 |

## 4. 配置与文本资源

### 4.1 c2e model.cfg（341 B，14 键）【确证】（E-c918ebbb2a9d）

| 键 | 值 | 读法 |
|---|---|---|
| model-path | model-140000-qsh64 | 权重前缀，对应 model-140000-qsh64.bin |
| src-vocab | en.vocab | 源词表前缀，对应 en.vocab.bin |
| tgt-vocab | en.vocab | 目标词表同源词表前缀 |
| beam-width | 1 | 束宽 1（推断贪心解码） |
| num-frequent-words | 1000 | 高频词候选参数（语义未验证）【未知】 |
| num-candidate-words | 4000 | 候选词参数（语义未验证）【未知】 |
| bpe_codec_file | cnen.codec | 对应 cnen.codec.bin |
| lang_resource_path | lang_resource | 相对模型目录的子目录 |
| use-placeholder | true | 启用占位符 |
| placeholder-count | 5 | 占位符计数；bpe_exclude.voc 实有 6 行（0..5）【确证】 |
| bpe_exclude_voc_file | bpe_exclude.voc | 排除词表 |
| use-target-case-label | true | 启用目标大小写标签 |
| tgt-case-vocab | truecase.vocab | 对应 truecase.vocab.bin |
| version | 20220322 | 配置版本串 |

- cfg 引用不带 `.bin` 后缀，而盘上文件均带 `.bin`；【推断】加载器按前缀补 `.bin` 或按登记名解析。【确证 cfg/文件名；推断解析规则】
- `bpe_exclude.voc`（114 B）6 行：`youdaoplaceholder0`…`youdaoplaceholder5`；与 `placeholder-count=5` 的差异语义【未知】。【确证】
- `transformer_e2c/` 只有 `model.bin`、`model.dat`、`checklist`，**无 model.cfg**；其路由/参数【未知】。【确证】

### 4.2 lang_resource（14 文件，3,633,205 B）【确证首部预览】

| 文件（相对 lang_resource/） | 字节 | 内容观察 |
|---|---:|---|
| HONORIFICS | 366 | 英文敬称词表（A./Adj./Adm./Adv./Asst./B./…） |
| chnWordSegVocab | 1,798,807 | 中文分词词表（一家/两家/三家/…） |
| default_emoji | 181,974 | emoji-sequences.txt 头（Unicode 2020-08-31） |
| default_linuxpath_suffix | 44 | bin/dev/etc/home/lib/proc/root/sbin/usr/var |
| default_placeholder_url_domainName_suffix | 44 | com/cn/us/uk/jp/hk/net/org/edu/gov/biz/info |
| default_placeholder_url_prefix | 32 | ftp/http/https/mms/thunder/ed2k |
| default_postfix | 17 | d/m/ll/re/s/t/ve |
| default_prefix.en | 263 | adj/adm/adv/apr/asst/aug/ave/bldg/… |
| default_url_domainName_suffix | 19 | com/cn/net/org/edu |
| default_url_prefix | 32 | ftp/http/https/mms/thunder/ed2k |
| default_winpath_suffix | 79 | Program Files/Windows/Users/Documents and Settings/Program Files (x86) |
| engBiWord.dic | 5,876 | 英文双词/专名（Abraham Lincoln/Abu Simbel/Academy Awards/…） |
| engWord.dic | 28,045 | 英文词表（Aarhus/Aaron/A.B./Abbey/…） |
| Dic/jieba.dict.utf8.bin | 1,617,607 | YBB 二进制（首 4 B `88 59 42 42`，版本 `1a 00 00 00`），首部含类型标签；推断为 jieba 词典序列化 |

- 合计 3,633,205 B。【确证】（E-d3cf8d5fa0ee、E-c918ebbb2a9d）
- `default_prefix.*` 另有 de/id/pt/ru/sp 串在 libmini-nmt.so 中出现，但盘上只放 `default_prefix.en`；其他语言资源缺失为现状，是否运行时按语言选择【未知】。【确证串；未知用途】

### 4.3 checklist（md5 完整性清单）【确证】

- `transformer_c2e/checklist` 1,307 B / 20 行：每行 `<md5>  ./<相对路径>`，覆盖 20 个文件（不含 checklist 自身）；服务器解包树与笔上 `/oem` 的 `md5sum -c` 均 **20/20 OK**。【确证】（E-f09652dab2c7）
- `transformer_e2c/checklist` 92 B / 2 行（model.bin、model.dat），服务器与笔上均 **2/2 OK**。【确证】
- checklist 是 md5 清单而非签名（与 L4-06 cert 同类口径）；无签名/证书链。【推断，按格式判断】

## 5. YBB 格式头与容器结构

### 5.1 各文件头部观察（E-1676625aed9c）【确证】

| 文件 | 字节 | 前缀/魔数 | 头部可读串（偏移） | 备注 |
|---|---:|---|---|---|
| transformer_c2e/model-140000-qsh64.bin | 53,283,520 | `7b 49 00 00 ff`（u32=18811，byte[4]=0xff），`88 59 42 42 45 4e 43 1a`（\x88YBBENC）在 5 | map<str, pair<int,int>> @61；vec<str> @109；atnaofsh @161；vec< pair<int,int>> @169 | 各类型标签全文件仅 1 次；payload 抽样熵 6.651 bits/B |
| transformer_e2c/model.bin | 57,735,936 | u32[0]=21672；偏移 4..23 为 20×0xff；\x88YBBENCI 在 24 | 无可读 map/vec 标签 | payload 抽样熵 5.871 bits/B |
| transformer_e2c/model.dat | 1,555,880 | u32[0]=3795；\x88YBBENCI 在 4 | 无可读 map/vec 标签 | payload 抽样熵 7.999 bits/B |
| transformer_c2e/en.vocab.bin | 1,859,622 | `88 59 42 42 1a 00 00 00` | vocab.id2word / vocab.word2id / map<str, pair<int,int>> / vec<str> / vec< pair<int,int>> | 结构化偏移表（§6） |
| transformer_c2e/cnen.codec.bin | 1,195,957 | 同上 | bpe_codecs / meta_map / map<str,int> / vec<str> / map<str, pair<int,int>> | 结构化偏移表（§6） |
| transformer_c2e/truecase.vocab.bin | 6,714 | 同上 | vocab.id2word / vocab.word2id / map<str, pair<int,int>> / vec<str> | 结构化偏移表（§6） |
| transformer_c2e/lang_resource/Dic/jieba.dict.utf8.bin | 1,617,607 | 同上 | 首部 `map<str…` | 与词表同族 YBB 容器 |

- e2c 两文件对比：对齐 `model.dat[4:]` 与 `model.bin[24:]` 后**共享 156 B 前缀**，首个差异在 model.dat 偏移 160（`84 12 6e 39…`）/ model.bin 偏移 180（`83 05 66 3c…`）；二者不是前缀包含关系。【确证】（E-1676625aed9c）
- 熵口径：对偏移 4096 起 262,144 B 做字节直方图 Shannon 熵（bits/byte）；仅作“高/低结构度”参考，不能据此判定加密或量化。【确证数值；语义推断】
- **\x88YBBENC 与 \x88YBBENCI 的差别**：c2e 权重为 `ENC` + 0x1a，e2c 为 `ENCI` + 0x1a；含义【未知】。c2e 头内 `atnaofsh`（8 字符）语义【未知】。
- **张量层判断**：对 c2e 权重运行可打印串扫描并以 `encod|decod|layer|attn|attention|embed|weight|linear|ffn|vocab|transformer|model|param|int8|qsh|scale|bias` 过滤，命中 0 行（仅头部类型标签可读）→ payload 不是可直接读出的明文层名/形状表；是压缩、量化打包或加密【推断，三者未区分】。【确证扫描结果】

## 6. 词表与偏移表（E-2c597b82218f）

### 6.1 可复算结构

| 文件 | 字节 | 偏移表起点 | 槽数 | 前 8 槽 | 末值 | id2word blob 起止（长度） |
|---|---:|---:|---:|---|---:|---|
| en.vocab.bin | 1,859,622 | 262 | 76,296 | 0, 5, 10, 15, 18, 19, 22, 25 | 471,827 | 305,446–777,273（471,827） |
| truecase.vocab.bin | 6,714 | 262 | 144 | 0, 5, 10, 15, 18, 20, 22, 24 | 2,285 | 838–3,123（2,285） |
| cnen.codec.bin | 1,195,957 | 302 | 64,000 | 0, 3, 10, 17, 24, 31, 38, 46 | 683,460 | 首个 ASCII 串区 256,302–634,349（378,047） |

- 三张表均以 little-endian u32 存储、**严格非降（violations=0）**；槽数即数组长度（含首项 0）。【确证】
- 【推断】首槽 0 是空 token/哨兵；按此口径非空项为 en 76,295、truecase 143。该语义未由加载器验证 →【推断】。
- en.vocab.bin 样本 token（按偏移切分）：槽 0 空串；1 `<BOS>`、2 `<pad>`、3 `<EOS>`、4 `UNK`、5 `,`、6 `的`、7 `the`、8 `.`、9 `。`、10 `of`、11 `and`、12 `to`、13 `a`；末段为 `[unused_word0120]`…`[unused_word0126]`。【确证】
- truecase.vocab.bin 样本 token：槽 0 空串；1 `<BOS>`、2 `<pad>`、3 `<EOS>`、4 `UNK`、5 `AL`、6 `PU`、7 `FU`、8 `AU`、9 `OT`、10–13 `madeupword0000`…`0003`；末段同为 `[unused_word0120]`…`[unused_word0126]`。【确证】
- cnen.codec.bin 头部声明 `bpe_codecs` 与 `meta_map`，u32@298 = 64,000；偏移表覆盖到 683,460，大于首个 ASCII 串区（256,302–634,349）→ 第二段/其余结构未解码【未知】。bpe_codecs 语义为 BPE 编码表（按字段名推断）。【确证字段/推断语义】
- 功能关联（配置字面）：`src-vocab=tgt-vocab=en.vocab` 且 `bpe_codec_file=cnen.codec`、`tgt-case-vocab=truecase.vocab`；【推断】en.vocab 为中英共享词表，truecase 为大小写/真大小写标签表，cnen.codec 为 BPE 编解码表；未运行验证。

## 7. 权重张量规格、精度与量化

- **张量规格（rubric D 关键项）**：未从容器解码出任何张量名、shape、dtype、strides；层数/隐藏维/注意力头数/词向量维【未知】。仅确证权重文件大小：c2e 53,283,520 B、e2c model.bin 57,735,936 B、e2c model.dat 1,555,880 B。【确证字节；未知规格】
- **量化/精度**：文件名含 `qsh64`；libmini-nmt.so 含 `YBBENCI`、`quanto`、`_quantscale_`、`trans.codec`、`model.npz` 等串；libmini-llm.so 含 `per_tensor_quant_exp`、`per_token_quant_exp`、`GenericQuantTensor<int8_t/int16_t/int32_t>`、`Dump int8 tensor(exponent = `（L6-01 引擎面）。这些**不能**证明 c2e/e2c 权重位宽或量化粒度；位宽【未知】。【确证字符串；归属/位宽未知】
- **输入/输出样例**：未运行推理，没有文本输入→译文输出对、没有加载成功日志；样例项【未知】。

## 8. 调用链与库（静态重建）

### 8.1 libmini-nmt.so（L3-04 八引擎之一，SONAME libmini-nmt.so）【确证】（E-ce16adce3924）

- 大小 2,981,024 B / mode 644 / sha256 `33c1b9e0afed40a0800b9ce907ada69fc264dd1528b07183e8678c55af165984`；NEEDED 5 条：libz.so.1、libm.so.6、libgcc_s.so.1、libc.so.6、ld-linux-aarch64.so.1；**无 DT_NEEDED 到 libmini-llm/libqwen2translate**。
- dynsym 口径（L3-04）：190 有名项 = 14 defined + 176 undef；14 个定义导出（demangle）：`Init(std::string const&, std::string const&, int)`、`CheckData(std::string const&, std::string const&)`、`Destroy()`、`interrupt()`、`updatePatch()`、`updatePatch(std::string const&)`、`getPatchVersion()`、`saveChannelStats(std::string const&)`、`TryCombineResult(...)`、`TranslatorParas(...)` 重载 5 个（详见证据文件）。
- 关键字符串：`YNMT offline by An Yang and Chong Ruan.`、`Youdao offline NMT iOS version, released on 2017-10-17.`、`Oops........This is YNMT.`、`有道离线机器翻译 2017/10/17`、`version = `、`libmini-nmt.so`、`YBBENCI`、`model.npz`、`/model.npz`、`trans.codec`、`_quantscale_`、`quanto`、`/Dic/jieba.dict.utf8`、`/default_prefix.{en,de,id,pt,ru,sp}`、`/default_url_prefix`、`/default_postfix`、`/default_url_domainName_suffix`、`invalid header of footer`、`npz file invalid for global header`、`invalid model used`、`not valid dict folder`、`no such parameter in Model`、`patchs size = `、`is the minimum required ynmt lib`、`NPU model implementation required`、`NPU model not initialized`。【确证字符串命中；NPU 串是否为本机路径启用【未知】】
- 反向依赖（L3-04）：仅 `libyddal_base_nmt.so` 在 NEEDED 中，并导入 6 个符号：`Init`、`Destroy`、`interrupt`、`updatePatch`、`TranslatorParas`×2（完整符号表见 L3-04 revdeps_imports_mini-nmt.txt）。

### 8.2 libyddal_base_nmt.so（包装/调度层，不在 L3-04 八引擎统计内）【确证】

- 大小 153,512 B / mode 755 / sha256 `9bbc147ccc7f11d99e2d0d28871d4794c4d16b6c439649f839c057f57993c9b3`；SONAME libyddal_base_nmt.so；**28 条 NEEDED**（含 ld-linux），前三条直接依赖 libmini-nmt.so、libmini-llm.so、libqwen2translate.so，另有 resourcemanager/base_core/base_controls/base_ipc/base_log、ssl/cpr/curl/opencc/iconv/FLAC/speex/ev、ydubus 等。
- L3-04 `libs_identify.json` 口径：dynsym_total 475、named_def 342、named_undef 130、def_func 258、def_obj 84（本包 readelf awk 计数 474/344/130 含 SECTION，差在 SECTION，已注记于证据文件）。
- 导出 API 摘录（demangled）：`YAsyncLocalTranslator::Instance()`、`clearLocalNmtQueue()`、`setIsHaveProcessNewScan(bool const&)`、构造/析构；`YAsyncLocalTranslatorPrivate::localTransThreadFunc()`、`loadNmtPatch()`、`onResourceUpdated(...)`、`getCancleAppInputMark()`、`warpMessageToJson(...)`、构造/析构（完整见 E-ce16adce3924）。
- 字符串：`/oem/YoudaoDictPen/output/nmt/`、`/llmModel/`、`e2c`、`c2e`、`=localAiTrans=init=before=`、`=localAiTrans=init=after`、`=localAiTrans=qwen=run before=newScan=prompt=`、`#### local nmt result: `、`=nmt=onResourceAdded=`、`=nmt=onResourceUpdated=`、`=nmt=updatePatch=`、`=nmt=updatePatch=after=`、`loadNmtPatch`、`/oem/YoudaoDictPen/output/localdict/patch.bin`、`/oem/YoudaoDictPen/output/localdict/patchV2.bin`。【确证字符串；补丁文件在快照中是否在盘未在本卡核验】
- 反向 NEEDED 消费者（全树字节扫 + readelf -d 确认）：4 个——`oem/YoudaoDictPen/output/libs/libyddal_business_core.so`、`libyddal_business.so`、`etc/miniapp/jsapis/libjsapi_export_core.so`、`oem/secondary/etc/miniapp/jsapis/libjsapi_export.so`。【确证】（E-ce16adce3924）
- 笔上 recorded：`/proc/222/maps`（miniapp）映 libmini-nmt、libqwen2translate、libyddal_base_nmt；L3-04 快照 `/proc/214`（miniapp）映 libmini-nmt、libqwen2translate、libmini-llm。【确证仅加载事实】

### 8.3 静态调用链（箭头=依赖/接口存在，不代表已测调用次序）

```
miniapp（及 libyddal_business.so / libyddal_business_core.so / libjsapi_export*.so：NEEDED libyddal_base_nmt.so）
  └─ libyddal_base_nmt.so  [YAsyncLocalTranslator；strings: /oem/.../nmt/, /llmModel/, e2c, c2e]
        ├─ libmini-nmt.so          [Init / CheckData / TranslatorParas / updatePatch / interrupt / Destroy]
        │     strings: YNMT 2017-10-17, YBBENCI, model.npz, trans.codec, _quantscale_, /Dic/jieba.dict.utf8
        ├─ libmini-llm.so          [strings: /model.cfg, model-path, tokenizer-path, TransformersWeights,
        │                            per_tensor_quant_exp, per_token_quant_exp; GenericQuantTensor<i8/i16/i32>]
        └─ libqwen2translate.so    [strings: YBBENCI, model.dat, MINI-LLM-PATCH, patch-sentence-table]
                                  │
       数据候选（静态字符串可证路径前缀，装载器归属未实测）：
         /oem/YoudaoDictPen/output/nmt/transformer_c2e/  (model.cfg / model-140000-qsh64.bin / en.vocab.bin / cnen.codec.bin / truecase.vocab.bin / lang_resource)
         /oem/YoudaoDictPen/output/nmt/transformer_e2c/  (model.bin / model.dat / checklist)
         /oem/YoudaoDictPen/output/nmt/llmModel/         (model.cfg / model.npz / tokenizer.txt；L6-01)
```

- **装载器归属证据只到“字符串存在”级**：libmini-llm.so 含 `/model.cfg`、`model-path`、`tokenizer-path` 与 `TransformersWeights` 的 SelfAtt Q/K/V/Out、MLP Gate/Message/Out、Embedding、lm_head 等符号；libqwen2translate.so 含 `YBBENCI`、`model.dat`；libmini-nmt.so 含 `YBBENCI`、`model.npz`、`trans.codec`；libyddal_base_nmt.so 含 `c2e`/`e2c` 与 nmt 根路径。所检目录（`oem/YoudaoDictPen/output`、`usr/bin`、`usr/lib`、`etc/miniapp`、`oem/secondary`）的字面串 `transformer_c2e`、`transformer_e2c`、`model-140000-qsh64`、`cnen.codec` 只命中配置/清单自身，未命中任何 ELF → 目录名可能由运行时拼接/资源清单给出。【确证检索结果；路由为推断/未知】
- 【推断】最可能的分工：libqwen2translate（仅它显式串 `YBBENCI`+`model.dat`）消费 e2c 的 model.dat（YBBENCI）；libmini-llm 的 `/model.cfg`/`model-path` 机制消费带 model.cfg 的目录（c2e 或 llmModel）；libmini-nmt 的 `model.npz` 串更贴合 llmModel，但它同时含 YBBENCI 与 `/Dic/jieba.dict.utf8`（c2e 的 lang_resource 结构）——二者不能同时解释，故最终归属【未知】。需要运行期 openat/LD_DEBUG 或反汇编 `YAsyncLocalTranslator` 构造函数验证。

## 9. 精度、输入输出样例与深度判定

- **精度/量化**：见 §7，位宽与量化粒度【未知】（无 rknn/ONNX/TFLite 等可读元数据；YBB 权重未解码）。【确证无元数据；未知结论】
- **输入输出样例**：未执行任何加载/翻译；无输入文本、译文输出、耗时或内存样例 →【未知】。
- **深度 II（静态解剖）理由**：已达 D 类可交付项——文件清单与 sha256（§3）、格式头与结构（§5）、词表/偏移表字段规格（§6）、配置字段表（§4）、调用链静态重建与加载事实（§8）、置信标注与证据索引。**未达 III**：D 类关键主张之“张量规格”仅解出词表/编解码器，权重张量未解出；“输入输出样例”完全缺失；且无运行证据证明翻译链路被调用。按 SPEC §2.1“卡级深度取关键项最低值”取 **II**。

## 10. 未确认清单

| id | 未确认项 | 现状 | 需要的证据 |
|---|---|---|---|
| U1 | 无输入输出样例 | 未运行推理（深度 II 主因） | 受控加载日志 + 输入文本/译文输出 + 内存/时长 |
| U2 | YBB 权重张量规格 | 仅头与容器魔数；无层名/shape/dtype | 找到解码器/反汇编 loader，或运行期 dump |
| U3 | 量化位宽与粒度 | 仅文件名 qsh64 与库内 quanto/_quantscale_ 串 | rknn/量化解析或加载器反汇编 |
| U4 | c2e 头字段 u32=18811、0xff、atnaofsh 语义 | 已记录字节位置 | 解析器源码或对照样本 |
| U5 | e2c 无 model.cfg 的加载参数/方向 | 目录只有 3 文件 | loader 反汇编或运行期 openat |
| U6 | e2c model.bin 与 model.dat 的角色 | 共享 156 B 前缀后分叉 | 加载器字符串交叉引用或实测 |
| U7 | 三库与 c2e/e2c/llmModel 的精确路由 | 仅字符串级线索 | LD_DEBUG=bindings/openat 追踪 |
| U8 | cnen.codec.bin 第二段结构 | 偏移表覆盖超出首个 ASCII 串区 | 完整格式解析 |
| U9 | placeholder-count=5 与 6 行排除词表 | 数值不一致已记录 | 加载器占位符逻辑验证 |
| U10 | 版本差异 | 无第二版本样本 | 另一固件版本对照 |

覆盖说明：本检查覆盖 rootfs_x `output/nmt/` 全部 27 文件、`output/libs/` 中 libmini-nmt.so 与 libyddal_base_nmt.so，以及 libmini-llm.so/libqwen2translate.so 的字符串级旁证；笔上只读覆盖 `/oem/.../nmt` 校验、`/userdata`/`/userdisk`/`/mnt` 查找与进程 maps。未覆盖：翻译运行期调用、权重解码、cnen 第二段。以上未确认项如上非空。

## 11. Proposal（不改单一事实源）

Proposal: numbers.json 新增 `l6_02_nmt_dir_files=27`、`l6_02_nmt_dir_bytes=394350285`，以及 `l6_02_nmt_subdirs={llmModel:{files:3,bytes:275077597}, transformer_c2e:{files:21,bytes:59980780}, transformer_e2c:{files:3,bytes:59291908}}`（source: evidence/L6-02/01_inventory.txt；method: inventory.json 中 t=file、路径前缀过滤后计数与字节求和；snapshot: SNAP-2026-12-15）。
Proposal: numbers.json 新增 `l6_02_c2e_lang_resource_files=14`、`l6_02_c2e_lang_resource_bytes=3633205`（source: 01_inventory.txt；method: transformer_c2e/lang_resource/ 下 t=file 计数与字节求和）。
Proposal: numbers.json 新增 `l6_02_c2e_checklist_entries=20`、`l6_02_e2c_checklist_entries=2`（source: evidence/L6-02/05_md5_checklist.txt；method: md5sum -c 全通过，服务器与笔上一致）。
Proposal: numbers.json 新增 `l6_02_en_vocab_offsets=76296`、`l6_02_truecase_vocab_offsets=144`、`l6_02_cnen_codec_offsets=64000`（source: evidence/L6-02/04_vocab_structure.json；口径：偏移表槽数，含首项 0；strictly nondecreasing=true）。
Proposal: numbers.json 新增 `l6_02_en_vocab_blob_bytes=471827`、`l6_02_truecase_vocab_blob_bytes=2285`（source: 04_vocab_structure.json）。
Proposal: numbers.json 新增 `l6_02_c2e_model_bytes=53283520`、`l6_02_e2c_model_bin_bytes=57735936`、`l6_02_e2c_model_dat_bytes=1555880`、`l6_02_e2c_shared_prefix_bytes=156`（source: 01_inventory.txt、03_headers.txt）。
Proposal: numbers.json 新增 `l6_02_libyddal_base_nmt_bytes=153512`、`l6_02_libyddal_base_nmt_needed=28`、`l6_02_libyddal_base_nmt_named_def=342`、`l6_02_libyddal_base_nmt_named_undef=130`（source: 06_libs_symbols_strings.txt + evidence/L3-04/libs_identify.json；口径：named_def/named_undef 按 L3-04 的 named 口径，不含 SECTION）。
Proposal: numbers.json 已有 `l3_04_engine_data_dir_files.nmt=27` 与 `l3_04_lib_stats.mini-nmt.size=2981024` 均与本卡复算一致，建议不改值；不新增 conflicts.md 条目（无已证冲突）。

## 12. 证据索引（Tier 1，解析到 manifest.json）

| E ID | 文件（相对 evidence/L6-02/） | 字节 | 说明 |
|---|---|---:|---|
| E-d3cf8d5fa0ee | `01_inventory.txt` | 4707 | 29 条目（nmt 27 文件 + 2 库）相对路径/字节/权限/sha256 与子目录统计 |
| E-c918ebbb2a9d | `02_config_and_text.txt` | 3897 | c2e model.cfg、checklist、bpe_exclude.voc、e2c checklist/无 cfg、lang_resource 14 文件预览、llmModel 边界 |
| E-1676625aed9c | `03_headers.txt` | 4958 | YBB 容器头、magic 偏移、e2c 与 c2e 对比、payload 熵抽样 |
| E-2c597b82218f | `04_vocab_structure.json` | 3115 | en.vocab.bin 76296 项、truecase.vocab.bin 144 项、cnen.codec.bin 64000 项偏移表与样本 token |
| E-f09652dab2c7 | `05_md5_checklist.txt` | 1719 | 服务器与笔上 md5sum -c 校验输出（c2e 20/20、e2c 2/2 OK） |
| E-ce16adce3924 | `06_libs_symbols_strings.txt` | 9345 | libmini-nmt.so 与 libyddal_base_nmt.so 的 NEEDED/SONAME/dynsym/字符串/反向 NEEDED |
| E-120d44044e4e | `07_live_pen.txt` | 2209 | 笔上只读：挂载、/userdata 顶层、nmt 类文件查找、/oem nmt 大小、进程映射三库 |
| E-82eadfb29e53 | `README.md` | 3101 | 证据包说明、复现命令、口径与限制 |
| E-b5ee8df3076c | `scripts/gen_config_text.sh` | 1963 | 采集 02_config_and_text.txt 的只读脚本 |
| E-b37523c175ff | `scripts/gen_headers.py` | 2698 | 采集 03_headers.txt 的只读脚本 |
| E-5d3d29fc7603 | `scripts/gen_libs.sh` | 2748 | 采集 06_libs_symbols_strings.txt 的只读脚本 |
| E-65644de71fd9 | `scripts/gen_live_pen.sh` | 1665 | 笔上只读探针采集脚本（stdin 方式） |
| E-e6d5162ebc38 | `scripts/gen_md5_pen.sh` | 286 | 笔上 md5sum -c 采集脚本（stdin 方式） |
| E-613b457636be | `scripts/gen_md5_server.sh` | 368 | 服务器 md5sum -c 采集脚本 |
| E-6c27887c5b9a | `scripts/gen_vocab_json.py` | 2434 | 从词表/編解码器二进制解析偏移表并输出 04_vocab_structure.json |

> 数据文件为 recorded（只读采集）；scripts/ 为 replay（需设置 `ROOTFS_X` 环境变量指向解包树；笔上脚本经 stdin 执行）。本包不含模型权重、固件镜像、密钥/凭据值、完整 SN、设备 IP 或构建绝对路径；相关字符串在证据中已剔除或改为占位符。
