# L7-02 证据说明（四套签名栈）

> 快照 SNAP-2026-12-15 ｜ 桶 L7-02 ｜ 全部命令只读；未改动设备状态、未联网发包。
> 脱敏：不写完整密钥/完整 SN/本机绝对路径/构建路径；密钥仅留前 2 位 + `****`；SN 写作 `MEB0…`。

## 1. 原始物与身份（Tier 0，private-evidence）

| 原始物（仓库内相对路径） | sha256 | 字节 | 设备路径（只读核对） |
|---|---:|---:|---|
| `evidence/pilot/atlas_sample/E_libyddal_business_core.so` | `c49e2c065bb5…` | 1716232 | `/oem/YoudaoDictPen/output/libs/libyddal_business_core.so` |
| `libs/libfalcon.so` | `96f5b1f99c4c…` | 10559696 | `/usr/lib/libfalcon.so` |
| `libs/libjsapi_export_core.so` | `88ed844a911d…` | 1210280 | `/etc/miniapp/jsapis/libjsapi_export_core.so` |
| `libs/apps/jsapi_dump/8080292001695606__libjsapi_xmly_arm64-orange_20250609_111742_1071317784.so` | `5bff20d800c2…` | 1831448 | `/userdisk/jsapi_dump/<同名>.so` |

- 四个本地文件的 sha256 与设备侧 `sha256sum` 逐一相等（完整值见 `hashes.txt` 与 `manifest.json` 的 `raw_inputs`）。【确证】
- 历史笔记里 xmly / falcon / export_core 的目录名与本机 `libs/` 布局不同，哈希证明是同一对象。【确证】

## 2. 加工产物（Tier 1，公开脱敏）

| 别名 | 文件 | 生成方式 | replay |
|---|---|---|---|
| L7-02#1 | `elf_business_core.txt` | `analyze_elf.py elf <business_core>` | replay |
| L7-02#2 | `disasm_signparams.txt` | `disasm_signparams.py <business_core>`（capstone 5.0.7） | replay（需 capstone） |
| L7-02#3 | `pool_export_core.txt` | `analyze_elf.py range <export_core> ef8e0 efb60` | replay |
| L7-02#4 | `str_export_core.txt` | `analyze_elf.py str <export_core> '<regex>' 80` | replay |
| L7-02#5 | `str_export_core_errors.txt` | `analyze_elf.py str <export_core> '<错误类 regex>' 120` | replay |
| L7-02#6 | `str_xmly.txt` | `analyze_elf.py str <xmly> '<签名/OAuth regex>' 220` | replay |
| L7-02#7 | `str_xmly_crypto.txt` | `analyze_elf.py str <xmly> 'md5|sha1|hmac|calcSig' 60` | replay |
| L7-02#8 | `str_falcon.txt` | `analyze_elf.py str <falcon> '<阿里云 IoT regex>' 220` | replay |
| L7-02#9 | `hashes.txt` | `Get-FileHash` + 只读 ssh `sha256sum` | replay |
| L7-02#10 | `analyze_elf.py` | 纯标准库 ELF64 解析/字符串扫描（内建脱敏） | replay |
| L7-02#11 | `disasm_signparams.py` | capstone AArch64 反汇编 + .plt GOT 重定位解析 | replay |
| L7-02#12 | `notes.md` | 本文件 | — |

`E-<sha256[:12]>` 由 `build_manifest.py` 对每个产物现算后写入 `manifest.json`；别名→E 编号的映射以 manifest 为准。

## 3. 工具与条件

- 主机：Windows，PowerShell；Python 3.14.6；capstone 5.0.7（为反汇编本地 `pip install`，仅 `disasm_signparams.py` 需要）。
- SSH：OpenSSH 客户端，只读命令 `ls` / `find` / `sha256sum`；未在设备上执行任何写操作或联网动作。
- cwd 约定：相对路径以工作区根为基准（`ydpen-atlas/…`、`libs/…`）；设备路径为笔上路径。
- 本包不含任何原始抓包或运行日志；历史报告中的 27/27 复算属 recorded，本桶未复跑。

## 4. 本次复核到的关键事实（与历史笔记对照）

