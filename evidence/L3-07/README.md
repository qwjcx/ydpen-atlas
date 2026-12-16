# L3-07 网络库 · 证据包（Tier 1）

> 桶：L3-07 网络库（rubric B） · 快照：SNAP-2026-12-15 · 目录：`evidence/L3-07/`
> 所有路径均为仓库相对路径或设备路径；地址以 `<server>` / `<pen-ip>` 占位；不含完整 SN、密钥、CA 文件名、构建路径。

## 1. 采集条件

- 静态：服务器解包树 `<rootfs_x>`（system_a.img erofs 只读解包，4035 文件 / 1114 链接，与 `inventory.json` 一致）。全树 4,035 个文件、2,308,723,547 字节：逐文件判 ELF 魔数，共 1,069 个 ELF64 读入解析 `.dynamic`/`.dynsym`/`.gnu.version_r`。
- 运行态：同一支笔 root 只读 SSH，通过 stdin 管道执行本地 `.sh` 脚本（`ssh ... 'sh -s' < script`），只做 `cat/proc`、`sha256sum`、`readlink`、`strings`、`stat`、`grep`；未写设备、未发信号、未启停服务。
- 工具：服务器 `python3 3.12.3`（主解析脚本为纯标准库）、`readelf`/`strings`/`c++filt`（binutils）；PC `Python 3.14.x` 用于解包与汇总。

## 2. 文件清单与用途

| 文件 | 说明 | replay |
|---|---|---|
| `summary.json` | 25 个库的 ELF 元数据、SHA-256、SONAME/NEEDED/RUNPATH 标志、版本串、CA/TLS 关键串、`.dynsym` 计数与**完整导出分组表**（`export_groups`） | replayable |
| `dynsym_*.tsv`（20 个） | 主要库的 `.dynsym` **全表**（idx/value/size/bind/type/shndx/ver/name；含已定义与未定义） | replayable |
| `revdeps.json` | 按 SONAME 汇总的 DT_NEEDED 反向依赖 | replayable |
| `needed_network_index.tsv` | 全树 99 个涉及网络/TLS 的 ELF 的完整 NEEDED 列表 | replayable |
| `consumer_imports.json` | 消费者未定义符号与 25 库导出符号的交集（按库分组） | replayable |
| `dyninfo_key_consumers.txt` | 15 个关键 ELF 的 SONAME/NEEDED/RPATH（构建路径已替换 `<redacted-build-path>`）/相关未定义符号 | replayable |
| `embedded_stack_scan.txt` | 全树扫描静态嵌入 banner：仅 `libdmgr.so.1` 内嵌 libcurl 7.54.1 + OpenSSL 1.0.2l；OTA 三个二进制的 NEEDED/未定义符号计数 | replayable |
| `libcpr_exports_demangled.txt` | libcpr 318 个已定义导出的 demangle 名单 | replayable |
| `pen_probe.txt` | 笔上只读：15 个库 sha256、符号链接解析、进程 maps 命中、socket 表状态计数、CA 库信息（主机名已替换 `<pen-host>`） | recorded |
| `pen_sslstore.txt` | 笔上只读：`/etc/ssl/certs/ca-certificates.crt`、`openssl.cnf` 的 sha256/大小/证书块计数 | recorded |
| `pen_ldcache_env.txt` | 笔上只读：无 `/etc/ld.so.cache`；miniapp 进程环境 `LD_LIBRARY_PATH` 含 `/oem/YoudaoDictPen/output/libs` | recorded |
| `ca_store_compare.txt` | 快照 rootfs 与运行态 CA 包对比（148 vs 149 证书） | recorded |
| `server_version_mentions.txt` | 版本字面量定点探测 + 全树 soname 提及扫描（含一行构建路径已替换） | replayable |
| `scripts/netlib_scan.py` | 主脚本：ELF64 解析、dynsym/分组/版本串/关键串、全树反向依赖与导入交集；`--bundle` 输出 base64+gzip JSON | replayable |
| `scripts/unpack_bundle.py` | 解包 `--bundle` 输出到本目录 | replayable |
| `scripts/needed_index.py` | 全树 DT_NEEDED 索引（`needed_network_index.tsv`） | replayable |
| `scripts/dyninfo.py` | 单 ELF 动态段/未定义符号明细（`dyninfo_key_consumers.txt`） | replayable |
| `scripts/probe_pen.sh` | 笔上只读运行期探测（maps/哈希/socket/CA） | replayable |
| `scripts/probe_pen_sslstore.sh` | 笔上只读 CA 库探测 | replayable |
| `scripts/probe_pen_ldcache.sh` | 笔上只读 ld.so.cache / 进程环境探测 | replayable |
| `scripts/probe_server_strings.sh` | 服务器版本串与提及扫描 | replayable |
| `scripts/build_manifest.py` / `scripts/selfcheck.py` / `scripts/verify_card_numbers.py` | 生成 manifest / 自检（哈希、E-ID、无孤儿、脱敏）/ 复算卡内头条数字 | replayable |

## 3. 重放

```sh
# 静态（服务器；脚本经 stdin，不落盘到服务器）
cat scripts/netlib_scan.py | ssh -i <ssh-key> -p <server-port> <server-user>@<server> \
  "sudo python3 - --root <rootfs_x> --bundle" > bundle.json
python3 scripts/unpack_bundle.py bundle.json .
cat scripts/needed_index.py | ssh -i <ssh-key> -p <server-port> <server-user>@<server> \
  "sudo python3 - --root <rootfs_x>" > needed_network_index.tsv
# 运行态（笔；脚本经 stdin）
ssh -i <ssh-key> -p <pen-port> root@<pen-ip> 'sh -s' < scripts/probe_pen.sh > pen_probe.txt
ssh -i <ssh-key> -p <pen-port> root@<pen-ip> 'sh -s' < scripts/probe_pen_sslstore.sh > pen_sslstore.txt
ssh -i <ssh-key> -p <pen-port> root@<pen-ip> 'sh -s' < scripts/probe_pen_ldcache.sh > pen_ldcache_env.txt
```

## 4. 限制与脱敏

- 深度 II：只做静态解析 + 只读运行期观察（映射/哈希/环境），未调用任何库函数、未发起 TLS 握手、未验证证书校验开关的实际取值。
- `libcpp` 名称经服务器 `c++filt` demangle；`g++` v3 ABI 名字含 `[abi:cxx11]`。
- 二进制本体不入库（第三方固件）；证据仅含元数据、符号名、可打印字符串摘录。
- 已脱敏：固件构建根路径行、`<pen-host>` 主机名、RPATH 构建路径、内网 IP、ssh 密钥路径（均不入本目录）。
- `pen_*.txt` 为 recorded（运行态观察一次）；静态 JSON/TSV 为 replayable（同镜像可复算）。
