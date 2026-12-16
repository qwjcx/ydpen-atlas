echo ===V4L===
for d in /sys/class/video4linux/video*; do
  n=${d##*/}
  name=$(cat $d/name)
  dev=$(readlink -f $d/device)
  drv=$(readlink -f $d/device/driver)
  echo "$n|$name|$dev|$drv|$(cat $d/dev)"
done
echo ===V4L_COUNT===
ls -d /sys/class/video4linux/video* | wc -l
echo ===DEVVIDEO_COUNT===
ls /dev/video* 2>/dev/null | wc -l
echo ===VIDEO0_ATTRS===
ls /sys/class/video4linux/video0/
echo ===I2C_5_0030===
ls -l /sys/bus/i2c/devices/5-0030/
echo ===I2C_5_0030_LINKS===
echo driver=$(readlink -f /sys/bus/i2c/devices/5-0030/driver)
echo of_node=$(readlink -f /sys/bus/i2c/devices/5-0030/of_node)
echo name=$(cat /sys/bus/i2c/devices/5-0030/name 2>/dev/null)
echo modalias=$(cat /sys/bus/i2c/devices/5-0030/modalias 2>/dev/null)
echo ===I2C5===
echo i2c5_of=$(readlink -f /sys/bus/i2c/devices/i2c-5/of_node)
echo i2c5_name=$(cat /sys/bus/i2c/devices/i2c-5/name)
echo ===I2C_LIST===
for x in /sys/bus/i2c/devices/*-*; do echo "${x##*/}|$(cat $x/name 2>/dev/null)|$(readlink -f $x/driver 2>/dev/null)"; done
echo ===MEDIA===
ls -l /dev/media* 2>/dev/null; ls /sys/class/media* 2>/dev/null
echo ===TOOLS===
which v4l2-ctl media-ctl 2>&1; echo which_exit=$?
echo ===MODULES===
grep -Ei 'rkcif|rkisp|sc2356|dphy|video|rkaiq' /proc/modules
echo ===DMESG===
dmesg | grep -Ei 'sc2356|rkcif|rkisp|csi2-dphy' | head -100
echo ===DT_SC2356===
grep -rl sc2356 /proc/device-tree 2>/dev/null | head -20
echo ===DT_CAMERA_NODES===
ls -d /proc/device-tree/csi2-dphy* /proc/device-tree/*rkcif* /proc/device-tree/*rkisp* /proc/device-tree/*sc2356* /proc/device-tree/*cam* 2>/dev/null
echo ===PROC_DEVICES===
grep -Ei 'video|media|rga|mpp' /proc/devices
echo ===PS_CAM===
ps -ef | grep -Ei 'rkaiq|CaptureFrame|runCapFrame' | grep -v grep
echo ===DONE===