1. 【确证】`libyddal_business_core.so` 的 `.dynsym` 中 `v110::signParams` 恰有 5 份实例，均 1192 字节：`std::map` @0xc4eec、`cpr::Parameters` @0xc5394、`cpr::Payload` @0xc583c、`cpr::Multipart` @0xc5ce4、`std::unordered_map` @0xc618c（与历史报告一致）。
2. 【确证】5 份实例各自反汇编：字面量引用顺序一致 `deviceSn(0x1546c2) → keyid(0x15786b) → mysticTime(0x1547f2) → key=(0x1618ce)`；均出现 `'='(0x3d)`、`'&'(0x26)` 立即数；均调用 `YSystemInfoModule::getSNInfo`、`TimeUtils::getTimestampWithMilliseconds`、`StrUtils::md5Hex`（w1=0 → 小写）与 `addParam`。
3. 【确证】`keyid` 的 0x15786b 是字符串 `dictpen_keyid`（0x157863）的后缀偏移；` key=` 的可打印串起点为 0x1618cd，`key=` 字面量起点 0x1618ce（与历史笔记一致）。
4. 【确证】`libyddal_business_core.so` 内不含历史报告里那把固定密钥的明文前缀（字节探测 miss）——与“盐由调用方以第 3 参数传入”一致。
5. 【确证】`libjsapi_export_core.so` 0xef9b8–0xef9ec 连续池：`appId, keyId, secretKey, method, timeout, useCookies, isOpenApi`；0xefac8–0xefae8 连续池：`appKey, salt, curtime, signType, v3, sign`（v3 为新增细节，推断为 signType 默认值）。
6. 【确证】`export_core` 在 `dictpen_keyid` 同一 `.rodata` 窗口含一个 `0J****`（长度 13）常量；仅登记脱敏形态，属性未验证。
7. 【确证】xmly 库同时内嵌 `https://api.ximalaya.com/` 与 `https://m.test.ximalaya.com/`、`useTestHttp` 字段与 `testHttp=%d` 日志；签名器日志要求 `secret`/`text` 两个键，并含 `calc md5 failure` / `calc sig failure` 分支；另有 `XmEncryptorMD5.c`、`XmEncryptorSHA1.c`、`XmEncryptor_md5`、`Xy_MD5Update/Final`、`xy_sha1_hmac_*` 符号痕迹（静态存在，未证明 calcSig 选哪一种）。
8. 【确证】`libfalcon.so` 含 `hmacsha256` 模板 8 条（random/timestamp、instanceId 变体、dynreg JSON、明文拼接）、`authType=connwl,securemode=-2` 变体、测试主机 `iot-test-pre/daily…` 与生产后缀模板 `.mqtt.iothub.aliyuncs.com`、`.iot-as-mqtt.cn-shanghai.aliyuncs.com`；设备凭证来自 `local_deviceinfo.json` / `preferences.json` 字段。
9. 【确证】business_core 同库还存在“四套栈”叙事未覆盖的签名字符串：`from=%s&keyid=%s&mysticTime=%s&q=%s&to=%s&key=%s`、其 `&sign=%s` 变体、`fanyi.youdao.com` 三条带 `salt=%s&sign=%s` 的 URL 模板、`ydsecret://…/sign/9J****` 凭据 URI。其算法/调用点本次未恢复（未知）。

## 5. 脱敏与红线

- 密钥类：只留前 2 位 + `****`（business_core `ydsecret` URI 内段、export_core `0J****`、历史报告中的固定密钥一律不写原文）。
- SN：只写 `MEB0…`（示例/来源说明），不写完整 15 位。
- 构建路径：`analyze_elf.py` 输出时将构建机源码路径前缀替换为 `<BUILD_PATH>/`。
- 文档不写本机绝对路径；脚本内路径参数由命令行传入，不含硬编码主机路径（hash 文件与 manifest 用相对路径）。

## 6. 未复核 / 边界

- 未做动态抓包、未联网、未执行目标代码：四套栈的运行时行为、服务端错误码、线上是否实际使用均为未知。
- xmly `calcSig` / `computeHttpAPISig` 的源串拼接与算法选择未反汇编，属未知。
- falcon 未反汇编，HMAC key 来源与输出编码、实际连接与 env 选择为推断/未知。
- 历史报告 27/27 日志复算与 3 组抓包样本：raw 不随本包，未复跑，标注 recorded。