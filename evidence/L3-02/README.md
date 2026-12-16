# L3-02 libquickjs 证据包（evidence/L3-02）

- 对象：`usr/lib/libquickjs.so`（rootfs_x 相对路径；设备上为 `/usr/lib/libquickjs.so`）。
- 锚定哈希：SHA-256 `17629d248379edc992dcc6e3a06071186f20b0e244c282ca1fbe9452856d2d01`，952,192 字节；inventory.json 与设备只读 `sha256sum` 三方一致。
- Tier 1（公开脱敏）：本目录全部为文本/JSON/TSV/脚本；**不含二进制本体、不含上游源码副本**。固件库与第三方源码均不进入公开仓库。
- 快照：SNAP-2026-12-15；设备内核 Linux 5.10.160 aarch64（只读探测记录于 device_probe.txt）。

## 一、复现命令（cwd = 同时含 `ydpen-atlas/` 的工作目录；二进制不进仓库）

```powershell
# 0) 取只读副本（从快照解包树 rootfs_x 或设备 /usr/lib）；不要提交到仓库
#    例：scp <rootfs_x>/usr/lib/libquickjs.so <work>/libquickjs.so
Get-FileHash -Algorithm SHA256 <work>\libquickjs.so
# 期望 17629D248379EDC992DCC6E3A06071186F20B0E244C282CA1FBE9452856D2D01

# 1) ELF 元数据 / dynsym 全表 / 导出分组 / 关键函数调用图与字符串引用 / 复算
python ydpen-atlas\evidence\L3-02\analyze_libquickjs.py <work>\libquickjs.so ydpen-atlas\evidence\L3-02
#    依赖：Python 3.14 + pyelftools（运行期临时安装）+ capstone 5.0.7

# 2) 与上游 Bellard QuickJS 2020-07-05 对比（脚本自行下载固定提交到内存/缓存；缓存目录参数可选）
python ydpen-atlas\evidence\L3-02\compare_upstream.py <work>\libquickjs.so ydpen-atlas\evidence\L3-02 <cache_dir>

# 3) 字节码 .js.bin 头解析：先把 5 个文件放到 evidence/L3-02/_bin/（目录不随包提交）
python ydpen-atlas\evidence\L3-02\parse_jsbin.py

# 4) 关键反汇编摘录
python ydpen-atlas\evidence\L3-02\disasm_excerpts.py <work>\libquickjs.so ydpen-atlas\evidence\L3-02\disasm_excerpts.txt

# 5) 服务器端扫描（rootfs_x；经 stdin 送入，不落脚本到服务器）
#    revdeps_scan.py          -> revdeps_rootfs.json       （1069 个 ELF 的 DT_NEEDED）
#    consumer_imports_scan.py -> consumer_imports.json     （消费者 UNDEF ∩ libquickjs 401 导出）
#    jquickbase_scan.py       -> jquickbase_check.json     （9 个 jquick_* 导入的解析）
#    Get-Content -Raw <script> | ssh <server> "sudo python3 -" > <out>.json

# 6) 设备只读探测（经 stdin 送 device_probe.sh；不改设备）
Get-Content -Raw ydpen-atlas\evidence\L3-02\device_probe.sh | ssh <pen> 'sh -s' > device_probe.txt

# 7) 数字复算 / inventory 对照
python ydpen-atlas\evidence\L3-02\inventory_extract.py
python ydpen-atlas\evidence\L3-02\build_manifest.py
```

## 二、产物清单（manifest.json 为正式索引，E ID = sha256 前 12 位）

