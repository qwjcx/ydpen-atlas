---
id: L3-09
layer: L3
title: "/usr/lib全清点"
rubric: B
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: "usr/lib 全量清单（2417 条目 = 2040 文件 + 377 符号链接；字节/权限/SHA-256）+ 531 个 ELF 的元数据与导出计数 + 直系 241 个 ELF 的 DT_NEEDED 反向依赖 + 5 个候选专桶线索；静态快照 SNAP-2026-12-15"
owner: w3
reviewer: ""
evidence: evidence/L3-09/manifest.json
unknowns:
  - "未运行或 dlopen 任何库：静态 DT_NEEDED 之外的运行时装载（dlopen/dlsym）与真实调用链未验证；liblvgl*.so、libMobileAPI_SHARED.so 等 0 个外部 DT_NEEDED 的库可能由 dlopen 装载，未证实"
  - "导出符号名称全表只覆盖 5 个候选库（2075 条）；其余 236 个直系 ELF 只有 dynsym 计数，名称全表留给对应专桶"
  - "rootfs_x 解包树受 C-018 影响可能丢失 SUID/SGID：探针 SUID=0 / SGID=0 不代表 system_a.img 原盘为 0；本卡不做 /usr/lib 的 SUID 结论"
  - "inventory 不收目录软链（C-024）：usr/lib/terminfo 只在服务器探针出现；本卡以 inventory 2417 条目为准，目录软链未全量核对"
  - "5 个直系库的文件名主版本与 SONAME 主版本不一致（mbedcrypto/mbedtls/mbedx509、rockchip_mpp/vpu）；盘上有 SONAME 链接，实际运行时是否全部解析到未实测"
  - "反向依赖只覆盖 rootfs_x 中 usr/lib 之外 492 个 ELF 的 DT_NEEDED；静态链接、脚本调用、内核模块与非 ELF 依赖不在内"
  - "未二次解包 system_a.img 做位级比对：inventory 哈希已与服务器 rootfs_x 实算 2040/2040 一致，但未证明 rootfs_x 与镜像逐字节等价"
  - "未对嵌套子树（perl5、gstreamer-1.0、pulse-14.2、alsa-lib 等）逐模块做 API/调用链解剖，本卡只有总量、ELF 元数据与格式分类"
updated_at: 2026-12-15
---

# L3-09 · /usr/lib 全清点（rubric B）

> 对象：快照 SNAP-2026-12-15 的 `usr/lib/`（inventory 中 2417 条目）。
> 方法：静态全量清单（inventory.json）+ 服务器 rootfs_x 只读探针（lstat、全文件 SHA-256、ELF 头/动态段解析、usr/lib 外 ELF 的 DT_NEEDED 局部扫描）。未连线设备、未运行目标库、未修改设备或服务器。
> 深度：II（静态解剖）。rubric B 的"导出符号全表/反向依赖/关键调用链"在全清点粒度下按"全量条目 + ELF 元数据 + 计数 + 候选库全量符号"交付，逐库 API 深挖留给专桶（边界见 §10）。

## 0. 一页结论

- **总量**：`usr/lib/` 共 **2,417 条目 = 2,040 文件 + 377 符号链接**；文件字节合计 **146,998,138 B（140.19 MiB）**；链接的 lstat 大小合计 7,672 B（目标字符串长度，不计入内容字节）。【确证】（E-7b2aea140ab7、E-d08256cb8aa0）
- **直系 vs 子目录**：直系 `usr/lib/*` 616 条目（245 文件 + 371 链接，100,314,816 B，占字节 68.24%）；15 个子目录合计 1,801 条目（1,795 文件 + 6 链接）。条目最多的子目录是 `usr/lib/perl5`（1,340 文件，32,029,021 B，21.79% 字节）。【确证】（E-1d8fb692b20d、E-7b2aea140ab7）
- **格式**：2,040 个文件中 **ELF 531 个**（127,174,048 B，占字节 86.51%）、text 1,467、script 29、data 13。531 个 ELF 全部是 64 位小端 AArch64（`e_machine=183`）、`e_type=0x3`（ET_DYN）。【确证】（E-beffa3e07a6e、E-7b2aea140ab7）
- **版本族**：直系 `lib*.so*` 611 条目（242 文件 + 369 链接）→ **253 个版本族**（610 条目；另 1 条 `libstdc++.so.6.0.29-gdb.py` 不入族）。166 族为"1 实文件 + 2 链接"；13 族仅 1 条链接；**未发现同族并存的多个主版本 ELF**；唯一"2 实文件"族是 `libgcc_s.so`，其中 `libgcc_s.so` 只是 132 B 的链接脚本（text），`libgcc_s.so.1` 才是 75,968 B ELF。【确证】（E-5673136810c7）
- **Top 30**：前 30 大文件合计 81,638,066 B，占全部文件字节 **55.54%**；前三为 `libavcodec.so.58.134.100` 11,390,608 B、`libfalcon.so` 10,559,696 B、`libMobileAPI_SHARED.so` 5,252,664 B。【确证】（E-b8361a063ad2）
- **去重**：`usr/lib/` 内相同 SHA-256 仅 3 组、多出 3 个文件、潜在可省 9,112 B，全部是 `perl5/5.32.1/Unicode/Collate/Locale` 成对文件（nb/nn、tn/nso、mr/sa）。全库范围内同 SHA 的"另一路径"也仅这 6 个文件，**没有** usr/lib 与 oem/其他目录同哈希的库。【确证】（E-8ed96f353138、E-4bb3289b29c9）
- **反向依赖**：扫描 rootfs_x 中 usr/lib 之外 **492 个 ELF** 的 `DT_NEEDED`；被最多外部 ELF 需要的直系库是 libc.so.6（490）、ld-linux-aarch64.so.1（446）、libm.so.6（211）、libgcc_s.so.1（76）、libstdc++.so.6（74）。241 个直系 ELF 中有 88 个外部 DT_NEEDED 依赖数为 0（可能 dlopen 或只被 usr/lib 内部使用，待验证）。【确证/推断】（E-d4cb5fa72a96、E-cbfaf7f27ce1）
- **SONAME 异常**：5 个直系 ELF 的 SONAME 主版本与文件名主版本冲突（mbedcrypto/mbedtls/mbedx509、rockchip_mpp/vpu）；1 个直系 ELF（libwpa_client.so）无 SONAME。盘上均有对应 SONAME 链接补齐。【确证】（E-7b2aea140ab7、E-5673136810c7）
- **命名反差**：`libMobileAPI_SHARED.so`（5,252,664 B，Top 3）的 31 个已定义导出符号中 30 个以 `AAC_` 开头（如 AAC_initialize、AAC_processBlock、AAC_create）；字符串样本亦含 AAC_initialize。【确证】（E-d81614a5c97e、E-2578a5e7e78f）
- **交叉校验**：inventory 的 2,417 条目逐条对上服务器 rootfs_x：类型 0 不符、大小 0 不符、**SHA-256 2,040/2,040 一致**、链接目标 0 不符、文件模式 0 不符。服务器探针多 1 条 `usr/lib/terminfo`（目录软链，inventory 按 C-024 不收）。【确证】（E-c61ae6cbde2f）

## 1. 口径、输入与复算

### 1.1 输入与产出

