# L4-06 amr_manifest_cert 证据包（evidence/L4-06）

- 桶：L4-06（rubric B）。快照 SNAP-2026-12-15。全部为静态证据，深度 II。
- Tier 1（公开脱敏）：本目录只有脚本、JSON/TSV 文本与 manifest 元数据；**不含** .amr 包、.so、公钥/私钥或任何固件二进制本体。
- 原始输入（Tier 0，不随仓库）：快照解包树 `<rootfs_x>` 的 `etc/miniapp/resources/presetpkgs/`（2 个）与 `oem/secondary/etc/miniapp/resources/presetpkgs/`（37 个）下全部 39 个 `.amr`；以及抽取出的拍照朗读 `manifest.json`（已作为 `photo_manifest.json` 收录，纯清单文本）。
- 锚定哈希：`usr/lib/libfalcon.so` 10,559,696 B，sha256 `96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5`（与 L3-01、设备只读核对一致）；`usr/bin/miniapp` 6,032 B `79127860d5c0db7a…`；`usr/bin/miniapp_cli` 18,320 B `ae29e40181aa2628…`；`usr/lib/libJQuickBase.so` 100,248 B `a76d1ecb1823cf79…`；`etc/pubkey.pem` 272 B（PEM 公钥，DER 162 B，sha256 `e2efbfde…`；**未发现** PMS 代码引用它）。

## 一、文件说明

| 文件 | 说明 |
|---|---|
| `amr_scan.json` | 39 个预设 .amr 的全量扫描：路径、字节数、sha256、ZIP 成员统计、manifest 字段、cert 计数/扩展名、逐条 size+md5 复算、member↔cert 差集；含拍照朗读 166 条 cert 全表。`source` 字段为 `rootfs_x`。 |
| `summary.json` | 由 `summarize_amr.py` 从 `amr_scan.json` 复算的卡内数字（39/17238/17170/17170 等）。 |
| `amr_table.tsv` | 39 行：appid、appName、version、bytes、sha256、members、cert_entries、cert_matched、extra_not_in_cert、所在目录。 |
| `photo_manifest.json` | 拍照朗读 8001735023580768 的 manifest.json 原文（21,271 B；8 顶层键、cert 166 条）。 |
| `local_packages_primary.json` / `local_packages_secondary.json` / `local_packages_thirdparty.json` | 三份包索引（version 4.8.7/4.8.7/0.0.3；PackageList 2/33/8 条）。 |
| `dump_vs_amr.json` | `dump/manifests.txt`（38 段已安装 manifest）与本快照 39 个 .amr 内 manifest 的对账摘要（33 重合、28 字节相同、5 份版本较新；5 仅 dump、6 仅 amr）。 |
| `custom_amr_check.json` | 3 个自建/改包 .amr 样本的对照（appid/版本/成员数/cert 数/扩展名；不含 .key/.crt 文件名与内容）。 |
| `pms_analysis.json` | libfalcon ELF 元数据、字符串地址、xref 函数、关键函数反汇编引用、导出 PMS 相关符号（163 条，含 demangled）。 |
| `pms_disasm.json` / `pms_windows.json` | 关键函数（executeInstallPackage / verifyAmrContent / processArchLibs 等）的 BL 目标与字符串引用处指令窗口。 |
| `bl_callers.json` | 对 `verifyAmrContent`/`processArchLibs`/`miniUnzip`/`installPackageDirect` 等目标的原始 BL 调用者扫描（结果为空 → 这些函数经间接/虚派发被调用，直接调用边未解析）。 |
| `addrcheck_remote.py` | 核对 libfalcon .rodata 目标串虚拟地址（`libs/` 0x886230、`__templibs` 0x8867c0、`extract arch libs from %s` 0x8867d0、`[PMS]empty filepath.` 0x886d58 等）。 |
| `scan_amr_remote.py` | 生成 `amr_scan.json` 的服务器端脚本（参数：rootfs_x 路径；仅标准库）。 |
| `analyze_pms_remote.py` / `disasm_pms_remote.py` / `disasm_windows_remote.py` / `bl_callers_remote.py` | 生成各 pms_*.json / bl_callers.json 的服务器端脚本（参数：libfalcon.so 路径；需 pyelftools 0.33 + capstone 5.0.7）。 |
| `summarize_amr.py` / `dump_vs_amr.py` / `custom_amr_check.py` / `build_manifest.py` | 本地复算与 manifest 生成脚本（Python 3 标准库）。 |

