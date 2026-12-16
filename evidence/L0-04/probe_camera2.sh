echo ===DT_SC2356_PROPS===
ls /proc/device-tree/i2c@ffa40000/sc2356@30/
echo ---compatible
tr '\0' ' ' < /proc/device-tree/i2c@ffa40000/sc2356@30/compatible; echo
echo ---name
tr '\0' ' ' < /proc/device-tree/i2c@ffa40000/sc2356@30/name; echo
echo ---reg
od -An -tx1 /proc/device-tree/i2c@ffa40000/sc2356@30/reg
echo ===DT_DPHY0===
ls /proc/device-tree/csi2-dphy0/; ls /proc/device-tree/csi2-dphy0/ports/port@0/ 2>/dev/null
echo ---dphy0 compatible
tr '\0' ' ' < /proc/device-tree/csi2-dphy0/compatible; echo
echo ===DT_RKCIF_LVDS===
ls /proc/device-tree/rkcif-mipi-lvds/ports/port@0/ 2>/dev/null; ls /proc/device-tree/rkcif-mipi-lvds/ports/ 2>/dev/null
echo ===DT_RKISP===
ls /proc/device-tree/rkisp-vir0/ports/ 2>/dev/null
echo ===SYS_MODULE===
ls -d /sys/module/sc2356 /sys/module/rkcif /sys/module/rkisp* /sys/module/video* /sys/module/rockchip* 2>/dev/null
echo ===V4L2_LIST===
v4l2-ctl --list-devices 2>&1 | head -80
echo ===MEDIA_TOPOLOGY===
for m in /dev/media0 /dev/media1 /dev/media2 /dev/media3; do echo "### $m"; media-ctl -d $m -p 2>&1 | grep -E 'driver|model|entity:|pad[0-9]|<-' | head -70; done
echo ===FD_CAPTURE===
ls -l /proc/483/fd 2>/dev/null | grep -E 'video|media' 
echo ===FD_RKAIQ===
ls -l /proc/411/fd 2>/dev/null | grep -E 'video|media'
echo ===DMESG_TAIL===
dmesg | grep -Ei 'sc2356|rkcif|rkisp-vir0' | tail -30
echo ===DMESG_WARN===
dmesg | grep -Ei 'sc2356.*(fail|error|overflow)|rkisp-vir0.*(fail|error)|rkcif.*(fail|error)' | head -20
echo ===DONE===