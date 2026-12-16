---
id: L3-02
layer: L3
title: libquickjs · 小程序 QuickJS 引擎
rubric: B
depth: II
status: draft
snapshot: SNAP-2026-12-15
scope: 库/API · libquickjs.so 静态解剖（ELF/导出全表/反向依赖/字节码格式/定制点/安全边界）
owner: w3
reviewer: ""
evidence: evidence/L3-02/manifest.json
unknowns:
  - "深度为 II：未在设备上运行 JS、未调用任何 QJS_/JS_ API；快照导出、MVVM 钩子、模块加载的运行时行为未验证"
  - "/userdata 与 app 安装目录未扫描：应用随包 libjsapi_*.so 是否自带或 dlopen 第二份 QuickJS 未证实"
  - "recovery.img/boot 等其它分区镜像内是否另有 libquickjs 未检查（rootfs_x 与设备 /usr /oem /etc /data 按名只找到 1 份）"
  - "JS_ReadObject 是否已加签名/校验和（本桶仅静态确认 BC_VERSION 与原子表布局；未见校验字符串/函数）"
  - "反向依赖仅覆盖 DT_NEEDED：dlopen/dlsym 方式的使用者无法由动态段发现"
  - "QJS_* 定制函数的精确源码语义（入参/返回值/线程模型）未取得；仅按反汇编与字符串定性"
  - "82 个导出名不在上游 2020-07-05 源码文本中，是供应商新增/改名；二进制内函数体级别的回补补丁无法用此方法排除"
updated_at: 2026-12-15
---

# L3-02 · libquickjs（rubric B 库/API）

> 对象：`usr/lib/libquickjs.so`（rootfs_x 相对路径；设备 `/usr/lib/libquickjs.so`）。SHA-256 `17629d248379edc992dcc6e3a06071186f20b0e244c282ca1fbe9452856d2d01`，952,192 字节。inventory.json、快照解包树与设备只读 `sha256sum` 三方一致。【确证】（`elf_meta.json`、`inventory_keys.json`、`device_probe.txt`；E-e65d3c6a9708、E-766bfeceeb08、E-adfba5ed26e9）
> 深度说明：全部为离线静态解析（pyelftools + capstone 5.0.7）与服务器/设备**只读**扫描；未运行 JS、未调用 API，按 SPEC §2.1 取 **II**。【确证】（`README.md`，E-96bc904483ca）

## 0. 一页结论

- **只有 1 份 libquickjs**：rootfs_x 全量 1,069 个 ELF 的 DT_NEEDED 扫描 + 按名查找，仅 `usr/lib/libquickjs.so`；设备只读 `find /usr /oem /etc /data -name '*quickjs*'` 同样仅 1 条，且 live 进程 pid 222 映射了它。设备上另有 5 个框架 `.js.bin`。【确证】（`revdeps_rootfs.json`、`device_probe.txt`；E-ec2e22cbdfcf、E-adfba5ed26e9）
- ELF：64 位 AArch64 `ET_DYN`，6 个程序头、25 个节，无 `.symtab`/`.debug*`/build-id，SONAME `libquickjs.so`；`.comment` = `GCC: (Buildroot -g2da3584d01) 11.3.0`；有 DT_RPATH（198 字符，已脱敏）；`DT_BIND_NOW`+`FLAGS_1=1`+`PT_GNU_RELRO`（Full RELRO）、`PT_GNU_STACK` RW（NX）。（`elf_meta.json`）【确证】
- 符号：`.dynsym` 482 项，**有名 479，已定义导出 401，未定义导入 78**；401 个已定义全为 `STB_GLOBAL`（`STT_FUNC` 398 + `STT_OBJECT` 3），全部 `STV_DEFAULT`，无 verdef（未做符号版本化）。导出面含大量引擎内部函数（`js_malloc`、`dbuf_write`、`JS_GetPropertyInternal` 等）。【确证】（`verify_report.json`、`exports_defined.tsv`；E-cffb0d02ff51、E-07a6ddaa50a5）
- 来源：**Bellard QuickJS 2020-07-05**（`.rodata` 版本串 `QuickJS memory usage -- 2020-07-05 version, %d-bit, malloc limit: %ld` @0xc7290）；`BC_VERSION=1` 且含 `bigint is not supported` → **CONFIG_BIGNUM 未开**。【确证】（`key_strings.json`、`strings_rodata_all.txt`；E-f7fd6968b022、E-451673727459）
- 定制：**41 个 `QJS_*` + 2 个 `QJSMVVM*`** 导出；与上游 2020-07-05 源码（固定提交 8900766）逐名比对，401 个导出中 319 个存在、**82 个不存在**（QJS_* 41、QJSMVVM* 2、McHash*/mc_* 18、SS*/_write*/escape* 14、Adp* 2、prof* 2、其它 JS* 3）。【确证/推断】（`upstream_diff.json`、`exports_grouped.tsv`；E-f08f4590e5a9、E-e4d7873163a6）
- 反向依赖：**7 个 DT_NEEDED 直接消费者**（rootfs_x）。导入 libquickjs 符号数：`libfalcon.so` 90、`libjsapi_proxy.so` 73、`libjsapi_export_core.so` 18、`libjsapi_export.so` 20；`libyddal_business(.core).so` 与 `usr/bin/miniapp` 为 0（仅传递依赖）。【确证】（`revdeps_rootfs.json`、`consumer_imports.json`；E-ec2e22cbdfcf、E-c7792d7c1c50）
- 关键链：`JS_NewRuntime` → `jquick_mutex_create` + `JS_NewRuntime2`；`JS_NewContext` → `JS_NewContextRaw` + 10 个 `JS_AddIntrinsic*`（含 `JS_AddIntrinsicEval`）；`JS_Eval` 经 `ctx+0x1b0` 的 eval_internal 分派（未注册才抛 `eval is not supported` @0xc7c90，本构建默认已注册）；`QJS_CompileScript` 拼 `(function CompiledFunc(...) {...})` 再走 eval_internal；`QJS_ImportModule` 走 `JS_SetModuleLoaderFunc` 存入的 loader（rt+0x138）后 `JS_EvalFunction`。【确证】（`callgraph_keyfuncs.txt`、`disasm_excerpts.txt`；E-1f957f40c26a、E-f590b7139960）
- 字节码：`JS_ReadObject` 首字节必须 =1（BC_VERSION），否则 `invalid version (%d expected=%d)` @0xc9cb8；随后是 **leb128 原子数 + 原子串表**（长度编码 `(len<<1)|wide`），再是对象区。5 个框架 `.js.bin` 全部以 `01` 开头、原子表可完整解析（110/974/101/234/7 个原子）；抽查的 3 个（util/events/qjs-dbus）对象区首字节为 `0x0f`=BC_TAG_MODULE。【确证】（`disasm_excerpts.txt`、`jsbin_parse.json`；E-f590b7139960、E-1520b7c6d0e1）
- 安全观察：无符号隐藏（401 个内部符号全导出）；字节码头静态只看到版本字节，未见签名/校验；`miniapp_cli` 帮助串暴露 `memoryUsage/memoryUsageGC/dumpMemory`（dump 到 `/tmp/httpdump.snapshot`，V8 风格堆快照 JSON），CLI 自身不链接 libquickjs，经 `/var/run/miniapp-dbg.socket` 触发。【确证/推断】（`strings_rodata_all.txt`、`consumer_imports.json`、`miniapp_cli` 字符串；见 §10）