| 输入/脚本 | 说明 | 输出（均在 evidence/L3-09/） |
|---|---|---|
| `inventory.json` | 4035 文件 + 1114 链接的全库清单（rootfs_x） | 作为 usr/lib 条目的主口径 |
| `scripts/probe_server_usrlib.py` | 服务器 rootfs_x 只读：usr/lib 全量 lstat、SHA-256、ELF 头/动态段 | `raw_usr_lib_probe.tsv`（2418 数据行） |
| `scripts/probe_server_revdeps.py` | 服务器 rootfs_x 只读：usr/lib 之外 ELF 的 DT_NEEDED | `raw_revdeps_probe.tsv`（492 个 ELF） |
| `scripts/probe_server_candidate_exports.py` | 服务器 rootfs_x 只读：5 个候选库的已定义导出符号 | `candidate_exports.tsv`（2075 行） |
| `scripts/probe_server_candidate_strings.py` | 服务器 rootfs_x 只读：7 个候选库关键词字符串（去路径、限长） | `candidate_strings.tsv`（280 行） |
| `scripts/analyze_usr_lib.py` | 本地复算入口：inventory + 探针 → 全表/分组/去重/校验 | 其余 13 个 TSV/JSON（见 §12） |

【确证】复算命令与预期输出见 E-e7d25f3ddfa3（README）第 3 节；工具版本：本地 Python 3.14.6、服务器 Python 3.12.3；证据 ID = `E-<sha256[:12]>`。

### 1.2 口径定义

- `usr/lib/`：inventory 中路径以 `usr/lib/` 开头的条目，不含 `usr/libexec/`；"直系"指路径深度 `usr/lib/<name>`（2 个斜杠）。【确证】
- 字节：仅普通文件 `st_size` 求和；链接的 size 是目标字符串长度（7,672 B），不当作内容。【确证】
- ELF：文件头 `\x7fELF` 且可解析；非 ELF 粗分为 text / script / data（text=前 512 B 中 ≥90% 可打印 ASCII；script=#! 开头；data=其余）。【确证】
- 版本族：直系 `lib*.so*` 名匹配 `^(lib.+?\.so)(?:\.(\d+(?:\.\d+)*))?$`，取第 1 组为族名；`libstdc++.so.6.0.29-gdb.py` 与 `ld-linux-aarch64.so.1` 不入族。**【确证】
- 前缀分组：直系 `lib*.so*`（含链接）basename 前 6 个字符（如 libgst、libope），仅展示口径；完整版本族见 `so_families.tsv`。【确证】
- dynsym：`.dynsym` 表项总数 / 有名项（st_name≠0）/ 已定义且绑定 GLOBAL、WEAK 或 UNIQUE 的有名项（本卡称"导出"）/ 未定义有名项（导入）。【确证】
- 反向依赖：仅名字匹配（DT_NEEDED 名 → 直系 SONAME）；非运行态映射，不含 dlopen。【确证】

### 1.3 numbers.json 对照

| numbers.json 键 | 值 | 本卡复算 | 结论 |
|---|---:|---|---|
| inventory_files | 4035 | inventory 中 `t=f` 计数 4035 | 一致【确证】 |
| inventory_symlinks | 1114 | inventory 中 `t=l` 计数 1114 | 一致【确证】 |
| inventory_bytes | 2308723547 | 全库 4035 文件 `st_size` 求和 2308723547 | 一致【确证】 |
| inventory_usr_lib_files | 2417 | `usr/lib/` 条目 2417（仅文件 2040，链接 377） | 数值一致；键名"files"把 377 链接计入，口径有歧义 → 见 §13 Proposal【确证】 |

## 2. 总量：文件、链接、字节、权限、格式

### 2.1 文件 vs 链接与大小

| 指标 | 值 | 备注 |
|---|---:|---|
| usr/lib 条目 | 2,417 | inventory 前缀匹配 |
| 普通文件 | 2,040 | `t=f` |
| 符号链接 | 377 | `t=l`；377/377 在 usr/lib 内可解析到文件（0 悬空、0 循环） |
| 文件字节合计 | 146,998,138 B（140.19 MiB） | 仅普通文件 |
| 链接 lstat 大小合计 | 7,672 B | 目标字符串长度，不计内容 |
| 直系条目 | 616（245 文件 + 371 链接） | 100,314,816 B，占字节 68.24% |
| 子目录条目 | 1,801（1,795 文件 + 6 链接） | 15 个二级子目录 |
| 父目录数 | 307 | 全部 `usr/lib/...` 条目的 dirname 去重 |

【确证】（E-7b2aea140ab7、E-d08256cb8aa0）

### 2.2 权限（文件）

| 模式 | 文件数 | 占比 |
|---|---:|---:|
| 0o444 | 1,294 | 63.43% |
| 0o755 | 492 | 24.12% |
| 0o644 | 204 | 10.00% |
| 0o555 | 50 | 2.45% |

【确证】inventory 与 rootfs_x 探针的 2,040 个文件模式逐条一致。**注意**：rootfs_x 解包树按 C-018 可能丢失 SUID/SGID；探针 SUID=0、SGID=0 不能推断 system_a.img 原盘为 0，本卡不做 SUID 结论。【未知】（E-c61ae6cbde2f）

### 2.3 格式分类（2,040 文件）

| 格式 | 文件数 | 字节 | 说明 |
|---|---:|---:|---|
| ELF | 531 | 127,174,048（86.51%） | 全部 64 位、小端、AArch64、ET_DYN |
| text | 1,467 | — | 主要是 perl5 的 .pm/.pl 与 Unicode 数据 |
| script | 29 | — | #! 开头（pm-utils、dhcpcd 等） |
| data | 13 | — | firmware 二进制等 |

【确证】ELF 头部统计：`elf_bits/endian/type = 64/le/0x3` 531/531；`e_machine=183` 531/531。（E-beffa3e07a6e、E-7b2aea140ab7）

### 2.4 ELF 的二级目录分布

| 位置 | ELF 数 |
|---|---:|
| usr/lib（直系） | 241 |
| usr/lib/pulse-14.2 | 85 |
| usr/lib/gstreamer-1.0 | 83 |
| usr/lib/perl5 | 49 |
| usr/lib/alsa-lib | 14 |
| usr/lib/ts | 14 |
| usr/lib/gdk-pixbuf-2.0 | 12 |
| usr/lib/traceevent | 12 |
| usr/lib/udev | 6 |
| usr/lib/libv4l | 5 |
| usr/lib/mpg123 | 3 |
| usr/lib/pulseaudio | 3 |
| usr/lib/gio | 2 |
| usr/lib/pm-utils | 2 |
| 合计 | 531 |

【确证】（E-7b2aea140ab7）

## 3. 分组统计

### 3.1 二级目录（16 组，按字节降序）