| 文件 | 说明 | replay/recorded |
|---|---|---|
| `elf_meta.json` | ELF 头、节表、PT 段、dynamic（NEEDED/SONAME/FLAGS_1/BIND_NOW；RPATH 已脱敏为长度+哈希前缀）、verneed、.comment、dynsym 计数 | replay |
| `dynsym_named.tsv` | .dynsym 全量有名符号 479 行（idx/value/size/bind/type/shndx/name） | replay |
| `exports_defined.tsv` | 已定义导出 401 行 | replay |
| `imports.tsv` | 未定义导入 78 行 | replay |
| `exports_grouped.tsv` | 401 个已定义导出的分组全表（14 组，含组内符号名） | replay |
| `verify_report.json` | 复算总表（482/479/401/78/41+2/5/7/5 等） | replay |
| `key_strings.json` | .rodata 关键字符串（版本、字节码、模块、快照、MVVM） | replay |
| `strings_rodata_all.txt` | .rodata 全部 ≥4 字节可打印串 1,788 条（地址+文本） | replay |
| `callgraph_keyfuncs.txt` | 29 个关键函数的直接 BL/B 目标（含 PLT 解析） | replay |
| `refs_keyfuncs.json` | 关键函数的 .rodata 字符串引用（ADRP+ADD 解码） | replay |
| `disasm_excerpts.txt` | JS_ReadObject/JS_Eval/JS_AddIntrinsicEval/QJS_CompileScript/QJS_ImportModule/JS_NewRuntime 反汇编摘录（带字符串注释） | replay |
| `upstream_diff.json` | 与上游固定提交 8900766（2020-07-05）源码标识符对比：319 存在 / 82 不存在（分组） | replay（需网络或缓存） |
| `revdeps_rootfs.json` | rootfs_x 全量 ELF 扫描：1,069 个 ELF；按名 quickjs 仅 1 个；DT_NEEDED 消费者 7 个 | replay（服务器） |
| `consumer_imports.json` | 7 个消费者 + miniapp_cli 的 UNDEF∩libquickjs 导出清单（18/20/0/0/0/90/73/0） | replay（服务器） |
| `jquickbase_check.json` | libquickjs 的 9 个 jquick_* 导入全部由 libJQuickBase.so 定义 | replay（服务器） |
| `inventory_keys.json` | inventory.json 相关条目（大小/hash）摘录 | replay |
| `jsbin_parse.json` | 5 个框架 .js.bin 头解析：version=1、atom_count 110/974/101/234/7、对象区起始、哈希 | replay（需先放 _bin） |
| `device_probe.txt` | 设备只读：sha256sum、find、/proc/222/maps、内核版本 | recorded |
| `analyze_libquickjs.py`, `compare_upstream.py`, `parse_jsbin.py`, `disasm_excerpts.py`, `revdeps_scan.py`, `consumer_imports_scan.py`, `jquickbase_scan.py`, `inventory_extract.py`, `device_probe.sh`, `build_manifest.py` | 复现脚本 | replay |

## 三、关键摘录（摘要）

- 版本串：`QuickJS memory usage -- 2020-07-05 version, %d-bit, malloc limit: %ld` @0xc7290（Bellard QuickJS 2020-07-05，CONFIG_BIGNUM 关闭：BC_VERSION=1、存在 `bigint is not supported`）。
- 导入：5 条 DT_NEEDED（libJQuickBase、libyddal_base_log、libydhal_logging、libc、ld-linux）；78 个未定义符号中 9 个 jquick_* 全在 libJQuickBase 定义。
- 定制导出：41 个 QJS_* + 2 个 QJSMVVM*；与上游源码对比 82 个导出名在上游不存在（QJS_* 41、QJSMVVM* 2、McHash*/mc_* 18、SS*/_write*/escape* 14、prof* 2、Adp* 2、other 3）。
- 字节码：`JS_ReadObject` 首字节必须 =1（BC_VERSION），否则 `invalid version (%d expected=%d)`；随后 leb128 原子数（第 1 字节起）；5 个框架 .js.bin 全部以 0x01 开头、原子表可完整解析；抽查 3 个（util/events/qjs-dbus）对象区首字节 0x0f=BC_TAG_MODULE（jsfm-nvue/jsfm-service 仅验证到原子表）。
- 快照：`QJS_DumpSnapshot` → `QJS_RunSnapshot` → V8 compat `"snapshot": {"node_fields":...}` JSON（不是 VM 镜像）；`miniapp_cli` 帮助串 `dumpMemory -- dump QuickJS memory to /tmp/httpdump.snapshot`（CLI 不链接 libquickjs，经 `/var/run/miniapp-dbg.socket` 触发）。

## 四、脱敏与限制

- 证据内不含完整 SN、密钥、本机绝对路径、设备 IP。RPATH/构建路径仅以长度 + sha256 前缀出现；上游比对只记录提交 URL、文件哈希与标识符差集。
- 深度 II：未在设备运行 JS/调用 API；所有行为结论来自静态解码与只读探测。服务器端 rootfs_x 扫描不含 /userdata（应用安装目录）中的副本。
