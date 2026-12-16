# L8-04 攻击面矩阵 · 证据说明（notes）

- 桶：L8-04（L8 安全层，rubric F）
- 快照：SNAP-2026-12-15；证据生成于本波（W9）。
- 只读声明：本桶未连接设备、未修改设备/服务器、未执行任何利用或载荷；全部数字由读入既有 Tier 1 文本证据与本仓 numbers.json 派生。
- 产物：`matrix_rows.json`（人工整编的 32 行矩阵行）→ `build_matrix.mjs` → `attack_surface_matrix.tsv`、`matrix_summary.json`、`listeners_proc_net.txt`。

## 1. 输入来源（均为仓库相对路径，只读取）

| 源 | 用途 |
|---|---|
| `evidence/L8-04/matrix_rows.json` | 32 行矩阵原始定义（入口/前提/鉴权/影响/缓解/证据桶/置信） |
| `numbers.json` | 41 个被矩阵引用的数字键逐一回指与取值核对 |
| `evidence/L2-04/02_sockets.txt` | 解析 `/proc/net/tcp`、`/proc/net/udp` 监听行（5 TCP + 3 UDP） |
| `evidence/L2-04/01_ps.txt`、`evidence/L1-05/07_miniapp_dbg_socket.txt` | inode→进程（dnsmasq、dhcpcd、miniapp）归属 |
| `evidence/L2-06/out_summary.txt`、`docs/L2-06-用户权限与进程模型.md` | 进程权限、SUID、UNIX socket 权限面 |
| `evidence/L5-00/jsapi_usage.json`、`evidence/L5-00/apps.json` | JSAPI 敏感方法在 38 个已安装 app 中的词法使用面 |
| `evidence/L7-03/switch_hits.json`（meta） | 测试开关 / 明文 http / corp 计数 |
| `evidence/L4-06/summary.json` | 39 个预设 .amr、ZIP 成员与路径安全元数据 |

## 2. 方法与字段口径

- `build_matrix.mjs` 先校验每行 10 个必填字段与 id 唯一，再对 `numbers` 字段中列出的 numbers.json 键逐一取值核对（缺失即抛错）；随后解析监听 socket、JSAPI 使用统计、开关与 .amr 汇总，写出 TSV 与 summary。
- TSV 列：`id, layer, entry, prereq, auth, impact_cia, impact, evidence, mitigation, confidence`。
- 监听行解析规则：TCP 取 state `0A`，UDP 取 state `07`；只输出本地监听地址与十进制端口，不输出任何对端地址；非 0.0.0.0 / 非 127.0.0.1 的本地地址统一写作 `<iface-ip>`。
- inode→进程归属：在 `evidence/L2-04/01_ps.txt` 的 fd 列表中以 `socket:[inode]` 精确匹配（dnsmasq 3700/3703/3704、dhcpcd 3577、miniapp 9254 为确证）；3008/10244/10245 的归属沿用 L2-04 §0.6 的结论（推断，均属项目期注入进程）。
- JSAPI 使用面是 38 个已安装 app 的 `*.js.bin` 文本原子/标识符扫描（词法级），不等于运行期调用；统计取自 L5-00 `jsapi_usage.json` 的 `core_member_apps`。
- 置信口径：【确证】= 既有 Tier 1 静态/记录态证据直接可见；【推断】= 由确证材料按通用语义推导、未实跑；【未知】= 本快照无数据或未验证。

## 3. 复现

```sh
# 在仓库根目录执行（只写 evidence/L8-04/ 下的派生文件）
node evidence/L8-04/build_matrix.mjs
node evidence/L8-04/make_manifest.mjs
```

- 环境：Node.js v26.15.0（仅标准库：fs/path/crypto/url）。
- 输入文件属于既有 Tier 1（L2-04/L2-06/L5-00/L7-03/L4-06），未被本桶修改；同版本 Node 下重跑应得到相同 TSV/summary/listeners（源文件未变则字节一致）。
- 重跑后 `make_manifest.mjs` 重新计算 sha256 与 E-id，manifest.json 自身不入清单（与既有桶一致）。