| 分组 | 条目 | 文件 | 链接 | 文件字节 |
|---|---:|---:|---:|---:|
| usr/lib（直系） | 616 | 245 | 371 | 100,314,816 |
| usr/lib/perl5 | 1,340 | 1,340 | 0 | 32,029,021 |
| usr/lib/gstreamer-1.0 | 83 | 83 | 0 | 8,523,904 |
| usr/lib/pulse-14.2 | 85 | 85 | 0 | 2,431,608 |
| usr/lib/pulseaudio | 3 | 3 | 0 | 1,050,488 |
| usr/lib/firmware | 9 | 9 | 0 | 842,804 |
| usr/lib/udev | 184 | 184 | 0 | 659,319 |
| usr/lib/alsa-lib | 20 | 14 | 6 | 276,624 |
| usr/lib/gio | 2 | 2 | 0 | 237,144 |
| usr/lib/gdk-pixbuf-2.0 | 13 | 13 | 0 | 224,733 |
| usr/lib/ts | 14 | 14 | 0 | 135,056 |
| usr/lib/traceevent | 12 | 12 | 0 | 95,096 |
| usr/lib/libv4l | 5 | 5 | 0 | 65,992 |
| usr/lib/pm-utils | 24 | 24 | 0 | 63,043 |
| usr/lib/mpg123 | 3 | 3 | 0 | 29,712 |
| usr/lib/dhcpcd | 4 | 4 | 0 | 18,778 |
| 合计 | 2,417 | 2,040 | 377 | 146,998,138 |

【确证】（E-1d8fb692b20d）

### 3.2 直系 `lib*.so*` 前缀分组（前 6 字符；150 组，列出条目数前 18）

| 前缀 | 条目 | 文件 | 链接 | 文件字节 | 版本族数 |
|---|---:|---:|---:|---:|---:|
| libgst | 92 | 31 | 61 | 4,922,136 | 31 |
| libnl- | 18 | 6 | 12 | 879,160 | 6 |
| libope | 18 | 6 | 12 | 5,530,488 | 6 |
| libboo | 16 | 8 | 8 | 785,296 | 8 |
| libeve | 15 | 5 | 10 | 685,352 | 10 |
| libdbu | 12 | 4 | 8 | 683,736 | 4 |
| libv4l | 12 | 4 | 8 | 241,528 | 4 |
| libmbe | 9 | 3 | 6 | 694,824 | 3 |
| libmpe | 9 | 3 | 6 | 271,880 | 4 |
| libpcr | 9 | 3 | 6 | 271,592 | 3 |
| libpul | 9 | 3 | 6 | 329,944 | 3 |
| libthe | 9 | 3 | 6 | 353,632 | 3 |
| libvor | 9 | 3 | 6 | 832,632 | 3 |
| libroc | 7 | 3 | 4 | 1,778,344 | 3 |
| libFLA | 6 | 2 | 4 | 290,320 | 2 |
| libato | 6 | 2 | 4 | 148,880 | 2 |
| libavf | 6 | 2 | 4 | 5,799,976 | 2 |
| libfaa | 6 | 2 | 4 | 437,584 | 2 |

【确证】注：前缀是按文件名前 6 字符的机械分组，仅用于看体量集中度；libav* 被拆在 libavc/libavf/libavu 等前缀里，完整族数据以 `so_families.tsv` 为准。611 条目合计与直系 lib*.so* 总数一致（E-0b2c8546acef）。

### 3.3 版本族（253 族；按字节前 12）

| 族（去版本后缀） | 条目 | 文件 | 链接 | 文件字节 | 版本标记 | 实文件 basename |
|---|---:|---:|---:|---:|---|---|
| libavcodec.so | 3 | 1 | 2 | 11,390,608 | 58.134.100 / 58 | libavcodec.so.58.134.100 |
| libfalcon.so | 1 | 1 | 0 | 10,559,696 | — | libfalcon.so |
| libMobileAPI_SHARED.so | 1 | 1 | 0 | 5,252,664 | — | libMobileAPI_SHARED.so |
| librknnrt.so | 1 | 1 | 0 | 4,892,656 | — | librknnrt.so |
| libavfilter.so | 3 | 1 | 2 | 3,366,520 | 7.110.100 / 7 | libavfilter.so.7.110.100 |
| liblvgl_demos.so | 1 | 1 | 0 | 3,334,816 | — | liblvgl_demos.so |
| libdmgr.so | 2 | 1 | 1 | 2,880,784 | 1 | libdmgr.so.1 |
| libcrypto.so | 2 | 1 | 1 | 2,449,008 | 1.1 | libcrypto.so.1.1 |
| libavformat.so | 3 | 1 | 2 | 2,433,456 | 58.76.100 / 58 | libavformat.so.58.76.100 |
| libopencv_imgproc.so | 3 | 1 | 2 | 2,022,992 | 3.4.15 / 3.4 | libopencv_imgproc.so.3.4.15 |
| librkaiq.so | 1 | 1 | 0 | 2,010,336 | — | librkaiq.so |
| libgio-2.0.so | 3 | 1 | 2 | 1,785,080 | 0.6800.4 / 0 | libgio-2.0.so.0.6800.4 |

【确证】全量 253 族见 E-5673136810c7。注：`versions` 列把实文件的完整版本与链接的 SONAME 版本都列出，故一族内出现两个标记（如 58.134.100 / 58）是正常布局。

## 4. Top 30 大文件

| # | 字节 | 路径（均 usr/lib/…） | SHA-256 前 16 | 格式 |
|---:|---:|---|---|---|
| 1 | 11,390,608 | libavcodec.so.58.134.100 | d7befdb667b421cf | ELF |
| 2 | 10,559,696 | libfalcon.so | 96f5b1f99c4c69ed | ELF |
| 3 | 5,252,664 | libMobileAPI_SHARED.so | f1e89815c92a50c7 | ELF |
| 4 | 4,892,656 | librknnrt.so | 668b1e2e90690ff4 | ELF |
| 5 | 3,366,520 | libavfilter.so.7.110.100 | 786667bb4489fa62 | ELF |
| 6 | 3,334,816 | liblvgl_demos.so | 4ee3d2a467742421 | ELF |
| 7 | 2,880,784 | libdmgr.so.1 | 14fc4d50f7446aa6 | ELF |
| 8 | 2,709,200 | perl5/5.32.1/aarch64-linux/auto/Encode/JP/JP.so | 1befdc4819349452 | ELF |
| 9 | 2,449,008 | libcrypto.so.1.1 | 09c047743ed259ce | ELF |
| 10 | 2,433,456 | libavformat.so.58.76.100 | c364fc8334c4fb34 | ELF |
| 11 | 2,365,136 | perl5/5.32.1/aarch64-linux/auto/Encode/KR/KR.so | 2f498c36fa666373 | ELF |
| 12 | 2,053,840 | perl5/5.32.1/aarch64-linux/auto/Encode/CN/CN.so | adf8713d1774aa89 | ELF |
| 13 | 2,022,992 | libopencv_imgproc.so.3.4.15 | dc92d9e258cdfdc6 | ELF |
| 14 | 2,010,336 | librkaiq.so | 2fe5fad466209d90 | ELF |
| 15 | 1,984,208 | perl5/5.32.1/aarch64-linux/auto/Encode/TW/TW.so | ff350b9b6294fabc | ELF |
| 16 | 1,840,738 | perl5/5.32.1/Unicode/Collate/allkeys.txt | d4c477aaeb59e026 | text |
| 17 | 1,785,080 | libgio-2.0.so.0.6800.4 | 89c6b6294eb3354c | ELF |
| 18 | 1,753,544 | libstdc++.so.6.0.29 | 77280d912c04c9ee | ELF |
| 19 | 1,750,248 | libgnutls.so.30.30.0 | e4d2c2345ac521a8 | ELF |
| 20 | 1,689,624 | libopencv_core.so.3.4.15 | 84da04f1d987045f | ELF |
| 21 | 1,622,048 | librockchip_mpp.so.0 | 354f692c2e074432 | ELF |
| 22 | 1,529,864 | liblvgl.so | bc484c2e9f84275b | ELF |
| 23 | 1,529,632 | libunistring.so.2.1.0 | 703f24bbf8effdcc | ELF |
| 24 | 1,484,496 | perl5/5.32.1/aarch64-linux/auto/Unicode/Collate/Collate.so | 2c020f15414fc129 | ELF |
| 25 | 1,392,848 | libc.so.6 | e48e3acd4455291f | ELF |
| 26 | 1,225,256 | libxml2.so.2.9.14 | f124662a7a054579 | ELF |
| 27 | 1,138,000 | libglib-2.0.so.0.6800.4 | 5e30252e67446de8 | ELF |
| 28 | 1,091,224 | perl5/5.32.1/unicore/Name.pl | 485c7fd9c3486d9e | text |
| 29 | 1,062,968 | libgstreamer-1.0.so.0.2200.0 | f8c64d5918fbc614 | ELF |
| 30 | 1,036,576 | libsqlite3.so.0.8.6 | 7a7f11fc8781c1b1 | ELF |

