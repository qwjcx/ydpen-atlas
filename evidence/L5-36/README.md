# L5-36 证据包 · 验证引导（appid 8080282888534774）

- 快照：SNAP-2026-12-15 ｜ rubric A（应用/UI）｜深度 II（静态解剖；无运行日志/抓包/截图）
- 预设包：rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080282888534774.amr，146,497,875 B，sha256 a8baa1be6c45e9aa25c30060dbb0352f03881b66b8209393752ecefb67a2f200
- Tier 0 原始物（.amr、解包树、1922 PNG/3 MP3）只留在本机私有 vault，不在 evidence/，不入公开仓库。本目录只有脚本、脱敏摘录、哈希与统计。
- 设备只读探针：已安装槽位 a/，1944 文件；data/ 空；miniapp 进程 maps 未命中本 appid 与 verify（见 device_probe.txt 记录时点）。

## 复现步骤（占位符；不含本机绝对路径、密钥路径或内网 IP）

    python unpack_amr.py <amr> <unpacked_dir> zip_inspect.json
    python analyze_app.py <unpacked_dir> <out_dir>
    python analyze_elf.py <unpacked_dir>/libs/arm64-orange/libjsapi_verify.so <stage>/elf_jsapi.json <stage>/m_jsapi.txt
    python analyze_elf.py <unpacked_dir>/libs/arm64-orange/libbusiness_verify.so <stage>/elf_business.json <stage>/m_business.txt
    # 反修饰：把 m_*.txt 经 stdin 送入装有 binutils 的 Linux 主机（只读，不落盘）
    ssh <server> c++filt < <stage>/m_jsapi.txt > <stage>/d_jsapi.txt
    ssh <server> c++filt < <stage>/m_business.txt > <stage>/d_business.txt
    python extract_strings.py <unpacked_dir>/libs/arm64-orange/libjsapi_verify.so <stage>/str_jsapi.json
    python extract_strings.py <unpacked_dir>/libs/arm64-orange/libbusiness_verify.so <stage>/str_business.json
    python build_native_reports.py <stage> <unpacked_dir> <out_dir>
    python make_comparison.py <unpacked_dir> <zip_inspect.json>
    python make_manifest.py

设备只读探针（只读）：

    ssh -p 2222 root@<pen-ip> 'sh -s' < device_probe.sh > device_probe.txt

## 文件说明（E 编号 = sha256[:12]，别名 L5-36#n 与 E 编号映射见 manifest.json）

| 文件 | 用途 |
|---|---|
| zip_inspect.json | .amr ZIP 容器检查（1944 成员、压缩法 8、无重复、无 ZIP64、testzip 无坏成员、成员日期 2026-04-22） |
| app_audit.txt | manifest/cert/盘上对账（1943/1943 一致、0 失配；盘上仅 manifest.json 不在 cert；逐文件 sha256/md5） |
| atom_tables.json | 16 个 *.js.bin 的 QuickJS atom 表（7,428 atom；宽 atom 73/去重 59；共享构建前缀归一为 <src>/） |
| depgraph.json | require 依赖图（16 节点 / 31 条去重边 / 0 悬空；3 根 / 8 叶） |
| pages.json | app.js.bin 的 pages 表（2 项）与页面配置区 atom、全部 .vue 源标记 47 个 |
| ui_strings.json | 宽字符 UI 串 73 条 / 去重 59 条，按 9 个模块分组 |
| img_audit.json | 1922 张 PNG 引用审计（1922 被引用、0 缺失、0 未引用）+ 3 个 MP3 |
| hooks.json | 生命周期/渲染钩子分布、45 个 data-v-* scope、47 个 .vue 标记、25 个有效 theme-* |
| kw_matrix.txt | 148 个探针词的模块命中矩阵 |
| api_candidates.json | JS 侧 URL/斜杠路径/falcon:// /manager getter/16 位 appid(88)/设备路径 |
| stats.json | 汇总统计（文件、atom、图、页面、cert、资源、so） |
| elf_report.json | 两个 .so 的 ELF64 头/节表/NEEDED/动态符号全量（含 c++filt 反修饰名） |
| jsapi_verify_table.json | verify 模块、JSVerifyProxy、YVerifyManager 系列、端点与字段的结构化表 |
| so_strings_filtered.txt | 两个 .so 的脱敏应用字符串（URL/字段/日志/SSM 模板/拼音表占位） |
| so_endpoint_context.json | 生产/测试 URL 与 verify atom 的 ±700B 字符串上下文（构建路径已替换） |
| device_probe.txt | 设备只读探针原始输出（recorded） |
| device_vs_preset.json | 预设 vs 设备安装对比（manifest/js md5 一致；两个 .so 改名放大） |
| analyze_app.py / analyze_elf.py / extract_strings.py / build_native_reports.py / make_comparison.py / unpack_amr.py / make_manifest.py | 可复算脚本 |
| device_probe.sh | 设备只读探针脚本（经 stdin 交 sh -s） |

## 脱敏与限制

- 输出不含本机绝对路径/盘符、不含 SSH 密钥、不含内网/公网主机地址（本证据包不记录 svr IP）；设备路径仅保留运行时路径 /userdisk/... 与 /data/cfg/license（应用逻辑常量）。
- 两个 .so 的构建/RPATH 路径（/data[0-9]+/.../workspace...）在全部输出中被丢弃/替换为 <build-path-redacted>；可读字符串未发现硬编码密钥/口令。
- 未运行该小程序、未抓包、未反编译字节码：页面切换、生命周期触发时序、JS→native 桥调用点调用语法、请求字段级 schema、签名步骤、各主题/平台版选的运行时判定条件均无运行证据（详见卡片 unknowns）。
- 版本对比只做了关键文件 md5 抽查（manifest.json + 6 个核心 js.bin + 2 个 .so），未逐文件在设备端比对 1944 项。
