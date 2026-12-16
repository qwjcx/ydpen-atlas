---
id: L2-02
layer: L2
title: guardian_run守护模型
rubric: F
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: "L2 系统服务：guardian_run 二进制静态解剖（CLI 契约、信号、fork→execvp→wait→sleep→自重载状态机）、14 实例/14 受管入口、PPID/权限/fd、无 guardian 的服务清单（只读采集，不含故障注入）"
owner: w2
reviewer: ""
evidence: evidence/L2-02/manifest.json
unknowns:
  - "状态机恢复分支未实跑：只读窗口未 kill/故障注入，恢复链为静态推导，depth 收口为 II"
  - "成功 wait 后未清零 errno：errno 残留 ECHILD(10) 时是否会触发跳过 sleep(1) 的快路径，未实跑"
  - "/tmp/guard_list 用途未知（S01systeminit 与 S50launcher 仅写入；guardian_run 六个 rodata 字符串与反汇编均不引用）"
  - "guardian_run 两条 stdout 消息无换行且无 fflush，execvp 后是否实际出现在 /dev/console 未知"
  - "缺失目标命令时的约 1 Hz 重试循环、execvp 自重载失败后的退出、guardian 被 SIGTERM/SIGKILL 后的子进程去向，均未实跑"
  - "无 guardian 守护（含 hciattach）崩溃后是否真的不恢复，仅有脚本静态推断，未做故障注入"
updated_at: 2026-12-15
---

# L2-02 guardian_run守护模型

> 桶名沿用 coverage.json（「guardian_run守护模型」）。本文证据短别名 `E-<sha256[:12]>` 均可在 [manifest](../evidence/L2-02/manifest.json) 解析到 sha256 与文件。
> 置信约定：**【确证】** = 快照二进制反汇编、ps//proc 实测或脚本原文直接可见；**【推断】** = 由直接证据推导、未直接观测；**【未知】** = 本桶未确认。
> 分工：逐进程依赖/权限/socket 见 [L2-04 常驻进程逐个](L2-04-常驻进程.md)；本卡只解剖「监管模型」本身。

## 0. 结论速览

1. **本体**：`/usr/bin/guardian_run`，10016 B，ELF64 LE / AArch64 / ET_DYN，sha256 `ed0c397fe3de65bb4c81f889ec1b0d3da58a3aff47f2cdc632ac9e0cf0b5535d`；仅依赖 libc（14 个非弱导入 libc 函数）；`.text` 704 B / 176 条指令；rodata 仅 6 条字符串。【确证】（E-87cbe10e2135、E-d6e970868adf；与 W0 E-d8a21fe75ea7 逐条比对一致 E-01e38719482d）
2. **CLI 契约**：`guardian_run <cmd> [args…]`，不解析选项、不读配置、无白名单。`argc<=1` → 两行 usage 打到 stderr 后 `exit(0)`（错误用法也返回 0）。【确证】（0x0b10–0x0b48）
3. **主循环**：`sigaction(SIGPIPE, SIG_IGN)` → `fork()` → 子进程 `fprintf(stdout,"[%s] will start!",argv[1])` 后 `execvp(argv[1], &argv[1])`；父进程 `wait(&status)` → 打印原始 wait status → 读 errno：非 ECHILD 则 `sleep(1)` 再 `wait`，返回 -1 或 errno==ECHILD 时打印 “Success…” 并以 `execvp(argv[0], argv)` 就地重载自身，回到 fork。【确证】（0x0b4c–0x0c60）
4. **无退避、无上限、无计数、无清理**：常量 `sleep(1)` 是唯一延时；没有递增/封顶/熔断，没有先杀旧子进程，没有状态落盘。被管命令一退出（正常或崩溃），约 1 s 后换新子 PID 重来。【确证】（静态）
5. **延时是条件性的**：`sleep(1)` 只在「wait 成功返回且 errno != ECHILD」分支执行；若成功 wait 后 errno 残留 10（ECHILD），直接跳到自重载（无延时）。wait 返回 -1（任意 errno）也直接自重载。【确证】（0x0c00–0x0c0c、0x0be8–0x0bec、0x0c38–0x0c4c）；实际触发与否【推断】
6. **信号面极窄**：全程序仅一次 `sigaction`（signum=13 SIGPIPE，handler=1 SIG_IGN，sa_flags=0）；未安装 SIGTERM/SIGINT/SIGCHLD 处理器。`killall guardian_run` 只杀监管壳，子进程不随之退出（由脚本另行 killall）；也没有任何机制重启 guardian 自身。【确证】（静态）；运行后果【推断】
7. **14 实例 / 14 受管入口**：W0 ps 快照里 `/usr/bin/guardian_run` 恰 14 行，`guardian_run` 之后的 argv 去重后 14 个互不相同；14/14 `PPID=1`、State=S、Uid=0、CapEff=`000001ffffffffff`、Threads=1、fd 0→`/dev/null`、1/2→`/dev/console`。【确证】（E-8670ca50a8d4；源 E-394a18162f72）
8. **W2 只读复核**（2026-12-16 02:06 CST，同一设备后续开机）：仍 14 个 guardian_run、全部 PPID=1、uid=0、CapEff full；`/usr/bin/guardian_run` sha256 与快照一致（PID 已换新）。【确证】（E-7dbc0c3fc325、E-56a0d97d3d17）
9. **没有 guardian 的服务**（10 类、对应 ps 14 行）：rkaiq_3A_server（含 sh -c 包装）、dbus-daemon、syslogd、klogd、dhcpcd（1 主 3 代理）、watch_ntpd.sh、dnsmasq、crond、input-event-daemon、hciattach —— 祖先链均不含 guardian_run，崩溃后无自动重启路径。【确证】（E-90532ef75125、E-2a036e73f48d）；不恢复为静态推断

