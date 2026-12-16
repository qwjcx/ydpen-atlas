#!/bin/sh
# X-05 read-only live probe. No writes to the device; all commands are ls/cat/grep/sha256sum/ps/readlink.
echo "# X-05 live read-only probe; kernel $(uname -r) $(uname -m)"
echo "date=$(date)"
echo "uptime_s=$(cut -d. -f1 /proc/uptime)"
echo "uid=$(id -u)"
echo '## firmware files (sha256, live)'
for f in /lib/firmware/*.bin /lib/firmware/*.txt /etc/firmware/*.bin; do [ -f "$f" ] && sha256sum "$f"; done
echo '## key module files (sha256, live)'
for f in /system/lib/modules/bes2600.ko /system/lib/modules/hynitron_touch.ko /system/lib/modules/gc05a2.ko /system/lib/modules/dw9714.ko /system/lib/modules/gs-da267.ko /system/lib/modules/dio4480.ko; do [ -f "$f" ] && sha256sum "$f"; done
echo '## firmware_class params / sysfs'
ls /sys/module/firmware_class/parameters 2>&1
for p in /sys/module/firmware_class/parameters/*; do echo "$p=$(cat $p 2>&1)"; done
ls -d /sys/class/firmware 2>&1
echo '## dmesg ring'
echo "dmesg_lines=$(dmesg | wc -l)"
echo "dmesg_firmware_matches=$(dmesg | grep -ci firmware)"
echo '## /proc/modules (peripheral-relevant)'
grep -E '^(gs_da267|dio4480|hci_uart|bluetooth|bes2600|mac80211|libarc4|cfg80211|rfkill_rk|rfkill|hynitron_touch|gc05a2|dw9714) ' /proc/modules
echo '## bes2600 + sdio + rfkill'
for p in /sys/module/bes2600/parameters/*; do echo "$p=$(cat $p 2>&1)"; done
ls /sys/bus/sdio/devices 2>&1
for d in /sys/bus/sdio/devices/*; do echo "$(basename $d) driver=$(basename $(readlink $d/driver)) vendor=$(cat $d/vendor) device=$(cat $d/device)"; done 2>&1
for r in /sys/class/rfkill/rfkill*; do echo "$(basename $r) name=$(cat $r/name) type=$(cat $r/type) state=$(cat $r/state) soft=$(cat $r/soft)"; done 2>&1
echo '## touch'
echo "1-001a_attrs=$(ls /sys/bus/i2c/devices/1-001a 2>&1 | tr '\n' ' ')"
ls /sys/kernel/touchscreen 2>&1; for p in /sys/kernel/touchscreen/*; do [ -f "$p" ] && echo "$p=$(cat $p 2>&1)"; done
echo "hynitron_touch_module_attrs=$(ls /sys/module/hynitron_touch 2>&1 | tr '\n' ' ')"
echo '## camera/vcm sysfs'
for d in 2-0037 2-000c 5-0030; do echo "-- $d attrs=$(ls /sys/bus/i2c/devices/$d 2>&1 | tr '\n' ' ')"; echo "driver=$(basename $(readlink /sys/bus/i2c/devices/$d/driver 2>/dev/null)) name=$(cat /sys/bus/i2c/devices/$d/name)"; done
for f in /proc/device-tree/i2c@ffa40000/sc2356@30/rockchip,camera-module-name /proc/device-tree/i2c@ffa40000/sc2356@30/rockchip,camera-module-lens-name /proc/device-tree/i2c@ffa10000/gc05a2@37/rockchip,camera-module-name /proc/device-tree/i2c@ffa10000/gc05a2@37/rockchip,camera-module-lens-name; do echo "$(basename $f)=$(tr -d '\0' < $f 2>&1)"; done
for f in /proc/device-tree/dsi@ffb10000/panel@0/panel-init-sequence /proc/device-tree/dsi@ffb10000/panel@0/panel-exit-sequence; do [ -e $f ] && echo "$(basename $f)_bytes=$(wc -c < $f)"; done
echo '## audio / smart-PA modules'
echo "module_names=$(ls /sys/module | grep -Ei 'aw883|aw8680|rk817|snd_soc' | tr '\n' ' ')"
echo "snd_soc_rk817_pa_mode=$(cat /sys/module/snd_soc_rk817/parameters/pa_mode 2>&1)"
echo "rk817_codec_driver=$(ls /sys/bus/platform/drivers/rk817-codec 2>&1 | tr '\n' ' ')"
echo '## gsensor / iio'
echo "gsensor_attrs=$(ls /sys/kernel/gsensor 2>&1 | tr '\n' ' ')"
for p in axis_data cali_data report_frequency wake_enable report_active; do echo "$p=$(cat /sys/kernel/gsensor/$p 2>&1)"; done
echo "gsensor_chip_id=$(cat /proc/gsensor/chip_id 2>&1)"
ls /sys/bus/iio/devices 2>&1; for d in /sys/bus/iio/devices/iio:device*; do echo "$(basename $d) name=$(cat $d/name 2>&1)"; done
echo '## kallsyms keyword counts'
for k in aw8680 aw883 cst3240 hynitron sc2356 gc05a2; do echo "$k=$(grep -ci $k /proc/kallsyms 2>/dev/null)"; done
grep -i 'cst3240' /proc/kallsyms | head -n 3
echo '## i2c clients and drivers'
for d in /sys/bus/i2c/devices/*; do [ -f $d/name ] && echo "$(basename $d) $(cat $d/name) $(basename $(readlink $d/driver 2>/dev/null) 2>/dev/null)"; done
ls /sys/bus/i2c/drivers | grep -Ei 'aw8680|aw883|gc05a2|dw9714|sc2356|hyn_ts|rk808|mir3da'
ls -d /sys/bus/i2c/devices/0-005c 2>&1
echo '## /data/cfg calibration/firmware data (root only)'
ls -la /data/cfg/bes2600* 2>&1
for f in /data/cfg/bes2600_factory.txt /data/cfg/bes2600_dpd.bin /data/cfg/bes2600_dpd_golden.bin; do [ -f $f ] && sha256sum $f; done
echo '## rkaiq 3A'
ps w | grep -E 'rkaiq_3A_server' | grep -v grep | head -n 4
for p in $(pidof rkaiq_3A_server 2>/dev/null); do echo "pid=$p cmd=$(tr '\0' ' ' < /proc/$p/cmdline)"; ls -l /proc/$p/fd 2>/dev/null | grep -E 'subdev|video|aiq' | awk '{print $9" -> "$11}' | head -n 24; done
ls -la /tmp/.rkaiq_3A /tmp/sensor.conf 2>&1
echo '## misc'
echo "scmi_fw_ver=$(cat /sys/devices/platform/firmware:scmi/firmware_version 2>&1)"
ls /sys/class/bluetooth 2>&1
ls -la /proc/config.gz 2>&1
echo '## interrupts (filtered)'
grep -Ei 'hynitron|gsensor|sdhci|rk817' /proc/interrupts | head -n 14
echo '## /proc/devices (filtered)'
grep -Ei 'bes|rfkill|iio' /proc/devices
echo END