【确证】合计 81,638,066 B = 全部文件字节的 55.54%；完整 64 位 SHA-256 见 E-b8361a063ad2。

## 5. .so 版本族与版本异常

### 5.1 族内布局

| 模式（实文件/链接） | 族数 |
|---|---:|
| 1 / 2（标准 libfoo.so → libfoo.so.M → 实文件） | 166 |
| 1 / 0（只有实文件） | 49 |
| 1 / 1 | 24 |
| 0 / 1（仅链接，链到带版本前缀命名的文件） | 13 |
| 2 / 0 | 1（libgcc_s.so） |
| 合计 | 253 |

【确证】（E-5673136810c7、E-7b2aea140ab7）

- **同名多版本**：没有发现同一族并存多个主版本 ELF（例如同时有 libfoo.so.1 与 libfoo.so.2 实文件）。唯一"2 个实文件"是 libgcc_s.so：`libgcc_s.so` 为 132 B 的 text 链接脚本（sha256 69a56a99…），`libgcc_s.so.1` 为 75,968 B ELF（sha256 8a59850e…）。另有 `libstdc++.so.6.0.29-gdb.py`（2,598 B text）不是 ELF、不属正则族。【确证】
- **仅链接的 13 族**：libcurses.so（→ libncurses.so.6.1）、libevent.so / libevent_core.so / libevent_extra.so / libevent_openssl.so / libevent_pthreads.so（→ libevent-*-2.1.so.7.0.1）、liblavfile.so / liblavjpeg.so / libmjpegutils.so / libmpeg2encpp.so / libmplex2.so（→ *-2.2.so.0.0.0）、libpng.so（→ libpng16.so）、librknn_api.so（→ librknnrt.so）。【确证】（E-7b2aea140ab7）

### 5.2 SONAME 与文件名主版本冲突（5 个）

判定：把文件名与 SONAME 各拆成 `lib*.so` 基名 + 数字版本元组；任一方版本元组是另一方前缀则属正常（如 libboost_*.so.1.77.0、libcrypto.so.1.1、libopencv_*.so.3.4），否则记冲突。

| 文件名 | 大小（B） | SONAME | 盘上补齐链接 | 冲突初判 |
|---|---:|---|---|---|
| usr/lib/libmbedcrypto.so.2.16.11 | 383,928 | libmbedcrypto.so.3 | libmbedcrypto.so.3 → libmbedcrypto.so.2.16.11 | 文件名 2.x / SONAME 3【确证】 |
| usr/lib/libmbedtls.so.2.16.11 | 182,040 | libmbedtls.so.12 | libmbedtls.so.12 → libmbedtls.so.2.16.11 | 文件名 2.x / SONAME 12【确证】 |
| usr/lib/libmbedx509.so.2.16.11 | 128,856 | libmbedx509.so.0 | libmbedx509.so.0 → libmbedx509.so.2.16.11 | 文件名 2.x / SONAME 0【确证】 |
| usr/lib/librockchip_mpp.so.0 | 1,622,048 | librockchip_mpp.so.1 | librockchip_mpp.so.1 → librockchip_mpp.so.0 | 文件名 .so.0 / SONAME .so.1【确证】 |
| usr/lib/librockchip_vpu.so.0 | 63,192 | librockchip_vpu.so.1 | librockchip_vpu.so.1 → librockchip_vpu.so.0 | 文件名 .so.0 / SONAME .so.1【确证】 |

【确证】5 个库均存在以 SONAME 命名的盘上链接（E-7b2aea140ab7、E-5673136810c7）。**推断**：运行时按 SONAME 可正常解析到这里；但未在设备上 dlopen/ldd 验证（标【未知】于 unknowns）。

- 无 SONAME 的直系 ELF：`usr/lib/libwpa_client.so`（38,536 B，sha256 f68f47c9…）。【确证】
- 全 531 个 ELF 中 4 个有 DT_RPATH、176 个有 DT_RUNPATH（直系 241 个中分别为 4、51）。本卡不记录其值（脱敏），仅布尔计数。【确证】（E-7b2aea140ab7、E-cbfaf7f27ce1）

## 6. ELF 元数据与导出符号

### 6.1 直系 241 个 ELF 的 dynsym 汇总

| 指标 | 值 |
|---|---:|
| 直系 ELF 数 | 241 |
| .dynsym 表项总数 | 110,160 |
| 有名项 | 109,437 |
| 已定义导出（GLOBAL/WEAK/UNIQUE 且有名字） | 83,255 |
| 未定义有名项（导入） | 26,182 |
| 有 DT_NEEDED 的 ELF | 241 / 241 |
| 全 531 个 ELF 的 ET_DYN / 64 位小端 / AArch64 | 531 / 531 / 531 |

【确证】（E-7b2aea140ab7、E-cbfaf7f27ce1）

### 6.2 直系 ELF 前 15（按字节；含 Sony/依赖计数）