## 1. 二进制身份与快照锚点

| 项 | 值 | 依据 |
|---|---|---|
| 路径 / 权限 | /usr/bin/guardian_run；-rwxr-xr-x root root；mtime 2026-04-22 | E-87cbe10e2135（W0 ls 同值 E-7fd51f1bf339） |
| 字节数 / sha256 | 10016 B；`ed0c397fe3de65bb4c81f889ec1b0d3da58a3aff47f2cdc632ac9e0cf0b5535d` | E-87cbe10e2135、E-7dbc0c3fc325（设备上 sha256sum 同值） |
| ELF | ELF64、小端、AArch64(183)、type=3（ET_DYN/PIE）、entry=0xc80、phnum=9、shnum=25 | E-87cbe10e2135 |
| 动态依赖 | `NEEDED libc.so.6`、`NEEDED ld-linux-aarch64.so.1`；BIND_NOW（FLAGS_1=0x8000001） | E-87cbe10e2135 |
| 关键节区 | `.plt` 0x990/272 B；`.text` 0xac0/704 B；`.rodata` 0xd94/201 B；`.got` 0x11f28/216 B；`.dynamic` 0x11d18/528 B | E-87cbe10e2135 |
| 交叉校验 | L2-02 独立重放与 W0 反汇编：`.text` 176/176 条指令（地址+助记符+操作数）一致，mismatch=0；两处 sha256 相同 | E-01e38719482d（E-8db3df876456） |

静态来源：快照 rootfs（SNAP-2026-12-15）解包树中的 `usr/bin/guardian_run`，分析时取到本地临时副本（未入库，分析后删除）；W0 证据包内另有同哈希的 strings/ls 记录（E-7fd51f1bf339）。【确证】

## 2. 静态解剖：导入、字符串与契约

### 2.1 导入符号（.dynsym 20 个有名符号，PLT 桩→调用点）

| 类别 | 符号 | PLT 桩 | `.text` 调用点 |
|---|---|---|---:|
| libc 函数 | memset | 0xa00 | 0xaf4 |
| libc 函数 | sigaction | 0xa30 | 0xb0c |
| libc 函数 | fputs | 0x9b0 | 0xb2c、0xb6c |
| libc 函数 | fprintf | 0xa90 | 0xb40、0xbb0、0xbfc、0xc28 |
| libc 函数 | exit | 0x9c0 | 0xb48 |
| libc 函数 | fork | 0x9f0 | 0xb4c |
| libc 函数 | __stack_chk_fail | 0xa20 | 0xb8c |
| libc 函数 | execvp | 0xa60 | 0xbbc（子进程路径与自重载路径共用） |
| libc 函数 | wait | 0xa70 | 0xbd4、0xc44 |
| libc 函数 | __errno_location | 0xa80 | 0xc00 |
| libc 函数 | sleep | 0xa10 | 0xc3c |
| libc 函数 | abort | 0xa50 | 0xcb0（__libc_start_main 返回后的兜底） |
| libc 函数 | __libc_start_main | 0x9d0 | 0xcac（_start，main=0xac0 由 GOT 0x11ff0 的 RELATIVE+0xac0 提供） |
| libc 函数 | __cxa_finalize | 0x9e0 | 0xd60（析构辅助） |
| 弱函数 | __gmon_start__ | 0xa40 | 0xcc0（frame_dummy 的跳转） |
| 数据 | stderr / stdout / __stack_chk_guard | — | GOT/COPY 重定位 0x11fd0 / 0x11fd8 / 0x11fe8 |
| 弱数据 | _ITM_deregisterTMCloneTable / _ITM_registerTMCloneTable | — | 未调用 |