## 1. 对象、份数与“版本差异”

### 1.1 份数（rootfs_x + 设备只读）

| 检查 | 结果 | 置信 | 证据 |
|---|---|---|---|
| inventory.json 名字含 quickjs | 仅 `usr/lib/libquickjs.so`（952,192 B，sha 17629d24…） | 【确证】 | `inventory_keys.json` |
| rootfs_x 全量 ELF（1,069 个）DT_NEEDED 含 quickjs | 消费者 7 个（见 §5）；名字含 quickjs 的文件 1 个 | 【确证】 | `revdeps_rootfs.json` |
| rootfs_x 嵌入串扫描（`QuickJS memory usage`/`libquickjs.so`/`QJS_CompileScript`） | `QuickJS memory usage` 命中 2 个文件：libquickjs.so 与 `usr/bin/miniapp_cli`（18,320 B 的帮助串）；`QJS_CompileScript` 命中 libquickjs + libfalcon；`QJS_RunSnapshot` 仅 libquickjs | 【确证】 | 快照扫描（见 `revdeps_rootfs.json` 的 `elf_count` 同脚本方法） |
| `libjsapi*` 系列命名文件 | 3 个：`libjsapi_export_core.so`、`libjsapi_export.so`、`libjsapi_proxy.so`（无 app 随包 libjsapi_* 落 rootfs） | 【确证】 | 服务器扫描（§5） |
| 设备只读 | `sha256sum` 一致；`find … *quickjs*` 仅 `/usr/lib/libquickjs.so`；`/proc/222/maps` 映射；5 个 `.js.bin` | 【确证】 | `device_probe.txt` |
| 第二版本 / recovery / userdata | 未发现第二份；recovery 与 /userdata 未扫描 | 【未知】 | 见 unknowns |

- 结论：本快照内 **不存在多份/多版本 libquickjs.so**；无 SONAME 版本后缀（`libquickjs.so`，无数字 ABI 后缀）。【确证】
- `usr/bin/miniapp_cli` 不是引擎副本：18,320 B，DT_NEEDED 仅 libstdc++/libm/libgcc_s/libc/ld-linux，不链接 libquickjs，只有 `memoryUsage`/`memoryUsageGC`/`dumpMemory` 等帮助串提到 QuickJS（走 `/var/run/miniapp-dbg.socket`）。【确证/推断】（`consumer_imports.json` 中 miniapp_cli 导入数 0；帮助串见 §10）

### 1.2 版本标识

| 项 | 值 | 置信 |
|---|---|---|
| 引擎自称 | `QuickJS memory usage -- 2020-07-05 version, %d-bit, malloc limit: %ld`（.rodata 0xc7290） | 【确证】 |
| 字节码版本 | `BC_VERSION=1`（`JS_ReadObject` 首字节比较 `cmp w2,#1`；错误串 @0xc9cb8） | 【确证】 |
| BIGNUM | 关：`bigint is not supported` @0xc7b18；`JS_NewBigInt64` 仅 12 B 抛错桩；无 `JS_AddIntrinsicBigInt/BigFloat/BigDecimal` 导出 | 【确证/推断】 |
| 编译器 | `GCC: (Buildroot -g2da3584d01) 11.3.0`（.comment 37 B） | 【确证】 |
| 上游比对 | Bellard quickjs 提交 `89007660998db0ee55f0ab3b34bb1a84f86fd3c4`（2020-07-05）6 个源文件；401 导出中 319 个标识符存在、82 个不存在 | 【确证/推断】 |

- 判定 `CONFIG_BIGNUM` 关闭的依据是三处一致：版本串无 `BigNum ` 前缀、`BC_VERSION=1`（上游定义 `CONFIG_BIGNUM → BC_BASE_VERSION 2`）、`bigint is not supported` 串存在。【确证】（上游源码为固定提交，哈希见 `upstream_diff.json`）
- 说明：`bf_*/bfdec_*/mp_*` 等 libbf 符号仍导出（61/19/19 个），但不代表启用了 JS BigInt 语义（上游非 BIGNUM 构建也会编入 libbf 相关代码）。【推断】
- **版本差异**：盘上只有这一个版本，无法做“新旧两版”直接 diff；差异结论来自与上游固定提交源码的标识符对比。【确证/推断】

## 2. ELF 元数据与哈希

| 项 | 值 | 置信 |
|---|---|---|
| SHA-256 / 大小 | `17629d248379edc992dcc6e3a06071186f20b0e244c282ca1fbe9452856d2d01` / 952,192 B | 【确证】 |
| 类型 | 64 位小端 `ET_DYN`、`EM_AARCH64`、entry 0、flags 0 | 【确证】 |
| 程序头 / 节 | 6 个 phdr / 25 个节 | 【确证】 |
| 调试 | 无 `.symtab`、无 `.debug*`、无 `.note.gnu.build-id` | 【确证】 |
| SONAME | `libquickjs.so` | 【确证】 |
| DT_NEEDED | 5 项：libJQuickBase.so、libyddal_base_log.so、libydhal_logging.so、libc.so.6、ld-linux-aarch64.so.1 | 【确证】 |
| 路径 | 有 DT_RPATH（198 字符，构建路径已脱敏：仅记长度+sha 前 12）；无 RUNPATH | 【确证】 |
| 加固 | `DT_BIND_NOW`、`FLAGS_1=1`、`PT_GNU_RELRO`（覆盖 0xf2868+0x5798）；`PT_GNU_STACK` RW 无 X；导入 `__stack_chk_fail/__stack_chk_guard/__memcpy_chk` | 【确证】 |
| 符号版本需求 | libc.so.6、ld-linux-aarch64.so.1：仅 GLIBC_2.17 | 【确证】 |
| verdef | 无（导出符号无版本节点） | 【确证】 |