## 二、复现（cwd = 含 ydpen-atlas/ 的工作目录；二进制从快照解包树只读取得，不入库）

```bash
# 1) 39 个 .amr 全量扫描（服务器 python3.12 + 标准库）
python3 evidence/L4-06/scan_amr_remote.py <rootfs_x> > evidence/L4-06/amr_scan.json
# 2) 复算卡内数字与 39 行表
python evidence/L4-06/summarize_amr.py
# 3) libfalcon PMS 字符串/符号/反汇编（capstone 5.0.7 + pyelftools 0.33）
python3 evidence/L4-06/analyze_pms_remote.py <rootfs_x>/usr/lib/libfalcon.so > evidence/L4-06/pms_analysis.json
python3 evidence/L4-06/disasm_pms_remote.py <rootfs_x>/usr/lib/libfalcon.so > evidence/L4-06/pms_disasm.json
python3 evidence/L4-06/disasm_windows_remote.py <rootfs_x>/usr/lib/libfalcon.so > evidence/L4-06/pms_windows.json
python3 evidence/L4-06/bl_callers_remote.py <rootfs_x>/usr/lib/libfalcon.so > evidence/L4-06/bl_callers.json
# 4) 与已安装 manifest dump 对账（Tier 0 输入为其一路径参数）
python evidence/L4-06/dump_vs_amr.py <dump>/manifests.txt
# 5) 自建/改包 .amr 对照（路径参数）
python evidence/L4-06/custom_amr_check.py <panel.amr> <config_app.amr> <ref_app.amr>
```

## 三、期望值（复算基线）

- 39 个 .amr；总字节 693,591,921；ZIP 成员 17,238（最少 7、最多 2,627）；全部 deflate、create_system=3、无 zip64、无重复名、无 `..`/绝对路径/反斜杠、testzip 全通过、无包注释。
- manifest：39/39 存在且 appid 与文件名一致；version 全为 2.8.10；quickjs 全为 {version: 20200705, bigNum:false}；meta 全为 {otaVersion: 4.8.6}；icon 29/39；顶层键集合仅两种（有/无 icon）。
- cert：17,170 条，17,170/17,170 size+md5 与 .amr 内成员一致（0 缺失、0 不一致）；cert 覆盖除 `manifest.json`（39）与顶层 icon（29）外的全部成员；成员合计 17238 = 17170 + 39 + 29。
- cert 扩展名合计：png 14893 / bin 2020 / jpg 99 / so 67 / gif 65 / mp3 22 / wav 2 / jpeg 1 / DS_Store 1；cert 内 size 合计 767,803,329。
- 拍照朗读 8001735023580768：.amr 3,984,465 B（sha256 `7cbe3365…a261`），168 成员（125 png + 39 bin + 2 so + manifest.json + app_icon.png），cert 166 条全部 size+md5 一致；app_icon.png 与 manifest.json 不在 cert。
- appid：46 个去重取值（dump 38 ∪ amr 39 ∪ 自建 3），全部匹配 `^8[0-9]{15}$`；39 个预设包前缀 800=24、808=15。
- 安装链字符串：`[PMS]unzip amr failed.`@0x886d88、`manifest.json`@0x886da0、`[PMS]parse manifest.json failed.`@0x886db0、`[PMS]appid(%s) or version(%s) invalid.`@0x886df0、`[PMS]md5 check failed.`@0x886e18、`[PMS]processArchLibs failed.`@0x886e30、`[PMS]rename(%s, %s) failed, try CopyDir.`@0x886e80、`[PMS]install package (%s) success.`@0x886ee0；verifyAmrContent 引用 `cert`@0x8868a8、`md5`@0x8868f8、`[PMS]%s not exist`@0x8868b0、`[PMS]%s size = %d, not equal describe size %d`@0x8868c8、`[PMS]%s md5 = %s, not equal describe md5 %s`@0x886900。

## 四、限制与脱敏

- 没有在设备上安装/打开任何小程序，也没有取运行日志；不能判定运行期是否还有 PMS 之外的签名校验（本卡收 II 的理由）。
- libfalcon 关键 PMS 方法（verifyAmrContent、processArchLibs、miniUnzip 等）在 `.text` 内无直接 BL 调用者，推断经函数指针/虚派发进入；直接调用边未解析。
- `processArchLibs` 将架构库目录改名/摊平的精确规则（含已安装树 `_841018504` 后缀的来源）未完全还原。
- 未收录任何私钥、证书主体、CA 文件名、设备序列号、内网地址或构建路径；三份包索引 JSON 只含 appid/名称/分类/相对路径。