【确证】（E-87cbe10e2135）。**没有** `kill/ killpg/ setsid/ daemon/ open/ read/ write/ fflush/ syslog/ setpriority/ prctl` 等导入：无锁文件、无 pidfile、无配置读取、无日志落盘、无优先级调整。

### 2.2 rodata 字符串（全部 6 条）

| 地址 | 字符串 | 用途 |
|---|---|---|
| 0xd98 | `This is daemon for spawning, please re run:` | argc<=1 用法提示（fputs→stderr） |
| 0xdc5 | `        %s cmd args` | argc<=1 第二行（fprintf→stderr，填 argv[0]） |
| 0xdda | `fork new thread error!` | fork 失败（fputs→stderr） |
| 0xdf2 | `[%s] will start!` | 子进程 exec 前（fprintf→stdout，填 argv[1]） |
| 0xe04 | `Child pid = %ld exit code=%d.` | 父进程 wait 成功后（fprintf→stderr，填 pid 与原始 status） |
| 0xe23 | `Success for waitting for child to exit, then spawn [%s]!` | 自重载前（fprintf→stdout，填 argv[1]） |

【确证】（E-87cbe10e2135；拼写 `waitting` / `re run` 为二进制原文）。字符串区没有 `guardian`、`guard_list`、路径或配置键。

### 2.3 命令行契约

- 入口 `main(argc, argv)` = 0xac0；`argc` 存于 w20，`argv` 存于 x19。【确证】
- `argc > 1`：受管命令 = `argv[1]`，参数数组 = `&argv[1]`（即 argv[1..] 原样传下去）；自重载时用 `argv[0]` 与完整 `argv`。所以受管命令写绝对路径（`/usr/bin/runDictPen`）或裸名（`ubusd`，由 execvp 走 PATH 解析，实测 exe=`/usr/sbin/ubusd`）。【确证】（静态；ubusd 解析见 E-8670ca50a8d4 的直接子进程 exe）
- `argc <= 1`：`fputs("This is daemon for spawning, please re run:", stderr)` + `fprintf(stderr, "        %s cmd args", argv[0])` + `exit(0)`。【确证】（0x0b18–0x0b48）
- 无 `--help`、无版本号、无选项、无环境变量读取、无白名单/黑名单、无并发实例检查。【确证】（导入与全量指令）

### 2.4 初始化动作

`memset(sp+0x48, 0, 0x90)` 清零 sigaction 结构尾部（sa_mask/sa_flags/sa_restorer）；`[sp+0x40] = 1`（SIG_IGN）；`sigaction(13, sp+0x40, NULL)`。这是 0xac0–0xb0c 的全部初始化，随后即 argc 判定。【确证】（E-87cbe10e2135）

## 3. 状态机（静态推导；恢复分支未实跑）

### 3.1 状态表

| 状态 | 地址 | 进入条件 | 动作 | 出口 |
|---|---:|---|---|---|
| S0 初始化 | 0xac0–0xb10 | 进程启动或自重载完成 | 清零 sigaction 结构；忽略 SIGPIPE；读 argc | argc>1 → S1；argc<=1 → 打印 usage → `exit(0)` |
| S1 fork | 0xb4c–0xb54 | S0 通过 | `w0 = fork()` | pid<0 → fputs(stderr) → return 0；pid==0 → S2；pid>0 → S3 |
| S2 子进程 exec | 0xb94–0xbbc | `fork` 返回 0 | `fprintf(stdout,"[%s] will start!",argv[1])`；`execvp(argv[1], &argv[1])` | 成功：进程映像变为被管命令（本 guardian 子进程不再返回）；失败：跳到 0xb70 栈检查 → return 0（静默退出，退出码 0） |
| S3 父进程 wait #1 | 0xbc4–0xc0c | `fork` 返回 >0 | `wait(&status)`（阻塞，status 初值 0）。若 ret != -1：fprintf(stderr, "Child pid = %ld exit code=%d.", pid, status)；读 `*__errno_location()` | ret==-1 → S5；ret!=-1 且 errno==ECHILD(0xa) → S5；ret!=-1 且 errno!=ECHILD → S4 |
| S4 sleep 后再收 | 0xc38–0xc4c | S3 的 errno!=ECHILD 分支 | `sleep(1)`；`wait(&status)`；回到 S3 的 0xbe8 判定 | ret==-1 → S5；ret!=-1 → 再打印一次并再判 errno（实际不会再收到：唯一子已被回收） |
| S5 自重载 | 0xc10–0xc34 → 0xbbc | S3 收到 -1 或 errno==ECHILD | fprintf(stdout,"Success for waitting for child to exit, then spawn [%s]!",argv[1])；`execvp(argv[0], argv)` | 成功：同一 PID 重新装载自身 → 回到 S0（重新 sigaction、重新 fork）；失败：经 0xb70 栈检查 → return 0（监管终止） |