| 文件 | 字节 | SONAME | dynsym 总 | 导出 | 导入 | NEEDED 条数 | 外部 DT_NEEDED 依赖者 | usr/lib 内入度 |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| libavcodec.so.58.134.100 | 11,390,608 | libavcodec.so.58 | 665 | 241 | 421 | 14 | 9 | 5 |
| libfalcon.so | 10,559,696 | libfalcon.so | 19,831 | 18,820 | 1,008 | 27 | 5 | 0 |
| libMobileAPI_SHARED.so | 5,252,664 | libMobileAPI_SHARED.so | 389 | 31 | 355 | 4 | 0 | 0 |
| librknnrt.so | 4,892,656 | librknnrt.so | 687 | 393 | 291 | 5 | 7 | 1 |
| libavfilter.so.7.110.100 | 3,366,520 | libavfilter.so.7 | 459 | 69 | 387 | 12 | 8 | 1 |
| liblvgl_demos.so | 3,334,816 | liblvgl_demos.so | 386 | 89 | 294 | 3 | 0 | 0 |
| libdmgr.so.1 | 2,880,784 | libdmgr.so.1 | 209 | 35 | 171 | 7 | 2 | 0 |
| libcrypto.so.1.1 | 2,449,008 | libcrypto.so.1.1 | 4,566 | 4,414 | 149 | 3 | 46 | 13 |
| libavformat.so.58.76.100 | 2,433,456 | libavformat.so.58 | 676 | 177 | 496 | 9 | 9 | 2 |
| libopencv_imgproc.so.3.4.15 | 2,022,992 | libopencv_imgproc.so.3.4 | 735 | 400 | 332 | 7 | 4 | 4 |
| librkaiq.so | 2,010,336 | librkaiq.so | 679 | 474 | 202 | 6 | 1 | 1 |
| libgio-2.0.so.0.6800.4 | 1,785,080 | libgio-2.0.so.0 | 2,988 | 2,046 | 939 | 7 | 10 | 19 |
| libstdc++.so.6.0.29 | 1,753,544 | libstdc++.so.6 | 6,173 | 5,976 | 194 | 3 | 74 | 46 |
| libgnutls.so.30.30.0 | 1,750,248 | libgnutls.so.30 | 1,731 | 1,270 | 458 | 10 | 0 | 4 |
| libopencv_core.so.3.4.15 | 1,689,624 | libopencv_core.so.3.4 | 2,180 | 1,955 | 222 | 8 | 6 | 7 |

【确证】"外部依赖者"= usr/lib 之外 492 个 ELF 中 DT_NEEDED 匹配该 SONAME 的个数；"内入度"= usr/lib 内 531 个 ELF 中匹配该 SONAME 的个数。全 531 行见 E-cbfaf7f27ce1。（libfalcon 的 19,831 表项与 L3-01 卡 19,828 有名符号口径可互证：本表计的是 .dynsym 表项总数，L3-01 为有名项数。）

### 6.3 候选库导出符号全表（5 库，2075 行）

| 库 | dynsym 表项 | 已定义导出 | 关键导出样例 | 导出前缀分布 |
|---|---:|---:|---|---|
| libavcodec.so.58.134.100 | 665 | 241 | avcodec_send_packet、avcodec_receive_frame、avcodec_get_subtitle_rect_class | av* 为主 |
| libMobileAPI_SHARED.so | 389 | 31 | AAC_initialize、AAC_processBlock、AAC_create、AAC_loadPreset | AAC_ 30 / 其他 1（aac） |
| libdmgr.so.1 | 209 | 35 | dmgr_register_socket、dmgr_check_version、dmgr_async_download_version、dmgr_register_device_to_server | dmgr_ 26 / 其他 9（_edata、_init 等） |
| librknnrt.so | 687 | 393 | rknn_init、rknn_run、rknn_query（rknn* 24） | 含大量 C++/std weak 符号 |
| liblvgl.so | 1,419 | 1,375 | lv_obj_create、lv_disp_get_scr_act、lv_obj_set_style_opa（lv_ 1,162） | lv_ 为主 |

【确证】全 2,075 行（lib_path、soname、bind、type、shndx、value、size、name）见 E-d81614a5c97e；字符串佐证见 E-2578a5e7e78f（AAC_initialize、handleIncompatibleVersion、api_version、dmgr_version、lv_disp_get_scr_act、rknn_init、rk_aiq_user_api2_*、show_mpp_version 等）。

> 边界：除这 5 个库外，其余 236 个直系 ELF 只给 dynsym 计数（E-cbfaf7f27ce1），未做导出名称全表；各专桶须按 rubric B 补齐（见 §10）。

## 7. 反向依赖与静态调用链

### 7.1 外部 ELF 的 DT_NEEDED（492 个，按一级/二级目录）

| 位置 | ELF 数 |
|---|---:|
| usr/bin | 380 |
| oem/YoudaoDictPen | 42 |
| usr/sbin | 37 |
| opt/unixbench | 18 |
| usr/libexec | 9 |
| usr/share | 3 |
| etc/miniapp | 2 |
| oem/secondary | 1 |
| 合计 | 492 |

【确证】（E-c61ae6cbde2f、E-e61cd6830ea3）

### 7.2 被 usr/lib 之外 ELF 需要最多的直系库（Top 20）

| SONAME | 外部依赖者数 |
|---|---:|
| libc.so.6 | 490 |
| ld-linux-aarch64.so.1 | 446 |
| libm.so.6 | 211 |
| libgcc_s.so.1 | 76 |
| libstdc++.so.6 | 74 |
| libz.so.1 | 47 |
| libcrypto.so.1.1 | 46 |
| libmjpegutils-2.2.so.0 | 46 |
| libydubus_sender.so | 43 |
| libtirpc.so.3 | 42 |
| libydhal_devices.so | 41 |
| libssl.so.1.1 | 38 |
| libydubus_center.so | 38 |
| libydhal_base.so | 36 |
| libiconv.so.2 | 33 |
| libglib-2.0.so.0 | 31 |
| libydhal_logging.so | 27 |
| libcurl.so.4 | 26 |
| libuuid.so.1 | 25 |
| libcjson.so.1 | 22 |

【确证】（E-d4cb5fa72a96）

代表性依赖者（从 revdeps_outside.tsv 的路径表）：
- libcrypto.so.1.1 / libssl.so.1.1：46 / 38 个；含 `etc/miniapp/jsapis/libjsapi_export_core.so`、多个 oem 业务库、usr/bin/curl、usr/bin/ssh 系、usr/bin/ota_mgr、usr/bin/ota_download、usr/sbin/sshd、usr/sbin/wpa_supplicant 等。【确证】
- libcurl.so.4：26 个；含 libjsapi_export_core、oem 的 libcpr/多个 libyddal_*、usr/bin/curl、usr/bin/miniapp、usr/bin/ota_download、usr/bin/ota_mgr、usr/bin/CaptureFrame 等。【确证】
- libavcodec.so.58 / libavformat.so.58 / libavutil.so.56：各 9 个；依赖者含 libjsapi_export_core、oem 的 SoundPlayer、SoundRecord、libvhumanoffline、libyddal_adapter、libyddal_business、usr/bin/ffmpeg、usr/bin/ffprobe。【确证】
- librknnrt.so：7 个；SoundPlayer、libYoudaoStitch、libvhumanoffline、libyocr、libytts、usr/bin/CaptureFrame、usr/bin/rknn_common_test。【确证】
- librockchip_mpp.so.1（SONAME；实文件 librockchip_mpp.so.0）：8 个；全部是 usr/bin/mpi_*_test 与 mpp_info_test。【确证】
- librkaiq.so：1 个（usr/bin/rkaiq_3A_server）；libdmgr.so.1：2 个（usr/bin/ota_download、usr/bin/ota_mgr）。【确证】
- libglib-2.0.so.0：31 个；含 libvhumanoffline、usr/bin/miniapp、gst-*、gdk-pixbuf-*、bluealsa、bluetoothd 等。【确证】
- libpulse.so.0：6 个；pacat、pacmd、pactl、pasuspender、pulseaudio、usr/libexec/pulse/gsettings-helper。【确证】
- libgstreamer-1.0.so.0：11 个；libvhumanoffline、usr/bin/miniapp、gst-* 工具、usr/libexec/gstreamer-1.0/gst-plugin-scanner。【确证】
- libsqlite3.so.0：10 个；libjsapi_export_core、SoundPlayer、SoundRecord、libyddal_*、usr/bin/miniapp、usr/bin/sqlite3。【确证】
- libasound.so.2：12 个；alsamixer、amixer、aplay、arecord、aserver、bluealsa-aplay、hal-audio、mpg123 系、out123、alsactl。【确证】

