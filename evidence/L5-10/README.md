# evidence/L5-10 · 录音服务（appid 8001670668055425，2.8.10）

公开脱敏 Tier 1 证据包。原始 .amr、笔上 .so 与临时解包树属 Tier 0 固件内容，不在本目录、不入公开仓库。

## 原料

- 预设包：`oem/secondary/etc/miniapp/resources/presetpkgs/8001670668055425.amr`（rootfs_x 相对路径）
  - 127,150 B，sha256 `7079c0630a18416299509a6467d6898844d1ae9b8c45c8ac18f18c01c1d14675`
  - ZIP 7 成员：4 × *.js.bin（12,700 B）、manifest.json（1,280 B）、2 × .so（397,104 B）
- 笔上已安装树（只读探针）：`/userdisk/secondary/miniapp/data/mini_app/pkg/8001670668055425/`

## 复现（分析机；<extracted_dir> 为 .amr 解包临时目录）

```
python 01_stats.py <amr> <extracted_dir> 01_stats.json
python 02_atoms.py <extracted_dir> 02_atoms.json
python 03_elf.py <extracted_dir>/libs/arm64-orange 03_elf.json
python 04_strings.py <extracted_dir>/libs/arm64-orange 04_strings.json
python 05_depgraph.py 02_atoms.json 05_depgraph.json
python 06_jsapi.py 03_elf.json 02_atoms.json 06_jsapi.json
python 07_pages_lifecycle.py 02_atoms.json 07_pages_lifecycle.json
python 08_installed_compare.py 01_stats.json 09_device_probe.txt 08_installed_compare.json
```

- 探针（LF 换行，stdin 送入，只读；不内联管道或引号）：

```
ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < 09_device_probe.sh > 09_device_probe.txt
ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < 10_installed_manifest_probe.sh > 10_installed_manifest_probe.txt
ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < 11_runtime_maps_probe.sh > 11_runtime_maps_probe.txt
```

- 反查（服务器只读；<rootfs_x> 为解包根）：

```
ssh -i <server-key> -p <ssh-port> <user>@<server> 'python3 -' < 11_inbound_scan.py <rootfs_x> 11_inbound_scan.json
```

## 脱敏

- 设备主机名替换为 `<pen-host>`，不写设备 IP。
- 构建路径（RPATH/RUNPATH 与日志内源码路径）替换为 `<build-path>` / `<redacted-build-path>`。
- 凭据只保留键名/形态：两枚 .so 中硬编码凭据类字面量候选 0 条；`setPoemReciteAppKeyAndSecret` / `setSpeechParam` 的参数值不在包内。
- 已安装 .so 的 ELF 摘要为 `recorded`（笔上 .so 仅在分析机临时目录解析，不入公开证据）；sha256 可由 09 探针输出复核。