【确证】（全部地址与分支来自 E-87cbe10e2135 的 176 条指令重放）。

```
 main(0xac0)
   | memset + sigaction(SIGPIPE, SIG_IGN)
   +-- argc<=1 --> fputs/fprintf(stderr, usage) --> exit(0)
   v
 [S1] fork() 0xb4c
   +-- pid<0  --> fputs(stderr, "fork new thread error!") --> return 0
   +-- pid==0 [S2] fprintf(stdout, "[%s] will start!", argv[1])
   |              execvp(argv[1], &argv[1])
   |                +-- ok   : 映像变为被管命令（不再是 guardian_run）
   |                +-- fail : return 0（静默，退出码 0）
   +-- pid>0  [S3] wait(&status) 0xbd4
                    +-- ret==-1 --------------------------------> [S5]
                    +-- ret!=-1 : fprintf(stderr, "Child pid = %ld exit code=%d.")
                                  errno = *__errno_location()
                                    +-- errno!=ECHILD -> [S4] sleep(1); wait(&status)
                                    |                          +-- ret==-1 --> [S5]
                                    |                          +-- ret!=-1 --> 回 S3 判定
                                    +-- errno==ECHILD ----------> [S5]
 [S5] fprintf(stdout, "Success for waitting for child to exit, then spawn [%s]!")
      execvp(argv[0], argv)
        +-- ok   : 同一 PID 重新装载自身 -> 回 [S1]（重新 sigaction）
        +-- fail : return 0（监管结束）
```

### 3.2 关键语义与边界

- **正常恢复路径**：被管命令（直接子进程）退出或被信号杀 → `wait` 返回 pid → 打印 → errno 通常不为 ECHILD → `sleep(1)` → 第二次 `wait` 返回 -1（ECHILD）→ 打印 “Success…” → `execvp(argv[0], argv)` 自重载 → 新 fork 出新子 PID。所以「约 1 s 后重启」= sleep(1) + fork/exec 开销；监管壳 PID 不变（exec 保持 PID），子 PID 每次换新。【确证】（静态）；跨重启 PID 行为未实跑观测【推断】。
- **“exit code=%d” 打印的是原始 wait status，不是 WEXITSTATUS**：`ldr w3,[sp,#0x3c]` 直接进 `%d`，程序内没有任何移位/掩码。正常 `exit(0)` 打印 0；`exit(1)` 打印 256；被 SIGKILL(9) 杀打印 9。【确证】（0xbf0、0xbf4、0xbfc）
- **errno 未清零的快路径（静态可见的代码事实）**：`wait` 成功后程序仍读 errno；若该值恰为 ECHILD(10)（例如 loop 之前或上一轮遗留），`b.ne` 不跳，直接落到 S5 自重载，跳过 `sleep(1)`。是否会触发、频率如何【未知】（无运行证据）。
- **缺命令时的无限重试**：`execvp(argv[1])` 失败 → 子进程 return 0 → 父进程看到一次「正常退出」→（正常 errno 路径）sleep(1) → 自重载 → fork → 再失败…… 约 1 次/秒，无上限、无日志。子进程除了一条可能被缓冲丢弃的 `will start!` 外没有任何错误输出（execvp 失败分支没有 perror）。【确证】（静态路径）；未实跑【推断】
- **fork 失败**：`fork` < 0 → fputs “fork new thread error!” → return 0 → 进程退出，无重试。【确证】（0xb50–0xb6c、0xb70–0xb88）
- **自重载失败**：`execvp(argv[0], argv)` 返回（如二进制被删）→ return 0，监管结束。【确证】（0xc34 跳 0xbbc；失败落 0xb70 → return 0）
- **信号语义**：只忽略 SIGPIPE；SIGTERM/SIGINT 走默认动作终止监管壳，不会转发给子进程；子进程被 init（PID 1）收养继续跑。因 init 脚本只在开机 start 一次、inittab 仅 `::respawn:-/bin/login`，监管壳一旦被杀无人拉起。停止流程因此必须另行 killall 各服务（S22 L828–830、S50 L884–908）。【确证】（静态反汇编 + 脚本）；运行后果【推断】（只读窗口未 kill）
- **SIGPIPE 继承**：子进程 `execvp` 时保留 SIG_IGN 处置（POSIX：exec 保留被忽略的信号），被管命令继承「SIGPIPE 被忽略」。【确证】（静态 + POSIX 语义）
- **stdout 消息可能不可见**：两条 `fprintf(stdout,…)` 的格式串无 `\n`，程序不调用 `fflush`；实测 guardian 的 fd1 为 `/dev/console`（tty，行缓冲）。子进程 exec 会丢弃 stdio 用户态缓冲，故 `will start!` 与 `Success…` 很可能从未落 console；stderr 无缓冲，`Child pid…` 可见。【推断】
- **不清理、不联动**：guardian 不 kill 任何进程、不检查子进程是否已残留、不关心子进程的后代（run* 脚本里的前台业务进程是孙进程；监管只等直接子进程 shell 退出）。【确证】（静态）