关键节（`elf_meta.json`）：【确证】

| 节 | 地址 | 大小 |
|---|---|---|
| .dynsym | 0x19b0 | 11,568 |
| .dynstr | 0x46e0 | 7,108 |
| .rela.dyn | 0x66a8 | 32,976（1,374 条） |
| .rela.plt | 0xe778 | 7,824（326 条） |
| .plt | 0x10620 | 5,248 |
| .text | 0x11aa0 | 702,512 |
| .rodata | 0xbd2f0 | 64,488 |
| .data.rel.ro | 0xf2880 | 19,072 |
| .dynamic | 0xf7300 | 592 |
| .bss | 0xf8048 | 24 |

## 3. NEEDED 与依赖解析

`DT_NEEDED` 5 项（`elf_meta.json`）：【确证】

| 类别 | 条目 |
|---|---|
| 厂商运行时 | libJQuickBase.so、libyddal_base_log.so、libydhal_logging.so |
| 系统 | libc.so.6、ld-linux-aarch64.so.1 |

- 78 个未定义导入（`imports.tsv`）：**9 个 `jquick_*`**（mutex_create/lock/unlock、condition_create/destroy/signal/wait/wait_with_timeout、get_current_time）全部由 `libJQuickBase.so`（263 个已定义有名符号）定义；其余为 libc/libm 的数学、内存、字符串、stdio 与 4 个弱 CRT 符号（`_ITM_*`、`__gmon_start__`、`__cxa_finalize`）。【确证】（`imports.tsv`、`jquickbase_check.json`；E-d17138306777、E-003c81595b3e）
- libJQuickBase 自身不依赖 libquickjs（NEEDED：日志 2 + libstdc++/libm/libgcc_s/libc/ld）。【确证】（`jquickbase_check.json`）
- 观察：`libyddal_base_log.so` 与 `libydhal_logging.so` 在 DT_NEEDED 中，但 78 个未定义符号里没有可归到日志库的符号；可能为构建脚本默认追加或经 libJQuickBase 传递，未能静态定位调用点。【推断】

## 4. 导出符号全表 / 分组全表

口径（`verify_report.json`）：【确证】

- `.dynsym` 共 482 项 → 有名 **479**（idx 3…481 共 479 个；idx 0–2 为空项），其中**已定义 401**、**未定义导入 78**。
- 已定义 401：`STB_GLOBAL` 401；`STT_FUNC` 398、`STT_OBJECT` 3（`lre_id_start_table_ascii`、`lre_id_continue_table_ascii`、`mp_pow_dec`）。`STV_DEFAULT` 479/479。
- 未定义 78：`STT_FUNC` 43、`STT_NOTYPE` 32（数学函数多为 NOTYPE）、`STT_OBJECT` 3（stdout/stderr/__stack_chk_guard）。
- 全表：`exports_defined.tsv`（401 行，E-07a6ddaa50a5）、`dynsym_named.tsv`（479 行，E-3e97839c5066）、`imports.tsv`（78 行，E-d17138306777）。`js_prefix` 按名字 `JS_` 前缀计 161 个。

分组全表（`exports_grouped.tsv` 含组内符号名单，E-e4d7873163a6）：【确证】

| 分组 | 符号数 | 备注 |
|---|---|---|
| JS_*（含 __JS_FreeValue/__JS_FreeValueRT） | 163 | 公共/internal 引擎 API：JS_NewRuntime/NewContext/Eval/ReadObject/WriteObject2/Call/CallConstructor/…（含未公开但导出的 `JS_SetPropertyInternal`、`JS_GetPropertyInternal`、`JS_ToStringInternal`、`JS_EvalObject`） |
| QJS_*（vendor） | 41 | 全部为上游源码中不存在的名字，清单见下 |
| QJSMVVM*（vendor 调试串） | 2 | `QJSMVVMActionToStr`、`QJSMVVMTypeToStr` |
| bf_* / bfdec_* / mp_*（libbf） | 61 / 19 / 19 | 多精度算术符号，即使 BIGNUM 关闭也导出 |
| lre_* / cr_*（libregexp） | 22 | 正则编译/执行/捕获 |
| unicode_*（libunicode） | 6 | 大小写/规范化/脚本属性 |
| cutils | 15 | dbuf_*、rqsort、pstrcpy/pstrcat、strstart、has_suffix |
| js_*（引擎内部） | 16 | js_malloc/js_free/js_realloc/js_strdup/js_parse_error 等 |
| McHash*/mc_*（vendor） | 18 | McHash_New/Add/Search/Remove/Clone…、McStrHash、McBinHash、mc_utf16_to_utf8 |
| heap-snapshot/profiler helpers（vendor） | 13 | SSAppend*/SS Calc/_SS*、_writeStrings/Nodes/EdgesData、get_js_prof_funcs、qjs_addr_id_bin_search、qjs_dump_error（js_init_module_prof 计入 js_* 16） |
| Adp*（vendor） | 2 | `AdpMallocZ`、`AdpStrdup` |
| custom string helpers（vendor） | 4 | JSStringToCStr、JSStringToCStrUtf8、doNotEscapeUtf16、doNotEscapeUtf8（JS_DumpMemoryUsageForDbuf 计入上面 JS_* 163） |
| 合计 | 401 | |

`QJS_*` 与 `QJSMVVM*` 全名单（43 个；地址/size 见 `exports_defined.tsv`）：【确证】

