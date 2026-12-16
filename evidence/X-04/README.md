# X-04 构建与溯源 · 证据包（Tier 1 公开脱敏）

- 桶：X-04 · 构建与溯源（rubric B）· 快照 SNAP-2026-12-15 · 生成 2026-12-16
- 输入：`rootfs_x`（system_a.img erofs 解包树，inventory.json 4,035 文件 + 1,114 符号链接）与 `fw_dump` 分区镜像（boot_a/b、uboot_a/b、recovery、system_a）。
- 入口：`manifest.json`（E-<sha256[:12]> → 文件）；原始物只有只读探针输出与快照派生件，本目录全部为公开脱敏产物。

## 1. 文件清单

| 文件 | 内容 |
|---|---|
| `01_elf_census.tsv` | 1,068 个 ELF 的逐行普查：路径/字节/位宽/类型/机器/`.comment`/build-id/`.symtab`/`.debug*`/RPATH 类别/构建标记/RPATH 标记/dynsym 数 |
| `02_elf_summary.json` | 01 的聚合：编译器族分布、build-id 统计与重复、symtab/debug、RPATH/RUNPATH、32 位与 ET_EXEC 名单、按顶层目录分组 |
| `03_embedded_paths.json` | ELF 内嵌路径模式与 mtime 普查（产品 build root → `<build-root>`；构建人/账户 → `<user>`；项目目录 token 保留）；含 50 个命中产品构建根的 ELF 名单 `build_root_files` |
| `04_fit_images.json` | boot_a/b、uboot_a/b、recovery 的 FIT 头/timestamp/各 image 属性/configuration/signature 节点（含 has_value=false）/内核与 U-Boot banner；system_a.img 尾部 AVB 探测 |
| `05_repo_manifest.json` | rootfs 内 `manifest.xml`（repo manifest）的聚合：196 个 project 的分类、upstream 分布、revision 统计与样本 |
| `06_upstream_banners.json` | ELF 内上游版本 banner（glibc/OpenSSL/libcurl/FFmpeg/GStreamer/BusyBox/GnuTLS 等）及其文件例 |
| `07_signing_surface.json` | CA bundle、公钥 `etc/pubkey.pem`、字符串引用它的 ELF、SSH host key 存在性、preset `.amr` manifest 的签名字段面 |
| `08_version_surface.json` | `/Version`、`/etc/os-release`（BUILD_INFO 路径已掩码）、`/etc/issue`、`local_packages.json`、39 个 preset `.amr` 的版本域 |
| `scripts/*` | 生成 01–08 的脚本与 `make_manifest.mjs` |

## 2. 复现（只读；不写服务器/设备）

```sh
# 变量为本地/服务器上的输入目录占位；脚本本身不固化绝对路径
python3 scripts/elf_census.py "$ROOTFS_X" > 01_elf_census.tsv
node    scripts/summarize_census.mjs 01_elf_census.tsv 02_elf_summary.json
python3 scripts/build_meta_scan.py "$ROOTFS_X" > 03_embedded_paths.json
node    scripts/fit_probe.js "$FW_DUMP" > 04_fit_images.json
python3 scripts/repo_manifest_scan.py "$ROOTFS_X" > 05_repo_manifest.json
python3 scripts/upstream_banners.py "$ROOTFS_X" > 06_upstream_banners.json
python3 scripts/signing_surface.py "$ROOTFS_X" > 07_signing_surface.json
python3 scripts/version_surface.py "$ROOTFS_X" > 08_version_surface.json
node    scripts/make_manifest.mjs     # 重算 sha256 并重写 manifest.json
```

- 工具版本：服务器 Python 3.12.3 + pyelftools 0.33（ELF 解析）＋ openssl（仅取公钥类型/位数）；本地 Node.js v26.15.0（census 聚合、FIT 解析）。
- `elf_census.py` 只读 ELF 节头与 `.comment`/`.note.gnu.build-id`/`.dynamic`；不反汇编、不执行。
- `fit_probe.js` 在镜像起始处解析 FDT（magic `0xd00dfeed`），并只读 `system_a.img` 末尾 64 KiB 探测 `AVBf`。

## 3. 脱敏规则（SPEC §10）

- 产品构建根：一律替换为 `<build-root>`，不输出原路径；CI 根 → `<ci-root>`；`/buildroot/output/...` → `<buildroot-out>/...`。
- 构建账户/人名：`/home/<user>/…` 中的人名一律替换为 `<user>`；保留上游项目目录 token（如 `opencv3.4.3`、`ASROffline2.0`、`VHumanOffline`）。
- 公钥只记 PEM 标签、DER 长度、算法与位数；SSH host key 只记文件名/类型/字节数，不读取、不导出内容。
- 私有内网仓库地址（manifest.xml 的 remote fetch）不进入公开证据：`05` 只记 `fetch_kind=relative-dot`。
- 未写入任何本机绝对路径；脚本以参数接收 rootfs/fw_dump 目录。`_work` 中间目录（含未掩码原始探针输出）已删除，无 Tier 0 留存。

## 4. 口径与限制

- ELF 计数为「可读文件头 `\x7fELF` 且解析成功」的全树普通文件（1,068），与 numbers.json `l3_04_rootfs_elfs_scanned=1068` 同口径；符号链接不计。
- `.comment` 多值（内核模块多目标文件）按去重后的族集合归一；`(none)` 表示无 `.comment` 节，不等于无编译器（多为 `strip` 过的第三方 `.so`）。
- RPATH 标记只记「值包含 build 相关 token」的布尔位，不记原值。
- `03` 的 mtime 是 `rootfs_x` 解包树时点：全部 4,035 个文件同为 2026-04-22 09:15:21 UTC（打包/解包覆盖），不能当逐文件构建时刻；构建时刻以 `04`/`08` 与 06 的 banner 为准。
- 本卡为静态 II：无源码、无构建脚本、无编译选项，也不重编译；FIT 签名是否被 U-Boot 强制校验、`etc/pubkey.pem` 的语义、SSH host key 是否被使用，均为未知（见卡片 unknowns）。