### 7.3 usr/lib 内 ELF 对直系库的需求（入度 Top 20）

| SONAME | usr/lib 内需求者数 |
|---|---:|
| libc.so.6 | 522 |
| ld-linux-aarch64.so.1 | 463 |
| libm.so.6 | 205 |
| libglib-2.0.so.0 | 138 |
| libgobject-2.0.so.0 | 127 |
| libgstreamer-1.0.so.0 | 113 |
| libpulse.so.0 | 94 |
| libgstbase-1.0.so.0 | 73 |
| libgcc_s.so.1 | 47 |
| libstdc++.so.6 | 46 |
| libgstvideo-1.0.so.0 | 44 |
| libgstaudio-1.0.so.0 | 32 |
| libasound.so.2 | 29 |
| libgsttag-1.0.so.0 | 25 |
| libgstpbutils-1.0.so.0 | 25 |
| libz.so.1 | 23 |
| libdbus-1.so.3 | 22 |
| libgio-2.0.so.0 | 19 |
| libiconv.so.2 | 17 |
| libogg.so.0 | 13 |

【确证】（E-7b2aea140ab7、E-cbfaf7f27ce1）

### 7.4 关键调用链（静态 DT_NEEDED 边；【推断】运行时实际使用未验证）

- **FFmpeg**：libavformat.so.58 → libavcodec.so.58 → libavutil.so.56 → libdrm.so.2/libm/libc；libavfilter.so.7 → libavformat + libavcodec + libswscale.so.5 + libswresample.so.3 + libavutil + libopencv_imgproc；libavdevice.so.58 → libavformat + libavcodec + libavfilter。【推断】（E-cbfaf7f27ce1）
- **GStreamer**：usr/lib/gstreamer-1.0 的 83 个插件 → libgstvideo/libgstbase/libgstaudio/libgstriff… → libgstreamer-1.0.so.0 → libgobject-2.0/libglib-2.0/libgmodule-2.0 → libpcre/libiconv/libc。【推断】
- **PulseAudio**：libpulse.so.0 → libpulsecommon-14.2.so（usr/lib/pulse-14.2）+ libdbus-1 + libiconv；usr/lib/pulse-14.2/modules 的 85 个模块 → libpulsecore-14.2.so / libpulsecommon-14.2.so；usr/lib/pulseaudio 的 3 个程序 → libpulse.so.0。【推断】
- **GLib/GIO**：libgio-2.0 → libgobject-2.0 → libglib-2.0 → libpcre + libiconv + libc；libgstreamer-1.0 亦依赖 libgobject/libglib。【推断】
- **TLS/HTTP**：libcurl.so.4 → libssl.so.1.1 + libcrypto.so.1.1 + libcares/libidn2/librtmp/libpsl/libz；libssl → libcrypto → libatomic + libc；libavformat 还直接需要 libgnutls.so.30。【推断】
- **falcon（与 L3-01 互证）**：libfalcon.so → libgstsdp/libgstapp/libgstvideo/libgstbase/libgstreamer-1.0 → glib 系；另需 libdrm.so.2、libcurl.so.4、libgobject-2.0 等 27 条 DT_NEEDED。【确证/推断】（E-cbfaf7f27ce1）
- **Rockchip 视觉**：librockchip_vpu.so.0 → librockchip_mpp.so.1（实文件 librockchip_mpp.so.0 的 SONAME）→ libstdc++/libm/libgcc_s/libc；librknnrt.so → libpthread/libstdc++/libm/libgcc_s/libc；librockchip_mpp.so.0 → 同上。【确证/推断】
- **AAC 库**：libMobileAPI_SHARED.so → libstdc++/libm/libgcc_s/libc（仅 4 条）；无外部 DT_NEEDED 依赖者。【确证】
- **dmgr**：libdmgr.so.1 → libdl/librt/libstdc++/libm/libgcc_s/libpthread/libc；外部仅 ota_download、ota_mgr 需要。【确证】

## 8. 去重

### 8.1 相同 SHA-256（usr/lib 内）

| SHA-256 前 12 | 字节/个 | 个数 | 路径（均 usr/lib/perl5/5.32.1/Unicode/Collate/Locale/…） |
|---|---:|---:|---|
| 0ed9688cf4b1 | 5,387 | 2 | nb.pl、nn.pl |
| a3fe5bb159c3 | 2,878 | 2 | tn.pl、nso.pl |
| aa048065362b | 847 | 2 | mr.pl、sa.pl |

合计 3 组、多出 3 个文件、若只留一份可省 9,112 B；全部位于 perl5 的 Collate/Locale（Unicode 排序 locale 的别名/等价数据）。【确证】（E-8ed96f353138、E-d08256cb8aa0）

### 8.2 全库跨目录同 SHA

- usr/lib 文件在 `inventory.json` 全库中有"另一路径同 SHA"的只有上表 6 个文件（同一 usr/lib 内的 3 对）；**没有** usr/lib 与 oem/、etc/、usr/bin/ 等其他目录同哈希的库。例如 `oem/YoudaoDictPen/output/libs/librknnrt.so`（4,892,776 B，sha256 59f7b1a6…）与 `usr/lib/librknnrt.so`（4,892,656 B，sha256 668b1e2e…）大小/哈希均不同，是两份不同构建/版本的文件。【确证】（E-4bb3289b29c9、E-d08256cb8aa0）

### 8.3 同名不同路径

- 2,040 个文件中，同名出现在多个路径的 basename 有 **123 组、多出 209 个文件**；绝大多数是 perl5 模块（Y.pl ×45、Util.pm ×6、N.pl ×6、Base.pm ×6、File.pm ×5、EX.pl/XX.pl ×4 等）。【确证】（E-a399e782affb）
- 含 `.so` 的同名组只有 1 个：`Util.so` 出现在 `perl5/5.32.1/aarch64-linux/auto/Hash/Util/Util.so` 与 `.../auto/List/Util/Util.so`（两者 SHA 不同）。【确证】（E-a399e782affb、E-8ed96f353138）

## 9. 值得单独立桶的 5 个库线索

> 现有 W3 桶表已有 L3-02 libquickjs、L3-03 libyddal平台层、L3-04 引擎库(8)、L3-05 图像库、L3-06 音频前端、L3-07 网络库、L3-08 检索文本；下列线索是否已被覆盖由 Lead 裁定，本卡只按体量/符号/依赖给出证据。以下数字均【确证】。