```
QJS_CleanObjectMVVMFlag QJS_CompileScript QJS_DumpAtomsOfCtx QJS_DumpClassArray
QJS_DumpGCObjectOfCtx QJS_DumpMemoryUsageOfCtx QJS_DumpSnapshot QJS_FreeModuleDef
QJS_GetABByteLength QJS_GetABOrABViewDataLen QJS_GetId QJS_GetJSClassId
QJS_GetJSClassIdName QJS_GetMVVMHook QJS_GetObjectMVVMFlag QJS_GetStack
QJS_ImportModule QJS_IsABOrABView QJS_IsArrayBuffer QJS_IsDataView QJS_IsSameValue
QJS_IsTypedArray QJS_MarkContext QJS_NewUint32ArrayLen QJS_NewUint8Array
QJS_NewUint8Array1 QJS_NewUint8Array2 QJS_NewUint8ArrayLen QJS_PauseAllMVVMHooks
QJS_PauseMVVMGetHook QJS_ResetAllMVVMHooks QJS_ResetMVVMGetHook QJS_RunSnapshot
QJS_SSFree QJS_SSGetError QJS_SSGetRt QJS_SSInit QJS_SetMVVMHook QJS_SetModuleName
QJS_SetObjectMVVMFlag QJS_prof_DumpMemoryUsageOfCtx
QJSMVVMActionToStr QJSMVVMTypeToStr
```

- 位于 `QJS_CleanObjectMVVMFlag…QJS_prof_DumpMemoryUsageOfCtx` 之间的是 41 个 `QJS_*`（含 MVVM 9 个、模块 3 个、AB/TypedArray 8 个、快照/剖析 12 个、编译/栈/标识等 9 个）。【确证】
- 风险提示：引擎内部函数（`js_malloc`、`dbuf_write`、`JS_GetPropertyInternal` 等）全部以 `STV_DEFAULT` 导出，可被任意已加载对象调用或符号介入（interposition）。【确证】

## 5. 反向依赖（rubric B 关键项）

方法：rootfs_x 全部 1,069 个 ELF 读取 `PT_DYNAMIC`，`DT_NEEDED` 含 `quickjs` 者入选；再在服务器端对每个消费者求 `UNDEF ∩ libquickjs 401 个已定义导出`。结果文件 `revdeps_rootfs.json`（E-ec2e22cbdfcf）、`consumer_imports.json`（E-c7792d7c1c50）。【确证】

| 消费者（rootfs 相对路径） | 大小 | SHA-256 | 导入 libquickjs 符号数 | 置信 |
|---|---|---|---|---|
| usr/lib/libfalcon.so | 10,559,696 | 96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5 | 90 | 【确证】 |
| usr/lib/libjsapi_proxy.so | 657,304 | 9dc7acc15e02a34f1b5a442d3cd80e9cc9aaed9f5220dde28f969f4a1054efb4 | 73 | 【确证】 |
| etc/miniapp/jsapis/libjsapi_export_core.so | 1,210,280 | 88ed844a911d7c0b318808fb6109fd8159563ebfba36978ecab678167c572535 | 18 | 【确证】 |
| oem/secondary/etc/miniapp/jsapis/libjsapi_export.so | 575,416 | ad52c12f83c15a077e3f2521432b0d11d41aed4c2c78d2c008f24ca43cc7a4fb | 20 | 【确证】 |
| oem/YoudaoDictPen/output/libs/libyddal_business_core.so | 1,716,232 | c49e2c065bb51b449f69892e0da0b64cdfa613b7f4093216de48e2d2886f7983 | 0 | 【确证】 |
| oem/YoudaoDictPen/output/libs/libyddal_business.so | 2,026,552 | ea4f9da4ece70c23d3bc8a5b49ee04399d853bf35f0378b40c9670e82dcb8de7 | 0 | 【确证】 |
| usr/bin/miniapp | 6,032 | 79127860d5c0db7a7b58414cc3300773e23f347a57e3ad03c868eafbafd8961e | 0 | 【确证】 |

要点：【确证/推断】

- `libfalcon.so`（L3-01）：`DT_NEEDED` 直接含 libquickjs，导入 **90** 个符号，覆盖 `JS_NewRuntime`、`JS_NewContext`、`JS_FreeRuntime`、`JS_FreeContext`、`JS_Eval`、`JS_ReadObject`、`JS_EvalFunction`、`JS_ResolveModule`、`JS_SetModuleLoaderFunc`、`JS_ExecutePendingJob`、`JS_Call`、`JS_CallConstructor`、`JS_GetTypedArrayBuffer`、`JS_MarkValue`，以及 vendor 扩展 `QJS_CompileScript`、`QJS_ImportModule`、`QJS_SetModuleName`、`QJS_FreeModuleDef`、`QJS_DumpSnapshot`、`QJS_SetMVVMHook`、`QJS_GetMVVMHook`、`QJS_SetObjectMVVMFlag`、`QJS_CleanObjectMVVMFlag`、`QJS_IsSameValue`、`QJS_prof_DumpMemoryUsageOfCtx`、`qjs_dump_error`、`dbuf_init/dbuf_write/dbuf_free`、`js_free`。与 L3-01 §5 记录的 `evalJSModule → JS_ReadObject / JS_Eval` 调用点一致；`JS_Eval` 实际分派到 `ctx->eval_internal`（见 §7）。【确证】
- **措辞更正（跨桶）**：L3-01 §0 写「自带 QuickJS 运行时」，其 §3 又写「把 QuickJS 作为外部依赖」；本桶实测定性为**动态依赖 libquickjs.so（DT_NEEDED）并导入 90 个符号，不是内嵌**。建议登记 conflicts（见 §12 Proposal）。【确证】
- `libjsapi_proxy.so`（73）：JS API 代理层的 JS 值/对象/类/ArrayBuffer/异常/模块基础 API（`JS_NewCFunctionData`、`JS_NewClass`、`JS_NewPromiseCapability`、`JS_ReadObject`、`JS_Eval`、`QJS_MarkContext` 等）；是系统级 JSAPI 的公共底座。【确证】
- `libjsapi_export_core.so`（18）与 `libjsapi_export.so`（20）：只用模块导出与值转换 API——`JS_NewCModule`、`JS_SetModuleExport`、`JS_AddModuleExport`、`JS_NewAtom`、`JS_FreeAtom`、`JS_NewString(Len)`、`JS_NewObject`、`JS_GetArrayBuffer`、`JS_ToBool/ToInt32/ToInt64/ToFloat64/ToCStringLen2`、`JS_SetPropertyStr`、`JS_GetPropertyStr`、`JS_ThrowTypeError`、`__JS_FreeValue` 等，用于把原生对象注册进引擎。【确证】
- `libyddal_business(.core).so`、`miniapp` 的 0 表示它们不在自身符号表直接引用 libquickjs（业务层经 libfalcon/libjsapi_* 间接使用）；`libyddal_business_core.so` 的 DT_NEEDED 含 libquickjs，属链接期依赖但无直接导入。【确证/推断】
- 覆盖限制：仅 rootfs_x；`/userdata` 与 app 安装目录（含随包 `libjsapi_*.so`）未扫；`dlopen` 使用者不可见 → 见 unknowns。【未知】

