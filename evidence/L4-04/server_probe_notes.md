# 服务器只读探测记录（脱敏）

环境：分析服务器（地址脱敏），以只读方式查看 rootfs_x 解包树；未改动镜像或设备。
设备路径前缀记为 `<rootfs_x>`。

命令（通过本地脚本 stdin 送入 ssh，避免引号/管道转义问题）：

```sh
sudo readelf -Ws --dyn-syms <rootfs_x>/usr/lib/libjsapi_proxy.so | grep -E 'loadQJSModule|registerCModuleLoader'
sudo grep -rl register_jq_jsapi <rootfs_x>/usr/lib <rootfs_x>/oem/YoudaoDictPen/output/libs <rootfs_x>/usr/bin <rootfs_x>/usr/libexec
```

观察输出（原样摘录，已去掉主机名/地址）：

- `libjsapi_proxy.so` 导出 `_ZN6falcon13loadQJSModuleERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEP9JSContextS7_`（0x82540, 328 B）与 `_ZN6falcon13loadQJSModuleEP9JSContextRKNSt7__cxx1112basic_string...`（0x82300, 220 B），以及 `registerCModuleLoader`（0x81610, 308 B）。
- `libJQuickBase.so` / `libquickjs.so` / `libfalcon.so` / `liboem libyddal_business_core.so` / `miniapp` 均无 `loadQJSModule` 定义；libfalcon 只有 UND 引用（dynsym idx 471）。
- `libjsapi_proxy.so` 另导出 `jqutil::JQModuleEnv::CreateModule(JSContext*, JSModuleDef*, std::string const&)`（0x6d030, 1480 B）。
- 全树 grep `register_jq_jsapi` 仅命中 `libfalcon.so` 自身（即其导出符号表；没有其它二进制引用该名字）。

`falcon::loadQJSModule(std::string const&, JSContext*, JSContext*)` 反汇编要点（0x82540，由 probe_loadqjsmodule.py 复现）：

- 0x82588：在全局 std::map 中按模块名在一次 std::map<string, JSModuleDef*(*)(JSContext*, std::string&)> 里查找（`_Rb_tree...find`）；0x825c0：`blr x2` 调用命中的函数指针。
- 0x825d4–0x82660：第二个 map（key 为 JSContext* 的 map<string, JSModuleDef*(*)(JSContext*, char const*)>）查找到则 `blr x2`。
- 0x82684：未命中时尾调用 0x2c830（不在本卡范围）。

结论：libfalcon 的 `register_jq_jsapi` 通过 libjsapi_proxy 的 `registerCModuleLoader(name, fn)` 把 13 个 jq 模块的 wrapper 登记进该全局 map；`falcon::JSModuleLoader::qjs_module_loader/@0x615480` → `falcon::loadQJSModule`（libjsapi_proxy）→ 命中 wrapper（libfalcon 0x75e360 等）→ `JS_NewCModule`/`JS_AddModuleExport` → cmod init → `jq::JSModuleEnv::CreateModule` → `jq::*_init`。

`register_jq_jsapi` 自身的触发点未定位：libfalcon .text 内无 BL/ADRP+GOT/重定位指向 0x75e3e0（见 jq_xrefs.json / jq_callers.json / jq_thunk_xrefs.json 均为 0 或仅自身 PLT 桩 0x270de0 无调用者），且其它库无该符号引用 → 疑似由外部 dlsym/字符串拼接调用或运行时注册，列为【未知】。

`storage_init`（0x78bb20，4 B）是单条 `b 0x78a000` 尾跳；实际注册体在 0x78a000–0x78ac90（0xc90 B），已纳入 trace_registration.py 的 storage_body。