> 本卡为 **II（静态解剖）+ 运行态清点**：状态机的 S2 失败、S3→S4→S5 恢复、S1 fork 失败、S5 自重载失败等分支全部来自反汇编，未在设备上做 kill/故障注入，因此不能按 III 收口。

## 4. 运行态：14 实例 / 14 受管入口

### 4.1 实例清单（W0 快照 ps，evidence/L2-04/01_ps.txt；重放见 E-8670ca50a8d4）

| # | guardian PID | PPID | STAT | 受管入口（argv[1..]） | 直接子进程（实测） | 拉起位点（03_initd 采集行号） |
|---:|---:|---:|---|---|---|---|
| 1 | 136 | 1 | S | `ubusd` | 146 `ubusd`（exe /usr/sbin/ubusd） | S01systeminit L765 |
| 2 | 156 | 1 | S | `/usr/bin/runDictPen` | 159 `/bin/sh /usr/bin/runDictPen`（→214 miniapp） | S01systeminit L702 |
| 3 | 321 | 1 | S | `/usr/bin/runSysconfigMgr` | 324 `/bin/sh /usr/bin/runSysconfigMgr` | S01systeminit L706 |
| 4 | 322 | 1 | S | `/usr/bin/runSoundPlayer start` | 325 `/bin/sh /usr/bin/runSoundPlayer start` | S01systeminit L708 |
| 5 | 371 | 1 | S | `/usr/bin/runCapFrame` | 375 `/bin/sh /usr/bin/runCapFrame` | S01systeminit L719 |
| 6 | 417 | 1 | S | `/usr/bin/runWpas` | 422 `/bin/sh /usr/bin/runWpas` | S01systeminit L794 |
| 7 | 418 | 1 | S | `/usr/bin/runWifiMgr` | 425 `/bin/sh /usr/bin/runWifiMgr` | S01systeminit L795 |
| 8 | 757 | 1 | S | `/usr/bin/runSoundRecord start` | 759 `/bin/sh /usr/bin/runSoundRecord start` | S22-app-launcher L825 |
| 9 | 1049 | 1 | S | `/usr/bin/run_uevent_monitor` | 1052 `/bin/sh /usr/bin/run_uevent_monitor` | S50launcher L859 |
| 10 | 1061 | 1 | S | `/usr/bin/run_input_event_monitor` | 1065 `/bin/sh /usr/bin/run_input_event_monitor` | S50launcher L860 |
| 11 | 1076 | 1 | S | `/usr/bin/runBluez` | 1080 `/bin/sh /usr/bin/runBluez` | S50launcher L862 |
| 12 | 1090 | 1 | S | `/usr/bin/runBlueAlsa` | 1092 `/bin/sh /usr/bin/runBlueAlsa` | S50launcher L863 |
| 13 | 1105 | 1 | S | `/usr/bin/runBtMgr` | 1108 `/bin/sh /usr/bin/runBtMgr` | S50launcher L865 |
| 14 | 1126 | 1 | S | `/usr/bin/runOtaMgr` | 1129 `/bin/sh /usr/bin/runOtaMgr` | S50launcher L866 |