## 6. 关键调用链（静态反汇编）

均为 AArch64 指令级解码（`callgraph_keyfuncs.txt` E-1f957f40c26a、`disasm_excerpts.txt` E-f590b7139960、`refs_keyfuncs.json` E-a2924a418130）。PLT 目标已用 `.rela.plt` 解析（326 条）。

### 6.1 运行时与上下文

- `JS_NewRuntime` @0xb9670 / 44 B：`bl jquick_mutex_create`（经 PLT → GOT 0xf7ed0）→ 返回值存 `.bss` 0xf8050（模块级全局锁句柄）；随后尾调用 `JS_NewRuntime2(&静态 malloc 函数表 @0xf65c0, NULL)`。【确证】（函数调用/地址为指令级事实；“全局锁”语义为推断）
- `JS_NewRuntime2` @0xb9300 / 880 B：内部调 `js_malloc_rt/js_mallocz_rt/js_free_rt`、`memset/memcpy/strlen`、`_SSInitRt`，错误路径 `JS_FreeRuntime`；`JS_FreeRuntime` @0xb8d20 / 1,500 B 调 `JS_FreeContext`、`JS_RunGC`、`_SSFreeRt`、`__JS_FreeValueRT`、`js_free_rt`，并输出 `free JSContext(%d) %p` 等调试串。【确证】
- `JS_NewContext` @0xb7d50 / 116 B → `JS_NewContextRaw` + **10 个内建**：BaseObjects、Date、Eval、JSON、MapSet、Promise、Proxy、RegExp、StringNormalize、TypedArrays。【确证】
- `JS_AddIntrinsicEval` @0xb32d0 / 16 B：`str x1,[x0,#0x1b0]`（把 `JS_EvalInternal` 指针写入 ctx+0x1b0）。【确证】
- `QJS_GetStack` @0xbc6a0 / 284 B：以 `Error` 构造器 + 取 `stack` 属性生成栈字符串（字符串 `Error`、`stack`）。【确证】

### 6.2 源码求值路径

- `JS_Eval` @0x652e0 / 64 B：`ldr x9,[x0,#0x1b0]; cbz → 抛 TypeError(`eval is not supported`, 0xc7c90)`；非空则 `br x9` 调 eval_internal(ctx, global_obj, input, len, filename, eval_flags, -1)。`JS_NewContext` 已调 `JS_AddIntrinsicEval`，故标准上下文里 eval 可用（不是被阉割的构建）。与上游 2020-07-05 同构（上游 quickjs.c 33113/48079）。【确证】
- `QJS_CompileScript` @0xbc430 / 604 B（自定义）：dbuf 拼串——先 `'('`（0x28），再 `function`(0xc9350)、` CompiledFunc(`(0xca310)、按可选参数表以 `','` 连接、`) {`(0xca320)、函数体、`})`(0xca328) → 形如 `(function CompiledFunc(<params>) {<body>})`；若 ctx+0x1b0 为空抛 `eval is not supported`，否则经它求值并返回结果（函数对象）。【确证】（字符串/指令级）
- `JS_EvalFunction` @0x6b150 / 488 B：仅接受 bytecode 函数/模块值，否则 `bytecode function expected`(0xc83f0)；调用后 `__JS_FreeValue`。【确证】
- `JS_ExecutePendingJob` @0x34e70 / 340 B：作业队列泵，调 `__JS_FreeValue`、`js_free`。【确证】

### 6.3 字节码路径

- `JS_ReadObject` @0xb6f90 / 764 B：读 `buf[0]` 必须 =1，否则 `JS_ThrowSyntaxError("invalid version (%d expected=%d)")`（0xc9cb8）；随后 leb128 读原子数（乘 4 分配 `idx_to_atom`）、读原子串表；越界错误串 `read after the end of the buffer`(0xc8120)；出错释放已建原子（`JS_FreeAtom`）。【确证】
- `JS_WriteObject` @0x79f60 / 12 B → `JS_WriteObject2` @0x79b60 / 1,016 B（dbuf_put/dbuf_putc/dbuf_realloc/memmove/dbuf_init2）——与上游 `JS_WriteObject` 包装 `JS_WriteObject2` 同构（上游把原子表移动到写出缓冲前端）。【确证/推断】
- `JS_ReadObject` 与 `JS_WriteObject2` 都没有版本号以外的头部字段（无魔数、无长度、无校验和、无签名）——这是上游格式；本桶未发现改动迹象。【确证/推断】

### 6.4 模块加载路径

- `JS_SetModuleLoaderFunc` @0x3b550 / 12 B：三个指针存 `[x0+0x138]`（x1/x2）与 `[x0+0x148]`（x3）——与上游签名 `JS_SetModuleLoaderFunc(JSRuntime *, normalize, loader, opaque)` 一致。【确证】
- `JS_ResolveModule` @0x96c60 / 272 B；`JS_DetectModule` @0x3b4b0 / 156 B；`JS_SetModuleExport(List)`/`JS_AddModuleExport(List)`/`JS_NewCModule` 均导出。【确证】（`exports_defined.tsv`）
- `QJS_ImportModule` @0xbcd00 / 564 B（自定义）：`ctx->rt = [ctx+0x18]`；读 loader `[rt+0x138]`（空则走 . 相对路径/其它分支，最终失败串 `QJS_ImportModule could not load module '%s'` @0xca380）；调用 loader 后 `JS_ResolveModule` 路径、最后 `JS_EvalFunction`；失败调 `JS_GetException`/`JS_ThrowReferenceError`。【确证】（调用目标与字符串；精确入参语义【推断】）
- `QJS_SetModuleName` @0x3b570 / 104 B：改写 `JSModuleDef.module_name`（偏移 +4）：已有则 `JS_FreeAtom`，再 `JS_DupAtom/JS_NewAtomLen` 写入新原子。【确证】（指令级）；与 L3-01 记录的 `evalJSModule → QJS_SetModuleName → JS_ResolveModule → QJS_FreeModuleDef` 顺序吻合。【确证】

