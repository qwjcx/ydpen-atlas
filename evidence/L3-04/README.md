# L3-04 引擎库（8）· 证据包 README

- 桶：L3-04 引擎库（8）｜rubric B（库/API）｜depth II（静态解剖）
- 快照：SNAP-2026-12-15；目标目录：`oem/YoudaoDictPen/output/libs`（rootfs_x 解包树，服务器端只读分析）
- 对象（8）：`libyocr.so` `libytts.so` `libyasr2.so` `libmini-nmt.so` `libqwen2translate.so` `libmini-llm.so` `libvhumanoffline.so` `libfuzzy_search.so`
- 二进制本体不入公开仓库；本目录只含脚本、元数据、符号表、字符串摘录与只读运行态映射。

## 1. 工具链与环境

- 服务器：Python 3.12.3、pyelftools 0.33、binutils（`c++filt` 存在）；2 核 / 3.9 GB RAM；只读访问 `rootfs_x`。
- 设备：只读 SSH stdin 脚本（`sh -s`）；仅读 `/proc/*/maps`，未执行任何引擎 API、未改设备状态。
- 本地：Windows Python 3.14（仅跑本地汇总/生成 manifest，不读二进制）。

## 2. 文件清单

| 文件/模式 | 内容 |
|---|---|
| `scan_libs.py` + `libs_identify.json` | 目录 49 项的 lstat/大小/哈希/SONAME/NEEDED/dynsym 计数与识别摘要 |
| `analyze_engines.py` + `engines_elf_meta.json` | 8 库 ELF 头/节表/动态段/版本需求/dynsym 计数/分组摘要/关键 API |
| `dynsym_<short>.tsv`（8） | 每库 `.dynsym` 全部有名符号全表（idx/value/size/bind/type/shndx/defined/name/demangled） |
| `exports_grouped_<short>.tsv`（8） | 已定义符号按去修饰名首命名空间/前缀分组全表 |
| `public_api.tsv` + `extract_public_api.py` | 人工口径的 8 库公开入口（185 行，规则见脚本） |
| `strings_model_<short>.txt` / `strings_ver_<short>.txt`（16） | .rodata 等可打印串的模型/版本关键词摘录（已脱敏） |
| `rootfs_elf_needed.tsv`（`revdeps_scan.py`） | 全树 1,068 个 ELF 的 soname 与 DT_NEEDED 全表 |
| `revdeps_<short>.tsv` / `revdeps_imports_<short>.txt` / `revdeps_summary.json` | 以 DT_NEEDED 判定的反向依赖 + 消费者实际导入符号交集 |
| `symbol_users_<short>.tsv` / `symbol_users_summary.json`（`symbol_users_scan.py`） | 全树 ELF 的 UND 符号 ∩ 各库已定义符号（不限 DT_NEEDED） |
| `same_basename_copies.tsv` | 全树同名库副本（空：未见第二副本） |
| `live_libs.sh` → `live_libs_maps.txt` | 设备只读：3 个进程映射 8 引擎的 `/proc/<pid>/maps` 摘录 |
| `live_related.sh` → `live_related_maps.txt` | 设备只读：`libYoudaoStitch.so`/`librknnrt.so`/`libopencc.so` 的进程映射旁证 |
| `engine_summary.json`（`build_summary.py`） | 卡内数字的可复算汇总（计数/字节/符号总计） |
| `sanitize_strings.py` / `sanitize_meta.py` / `probe_strings.py` | 脱敏与库识别辅助脚本 |
| `manifest.json` | 证据 ID（E-<sha256[:12]>）→ 文件 → 描述 |

## 3. 复算命令

占位符：`<server>` 为分析服务器（端口 50964，账号 ydpen，私钥在私有位置）；`<rootfs_x>` 为服务器解包树根；`<work>` 为服务器可写工作目录；`<pen-ip>` 为设备只读地址。

```text
# 3.1 目录识别（服务器；脚本从 stdin 传入）
Get-Content -Raw evidence/L3-04/scan_libs.py | ssh -i <key> -p 50964 ydpen@<server> \
  "python3 - <rootfs_x>/oem/YoudaoDictPen/output/libs <work>"

# 3.2 8 库 ELF/导出/字符串
Get-Content -Raw evidence/L3-04/analyze_engines.py | ssh -i <key> -p 50964 ydpen@<server> \
  "python3 - <rootfs_x>/oem/YoudaoDictPen/output/libs <work> libyocr.so libytts.so libyasr2.so libmini-nmt.so libqwen2translate.so libmini-llm.so libvhumanoffline.so libfuzzy_search.so"

# 3.3 全树 NEEDED 与 UND 符号交集
Get-Content -Raw evidence/L3-04/revdeps_scan.py | ssh -i <key> -p 50964 ydpen@<server> "python3 - <rootfs_x> <work>"
Get-Content -Raw evidence/L3-04/symbol_users_scan.py | ssh -i <key> -p 50964 ydpen@<server> "python3 - <rootfs_x> <work>"

# 3.4 从服务器取回输出后，本地生成公开入口表与汇总
python evidence/L3-04/extract_public_api.py   # 需与 dynsym_*.tsv 同目录
python evidence/L3-04/sanitize_strings.py     # 去掉构建机绝对路径等行
python evidence/L3-04/build_summary.py

# 3.5 设备只读映射（stdin 传脚本，不内联引号/管道）
Get-Content -Raw evidence/L3-04/live_libs.sh | ssh -i <key> -p 2222 root@<pen-ip> 'sh -s'
```

## 4. 口径与限制

- 计数口径：`dynsym named_defined` = `.dynsym` 中 `st_shndx != SHN_UNDEF` 且有名字的符号（含 FUNC/OBJECT/NOTYPE/TLS、含 WEAK/LOOS 与静态并入第三方符号）。
- 反向依赖分两层：`revdeps_*` 只认 DT_NEEDED；`symbol_users_*` 是全树 ELF 的 UND∩已定义符号交集（可发现未写 DT_NEEDED 的全局符号解析调用）。
- `symbol_users_*` 有共同符号碰撞（如 libyasr2 静态并入 OpenSSL，与 libssl/ssh 等出现大量同名交集；libyocr 与 `/usr/lib/libopencv_*.3.4.15` 出现 `cv::Mat` 析构同名交集）。卡内只采信与引擎业务命名空间/前缀一致的边，碰撞不计为调用者。
- 运行态映射为一次只读采样，只代表采样时点的 `/proc/*/maps`；不证明调用时序或执行过推理。
- 未反汇编，未运行引擎；未解析模型二进制格式（归 L6 桶）；未做跨固件版本比较（快照内无同名第二副本）。
- `scan_libs.py` 需要显式传入 rootfs libs 目录与输出目录；`probe_strings.py` 参数为 `<libdir> <libnames...>`。

## 5. 脱敏

- 本目录不含库二进制本体；字符串摘录已删除构建机绝对路径、用户名与本机/设备地址。
- 设备映射输出隐藏主机名；证据中不出现完整 SN、密钥、口令、IP 地址或本机绝对路径。
- 脚本内路径一律由命令行参数或 `__file__` 推导。

## 6. 证据 ID

- 规范：`E-<sha256[:12]>`；`manifest.json` 的 `entries[]` 为 {id, sha256, path, bytes, description, tier, replay}。
- 取证方式：Tier 1 公开脱敏证据；`replay: true` 表示可由脚本重放（需自备二进制快照），`false` 表示记录性摘要。