【确证】（实例/子进程/PPID/STAT：E-8670ca50a8d4；拉起/停止位点：E-2a036e73f48d，源自 E-7750b0a762ef）。计数：PS_FULL 共 156 行；guardian_run 14 行；`guardian_run` 后命令串去重 = 14；祖先链含 guardian_run 的行 41（= 14 guardian + 27 个子孙）；14/14 PPID=1、14/14 `State=S`、14/14 Uid/Gid 全 0、14/14 CapEff=`000001ffffffffff`、14/14 Threads=1、14/14 fd 为 0→/dev/null、1→/dev/console、2→/dev/console；exe 均 `/usr/bin/guardian_run`、cwd=/、NoNewPrivs=0。【确证】

### 4.2 拉起结构

- **S01systeminit（7 个）**：`application_init_with_fb` 内 L702 /usr/bin/runDictPen、L706 runSysconfigMgr、L708 runSoundPlayer start；`capture_frame_start` 内 L719 runCapFrame；其余 L765 `guardian_run ubusd`、L794 runWpas、L795 runWifiMgr。全部 `/usr/bin/guardian_run … &` 后台起，脚本退出后由 init 收养 → PPID=1。【确证】（E-2a036e73f48d）
- **S22-app-launcher（1 个）**：L825 `/usr/bin/guardian_run /usr/bin/runSoundRecord start &`。【确证】
- **S50launcher（6 个）**：`guardian_run_service`（L846–L852：先 `[ -f "$service_name" ]`，再 `/usr/bin/guardian_run $service_name &`，`sleep 0.01`）依次调用 L859 run_uevent_monitor、L860 run_input_event_monitor、L862 runBluez、L863 runBlueAlsa、L865 runBtMgr、L866 runOtaMgr。L861 的 runWpas 与 L864 的 runWifiMgr 均被注释（实际由 S01 拉起）。【确证】
- 7 + 1 + 6 = 14，与 ps 实测 14 实例、14 入口一一对应；没有 guardian_run 嵌套（受管入口全是 `/usr/bin/run*` 脚本或 `ubusd`，没有一个入口是 guardian_run 自身）。【确证】

### 4.3 「监管一个入口」≠「监管一个服务」

guardian 只对直接子进程 `wait`。14 个实例里只有 ubusd 是直接 exec 成被管守护；其余 13 个入口是 `/bin/sh /usr/bin/run*` 脚本，真正服务是孙进程（如 159→214 miniapp、325→342 SoundPlayer、422→545 wpa_supplicant、759→798 SoundRecord、1080→1658 bluetoothd）。脚本在前台跑服务，服务退出→脚本收尾退出→guardian 才感知并约 1 s 后重跑脚本。【确证】（ps 父子链 + 脚本静态）；因此 hciattach 这种经 `bt_init.sh` 自行 daemonize 到 PPID=1 的进程不在 guardian 的 `wait` 视野内。【确证】（ps）/【推断】（daemonize 细节）

## 5. 无 guardian 的进程清单

判定：对 PS_FULL 每行沿 PPID 链上溯到 1，链中无 guardian_run 即「无 guardian」。全量重放见 E-90532ef75125（脚本 E-a011b33ef14c）。

| 类 | PID（PPID） | 祖先链 | 备注 |
|---|---|---|---:|
| rkaiq_3A_server | 411（410）；包装 410（1） | 411→410 sh -c …\|logger→1 | load_3A_server.sh 用 start-stop-daemon 起一次 |
| dbus-daemon --system | 414（1） | 414→1 | uid 1000，CapEff=0（见 L2-04） |
| syslogd | 766（1） | 766→1 | S22syslogd 一次 |
| klogd | 771（1） | 771→1 | S23klogd 一次 |
| dhcpcd（1 主 + 3 代理） | 1025（1）；1026/1027/1028（1025） | 1026/1027/1028→1025→1 | 内部多进程，非 guardian |
| watch_ntpd.sh | 1046（1） | 1046→1 | 自身 shell 循环 |
| dnsmasq | 1172（1） | 1172→1 | S80dnsmasq |
| crond | 1285（1） | 1285→1 | S99crond |
| input-event-daemon | 1403（1） | 1403→1 | S99input-event-daemon（前台） |
| hciattach | 1619（1） | 1619→1 | 由 runBluez→bt_init.sh 调起后 daemonize，不属 guardian 子进程 |

【确证】（ps 行与 PPID 链：E-90532ef75125、E-8670ca50a8d4）；这些入口在 init 脚本里只被 start 一次、无 respawn 包装，退出后**没有**自动重启路径（静态推断）；未做故障注入，不宣称已实测「不恢复」。【推断】。计数：10 类，对应 ps 行 14 行（含 rkaiq 的 sh 包装 410 与 dhcpcd 4 行）。