## 7. 字节码数据格式（.js.bin）

来源：`disasm_excerpts.txt`（E-f590b7139960）+ `jsbin_parse.json`（E-1520b7c6d0e1）+ 上游 2020-07-05 `JS_WriteObjectAtoms/JS_ReadObjectAtoms`（哈希见 `upstream_diff.json`）。

- 布局（本桶静态核实头两段）：`[0]` BC_VERSION（必须 =1）→ leb128 原子数 → 原子串表（每串：leb128 `(len<<1)|is_wide` 后跟 len 个 UTF-8 字节或 len 个 UTF-16LE 码元）→ 对象区（首字节为 BCTag）。【确证】
  - 标签值：`BC_TAG_MODULE=15(0x0f)`、`BC_TAG_FUNCTION_BYTECODE=14(0x0e)`（上游枚举 1…21，见 `upstream_diff.json` 所钉提交）。
- 框架 `.js.bin`（`/etc/miniapp/resources/framework/`）实测：【确证】

| 文件（相对 /etc/miniapp/resources/framework/） | 大小 | SHA-256 | 首字节 | 原子数 | 原子表止偏移 | 对象区首字节 |
|---|---|---|---|---|---|---|
| jsfm-nvue.js.bin | 60,023 | 2a1ed2dc7696c4c6820cf493d7e17ea770d6637482bfeac87446a598302a6586 | 0x01 | 974 | 10,733 | 未抽查 |
| qjs-dbus.js.bin | 14,452 | 44c6e17ffac3e77ecbfb786d55f3541df09ff49d4ec7c48d598d10066d3260ab | 0x01 | 234 | 2,725 | 0x0f（MODULE） |
| events.js.bin | 6,230 | ccacc2806cba9e8f1014f9141266ac2c09d5d27b6d321143f6366f245ff47eb1 | 0x01 | 110 | 1,415 | 0x0f（MODULE） |
| jsfm-service.js.bin | 4,991 | c9a23ebff23c88cfed4f0e73dbb031b428e009a6e493fd611262e974e0973a7c | 0x01 | 101 | 1,173 | 未抽查 |
| util.js.bin | 219 | 0424f2f849787c0c44ca2a48bd0965947c270d437e9a2c4103852e8197a8b479 | 0x01 | 7 | 53 | 0x0f（MODULE） |

- 5 个文件的 version/原子数/原子串表全部完整解析（无剩余字节错位）；抽查 3 个（util/events/qjs-dbus）的对象区首字节均为 `0x0f`，jsfm-nvue/jsfm-service 对象区未再解析；原子表前几项直接给出模块自名与依赖（如 `qjs-dbus.js` → `dbus`、`util`、`events`、`_dbus`…；`events.js` 原子含 Node 风格事件名/错误串）。【确证】
- 这些是**明文可读的原子表 + 二进制字节码**：`strings` 即可读到模块名与标识符，但函数体已编译为字节码（如 `qjs-dbus.js.bin` 的 `_dbus`/`DBus`/`ServiceInterface` 等）。【确证】
- 口径区分：numbers.json `app_8001735023580768_js_bin`=39 是**单个应用包内**模块数（W0 L5-24 口径），与本卡 **rootfs 框架级 5 个** 不同作用域，不冲突。【确证】

## 8. 定制点清单（相对上游 2020-07-05）

| # | 定制点 | 证据 | 置信 |
|---|---|---|---|
| 1 | **43 个 `QJS_*/QJSMVVM*` 导出**（41+2）；另有 39 个非 QJS 前缀的导出名不在上游源码（McHash* 18、SS*/_write*/escape* 14、Adp* 2、prof* 2、其它 3）→ 共 82/401 | `upstream_diff.json`、`exports_grouped.tsv` | 【确证/推断】 |
| 2 | **源码编译包装 `QJS_CompileScript`**：把函数体包成 `(function CompiledFunc(params){body})` 求值（上游无此 API）；上游 `JS_Eval` 仍保留 | `disasm_excerpts.txt` §QJS_CompileScript、`refs_keyfuncs.json` | 【确证】 |
| 3 | **模块装载辅助 `QJS_ImportModule` / `QJS_SetModuleName` / `QJS_FreeModuleDef`**：在 loader/normalize 之上做 import 与模块名改写；错误串 `QJS_ImportModule could not load module '%s'` | `callgraph_keyfuncs.txt`、`refs_keyfuncs.json` | 【确证】 |
| 4 | **MVVM 观察钩子**：9 个 `QJS_*MVVM*` API（Set/Get/Pause/Reset/All、ObjectMVVMFlag Get/Set/Clean）+ 2 个字符串化；rodata 有 13 个 `QJS_MVVM_ACTION_*|PROP_*|ARRAY_*` 动作名（GCCOLLECT/GET/SET/ARRAY/SETTER/DEL…） | `exports_grouped.tsv`、`refs_keyfuncs.json`（QJS_* 字符串）、`strings_rodata_all.txt` | 【确证】（用途定性【推断】） |
| 5 | **V8 兼容堆快照序列化器**（非 VM 镜像）：`QJS_DumpSnapshot`→`JS_RunGC`→`QJS_SSInit`→`QJS_RunSnapshot`→`_writeStringsData/_writeNodesData/_writeEdgesData`；输出 `"snapshot": {"node_fields":[...],"edge_fields":[...]}`（V8 heap snapshot schema）；进度串 `dumpSnapshot progress %d/100`；耗时采样调 `jquick_get_current_time`(17 处) | `callgraph_keyfuncs.txt`、`refs_keyfuncs.json`(QJS_RunSnapshot/QJS_DumpSnapshot) | 【确证】 |
| 6 | **内存剖析钩子**：`QJS_prof_DumpMemoryUsageOfCtx`（4 B，到 `QJS_DumpMemoryUsageOfCtx` 的跳板）、`js_init_module_prof`、`get_js_prof_funcs`；`QJS_DumpAtomsOfCtx`/`QJS_DumpGCObjectOfCtx`/`QJS_DumpClassArray`/`QJS_GetId` 等调试导出 | `exports_defined.tsv`、`callgraph_keyfuncs.txt` | 【确证】 |
| 7 | **自定义哈希/字符串/分配辅助**：McHash_*（New/Add/Search/Remove/Clone/Clear…）、mc_utf16_to_utf8、McStrHash/McBinHash、JSStringToCStr/Utf8、doNotEscapeUtf16/Utf8、AdpMallocZ/AdpStrdup（后者仅 8 B 跳板） | `exports_grouped.tsv`、`exports_defined.tsv` | 【确证】 |
| 8 | **TypedArray/ArrayBuffer 便利 API**：QJS_IsABOrABView/IsArrayBuffer/IsDataView/IsTypedArray、QJS_GetABOrABViewDataLen/GetABByteLength、QJS_NewUint8Array{,1,2,Len}/NewUint32ArrayLen、QJS_IsSameValue、QJS_MarkContext | `exports_defined.tsv` | 【确证】 |
| 9 | **线程/时间基座外置**：230 个外部符号里 9 个 jquick_*（mutex/condition/time）来自 libJQuickBase；JS_NewRuntime 创建模块级 mutex | `imports.tsv`、`jquickbase_check.json`、`disasm_excerpts.txt` | 【确证】 |
| 10 | 字节码/模块格式本身 **未见改动**：BC_VERSION=1、原子表在前、对象区 BC_TAG_MODULE 与上游一致；js.bin 实测吻合 | §7 | 【确证】 |
| 11 | 回补补丁（bignore 修复、边界检查）**无法排除**；只做了源码标识符级对比 | `upstream_diff.json` 的 method 注记 | 【未知】 |

