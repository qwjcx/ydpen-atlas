#!/bin/sh
# L0-01 SoC - read-only supplementary collection (DT props / OPP / RKNPU debugfs / DRM)
echo '===== dt_node_props ====='
for n in gpu@ff320000 npu@ff300000 rga@ff440000 rkvdec@ff340100 jpegd@ff450000 vop@ff400000 dsi@ffb10000 isp@ff3f0000 rkcif@ff3e0000 dmc dfi@ff4c0000 otp@ff930000 clock-controller@ff100000 power-management@ff258000 interrupt-controller@fe901000 bus-soc; do echo "---- $n"; for f in /proc/device-tree/$n/*; do [ -f "$f" ] || continue; b=$(basename "$f"); echo "  $b: $(tr '\0' ' ' < "$f" | head -c 160 | tr -cd ' -~')"; done; done
echo '===== dt_aliases ====='
for f in /proc/device-tree/aliases/*; do [ -f "$f" ] && echo "$(basename $f): $(tr '\0' ' ' < "$f")"; done
echo '===== dt_memory ====='
echo "memory reg hex: $(od -An -tx1 /proc/device-tree/memory/reg | tr '\n' ' ')"
echo '---- reserved-memory'
ls /proc/device-tree/reserved-memory/
for d in /proc/device-tree/reserved-memory/*; do [ -d "$d" ] && echo "$(basename $d): reghex=$(od -An -tx1 "$d/reg" 2>/dev/null | tr '\n' ' ') no-map=$([ -f "$d/no-map" ] && echo yes || echo no) reusable=$([ -f "$d/reusable" ] && echo yes || echo no)"; done
echo '===== dt_opp_tables ====='
for t in cpu0-opp-table gpu-opp-table npu-opp-table dmc-opp-table; do echo "---- $t"; for d in /proc/device-tree/$t/opp*; do [ -d "$d" ] || continue; echo "  $(basename $d): opp-hz-raw=$(od -An -tx1 "$d/opp-hz" | tr -d '\n ') microvolt-raw=$(od -An -tx1 "$d/opp-microvolt" 2>/dev/null | tr -d '\n ')"; done; done
echo '===== rknpu_debugfs ====='
for f in /sys/kernel/debug/rknpu/*; do [ -f "$f" ] && echo "$(basename $f): $(tr '\n' ' ' < "$f" 2>/dev/null | head -c 200)"; done
echo '===== dri ====='
for d in /sys/class/drm/card* /sys/class/drm/renderD*; do echo "$(basename $d): dev=$(cat $d/dev 2>/dev/null) device=$(basename $(readlink -f $d/device 2>/dev/null) 2>/dev/null)"; done
echo '===== platform_key ====='
for d in ff100000.clock-controller ff258000.power-management ff300000.npu ff300000.npu/drm ff320000.gpu ff340100.rkvdec ff3e0000.rkcif ff3f0000.isp ff400000.vop ff440000.rga ff450000.jpegd ff210000.serial; do if [ -e /sys/bus/platform/devices/$d ]; then echo "$d present driver=$(basename $(readlink /sys/bus/platform/devices/$d/driver 2>/dev/null) 2>/dev/null)"; else echo "$d absent"; fi; done
echo '===== gpu_node ====='
ls -d /sys/devices/platform/*gpu* /sys/devices/platform/*mali* 2>/dev/null
echo "gpu compatible: $(tr '\0' ' ' < /proc/device-tree/gpu@ff320000/compatible)"
echo "gpu status: $(tr '\0' ' ' < /proc/device-tree/gpu@ff320000/status)"
echo '===== iommus ====='
ls /sys/devices/platform/ | grep iommu
echo '===== dmesg_soc_lines ====='
dmesg | grep -Ei 'rk3562|rknpu|rockchip-dmc|rockchip-thermal|cpu cpu0|rockchip-bus|rockchip-dfi|rockchip-cpuinfo|Booting Linux|Machine model|SMP: Total|psci|GIC|rockchip-pm-domain|vop2|cpuinfo' | head -60
echo '===== thermal_trips ====='
for t in /sys/class/thermal/thermal_zone0/trip_point_*; do echo "$(basename $t): type=$(cat $t/type 2>/dev/null) temp=$(cat $t/temp 2>/dev/null)"; done
echo '===== end ====='