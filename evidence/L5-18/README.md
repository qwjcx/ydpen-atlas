# evidence/L5-18 — AI拍照（appid 8001699004677776）证据包

rubric A（应用/UI）· 快照 SNAP-2026-12-15 · Tier 1 公开脱敏 · 生成 2026-12-16

## 1. 原料与边界

- 主原料：服务器只读解包树里的**预设 amr 包** `rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8001699004677776.amr`
  （2,924,512 B，sha256 `6ff360e318befd4033fa93422d77e2a35ee288cc11813e3c9235dc7451e9f1c3`）。ZIP 容器 212 成员：34 个 `.js.bin` + 174 张 `images/*.png` + `camera.png` 图标 + `manifest.json` + 2 个 `libs/arm64-orange/*.so`。
- 只读设备探针：笔上已安装树 `/userdisk/secondary/miniapp/data/mini_app/pkg/8001699004677776/`（`a/` 212 文件 + `data/` 3 张 JPG）。探针只 ls/find/md5sum/sha256sum/stat/grep/maps，**未写设备、未开小程序、未抓包**。
- 安装态核对：`a/` 212 文件与 amr 212 成员逐路径对齐后 **210 个 md5 相同**；仅 2 个 `.so` 被安装期改名并改写（`libs/arm64-orange/libX.so` → `libs/libX_713674709.so`，SONAME/NEEDED 改写、RUNPATH 指向 `a/libs/`、RPATH 清空、体积变大）。见 `installed_compare.txt`、`elf_installed_summary.json`。
- 原始 amr/解包树/设备 .so 均不随证据包发布：**`raw/`（Tier 0 固件原料，213 文件 6.47 MB）已移出仓库至私有 `vault_evidence_raw/L5-18/raw`**，需要复现时用 `fetch_amr.sh` 取回到 `evidence/L5-18/raw/`（不入库）。

## 2. 复现步骤

```
# 1) 取回预设 amr 并解包到 raw/pkg（只读取服务器解包树；host 用环境变量给）。
#    raw/ 属 Tier 0，不入库；已移至私有 vault_evidence_raw/L5-18/raw
SERVER=<server-host> SSH_PORT=<port> SSH_KEY=<ssh-key> sh fetch_amr.sh

# 2) 解析全部 js.bin 的 QuickJS atom 表并脱敏
python3 parse_atoms.py          # -> atom_tables.json
python3 scrub_atoms.py atom_tables.json   # 凭据值只留前 2 位 + ****

# 3) require 依赖图
python3 build_depgraph.py       # -> depgraph.json

# 4) 两个 .so 的 ELF 解析（DT_RPATH 构建路径剔除）
python3 elf_scan.py             # -> elf_report.json

# 5) .so 字符串 / 端点（构建路径行剔除、keyid 值掩码）
python3 so_strings.py           # -> so_strings.txt, so_endpoints.json

# 6) 对账 / 图片 / UI 宽 atom / 钩子矩阵 / 关键词矩阵 / 统计
python3 build_evidence.py       # -> app_audit.txt, img_audit.json, ui_strings.json,
                                #    hook_matrix.json, kw_matrix.txt, stats.json

# 7) 安装态对比（device_probe.txt 的 [7] md5 清单 vs amr）
python3 installed_compare.py    # -> installed_compare.txt

# 8) manifest（E-<sha256[:12]>）
python3 make_manifest.py

# 设备侧只读探针（可选重放）：
#   ssh -i <key> -p <port> root@<pen-ip> "sh -s" < probe_tree.sh
#   ssh -i <key> -p <port> root@<pen-ip> "sh -s" < probe_logs.sh
```

工具：Python 3 标准库（zipfile/json/re/struct/hashlib）。无第三方依赖，无编译/反编译。

## 3. 输出文件