对照：受 guardian 祖先链覆盖的 41 行 = 14 个 guardian 自身 + 27 个子孙（13 个 run* shell，以及 ubusd、miniapp、SoundPlayer、SoundRecord、CaptureFrame、sysconfig-manager、wpa_supplicant、wifi-manager、ueventmon、input_subsytem_monitor、bluealsa、bluetoothd、bt-manager、ota_mgr 共 14 个后代进程）。hciattach（1619）不在其中。【确证】（E-8670ca50a8d4）

## 6. /tmp/guard_list 与停止语义

- `S01systeminit` 的 `capture_frame_stop`（L726）与 `S50launcher` 的 stop（L884）都会 `echo > /tmp/guard_list`；但 guardian_run 的 6 条 rodata 字符串、全部 176 条指令与导入表都没有 `guard_list`，W0 采集时该文件也不存在（E-7fd51f1bf339）。用途【未知】，不臆测。【确证】（两侧静态）/【未知】（用途）
- **stop 必须自己杀子进程**：S22-app-launcher L828 `killall guardian_run`；S50launcher L885 `kill_services guardian_run`（`killall -9`），随后 L886–L908 逐个 `killall/ kill_services` sysconfig-manager、CaptureFrame、wifi-manager、bt-manager、wpa_supplicant、bluetoothd、bluealsa、input_subsytem_monitor、ueventmon、ota_mgr 等。这与 guardian 无 SIGTERM 转发、不杀子进程的静态语义一致。【确证】（脚本静态）；「killall guardian_run 会留下孤儿」为静态语义推导，未实跑【推断】

## 7. 数字口径（numbers.json 对照）与 Proposal

| 量 | 本卡复算值 | numbers.json 键 / 值 | 结论 |
|---|---:|---|---|
| guardian_run 实例数 | 14 | l2_04_guardian_run_instances = 14 | 一致 |
| 受管入口数（去重 argv[1..]） | 14 | l2_04_guardian_supervised_targets = 14 | 一致 |
| 重启延时 | 1 s（`sleep(1)`，仅 errno!=ECHILD 路径） | l2_04_guardian_restart_delay_s = 1 | 值一致；口径补注见 Proposal |
| 二进制字节数 | 10016 | （无键） | 需新增 |
| .text 字节 / 指令数 | 704 B / 176 条 | （无键） | 需新增 |
| rodata 字符串 | 6 | （无键） | 需新增 |
| ps 行数 / guardian 祖先链行数 | 156 / 41 | （无键） | 需新增 |

Proposal: numbers.json 新增 `l2_02_guardian_binary_bytes` = 10016（source: evidence/L2-02/01_guardian_run_static.txt；method: guardian_run 文件字节数，sha256 见该文件头；与设备 ls 一致）。
Proposal: numbers.json 新增 `l2_02_guardian_text_bytes` = 704、`l2_02_guardian_text_insns` = 176（.text 起址 0xac0、size 704；176 条指令，W0 与 L2-02 两次反汇编逐条一致，E-01e38719482d）。
Proposal: numbers.json 新增 `l2_02_guardian_imported_libc_funcs` = 14（非弱导入 libc 函数：fputs/exit/__libc_start_main/__cxa_finalize/fork/memset/sleep/__stack_chk_fail/sigaction/abort/execvp/wait/__errno_location/fprintf；另有弱符号 __gmon_start__、数据符号 stderr/stdout/__stack_chk_guard、2 个弱 ITM 符号）。
Proposal: numbers.json 新增 `l2_02_guardian_rodata_strings` = 6（0xd98–0xe2c 六条，见 §2.2）。
Proposal: numbers.json 新增 `l2_02_guardian_ps_rows` = 156、`l2_02_guardian_chain_rows` = 41、`l2_02_guardian_non_guarded_service_classes` = 10（PS_FULL 行数；祖先链含 guardian_run 的行数含 14 guardian 自身；无 guardian 服务类计数，对应 ps 行 14；E-90532ef75125）。
Proposal: numbers.json 的 `l2_04_guardian_restart_delay_s` 保持 value=1，建议 note 补口径「仅成功 wait 且 errno!=ECHILD 路径执行 sleep(1)；成功 wait 后若 errno 残留 ECHILD(10) 则跳过 sleep 直接自重载」。本卡未发现数值冲突，无需改 value。

## 8. 未知与边界

