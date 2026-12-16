# L0-03 显示与触摸 · 证据说明（EVIDENCE）

> 桶：L0-03（rubric C）｜snapshot：SNAP-2026-12-15｜证据均为 Tier 1 公开脱敏档。

## 1. 采集条件

- 静态原料：`fw_dump/meta/`（SNAP-2026-12-15 快照：dmesg.txt 3574 行、modules.txt、devices.txt、device_tree_ls.txt、uname.txt、cmdline.txt、mounts.txt）；`fw_dump/rootfs.tar`（rootfs）；服务器解包树 `rootfs_x`（/usr、/system、/oem 等合并视图）；仓库 `inventory.json`。
- 运行态只读补采：设备 SSH（端口 2222，root；只执行 ls/cat/readlink/od/head/grep/wc/find/ps 与读 /proc /sys /sys/kernel/debug）。采集时设备本地时间 2026-12-16 00:32–00:56 CST，同一轮开机（uname：Linux <pen-host> 5.10.160 #6 SMP Thu Apr 16 19:42:14 CST 2026 aarch64）。
- 采集时屏幕处于空闲熄屏态：`/tmp/.screen_state`=`screen_on=0`；`/sys/kernel/debug/dri/0/summary`=`Video Port0: DISABLED`；pwm `duty: 0 ns`；`/sys/class/backlight/backlight/actual_brightness`=255、`bl_power`=4。开机点亮态的显示链路仅由 dmesg（vop/dsi/panel）与设备树证明。
- 未做任何写操作：未写 brightness/bl_power/blank、未开关屏、未调用 miniapp/JS API、未 strace、未读触摸事件流。

## 2. 复现命令

```sh
# 运行态（PowerShell；<key> 为项目密钥路径，<pen-ip> 为设备地址）
Get-Content -Raw -Encoding UTF8 evidence/L0-03/probe_display.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s"
Get-Content -Raw -Encoding UTF8 evidence/L0-03/probe_display2.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s"
Get-Content -Raw -Encoding UTF8 evidence/L0-03/probe_display3.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s"
# rootfs 文本（服务器解包树；ROOTFS_X 指向 rootfs_x 绝对路径）
cat evidence/L0-03/probe_rootfs_text.sh | ssh <server> "ROOTFS_X=<rootfs_x> sh -s"
# 静态二进制：从 fw_dump/rootfs.tar 取 ./etc/miniapp/jsapis/libjsapi_export_core.so 与 ./oem/secondary/.../libjsapi_export.so；从 rootfs_x 取 hal-screen 等
python evidence/L0-03/dump_jsbrightness.py <libjsapi_export_core.so>
python evidence/L0-03/analyze_elf.py filter <libjsapi_export.so> "(?i)bright"
python evidence/L0-03/dump_deps.py <hal-screen> allstrings
python evidence/L0-03/dump_bin_strings.py <extracted-binaries-dir>
```

## 3. 文件与加工

| 文件 | 来源/加工 | 说明 |
|---|---|---|
| out1_live_sysfs_input.txt | probe_display.sh 输出（已删 SSH 警告行；主机名→<pen-host>） | /sys/class/{graphics,backlight,drm}、/dev/dri、debugfs dri、/proc/bus/input/devices、/dev/input/by-path、input4、i2c 1-001a、/etc/input-event-daemon.conf、DT backlight/dsi、fd 占用 |
| out2_rootfs_scripts.txt | probe_rootfs_text.sh 输出（rootfs_x 前缀替换为 rootfs_x/） | Orange 配置、screen_onoff/len_onoff.sh/screen_switch_drmmode/runLcdEsd/run_screen_test.sh/60-drm.rules、S99 片段、文件清单 |
| out3_jsbrightness_symbols.txt | dump_jsbrightness.py 输出 | libjsapi_export_core.so 的 dynsym 3189 条；15 个 JS*Proxy 类的 JQFunctionCallbackInfo 方法全表；JSBrightnessProxy 成员 14 个；字符串证据 |
| out4_binaries_strings.txt | dump_bin_strings.py 输出的关键字过滤结果 | hal-screen / screen_switch_nodrm / single_drm / drmdevice / input-event-handle / hynitron_touch.ko 的 strings |
| out5_live_dt_touch_debug.txt | probe_display2.sh 输出 | hynitron@1a 与 panel@0 的 DT 属性原始十六进制、hyn 模块 sysfs、debugfs dri 列表、framebuffer 计数、ps |
| out6_live_backlight_drm_summary.txt | probe_display3.sh 输出 | brightness-levels 字节数、DRM summary/state、debug pwm、/proc/interrupts、regulator 状态 |
| out7_hal_screen_elf.txt | dump_deps.py <hal-screen> allstrings | hal-screen 的 DT_NEEDED、导入符号、全部字符串（子命令与 ubus 主题） |
| out8_libydhal_devices_strings.txt | analyze_elf.py strings 过滤 | libydhal_devices.so 中 backlight/screen/input 相关字符串（sysfs 路径、亮度映射提示） |
| out9_yddal_brightness_strings.txt | libyddal_business_core.so strings 过滤（删除 1 行厂商构建路径，省略 _Z 修饰名行） | YBrightnessModule / YBrightnessModulePrivate / onScreenOnOff 等字符串 |
| out10_meta_dmesg_display.txt | fw_dump/meta/dmesg.txt 提取显示/触摸相关行（带原行号） | 3574 行中提取；含 vop/dsi/panel/backlight/lcd_gamma/hyn_ts 全生命周期行 |
| out11_meta_misc.txt | fw_dump/meta 静态摘录 | uname（主机名→<pen-host>）、cmdline、modules（hynitron_touch Live）、devices（13 input / 136 pts / 226 drm）、DT 顶层显示相关节点、input-event-daemon 挂载行 |
| out12_inventory_hits.txt | inventory.json 检索 | hyn/brightness/backlight/jsapi/screen/hal-screen 等 194 条命中（含文件类型/大小/符号链接目标） |
| out13_secondary_bright_syms.txt | analyze_elf.py filter <libjsapi_export.so> "(?i)bright" | 次级 JSAPI 库仅见 YDALAPI::YBrightnessModule::Instance/getScreenState 两个未定义引用，无 JSBrightnessProxy |

## 4. 脱敏（G5）

- 不含完整 SN、完整密钥、私钥、LAN 地址、本机绝对路径、厂商构建路径；SSH 主机警告行已剔除；主机名以 <pen-host> 替代；服务器 rootfs_x 绝对前缀替换为相对 `rootfs_x/`。
- out9 生成时按规则删除 1 行厂商构建路径（未入库）。
- 设备路径（/sys、/dev、/proc、/tmp）为设备内路径，保留。

## 5. 局限与深度

- 只读静态 + 只读运行态实测 → 深度 II；未做写屏/调光/触摸注入等受控实验，故不能定为 III。
- 采集时屏幕处于熄屏态，显示控制器运行时状态只代表该时刻；点亮态证据来自 dmesg。
- hynitron_touch.ko 字符串中出现 hyncheckbuf/hynfwupdate 等 sysfs 组名，但运行态 /sys/bus/i2c/devices/1-001a 下未见这些属性；是否创建失败/条件创建未知。
