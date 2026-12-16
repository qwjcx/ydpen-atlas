# L5-37 喜马拉雅少儿 · 证据包（Tier 1 公开脱敏）

> 桶：L5-37 ｜ rubric A ｜ appid 8080292001695606 ｜ 设备已安装 5.1.10（槽位 `a/`）｜ snapshot SNAP-2026-12-15。
> E 编号 = sha256[:12]，别名 `L5-37#n` 见 `manifest.json`。

## 1. 原料

- 设备只读：`/userdisk/secondary/miniapp/data/mini_app/pkg/8080292001695606/a/` 以 busybox `tar cf -` 经 ssh stdin 流导出到仓库外 scratch 解包（660 文件 / 11,906,476 B）。原始树与 .so 属 Tier 0，**未**进入本目录。
- `rootfs_x` 里没有 `8080292001695606` 的预设 `.amr`（服务器 `find` 0 命中）；本卡只以设备已安装树为原料。
- 设备只读探针 `device_probe.sh` → `device_probe.txt`（recorded）：pkg 父目录 38 个 app、仅槽位 `a`、`du -sk` a=13,376 KB、660 文件（424 png / 234 bin / 1 so / 1 json）、`manifest.json` md5 `f84ee7376f6ca2b591d6c1910bc1fd75`、`app.js.bin` md5 `005e0ec5aeb920b9c3be6eeabd3177c5`、`miniapp` pid 260、maps 958 行且命中本 appid 0 行（探针时未装载）；`data/` 仅 `sharedpreferences/` 1 个文件，未读内容。
- 对照：manifest 的 `cert` 列 678 条（234 bin + 423 png + 18 个各机型 `.so` + 3 个 `.DS_Store`）；盘上 657 条与 cert 的 size+md5 全一致（234 bin + 423 png），21 条不在盘（18 个 `.so` + 3 `.DS_Store`），盘上不在 cert 3 条（`manifest.json`、`app_icon.png`、安装期重命名的单个 `.so`）。

## 2. 脚本与复现

```sh
# 1) 设备只读采集（占位符替换；ssh 经 stdin 交给 sh -s）
ssh -i <key> -p 2222 root@<pen-ip> 'sh -s' < device_probe.sh > device_probe.txt
# 2) 把 a/ 树 tar 到仓库外 scratch 并解包（原始物不入库）
ssh -i <key> -p 2222 root@<pen-ip> 'tar -cf - -C /userdisk/secondary/miniapp/data/mini_app/pkg/8080292001695606/a .' > scratch/app_a.tar
tar -xf scratch/app_a.tar -C scratch/app
# 3) 派生（脚本用 __dirname，输出写到本目录）
node analyze_app.mjs <scratch/app> .
node elf_scan.mjs <scratch/app> .
node make_manifest.mjs
```

| 脚本 | 作用 |
|---|---|
| `device_probe.sh` | 笔上只读探针（目录/大小/计数/libs/md5/ps/maps 命中数） |
| `analyze_app.mjs` | manifest/cert 对账、QuickJS atom 表、require 图、pages、hooks、UI 串、图片、JSAPI 词法命中、端点、导航、内嵌 appid、stats |
| `elf_scan.mjs` | app 自带 `.so` 的 ELF64 `.dynsym/.dynamic` 扫描、代理类成员、模块 init、C 导出、过滤串 |
| `make_manifest.mjs` | 生成 `manifest.json`（E 编号 = sha256[:12]） |

## 3. 口径