| 文件 | 说明 |
|---|---|
| atom_tables.json | 34 个 js.bin 的 atom 表（8432 atom，宽字符 139）——已脱敏 |
| depgraph.json | require 图：34 节点 / 92 边 / 7 根 / 0 悬空（`./X.js` → 同包 `X.js.bin`） |
| elf_report.json | 包内 2 个 .so 的 ELF64 解析：头/section/NEEDED/dynsym/JS*Proxy/导入（RPATH 剔除） |
| elf_installed_summary.json | 已安装态 2 个 .so 的摘要（改名/改写的 SONAME/NEEDED/RUNPATH、size/sha256/md5、JS 类表） |
| so_strings.txt | 两个 .so 的关键词过滤可读串（构建路径行已剔除） |
| so_endpoints.json | 域名/URL/API 路径/参数键 + JS 侧路径字面量 |
| app_audit.txt | manifest / cert（210 条，0 不一致）/ 成员计数对账 |
| img_audit.json | 174 张 images/*.png 引用对账（0 缺失 / 0 未引用）+ camera.png 图标 |
| ui_strings.json | 15 个模块的宽字符 atom（中文 UI 词条 139 条） |
| hook_matrix.json | 生命周期/框架 atom → 模块矩阵 + 每模块 atom/wide 计数 |
| kw_matrix.txt | native 桥/导航/服务/生命周期/feature/主题 → 模块矩阵 |
| stats.json | 计数汇总（包/cert/JS 图/图片/原生库） |
| device_probe.txt | recorded：设备只读探针摘要 + 已安装 a/ 全量 md5（212 行） |
| runtime_logs.txt | recorded：2026-12-14 轮转日志中的 ai_camera 命中（host/SN 已脱敏） |
| installed_compare.txt | installed a/ vs amr：210 相同 / 2 个 .so 改写 |
| README.md | 本文件 |
| fetch_amr.sh, parse_atoms.py, scrub_atoms.py, build_depgraph.py, elf_scan.py, so_strings.py, build_evidence.py, installed_compare.py, probe_tree.sh, probe_logs.sh, make_manifest.py | 复现/探针脚本 |

## 4. 关键数字

- amr：2,924,512 B；ZIP 212 成员；未压缩 3,855,938 B（bin 686,460 / png 2,573,309 / json 27,009 / so 569,160）。
- manifest：appName `AI拍照`、version `2.8.10`、appid `8001699004677776`、icon `camera.png`、quickjs `20200705`/bigNum=false、meta.otaVersion `4.8.6`、supportUnInstall=false、supportCleanUp=true、addDesktop 14 键全 false；顶层 8 键，无 permissions/sign/signature。
- cert：210 条 {size,md5}，210/210 一致；未覆盖 2 个文件（`camera.png`、`manifest.json`）。
- JS：34 模块 / 8432 atom（宽 139）/ require 边 92 / 根 7 / 悬空 0。
- 图片：`images/*.png` 174 张（2,567,596 B）全部被 18 个模块静态引用；无缺失、无未引用；`camera.png` 5,713 B 为 manifest icon。
- 原生库（包内）：`libjsapi_ai_camera.so` 214,936 B，dynsym 661 / 导出 514（FUNC 398）/ 导入 146 / JS 类 2 个 30 成员；`libbusiness_ai_camera.so` 354,224 B，dynsym 933 / 导出 713（FUNC 540）/ 导入 219 / JS 类 0。
- 已安装态：`a/` 212 文件 4,162,538 B；两个 .so 为 490,272 B（business）与 385,488 B（jsapi）；miniapp（pid 222）maps 中 ai_camera 12 行、libfalcon 4 行、libquickjs 4 行。

- `raw/` 已移出 `evidence/`（私有 `vault_evidence_raw/L5-18/raw`）；manifest 不登记 raw 目录内任何文件。

## 5. 脱敏

- 凭据值（`cut.js.bin` 中 keyId/secretKey 邻接的 3 个 atom）仅保留前 2 位 + `****`；`.so` 中 `keyid=` 的值掩码为 `p****`。
- DT_RPATH 的厂商构建路径整段不写入证据（只记 `rpath_segments=14`）；`.so` 里含厂商构建路径前缀的行全部剔除。
- 设备 hostname 替换为 `<pen-host>`；日志中的设备 SN 片段替换为 `MEB0...`；网段 IP 不写入（用 `<pen-ip>`）。
- `data/` 只记目录/计数/字节数，不收录图片文件名与内容。

## 6. 限制

- 未反编译 QuickJS 字节码：调用链/参数语义为 atom 共现推断（rubric A 所需图/钩子/路由/桥调用点为静态确证；运行时顺序为推断）。
- 未受控打开小程序：`runtime_logs.txt` 是设备既有轮转日志（recorded，2026-12-14），且其 22:40:50 命中位于小P老师数据目录 → 只证明 aicamera 原生桥确实被调用，不证明本 app 的页面时序。
- 未抓包：HTTP 端点与参数名来自 `.so`/JS 字符串，字段 schema、签名算法与错误码分支未验证。