| # | 线索 | 规模与文件 | 关键观测 | 建议理由 |
|---|---|---|---|---|
| 1 | **FFmpeg/libav 媒体编解码栈** | 8 个实文件、18,373,864 B：libavcodec.so.58.134.100（11,390,608）、libavfilter.so.7.110.100（3,366,520）、libavformat.so.58.76.100（2,433,456）、libavutil.so.56.70.100（522,912）、libswscale.so.5.9.100（415,520）、libavdevice.so.58.13.100（81,456）、libswresample.so.3.9.100（87,840）、libavresample.so.4.0.0（75,552） | libavcodec 导出 241（avcodec_send_packet、avcodec_receive_frame 等）；外部 DT_NEEDED 依赖者各 9；被 SoundPlayer/SoundRecord/libvhumanoffline/libyddal_*/usr/bin/ffmpeg/ffprobe 依赖 | 字节体量第一的库族；与 L3-06 音频、L3-05 图像有交叉，建议独立"媒体编解码"或并入引擎桶 |
| 2 | **AAC 编解码库 libMobileAPI_SHARED.so** | 1 个实文件、5,252,664 B（全库第 3 大） | 31 个导出中 30 个 AAC_*（AAC_create/AAC_initialize/AAC_processBlock/AAC_loadPreset/AAC_HDSound_*）；字符串含 "AAC_initialize"、"handleIncompatibleVersion: Cannot use incompatible versions of config/runtime"、"api_version"；外部 DT_NEEDED 依赖者 0 | 名称像"Mobile API"，导出实为 AAC；若 L3-06 未覆盖，宜单列 AAC/音频解码桶并核实调用方（可能 dlopen） |
| 3 | **Rockchip 视觉/NPU 运行时** | 6 个实文件、8,805,168 B：librknnrt.so（4,892,656）、librkaiq.so（2,010,336）、librockchip_mpp.so.0（1,622,048）、librga.so.2.1.0（170,200）、librockchip_vpu.so.0（63,192）、librkcam.so.1.0（46,736） | rknn_init/rknn_run/rknn_query（导出 393，含 rknn* 24）；rk_aiq_user_api2_*（受影响 474 导出）；mpp_*（1,857 导出）；librknnrt 外部依赖者 7（libYoudaoStitch/libvhumanoffline/libyocr/libytts/SoundPlayer/CaptureFrame/rknn_common_test）；librockchip_mpp 8 个 mpi_* 测试；librkaiq 仅 rkaiq_3A_server | NPU/ISP/硬件编解码三套运行时合计近 8.8 MB、符号面大；与 L3-04/L3-05 边界需 Lead 划清 |
| 4 | **LVGL UI 渲染栈** | 2 个实文件、4,864,680 B：liblvgl.so（1,529,864，导出 1,375 中 lv_* 1,162）、liblvgl_demos.so（3,334,816，导出 89） | liblvgl_demos.so 的 DT_NEEDED 仅 liblvgl.so + libc + ld-linux；两者外部 DT_NEEDED 依赖者均 0（可能 dlopen 或未使用）；字符串含 lv_disp_get_scr_act、lv_obj_create 等 | LVGL 是独立 UI 工具链（与 libfalcon/QuickJS 不同），且 liblvgl_demos 为第 6 大文件；建议独立"LVGL 显示栈"或纳入 L3-01 之外的前端运行时 |
| 5 | **libdmgr.so.1 下载/版本管理客户端** | 1 个实文件、2,880,784 B | 导出 35 中 dmgr_* 26：dmgr_register_socket、dmgr_register_deviceinfo、dmgr_register_serverinfo、dmgr_register_salesinfo、dmgr_check_version、dmgr_async_download_version、dmgr_segment_download_version、dmgr_keepalive_with_server、dmgr_report_sales_tracker；外部依赖者仅 usr/bin/ota_download、usr/bin/ota_mgr | 承担 OTA/版本检查与分段下载、设备/服务器注册的客户端协议面；若 L3-07 网络库未覆盖，值得单列"OTA/下载客户端库"桶 |

【确证】数据来自 E-7b2aea140ab7（candidate_clues）、E-d81614a5c97e（导出）、E-2578a5e7e78f（字符串）、E-d4cb5fa72a96（外部依赖者）。

**非库但体量最大的子树（备查）**：`usr/lib/perl5` 有 1,340 个文件、32,029,021 B（21.79% 字节），其中 ELF 49、text 1,279、script 7、data 5；条目数占 usr/lib 的 55.44%。它是语言运行时而非单个共享库，本卡不把它计入"5 个库线索"；若需覆盖 Perl 模块面，建议单列"Perl 5.32.1 运行时"桶。【确证】（E-7b2aea140ab7）

## 10. rubric B 对照与深度边界

| rubric B 必交 | 本桶交付 | 证据 | 未覆盖面 |
|---|---|---|---|
| ELF 元数据与哈希 | 2,417 条目全量 SHA-256/大小/模式；531 ELF 的头字段、SONAME、NEEDED、dynsym 计数、verneed/verdef、rpath/runpath 布尔 | E-d08256cb8aa0、E-beffa3e07a6e、E-cbfaf7f27ce1、E-7b2aea140ab7 | 未读 section 级全部元数据（如 .gnu.version_r 的符号版本清单） |
| 导出符号全表/分组全表 | 5 个候选库 2,075 条已定义导出全表；241 个直系 ELF 的导出/导入计数 | E-d81614a5c97e、E-cbfaf7f27ce1 | 其余 236 个直系 ELF 的导出名称全表未做（逐库专桶） |
| 反向依赖 | usr/lib 内 531 ELF 的需求入度 Top；usr/lib 外 492 ELF 的 DT_NEEDED → 直系 SONAME 计数与路径表 | E-cbfaf7f27ce1、E-d4cb5fa72a96、E-e61cd6830ea3 | 仅静态 DT_NEEDED；dlopen、脚本、内核模块不在内 |
| 关键调用链 | §7.4 的 DT_NEEDED 链（FFmpeg/GStreamer/Pulse/GLib/TLS/falcon/Rockchip/AAC/dmgr） | E-cbfaf7f27ce1 | 不是动态调用图；各专桶需做符号级调用链 |
| 字符串证据 | 7 个候选库 280 条关键词筛选字符串（去路径、每库 ≤40 条） | E-2578a5e7e78f | 非全量 strings；仅用于命名/能力识别 |
| 数据格式 | ELF64 LE AArch64/ET_DYN 统一性、版本族布局、SONAME 冲突 | E-cbfaf7f27ce1、E-7b2aea140ab7、E-5673136810c7 | 本桶不是数据格式桶 |
| 版本差异 | 单快照内：253 族布局、5 个 SONAME 冲突、1 个无 SONAME；同族无并存主版本 | E-5673136810c7、E-7b2aea140ab7 | 无第二快照，无法做跨版本 diff |

【确证】深度取 II：未运行任何库，不满足 III 的"关键主张逐项运行证据"。

## 11. 未解与观察（除 front-matter unknowns 外）

