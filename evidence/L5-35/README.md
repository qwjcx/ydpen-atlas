# L5-35 个人中心（UserCenter, appid 8080282263329158）· Tier 1 证据包

> 对应卡片：`docs/L5-35-个人中心.md`。快照 `SNAP-2026-12-15`。原始 `.amr`、解包树、`.so` 二进制属 Tier 0，保存在私有 vault（`vault_evidence_raw/L5-35/`），**不入本目录**。

## 1. 对象与来源

- 预设包：服务器 `rootfs_x/oem/secondary/etc/miniapp/resources/presetpkgs/8080282263329158.amr`，2,327,775 B，sha256 `5fdec1ff160a7c8f49d1fe65468c94e33c93d49af717053025df881cb4debac3`；ZIP，160 成员。
- 设备安装树：`/userdisk/secondary/miniapp/data/mini_app/pkg/8080282263329158/a`（只读 ssh 探针），160 文件 / 3,275,623 B，manifest 与预设同 sha256 `258678f3…`；158 文件 md5 相同，2 个 `.so` 不同（安装版更大，符号计数不变）。
- 模块清单：manifest appName=个人中心，version=2.8.10，quickjs 20200705，meta.otaVersion=4.8.6。

## 2. 文件与别名

| 别名 | 文件 | 说明 |
|---|---|---|
| L5-35#1 | atom_tables.json | 36 个 js.bin（35 根 + services/userCenter.js）的 QuickJS atom 表（6,794 atom；宽字符 121/79 唯一/15 模块；构建源路径已掩码 `<build-src>`） |
| L5-35#2 | stats.json | 汇总计数（可复算） |
| L5-35#3 | app_audit.txt | manifest/cert/文件分组/安装树 md5 对比 |
| L5-35#4 | depgraph.json | require 依赖图：36 节点 / 147 边 / 10 根 / 28 未解析 |
| L5-35#5 | pages.json | 8 个页面入口映射与主题根组件分派 |
| L5-35#6 | hooks.txt | 生命周期钩子 atom 存在性矩阵 |
| L5-35#7 | jsapi_matrix.txt | JS 侧 API / 服务契约 / 31 native 方法出现矩阵 + BLE atom |
| L5-35#8 | cross_app.txt | 跨 app 消费者汇总（28 来源，26 命中 appid） |
| L5-35#9 | cross_app_callers.json | 外部消费者分类明细（直接服务客户端 16 桶 / 页面导航 17 桶） |
| L5-35#10 | endpoints.json | JS/so 端点、参数与脱敏记录 |
| L5-35#11 | so_summary.txt | 4 个 ELF 摘要、NEEDED、JSUserCenterProxy 31 方法全表、YUSERCENTER 导出符号 |
| L5-35#12 | so_strings_filtered.txt | .so 脱敏字符串摘录（2 条高熵字面量掩码） |
| L5-35#13 | device_probe.txt | 设备只读探针输出（160 文件 md5、进程 maps、日志行） |
| L5-35#14 | device_probe.sh | 只读探针脚本 |
| L5-35#15 | analyze.js | 汇总派生脚本 |
| L5-35#16 | atoms.js | QuickJS 字节码头 atom 表解析 |
| L5-35#17 | elf.js | ELF64 解析与反修饰 |
| L5-35#18 | strings.js | 可打印 ASCII 串抽取 |
| L5-35#19 | cross_app.js | 跨 app 消费者分类扫描 |
| L5-35#20 | make_manifest.js | 生成本 manifest |
| L5-35#21 | README.md | 本文件 |

## 3. 复现步骤（所有路径用占位符；脚本内不写死本机路径）

