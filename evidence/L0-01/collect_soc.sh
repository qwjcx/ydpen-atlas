#!/bin/sh
# L0-01 SoC与总线 · 只读采集脚本（设备端 /proc /sys / 设备树）
# 用法: Get-Content -Raw collect_soc.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s"
sec(){ echo; echo "===== $1 ====="; }
sec uname; uname -a
sec cpuinfo_filtered; grep -v '^Serial' /proc/cpuinfo
sec soc0; for f in /sys/devices/soc0/*; do [ -f "$f" ] && echo "$(basename $f): $(cat $f 2>/dev/null)"; done
sec cpu_present_online; echo -n 'present: '; cat /sys/devices/system/cpu/present; echo -n 'online: '; cat /sys/devices/system/cpu/online; echo -n 'possible: '; cat /sys/devices/system/cpu/possible
sec cpufreq_policy0; for f in /sys/devices/system/cpu/cpufreq/policy0/*; do [ -f "$f" ] && echo "$(basename $f): $(tr '\n' ' ' < $f 2>/dev/null)"; done
sec cpufreq_cpu0; for f in /sys/devices/system/cpu/cpu0/cpufreq/*; do [ -f "$f" ] && echo "$(basename $f): $(tr '\n' ' ' < $f 2>/dev/null)"; done
sec cpu_topology; for c in 0 1 2 3; do echo "-- cpu$c"; for f in /sys/devices/system/cpu/cpu$c/topology/*; do [ -f "$f" ] && echo "  $(basename $f): $(cat $f 2>/dev/null)"; done; done
sec cpu_capacity; for c in 0 1 2 3; do echo "cpu$c capacity: $(cat /sys/devices/system/cpu/cpu$c/cpu_capacity 2>/dev/null)"; done
sec cpuidle; ls /sys/devices/system/cpu/cpuidle 2>/dev/null; for c in 0; do ls /sys/devices/system/cpu/cpu$c/cpuidle 2>/dev/null; done
sec cpu_cache; for c in 0; do for d in /sys/devices/system/cpu/cpu$c/cache/index*; do [ -d "$d" ] && echo "$d: level=$(cat $d/level 2>/dev/null) type=$(cat $d/type 2>/dev/null) size=$(cat $d/size 2>/dev/null) ways=$(cat $d/ways_of_associativity 2>/dev/null) line=$(cat $d/coherency_line_size 2>/dev/null)"; done; done
sec dt_root; for f in model compatible; do echo -n "$f: "; tr '\0' ' ' < /proc/device-tree/$f; echo; done
sec dt_chosen; tr '\0' '\n' < /proc/device-tree/chosen/bootargs 2>/dev/null
sec dt_cpus; ls /proc/device-tree/cpus; for f in /proc/device-tree/cpus/cpu@*/compatible /proc/device-tree/cpus/cpu@*/enable-method /proc/device-tree/cpus/cpu@*/reg; do [ -f "$f" ] && echo "${f#/proc/device-tree/}: $(tr '\0' ' ' < $f | od -An -tx1 | tr '\n' ' ')"; done
sec dt_compat_map; find /proc/device-tree -maxdepth 3 -name compatible | sort | while read f; do printf '%s | ' "${f#/proc/device-tree/}"; tr '\0' ' ' < "$f"; echo; done
sec dt_status; for n in gpu@ff320000 npu@ff300000 dsi@ffb10000 vop@ff400000 rkvdec@ff340100 rga@ff440000 jpegd@ff450000 isp@ff3f0000 rkcif@ff3e0000 memory dmc bus-soc; do echo -n "$n status: "; cat /proc/device-tree/$n/status 2>/dev/null || echo -n '(none)'; echo; done
sec dt_bus_soc; ls /proc/device-tree/bus-soc 2>/dev/null; for f in /proc/device-tree/bus-soc/*; do [ -f "$f" ] && echo "$(basename $f): $(tr '\0' ' ' < $f | head -c 300)"; done
sec dt_compat_counts; total=$(find /proc/device-tree -name compatible | wc -l); echo "compatible_props=$total"
sec devfreq; for d in /sys/class/devfreq/*; do echo "-- $(basename $d)"; for f in cur_freq min_freq max_freq available_frequencies available_governors governor load polling_interval; do [ -f "$d/$f" ] && echo "  $f: $(tr '\n' ' ' < $d/$f 2>/dev/null)"; done; echo "  device: $(basename $(readlink $d/device 2>/dev/null) 2>/dev/null)"; done
sec thermal; for z in /sys/class/thermal/thermal_zone*; do echo "$(basename $z): type=$(cat $z/type 2>/dev/null) temp=$(cat $z/temp 2>/dev/null) policy=$(cat $z/policy 2>/dev/null)"; done; for c in /sys/class/thermal/cooling_device*; do echo "$(basename $c): type=$(cat $c/type 2>/dev/null) cur=$(cat $c/cur_state 2>/dev/null) max=$(cat $c/max_state 2>/dev/null)"; done
sec opp_debug; ls /sys/kernel/debug/opp 2>/dev/null; cat /sys/kernel/debug/opp/opp_summary 2>/dev/null
sec platform_devices_drivers; for d in /sys/bus/platform/devices/*; do drv=$(basename $(readlink $d/driver 2>/dev/null) 2>/dev/null); echo "$(basename $d) -> ${drv:-none}"; done
sec platform_drivers; ls /sys/bus/platform/drivers
sec i2c_devices; for d in /sys/bus/i2c/devices/*; do echo "$(basename $d) name=$(cat $d/name 2>/dev/null) driver=$(basename $(readlink $d/driver 2>/dev/null) 2>/dev/null)"; done
sec i2c_adapters; for a in /sys/class/i2c-adapter/i2c-*; do echo "$(basename $a) name=$(cat $a/name 2>/dev/null) base=$(cat $a/of_node/reg 2>/dev/null | od -An -tx1)"; done
sec spi_devices; for d in /sys/bus/spi/devices/*; do echo "$(basename $d) modalias=$(cat $d/modalias 2>/dev/null) driver=$(basename $(readlink $d/driver 2>/dev/null) 2>/dev/null)"; done
sec mmc; for d in /sys/class/mmc_host/mmc*; do echo "-- $(basename $d)"; for c in $d/mmc*:; do [ -d "$c" ] && echo "  $(basename $c) name=$(cat $c/name 2>/dev/null) type=$(cat $c/type 2>/dev/null) serial_skipped=1"; done; echo "  of_node=$(readlink $d/device/of_node 2>/dev/null)"; done
sec clocks; head -3 /sys/kernel/debug/clk/clk_summary 2>/dev/null; echo "total_clk_rows=$(wc -l < /sys/kernel/debug/clk/clk_summary 2>/dev/null)"; grep -Ei 'cpu|npu|gpu|ddr|dmc|aclk_|hclk_|pclk_|sclk_|vop|rga|isp|cif|vdec|jpeg|emmc|sdmmc|usb|uart|i2c|spi' /sys/kernel/debug/clk/clk_summary 2>/dev/null | head -160
sec interrupts; cat /proc/interrupts
sec iomem; cat /proc/iomem
sec nvidia_npu; ls /sys/devices/platform/ff300000.npu 2>/dev/null; echo "driver=$(basename $(readlink /sys/devices/platform/ff300000.npu/driver 2>/dev/null) 2>/dev/null)"; ls /dev/rknpu* /dev/dri 2>/dev/null; ls /sys/kernel/debug/rknpu 2>/dev/null
sec gpu; ls /sys/devices/platform/ff320000.gpu 2>/dev/null; echo "driver=$(basename $(readlink /sys/devices/platform/ff320000.gpu/driver 2>/dev/null) 2>/dev/null)"; ls -l /dev/dri 2>/dev/null; for f in /sys/kernel/debug/dri/0/name /sys/kernel/debug/dri/0/clients; do [ -f "$f" ] && echo "-- $f" && cat "$f"; done; ls /sys/kernel/debug/dri 2>/dev/null
sec pm_genpd; for f in /sys/kernel/debug/pm_genpd/pm_genpd_summary /sys/kernel/debug/pm_genpd/summary; do [ -f "$f" ] && echo "-- $f" && cat "$f"; done; ls /sys/kernel/debug/pm_genpd 2>/dev/null; ls /sys/kernel/debug/power 2>/dev/null
sec modules_count; grep -c . /proc/modules; awk '{print $1}' /proc/modules | tr '\n' ' '; echo
sec builtin_drivers; ls /sys/bus/platform/drivers | tr '\n' ' '; echo
sec rknn_userspace; ls /usr/lib/librknn* /usr/lib/libmali* /usr/lib/libGLES* /usr/lib/libEGL* /usr/lib/libvulkan* /usr/lib/librga* /usr/lib/libdrm* 2>/dev/null
sec end; echo done