- **dlopen-only 依赖未识别**：liblvgl.so、liblvgl_demos.so、libMobileAPI_SHARED.so 外部 DT_NEEDED 依赖者均为 0；可能由 usr/bin/miniapp 或其他进程 dlopen，也可能是未启用组件。待查字符串引用/运行时 /proc/<pid>/maps（【未知】）。【确证 0 个静态依赖者；推断 可能 dlopen】
- **libwpa_client.so 无 SONAME**：38,536 B，外部依赖者计数按 basename 回退匹配；若被链接，链接器记录的 DT_NEEDED 可能是该 basename。未验证实际使用者。【确证 无 SONAME；未知 使用者】
- **5 个 SONAME 冲突**：见 §5.2；均有盘上 SONAME 链接补齐，是否被实际装载未验证（建议登记 conflicts，见 §13）。【未知】
- **perl5 的 .so 模块**：49 个 ELF（如 Encode/JP、KR、CN、TW、Unicode/Collate），外部 DT_NEEDED 依赖者少；其调用方是 perl 解释器，属脚本运行时依赖，不在 ELF DT_NEEDED 反向依赖口径内。【确证】
- **usr/lib/terminfo 目录软链**：inventory 未收（C-024），服务器探针看到 1 条；不改变本卡 2,417 条目的口径。【确证】

## 12. 证据索引（全部 23 条，E-ID = E-sha256[:12]）

| E-ID | 字节 | 路径（evidence/L3-09/…） | 内容 |
|---|---:|---|---|
| E-e7d25f3ddfa3 | 5,643 | README.md | 证据包说明、复算命令、口径、限制、脱敏 |
| E-d08256cb8aa0 | 290,546 | usr_lib_entries.tsv | 2,417 条目全表（路径/类型/大小/模式/SHA-256/链接目标/格式/SONAME） |
| E-beffa3e07a6e | 395,039 | raw_usr_lib_probe.tsv | 服务器 usr/lib 只读探针原始输出（2,418 行） |
| E-e61cd6830ea3 | 55,372 | raw_revdeps_probe.tsv | usr/lib 外 492 ELF 的 DT_NEEDED 原始输出 |
| E-cbfaf7f27ce1 | 125,555 | elf_all.tsv | 531 ELF 逐文件元数据/依赖/入度/外部依赖者计数 |
| E-d4cb5fa72a96 | 69,248 | revdeps_outside.tsv | 直系库的外部反向依赖（含依赖者路径） |
| E-b8361a063ad2 | 3,623 | top30_files.tsv | Top 30 大文件（含完整 SHA-256） |
| E-1d8fb692b20d | 538 | second_level_groups.tsv | 16 个二级目录分组统计 |
| E-5673136810c7 | 36,422 | so_families.tsv | 253 个版本族全表 |
| E-0b2c8546acef | 3,299 | prefix6_groups.tsv | 150 个前 6 字符前缀分组 |
| E-8ed96f353138 | 579 | duplicates_sha.tsv | usr/lib 内相同 SHA 组（3 组） |
| E-4bb3289b29c9 | 653 | cross_dir_duplicates.tsv | 全库同 SHA 的其他路径（6 条） |
| E-a399e782affb | 15,732 | duplicate_basenames.tsv | 同名不同路径（123 组） |
| E-7b2aea140ab7 | 10,102 | summary.json | 汇总统计（含 candidate_clues、link_resolution） |
| E-c61ae6cbde2f | 1,114 | crosscheck.json | inventory ↔ rootfs_x 交叉校验与探针额外条目 |
| E-d81614a5c97e | 177,124 | candidate_exports.tsv | 5 个候选库导出符号全表（2,075 行） |
| E-2578a5e7e78f | 13,281 | candidate_strings.tsv | 7 个候选库关键词字符串样本（280 行） |
| E-dbf7b81621dc | 7,397 | scripts/probe_server_usrlib.py | 服务器 usr/lib 只读探针脚本 |
| E-f2626a157c14 | 3,570 | scripts/probe_server_revdeps.py | 服务器 usr/lib 外 DT_NEEDED 探针脚本 |
| E-5d3f8b13514e | 3,973 | scripts/probe_server_candidate_exports.py | 候选库导出符号提取脚本 |
| E-79739bb8ec39 | 1,165 | scripts/probe_server_candidate_strings.py | 候选库字符串样本提取脚本 |
| E-72187f87f91d | 21,000 | scripts/analyze_usr_lib.py | 本地汇总与交叉校验脚本 |
| E-0411d1e3c153 | 5,681 | scripts/make_manifest.py | manifest 生成脚本 |

【确证】23 条全部是本桶文件，manifest 的 path 为仓库相对路径，id 与 sha256[:12] 一致；复算见 README。

## 13. Proposal（不修改 numbers.json / conflicts.md，供整合编辑合入）

Proposal: numbers.json 现有 `inventory_usr_lib_files = 2417` 的值与本卡复算一致，但 `usr/lib/` 下真正普通文件为 **2,040**，另 **377** 条符号链接；建议在该键补 `method/note`：「2417 = 条目数（2040 文件 + 377 链接），非纯文件数」，或新增 `inventory_usr_lib_entries = 2417`、`inventory_usr_lib_files = 2040`（source: evidence/L3-09/summary.json; method: inventory items 前缀 usr/lib/ 按 t 分组；snapshot: SNAP-2026-12-15）。

Proposal: numbers.json 新增 `l3_09_usr_lib_entries = 2417`、`l3_09_usr_lib_files = 2040`、`l3_09_usr_lib_symlinks = 377`、`l3_09_usr_lib_file_bytes = 146998138`、`l3_09_usr_lib_direct_entries = 616`、`l3_09_usr_lib_elf_files = 531`、`l3_09_usr_lib_direct_elf = 241`、`l3_09_usr_lib_so_families = 253`、`l3_09_usr_lib_dup_sha_groups = 3`、`l3_09_usr_lib_top30_share_pct = 55.54`（source: evidence/L3-09/summary.json；method: evidence/L3-09/scripts/analyze_usr_lib.py；snapshot: SNAP-2026-12-15）。

Proposal: conflicts.md 登记 open（类型：数值/口径）——`numbers.json` 键 `inventory_usr_lib_files=2417` 的名称像"文件数"，实际含 377 条符号链接；本卡实测纯文件 2,040、链接 377、条目 2,417（source: evidence/L3-09/summary.json、evidence/L3-09/crosscheck.json）；建议以"条目"口径保留 2417 并新增纯文件键 2040（owner 整合编辑，status=open）。

Proposal: conflicts.md 登记 open（类型：数值/命名口径）——5 个直系库的文件名主版本与 SONAME 主版本不一致：libmbedcrypto.so.2.16.11→SONAME libmbedcrypto.so.3、libmbedtls.so.2.16.11→libmbedtls.so.12、libmbedx509.so.2.16.11→libmbedx509.so.0、librockchip_mpp.so.0→librockchip_mpp.so.1、librockchip_vpu.so.0→librockchip_vpu.so.1；盘上均存在以 SONAME 命名的链接（source: evidence/L3-09/elf_all.tsv、evidence/L3-09/so_families.tsv）；建议注记为供应方版本命名异常，运行态是否全部可用待专桶验证（owner 整合编辑，status=open）。

Proposal: conflicts.md 登记 open（类型：被否定假说）——按文件名把 `libMobileAPI_SHARED.so` 当作 Mobile API 业务库的假设不成立：其 31 个已定义导出中 30 个为 AAC_*（AAC_create/AAC_initialize/AAC_processBlock 等），字符串含 AAC_initialize、handleIncompatibleVersion、api_version；建议按"疑似 AAC 编解码库"命名与立桶，实际调用方未验证（source: evidence/L3-09/candidate_exports.tsv、evidence/L3-09/candidate_strings.tsv）。