- 【未知】状态机恢复分支未实跑：只读窗口未 kill、未故障注入；`fork` 失败、`execvp` 失败、自重载失败、SIGTERM 杀壳等分支只有静态证据（因此 depth=II）。
- 【未知】成功 `wait` 后未清零 errno：是否/多久触发过「残留 ECHILD → 跳过 sleep(1)」快路径，无运行证据，仅代码可见。
- 【未知】`/tmp/guard_list` 用途：两处 init 脚本写入，guardian_run 不引用，快照时不存在。
- 【未知】两条 stdout 消息（无换行、无 fflush）在真实 `/dev/console` 上是否出现；按 libc 缓冲语义推断很可能丢失。
- 【未知】缺目标命令时 ~1 Hz 无限重试、guardian 被 kill 后子进程被 init 收养且无人重启 guardian：均为静态推导，未实跑。
- 【未知】无 guardian 服务（含 hciattach）崩溃后是否确实无恢复：静态脚本推断，无故障注入。
- 【边界】本卡不评估各服务的业务依赖/权限细节（见 L2-04 与 L8 安全桶）；不引用 Tier 0 原始未脱敏件。

## 9. 证据索引（全部 Tier 1，sha256 见 manifest）

| 证据 ID | 文件 | 内容 | 类型 |
|---|---|---|---|
| E-87cbe10e2135 | 01_guardian_run_static.txt | ELF 头/节区/dynsym/dynamic/重定位/PLT 桩、176 条指令注释、调用表、控制流、rodata | replay |
| E-8670ca50a8d4 | 02_runtime_instances.txt | 14 实例、14 直接子进程、逐实例 /proc 详情与计数校验 | replay |
| E-90532ef75125 | 03_no_guardian_services.txt | 156 行 ps 的 guardian 覆盖划分；10 类无 guardian 服务 | replay |
| E-7dbc0c3fc325 | 04_live_probe.txt | W2 只读复核（2026-12-16 02:06:30 CST）：14 实例、sha256、/proc 状态与 fd | recorded |
| E-2a036e73f48d | 05_init_launch_sites.txt | S01systeminit/S22-app-launcher/S50launcher 拉起与 stop 位点摘录 | replay |
| E-01e38719482d | 06_crosscheck.txt | 176/176 指令一致、sha256 一致 | replay |
| E-d6e970868adf | scripts/analyze_guardian.py | 静态分析脚本（capstone） | tool |
| E-86761f2ac89f | scripts/derive_instances.py | 实例重放脚本 | tool |
| E-a011b33ef14c | scripts/derive_noguardian.py | 无 guardian 判定脚本 | tool |
| E-c2587519c2ad | scripts/derive_launchers.py | 拉起位点摘录脚本 | tool |
| E-8db3df876456 | scripts/crosscheck_disasm.py | 交叉校验脚本 | tool |
| E-56a0d97d3d17 | scripts/collect_probe.sh | 只读复核脚本 | tool |

外部引用（W0，均可在 evidence/L2-04/manifest.json 解析）：E-394a18162f72（ps）、E-7750b0a762ef（init 脚本）、E-7fd51f1bf339（ls/sha256/strings）、E-d8a21fe75ea7（W0 反汇编）。

## 10. 复现命令（仓库根，相对路径）

```sh
# 静态：先从快照镜像自取 guardian_run 到本地临时副本（原固件二进制不入库，SPEC §10）
# 校验 sha256 = ed0c397fe3de65bb4c81f889ec1b0d3da58a3aff47f2cdc632ac9e0cf0b5535d，然后：
python evidence/L2-02/scripts/analyze_guardian.py <local-copy-of-guardian_run> > evidence/L2-02/01_guardian_run_static.txt
python evidence/L2-02/scripts/crosscheck_disasm.py > evidence/L2-02/06_crosscheck.txt

# 运行态重放（只读，用 W0 已入库采集）
python evidence/L2-02/scripts/derive_instances.py   > evidence/L2-02/02_runtime_instances.txt
python evidence/L2-02/scripts/derive_noguardian.py  > evidence/L2-02/03_no_guardian_services.txt
python evidence/L2-02/scripts/derive_launchers.py   > evidence/L2-02/05_init_launch_sites.txt

# W2 只读复核（可选；ssh <pen> 为设备只读账号/端口占位）
ssh <pen> "sh -s" < evidence/L2-02/scripts/collect_probe.sh > evidence/L2-02/04_live_probe.txt

# 证据清单（E-id = sha256[:12]）
python evidence/L2-02/scripts/make_manifest.py
```

> 脱敏说明：本文与 evidence/L2-02/ 文本不含完整 SN、密钥、主机名后缀、设备 IP 或本机绝对路径；SN 一律写作 `MEB0…`；设备地址写作 `<pen-ip>`。