- atom 表：QuickJS 字节码头（版本字节=1 → leb128 atom 数 → leb128 头 `(len<<1)|is_wide` → UTF-8 或 UTF-16LE），只读原子表，不解析对象区、不反编译。234 个 js.bin 版本均为 1。
- require 边：模块 atom 以 `./` 或 `../` 开头、以 `.js` 结尾 → 相对模块所在目录规范化 + `.bin` → 命中同包文件才计边（去重）。234 节点 / 1,681 边 / 0 悬空（与 L5-00 全量图的 app 切片一致）。
- 页面：`app.js.bin` 的 `pages/**/*.{js,vue}` 路由 atom；name atom 取紧随其后的短标识符（105/109 有）；入口模块 = 含 `src/<route>` `.vue` atom 的 js.bin（109/109 命中）。
- JSAPI 使用面：词法下界（atom 精确等于模块字面量；成员名取 L4-01 core 16 类去 lifecycle 与 L4-02 secondary 10 类 jq 方法，跨类共享名 17 个剔除）。非运行期调用。
- 端点：全部模块中 `/` 开头的路径 atom（剔除设备路径与静态资源后缀）；httpRequest 模块给出 55 条 API 路径；其余来自功能模块的内联路径。
- `.so` API：dynsym 已定义 FUNC 符号 `_ZN<len>Class<len>Method...` 的前两个名字组件；`OnGCCollect` 等生命周期名同时列入。
- 脱敏：credential-like atom 按模式掩码（>=24 hex、>=20 大小写+数字混合、>=32 alnum token、appSN 形态、>=24 小写+数字）共 102 条，只记数量；atom 内 IPv4/本机绝对路径掩码；原生库只保留过滤后的模块名/方法名/端点路径串，不含密钥与构建路径。

## 4. 关键数字（详见 stats.json / stats 命令输出）

- 文件 660 / 11,906,476 B；js.bin 234（233 根 + 1 providers）4,149,545 B；图片 423（全 png）5,830,252 B；`.so` 1 个 1,831,448 B；manifest 83,541 B；app_icon.png 11,690 B。
- atom 48,108；wide 1,257（去重 983）；非 ASCII 去重 984。
- 依赖图 234 节点 / 1,681 边 / 0 悬空 / 111 个入度 0 根；入度最高 xmlyNativeSdk-37f539e9（136）、httpRequest-54fb3eb6（129）、mixins-fd7125f9（116）。
- 页面 109（105 有 name）；app.js 主题 13（全包并集 15）；钩子：app.js 含 onLaunch/onShow/onHide/onDestroy/beforeVueInstantiate/onUnload；render/staticRenderFns/_scopeId/__file 各 138 模块；data-v scope id 205；`.vue` 标记 315。
- JSAPI 词法：模块字面量 soundPlayer 107、systemInfo 107、lte 1、wifi 1；$service_proxy 107 模块；唯一驼峰成员 showToast 71、isLogin 59、themeName 37。
- 端点 205 唯一路径（24 模块，219 行）；前缀首位 ximalayaos-smart-wear/api 123 行；host 字面量 9、https URL 15、falcon 目标 1（`falcon://8001650599023931/mediaPlayerService`）。
- 内嵌 16 位 appid 23 个（baseInfo 中 22 个与名称成对，本 app 内部名 XMLY）；13 个对得上 coverage.json。
- `.so`：dynsym 2,183（已定义 1,944 = 296 OBJECT + 1,648 FUNC；未定义 239）；DT_NEEDED 14；模块 init 4（含 custom_init_jsapis）；未修饰 C 导出 64；代理类 XmJSMediaPlayerProxy 7 名、XmJSDownloadProxy 22 名（均含 OnGCCollect）；模块名 xmlyNativeSDK / xmlyDownload / xmlyPlayer；xmlyNativeSDK 方法串 12 个；.so 内过滤出 25 条 ximalayaos-* 端点路径。

## 5. 边界

- 深度 II：未反编译、未运行小程序、未切页、未抓包；生命周期顺序、桥调用实参与返回、端点签名参数均【未知】。
- `pages.json` 的 name atom 为 app.js.bin 原子顺序邻接启发式（105/109 命中，4 个路由无 name）；`nav.json` 的 nav_target_candidates 是 `navTo` 后 1–4 个 atom 的启发式，含少量非目标串。
- `.so` 中 3 个模块 init 符号与 3 个模块名串的逐一对应关系未反汇编确认；XmPlayerManager 等 10 个关键类的方法数（78/22/23/20/19/17/11/5）只作规模，全表在 so_api.json。
- 端口探针只读：未读 `data/sharedpreferences` 内容，只记文件数 1。

生成：W8 · 2026-12-15