```sh
# 1) 取预设包（到私有 vault；勿写入 evidence）
scp -i <key> -P 50964 <user>@<server>:<rootfs_x>/oem/secondary/etc/miniapp/resources/presetpkgs/8080282263329158.amr vault_evidence_raw/L5-35/
# 2) 解包（Tier 0，仅工作目录）
tar -xf vault_evidence_raw/L5-35/8080282263329158.amr -C <work>/x
# 3) atom 表（脱敏前原始表写工作目录）
node atoms.js <work>/x <work>/atoms_raw.json
# 4) ELF / 字符串
node elf.js <work>/elf_report.json <work>/x/libs/arm64-orange/libjsapi_user_center.so <work>/x/libs/arm64-orange/libbusiness_user_center.so <installed>/libjsapi_user_center_990837814.so <installed>/libbusiness_user_center_990837814.so
node strings.js <work>/so_strings.json <同上四个 .so>
# 5) 设备只读探针
ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < device_probe.sh > <work>/pen_probe_full.txt
# 6) 跨 app 扫描（只读 atlas evidence 与 vault raw）
node cross_app.js <atlas_root> <vault_raw_root> <work>/cross_app_callers.json
# 7) 汇总（写入本目录；重跑前先确认同快照）
node analyze.js <work>/x <work>/atoms_raw.json <work>/elf_report.json <work>/so_strings.json <work>/pen_probe_full.txt <work>/cross_app_callers.json .
```

## 4. 关键结论（卡片引用位置）

- 包：160 文件 / 3,087,615 B；分组 root=36 / assets=42 / images=79 / libs=2 / services=1；cert 159 条全匹配，manifest.json 不在 cert 内。
- 代码：36 js.bin / 730,511 B / 6,794 atom；require 图 36 节点 / 147 边 / 10 根 / 28 未解析（27 条外部共享 UI `<build-src>` + 1 条 `./`）。
- 页面 8：index、LoginTips、VLoginTips、SupervisionPage、RealTimeDisplayPage、VRealTimeDisplayPage、help、unloggedPage；根组件二选一（vIndex / index-1bbd5224），未登录页三分支（UnloggedPage-5b190418 / VUnloggedPage-ddc10f35 / UnloggedPage-0c7e9224）。
- 原生：2 个 `.so`（jsapi 124,824 B / business 108,440 B；安装版 228,208 / 156,200 B，dynsym/导出/导入不变）。JSAPI 模块 `userCenter` 导出 1 类 `JSUserCenterProxy`，31 方法 = 8 动作 + 9 属性 + 12 回调 + 2 生命周期。
- 跨 app 契约（`falcon://8080282263329158/userCenter`）：3 命令（isLogin / queryUserInfo / logout）、9 事件（isLoginChanged 等）、9 字段（userId … userGradeName）；扫描 28 个外部 atom 来源，26 桶命中 appid，16 桶含直接服务客户端，17 桶含 `/unloggedPage` 页面导航。
- 端点：`.so` 字面量含 4 个基址（dict.youdao.com login/logintest acc、hardware-app.youdao.com、hardware-app-test2.youdao.com）与 8 个路径串（hardware/report/deviceInfo、hardware/mbind/getBindQRCode、hardware/list、apollo/va/allow、login/inner/yid、login/inner/virtual、loginqrcode、loginstat）；JS 侧仅 `https://smart.youdao.com/m/`（二维码组件）。

## 5. 脱敏与限制

- `.so` 中 2 条高熵字面量（邻近 `dictpen_keyid` 与 `from=dictpen&yid=`）整体替换为 `<secret-redacted>`，不收录原值；不推断其用途。
- 构建源路径 atom 统一替换 `<build-src>`；仅保留设备只读路径 `/userdisk/...`、`/userdata/...`。
- 未运行 app、未点击页面、未抓包：所有运行时行为（登录状态变化、轮询时序、BLE 交互、跨 app 消息到达顺序）无运行证据，卡片深度 II。
- `cross_app` 仅覆盖有 atom 表的 28 个来源（evidence 27 桶 + vault raw L5-38），其余桶未知。
- 原始 `.amr`、解包树、`.so` 二进制不入公开证据目录。