## 4. 脱敏

- 不写完整 SN、密钥/凭据值、本机绝对路径、构建路径、盘符路径、设备局域网 IP；脚本只用 `import.meta.url` 推导仓库根。
- 监听表不含对端地址；不打印完整 `/proc/net/*` 行。
- 凭据形态/签名密钥材料归 L8-03 与 L7-02，本桶只引用其结论，不复写任何值。
- 矩阵只做防御性描述，不含可直接利用的步骤或载荷。

## 5. 限制与已知偏差

- 现场快照（SNAP-2026-12-15 运行窗口）含项目期注入物（`/userdisk/ssh` 的 sshd:2222、node mitm_server:443/127.0.0.1:8849、以及 `/userdisk` 上的自启钩子）。本桶把它们与 `origin=project-injected` 显式标出，不计入原厂默认攻击面；它们在本卡中仅作为“该机制真实可达”的现场证据（L2-04、L2-05）。
- `evidence/L2-04/02_sockets.txt` 采集时刻（2026-12-15 21:40 左右）与 `live-anomaly-ubus.md` 所述 2026-12-16 02:17 之后 ubus socket 缺失不是同一时点；本桶不据此推断长期状态。
- 端口 9307 的业务用途、协议与鉴权未抓包/未反编译验证；libfalcon 中的 WebSocket Server 与 DbgCmdViews 只是“用途推断”的旁证。
- 未做非 root 实跑：0666/0777 socket 的连接能力、setuid busybox 的提权效果、/tmp 标志位的非 root 创建后果，均为内核/协议语义推断，标注【推断】/【未知】。
- 未对全部 ELF（/usr/lib 531 个）做加固普查；加固结论仅覆盖 L3-01/L3-02/L4 证据直接涉及的库。
- “鉴权”列描述的是“已观察到的边界/鉴权机制”，不代表已证明不存在其它未采集的校验。

## 6. 与相邻桶的边界

- L8-01 权限模型审计：本桶只把权限事实（168/172 root、socket mode、SUID）作为矩阵的“前提/鉴权”列输入；权限模型本身的审计归 L8-01。
- L8-02 命令执行通道：本桶只登记与矩阵相关的可触达接口（execShell 方法名与词法使用、adbd 启动链、S99 自启脚本、miniapp_cli），命令注入/执行链细节归 L8-02。
- L8-03 凭据硬编码态：客户端内嵌签名密钥、Wi-Fi 凭据、产物中的密钥形态归 L8-03；本桶只引用“签名材料内嵌于客户端”的结论作为风险背景。
- L8-05 披露建议：本桶提供矩阵与缓解列；披露分级与对外建议归 L8-05。

## 7. 摘要数字（与 matrix_summary.json 一致）

- 矩阵行：32（物理/USB 4、本地 8、系统服务 4、网络 6、应用层 6、更新 4）；置信分布：纯确证 3、确证+推断 7、含未知 22。
- 监听：TCP 5（全接口 4 + 仅回环 1）+ UDP 3；其中原厂 5（TCP 2：dnsmasq:53、miniapp:9307；UDP 3：dnsmasq:53/67、dhcpcd:68），项目期注入 TCP 3（sshd:2222、node:443、127.0.0.1:8849）。
- 被矩阵引用的 numbers.json 键：41 个，全部存在（见 matrix_summary.numbers_crosscheck）。
- JSAPI 词法使用（38 app）：execShell 1（设置）、setAdbEnable 3（设置/个人中心/验证引导）、resetFactory 2（设置/小语种翻译）、reboot 1（验证引导）、powerOff 3、getEnvValue 1、httpBridge 8。
- 明文字面量（引自 L7-03/L4-06，未复算）：测试型 URL 47、生产明文 http URL 8、明文测试/corp URL 11、.so corp 主机 3；预设 .amr 39、ZIP 成员 17,238、无路径穿越/无 ZIP64。

## 8. 逐条证据回指

每行 `evidence` 列给出桶号与节/文件；本桶自产证据的 E 编号见 `manifest.json` 与卡片 §证据索引。其它桶的文件只读引用，未复制进本桶。