## 9. 安全边界与观察（静态）

- **无沙箱**：libquickjs 只是引擎，执行权限=宿主进程（小程序宿主为 miniapp/libfalcon 体系）；本库不含 seccomp/namespace/权限降级逻辑（导出表与字符串未见）。【推断】
- **全导出 + 无版本脚本**：401 个已定义符号全部 `STV_DEFAULT`/`STB_GLOBAL`，包含内部函数；任何加载 libquickjs 的进程可调用内部符号，且存在符号介入面（`js_malloc`、`JS_GetPropertyInternal` 等可被外部定义抢占）。【确证】
- **字节码信任边界**：`JS_ReadObject` 只校验 version 字节；未发现魔数/校验和/签名校验或 `JS_READ_OBJ_BYTECODE` 之外的来源白名单（该 flags 由调用方传入）。`libfalcon.so` 与 `libjsapi_proxy.so` 均导入 `JS_ReadObject` → 二者能以字节码方式加载模块。可写文件者（/etc/miniapp/resources/framework/*.js.bin 或应用包内 js.bin）理论上可注入本机代码；具体目录权限未测。【推断/未知】
- **源码求值未被禁用**：`JS_Eval` 在本构建中可用（`JS_NewContext` 已注册 eval_internal）；`eval is not supported` 只是未注册时的兜底，不构成缓解。【确证】
- **内存/栈限制由调用方决定**：`JS_SetMemoryLimit`、`JS_SetMaxStackSize`、`JS_SetGCThreshold`、`JS_SetInterruptHandler` 均导出（size 8–16 B 的 setter）；libfalcon 是否调用/取何值未在本桶验证（L3-01 未列）→ 资源上限未知。【确证（API 存在）/未知（取值）】
- **调试面**：`usr/bin/miniapp_cli`（18,320 B）帮助串列出 `memoryUsage`/`memoryUsageGC`/`dumpMemory`（"dump QuickJS memory to /tmp/httpdump.snapshot"）等命令；其不链接 libquickjs，而是连 `/var/run/miniapp-dbg.socket`（本机 Unix socket）转发给运行中的 miniapp 进程。`QJS_DumpSnapshot` 生成的 V8 堆快照 JSON 含 `strings`（JS 堆内字符串/原子），可包含小程序运行数据 → 落盘到 `/tmp`；socket 权限、/tmp 快照权限与是否自动清理未测。【确证（字符串）/未知（权限与运行行为）】
- **二进制加固**：Full RELRO + NX stack + stack canary + `__memcpy_chk`（FORTIFY 迹象）；无 build-id（不影响功能，影响补丁溯源）。【确证】

## 10. 数字复算（口径 → 值 → 方法/来源）

| 指标 | 值 | 复算方法 | 来源 | 置信 |
|---|---|---|---|---|
| 文件大小 | 952,192 B | os.path.getsize | `elf_meta.json` | 【确证】 |
| SHA-256 | 17629d24…6d2d01 | hashlib.sha256 | 同上 | 【确证】 |
| .dynsym 总项 / 有名 | 482 / 479 | dynsym.num_symbols；非空 name | `verify_report.json` | 【确证】 |
| 已定义导出 / 未定义导入 | 401 / 78 | st_shndx != SHN_UNDEF | 同上 | 【确证】 |
| 已定义 bind/type | GLOBAL 401；FUNC 398 / OBJECT 3 | Counter | 同上 | 【确证】 |
| QJS_* / QJS* 合计 | 41 / 43 | 前缀计数 | 同上 | 【确证】 |
| JS_ 前缀导出 | 161 | 前缀计数（组 163 含 __JS_ 2） | 同上 | 【确证】 |
| 上游源码中不存在的导出名 | 82 | 319+82=401；6 文件标识符集合 | `upstream_diff.json` | 【确证】 |
| DT_NEEDED 条数 | 5 | PT_DYNAMIC iter_tags | `elf_meta.json` | 【确证】 |
| rootfs 扫到 ELF / DT_NEEDED 消费者 | 1,069 / 7 | 服务器 rootfs_x 遍历 | `revdeps_rootfs.json` | 【确证】 |
| 框架 .js.bin | 5 | 仅 `etc/miniapp/resources/framework/**/*.js.bin` | `jsbin_parse.json` | 【确证】 |
| .rodata ≥4 字符可打印串 | 1,788 | 正则枚举 | `verify_report.json` | 【确证】 |
| 关键函数调用图条目 | 29 | KEY 列表 ∩ 导出 | `verify_report.json` | 【确证】 |

Proposal: numbers.json 新增 `quickjs_export_symbols_defined`=401（口径：`.dynsym` 已定义有名导出，全部 STB_GLOBAL；含内部符号），`quickjs_dynsym_named`=479，`quickjs_undefined_imports`=78，`quickjs_dt_needed_consumers`=7（rootfs_x 全量 1,069 ELF 的 DT_NEEDED 扫描），`quickjs_framework_js_bin`=5（/etc/miniapp/resources/framework 下 .js.bin；与 app_8001735023580768_js_bin=39 不同作用域），`quickjs_custom_exports_absent_upstream`=82，`quickjs_qjs_prefix_exports`=41（另 QJSMVVM* 2）。
Proposal: numbers.json 现有 258 键中没有 libquickjs 专属键，本卡未发现与既有值冲突；建议 `jsapi_core_classes`=16 等既有键口径不变。

## 11. 已知限制 / unknowns

1. 深度 II：未运行 JS、未调用 API、未挂载快照导出；运行时行为（快照生成、MVVM 钩子、模块加载回退）未验证。
2. /userdata 与 app 安装目录未扫描：应用随包 `libjsapi_*.so` 是否自带/加载另一份 QuickJS 未证实；rootfs_x 仅 3 个 libjsapi 文件。
3. recovery.img 等其它镜像未检查是否含第二份 libquickjs。
4. `dlopen` 使用者不可见（仅 DT_NEEDED）。
5. QJS_* 定制 API 的精确签名/语义（源码级）未取得，只能按反汇编与字符串定性。
6. 上游对比为“源码文本标识符”级：82 个缺失名是供应商新增/改名；无法排除 319 个同名函数内部的回补补丁。
7. int 字节码是否含完整性校验：静态未见校验和/签名代码与字符串，但仍属推断；`JS_ReadObject` 的 flags 实参（libfalcon 传入值）未在本桶解码（L3-01 只记录了调用点）。
8. `miniapp_cli` 的 /var/run/miniapp-dbg.socket 与 /tmp/httpdump.snapshot 的权限/生命周期未测。

## 12. 跨桶与冲突提案

- 与 **L3-01（libfalcon）** 一致项：`DT_NEEDED` 含 libquickjs；调用 `JS_ReadObject`/`JS_Eval`/`QJS_SetModuleName`/`JS_ResolveModule`/`QJS_FreeModuleDef`（本桶复算 libfalcon 导入 90 个，其中含上述全部）。【确证】（`consumer_imports.json`、`docs/L3-01-libfalcon.md` §5/§6）
Proposal: conflicts.md 登记「口径/措辞」条目——L3-01 §0 的「自带 QuickJS 运行时」与 §3 的「把 QuickJS 作为外部依赖」自相矛盾；本桶实测支持后者：`libfalcon.so` 的 `DT_NEEDED` 含 `libquickjs.so`，导入 90 个符号，非内嵌。建议 L3-01 改「依赖 libquickjs.so」。
- 与 W0 **L5-24** 无冲突：numbers.json `app_8001735023580768_js_bin`=39 为应用包内口径；本桶 5 为 rootfs 框架级口径。
- 与 W0 **L3-01** 的 `JS_NewRuntime failed` 串（0x8859e8）对应：libquickjs 侧 `JS_NewRuntime` 在 0xb9670，失败返回 NULL（调用方检查并报该串）。【推断】

## 13. 证据索引（`evidence/L3-02/manifest.json`）

| 证据 ID | 文件 | 内容 |
|---|---|---|
| E-e65d3c6a9708 | elf_meta.json | ELF 头/段/节/dynamic/verneed/.comment/符号计数（RPATH 已脱敏） |
| E-cffb0d02ff51 | verify_report.json | 复算总表 |
| E-3e97839c5066 | dynsym_named.tsv | .dynsym 479 行全表 |
| E-07a6ddaa50a5 | exports_defined.tsv | 401 个已定义导出全表 |
| E-d17138306777 | imports.tsv | 78 个未定义导入全表 |
| E-e4d7873163a6 | exports_grouped.tsv | 14 组分组全表（含符号名单） |
| E-f7fd6968b022 | key_strings.json | 关键字符串 |
| E-451673727459 | strings_rodata_all.txt | .rodata 全量可打印串 1,788 条 |
| E-1f957f40c26a | callgraph_keyfuncs.txt | 29 个关键函数调用图 |
| E-a2924a418130 | refs_keyfuncs.json | 关键函数字符串引用 |
| E-f590b7139960 | disasm_excerpts.txt | 6 段反汇编摘录（带字符串注释） |
| E-f08f4590e5a9 | upstream_diff.json | 上游 8900766 比对（319/82） |
| E-ec2e22cbdfcf | revdeps_rootfs.json | rootfs_x 全量 DT_NEEDED 扫描（1,069 ELF / 7 消费者） |
| E-c7792d7c1c50 | consumer_imports.json | 消费者导入符号明细（90/73/18/20/0/0/0） |
| E-003c81595b3e | jquickbase_check.json | 9 个 jquick_* 导入解析 |
| E-1520b7c6d0e1 | jsbin_parse.json | 5 个 .js.bin 头解析 |
| E-766bfeceeb08 | inventory_keys.json | inventory 相关条目 |
| E-adfba5ed26e9 | device_probe.txt | 设备只读探测输出 |
| E-96bc904483ca | README.md | 证据包说明与复现命令 |
| E-6b7c6eccefa9 / E-91fd9de35403 / E-395cccf14515 / E-cba1eccc0d90 | analyze_libquickjs.py / compare_upstream.py / parse_jsbin.py / disasm_excerpts.py | 复现脚本 |
| E-e9c9b47e465e / E-96d58a9fd384 / E-e5509abbb0b9 / E-eb95e0530d6f / E-2796051f76ad / E-9201df22950e | revdeps_scan.py / consumer_imports_scan.py / jquickbase_scan.py / inventory_extract.py / device_probe.sh / build_manifest.py | 扫描与打包脚本 |
